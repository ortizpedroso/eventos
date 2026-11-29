"""Identificação do organizador para o comprador (Decreto 7.962/2013).

Pessoa jurídica: razão social, CNPJ e endereço aparecem na página do evento.
Pessoa física: só o nome é público; CPF e endereço vão no comprovante enviado ao comprador (LGPD).
"""

from __future__ import annotations

from app.models import Usuario
from app.utils.cpf import formatar_documento


def _nome(org: Usuario) -> str:
    return (org.fiscal_nome or org.nome or "").strip()


def identificacao_publica(org: Usuario | None) -> dict | None:
    doc = (getattr(org, "fiscal_documento", None) or "") if org else ""
    if len(doc) != 14:
        return None
    return {"nome": _nome(org), "documento": formatar_documento(doc), "endereco": org.fiscal_endereco}


def linha_comprovante(org: Usuario | None) -> str | None:
    doc = (getattr(org, "fiscal_documento", None) or "") if org else ""
    if not doc:
        return None
    rotulo = "CNPJ" if len(doc) == 14 else "CPF"
    partes = [_nome(org), f"{rotulo} {formatar_documento(doc)}", (org.fiscal_endereco or "").strip()]
    return " · ".join(p for p in partes if p)
