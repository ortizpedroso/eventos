"""Códigos QR e validação de check-in."""

from __future__ import annotations

import hashlib
import hmac
import re
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models import Evento, Ingresso, Usuario
from config.settings import CHECKIN_REQUIRE_SIGNED, settings

_PREFIX = "EBR1"
_UUID_RE = re.compile(
    r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}",
    re.I,
)


def _secret() -> bytes:
    key = (settings.SECRET_KEY or "").strip()
    if not key:
        if CHECKIN_REQUIRE_SIGNED:
            raise RuntimeError("SECRET_KEY é obrigatória para check-in assinado")
        key = "dev-insecure-checkin"
    return key.encode("utf-8")


def assinatura_ingresso(ingresso_id: str, versao: int = 0) -> str:
    # 20 chars hex = 80 bits de entropia (recomendado para HMAC truncado).
    mensagem = ingresso_id if versao == 0 else f"{ingresso_id}:{versao}"
    return hmac.new(_secret(), mensagem.encode("utf-8"), hashlib.sha256).hexdigest()[:20]


def _assinatura_legada_ingresso(ingresso_id: str) -> str:
    """Formato anterior (12 chars/48 bits) — mantido só para validar QR Codes já emitidos

    antes desta mudança. Novos códigos (codigo_checkin) sempre usam assinatura_ingresso (20 chars).
    """
    return hmac.new(_secret(), ingresso_id.encode("utf-8"), hashlib.sha256).hexdigest()[:12]


CODIGO_SUBSTITUIDO = (
    "Este código foi substituído porque o ingresso foi repassado. Peça ao titular atual o código mais recente."
)


def codigo_checkin(ingresso_id: str, versao: int = 0) -> str:
    """Versão 0 mantém o formato original; cada repasse gera uma versão nova com outra assinatura."""
    if versao:
        return f"{_PREFIX}:{ingresso_id}:{versao}:{assinatura_ingresso(ingresso_id, versao)}"
    return f"{_PREFIX}:{ingresso_id}:{assinatura_ingresso(ingresso_id)}"


def ingresso_qr_payload(ingresso_id: str, versao: int = 0) -> str:
    """Payload no QR (compatível com leitura manual e URL legada)."""
    return codigo_checkin(ingresso_id, versao)


def exigir_codigo_vigente(versao_lida: int, ingresso: Ingresso) -> None:
    if versao_lida != (ingresso.codigo_versao or 0):
        raise ValueError(CODIGO_SUBSTITUIDO)


def normalizar_codigo_lido(codigo: str) -> str:
    """Extrai EBR1:… de URL (QR lido pela câmera), query ?c= ou texto livre."""
    raw = (codigo or "").strip()
    if not raw:
        return raw
    if raw.startswith(f"{_PREFIX}:"):
        return raw

    if "c=" in raw:
        from urllib.parse import parse_qs, unquote, urlparse

        try:
            parsed = urlparse(raw if "://" in raw else f"http://local/?{raw.lstrip('?')}")
            qs = parse_qs(parsed.query)
            if qs.get("c"):
                return unquote(qs["c"][0]).strip()
        except Exception:
            pass

    marker = f"{_PREFIX}:"
    if marker in raw:
        return raw[raw.find(marker) :]

    return raw


def extrair_codigo(codigo: str) -> tuple[str, int] | None:
    """(ingresso_id, versão do código) se a assinatura confere; a versão é comparada com a do ingresso depois."""
    raw = normalizar_codigo_lido(codigo)
    if not raw:
        return None

    if raw.startswith(f"{_PREFIX}:"):
        parts = [p.strip() for p in raw.split(":")]
        if len(parts) == 3:
            iid, sig = parts[1], parts[2]
            if iid and sig and (sig == assinatura_ingresso(iid) or sig == _assinatura_legada_ingresso(iid)):
                return iid, 0
        if len(parts) == 4 and parts[2].isdigit():
            iid, versao, sig = parts[1], int(parts[2]), parts[3]
            if iid and versao > 0 and sig == assinatura_ingresso(iid, versao):
                return iid, versao
        return None

    if CHECKIN_REQUIRE_SIGNED:
        return None

    m = _UUID_RE.search(raw)
    if m:
        return m.group(0), 0

    try:
        from uuid import UUID

        UUID(raw)
        return raw, 0
    except ValueError:
        return None


def extrair_ingresso_id(codigo: str) -> str | None:
    lido = extrair_codigo(codigo)
    return lido[0] if lido else None


def realizar_checkin(
    db: Session,
    organizador: Usuario,
    codigo: str,
) -> dict:
    lido = extrair_codigo(codigo)
    if not lido:
        raise ValueError("Código inválido ou ingresso não reconhecido.")
    ingresso_id, versao_lida = lido

    # SELECT FOR UPDATE: evita dupla validação quando dois leitores de QR
    # scanneiam o mesmo ingresso simultaneamente em portarias com filas paralelas.
    ingresso = (
        db.query(Ingresso)
        .filter(Ingresso.id == ingresso_id)
        .with_for_update()
        .first()
    )
    if not ingresso:
        raise ValueError("Ingresso não encontrado.")
    exigir_codigo_vigente(versao_lida, ingresso)

    evento = db.get(Evento, ingresso.evento_id)
    if not evento or evento.organizador_id != organizador.id:
        raise ValueError("Este ingresso não pertence aos seus eventos.")

    st = (ingresso.status or "").lower()
    if st == "usado":
        return {
            "ok": False,
            "ja_utilizado": True,
            "ingresso_id": ingresso.id,
            "participante_nome": ingresso.participante_nome,
            "evento_nome": evento.nome,
            "checkin_em": ingresso.checkin_em.isoformat() if ingresso.checkin_em else None,
            "mensagem": "Ingresso já validado na entrada.",
        }
    if st != "pago":
        raise ValueError(f"Ingresso com status «{st}» não pode entrar (aguardando pagamento ou cancelado).")

    agora = datetime.now(timezone.utc).replace(tzinfo=None)
    ingresso.status = "usado"
    ingresso.checkin_em = agora
    ingresso.checkin_por_id = organizador.id
    db.commit()
    db.refresh(ingresso)

    return {
        "ok": True,
        "ja_utilizado": False,
        "ingresso_id": ingresso.id,
        "participante_nome": ingresso.participante_nome,
        "evento_nome": evento.nome,
        "checkin_em": agora.isoformat(),
        "mensagem": "Check-in realizado com sucesso.",
    }


def realizar_checkin_portaria(
    db: Session,
    evento_id: str,
    codigo: str,
) -> dict:
    """Validação via link da portaria (sem login do colaborador)."""
    evento = db.get(Evento, evento_id)
    if not evento:
        raise ValueError("Evento não encontrado.")

    lido = extrair_codigo(codigo)
    if not lido:
        raise ValueError("Código inválido ou ingresso não reconhecido.")
    ingresso_id, versao_lida = lido

    # SELECT FOR UPDATE: evita dupla validação concorrente na portaria.
    ingresso = (
        db.query(Ingresso)
        .filter(Ingresso.id == ingresso_id)
        .with_for_update()
        .first()
    )
    if not ingresso:
        raise ValueError("Ingresso não encontrado.")
    exigir_codigo_vigente(versao_lida, ingresso)

    if ingresso.evento_id != evento.id:
        raise ValueError("Este ingresso é de outro evento.")

    st = (ingresso.status or "").lower()
    if st == "usado":
        return {
            "ok": False,
            "ja_utilizado": True,
            "ingresso_id": ingresso.id,
            "participante_nome": ingresso.participante_nome,
            "evento_nome": evento.nome,
            "checkin_em": ingresso.checkin_em.isoformat() if ingresso.checkin_em else None,
            "mensagem": "Ingresso já validado na entrada.",
        }
    if st != "pago":
        raise ValueError(f"Ingresso com status «{st}» não pode entrar (aguardando pagamento ou cancelado).")

    agora = datetime.now(timezone.utc).replace(tzinfo=None)
    ingresso.status = "usado"
    ingresso.checkin_em = agora
    ingresso.checkin_por_id = evento.organizador_id
    db.commit()
    db.refresh(ingresso)

    return {
        "ok": True,
        "ja_utilizado": False,
        "ingresso_id": ingresso.id,
        "participante_nome": ingresso.participante_nome,
        "evento_nome": evento.nome,
        "checkin_em": agora.isoformat(),
        "mensagem": "Entrada liberada.",
    }


def _codigo_atual(db: Session, ingresso_id: str) -> str:
    ingresso = db.get(Ingresso, ingresso_id)
    return codigo_checkin(ingresso_id, (ingresso.codigo_versao or 0) if ingresso else 0)


def realizar_checkin_por_id(
    db: Session,
    organizador: Usuario,
    ingresso_id: str,
) -> dict:
    """Check-in a partir da busca manual (organizador autenticado)."""
    return realizar_checkin(db, organizador, _codigo_atual(db, ingresso_id))


def realizar_checkin_portaria_por_id(
    db: Session,
    evento_id: str,
    ingresso_id: str,
) -> dict:
    """Check-in a partir da busca manual (link da portaria)."""
    return realizar_checkin_portaria(db, evento_id, _codigo_atual(db, ingresso_id))


def listar_ids_validos_portaria(db: Session, evento_id: str) -> list[dict]:
    """IDs e status dos ingressos do evento, para pré-carregar validação offline na portaria."""
    linhas = (
        db.query(Ingresso.id, Ingresso.status)
        .filter(Ingresso.evento_id == evento_id, Ingresso.status.in_(("pago", "usado")))
        .all()
    )
    return [{"ingresso_id": iid, "status": status} for iid, status in linhas]
