import logging
from datetime import datetime

from fastapi import APIRouter, HTTPException, Depends, Query, Request, Response
from app.deps.rate_limit import rate_limit_pdv_reenviar
from sqlalchemy.orm import Session, selectinload
from sqlalchemy import or_
from slugify import slugify

from app.models import Evento, EventoCupom, Usuario, get_db
from app.schemas.cupom import CupomResponse, CupomWrite
from app.schemas.evento import (
    AtualizarEventoRequest,
    CriarEventoRequest,
    EventoPublicadoUpdate,
    EventoResponse,
    montar_evento_response,
)
from app.routes.auth import get_usuario_atual, get_usuario_atual_opcional
from app.services.ingresso_lotes import (
    contar_ocupacao_por_lotes,
    criar_lotes_iniciais,
    sincronizar_preco_ingresso_evento,
    substituir_lotes_evento,
)
from app.services.evento_portaria import (
    garantir_checkin_token,
    gerar_checkin_token,
    regenerar_checkin_token,
    url_portaria,
)
from app.services.evento_vitrine import evento_parece_teste, filtrar_vitrine_plataforma
from app.services.moderacao_evento import exigir_evento_nao_suspenso
from app.services.registro_acesso import registrar_acesso
from app.utils.evento_cidade import resolver_cidade
from app.utils.public_errors import LISTA_EVENTOS_CLIENTE

logger = logging.getLogger(__name__)
router = APIRouter()


def _montar_lista_eventos(db: Session, eventos: list[Evento]) -> list[EventoResponse]:
    lote_ids = [l.id for e in eventos for l in e.ingresso_lotes]
    occ = contar_ocupacao_por_lotes(db, lote_ids)
    return [montar_evento_response(db, e, ocupacao_por_lote=occ) for e in eventos]


def _slug_unico(db: Session, nome: str) -> str:
    base = slugify(nome) or "evento"
    slug = base
    n = 1
    while db.query(Evento).filter(Evento.slug == slug).first():
        slug = f"{base}-{n}"
        n += 1
    return slug

@router.post("/criar", response_model=EventoResponse)
async def criar_evento(
    evento_data: CriarEventoRequest,
    request: Request,
    usuario_atual: Usuario = Depends(get_usuario_atual),
    db: Session = Depends(get_db)
):
    """Cria novo evento"""

    logger.info(f"Criando evento: {evento_data.nome} pelo usuário {usuario_atual.id}")

    if usuario_atual.tipo != "organizador":
        raise HTTPException(status_code=403, detail="Apenas organizadores podem criar eventos")

    slug = _slug_unico(db, evento_data.nome)
    novo_evento = Evento(
        nome=evento_data.nome,
        descricao=evento_data.descricao,
        data_inicio=evento_data.data_inicio,
        data_fim=evento_data.data_fim or evento_data.data_inicio,
        local=evento_data.local,
        cidade=resolver_cidade(evento_data.cidade, evento_data.local),
        imagem_url=evento_data.imagem_url,
        contato_telefone=evento_data.contato_telefone,
        contato_email=evento_data.contato_email,
        preco_ingresso=evento_data.preco_ingresso,
        categoria=evento_data.categoria.strip() or "Outros",
        mensagem_confirmacao=evento_data.mensagem_confirmacao,
        classificacao_etaria=evento_data.classificacao_etaria,
        o_que_levar=evento_data.o_que_levar,
        estacionamento=evento_data.estacionamento,
        organizador_id=usuario_atual.id,
        asaas_wallet_id=usuario_atual.asaas_wallet_id,
        slug=slug,
        publicado=evento_data.publicado,
        limite_ingressos_por_cpf=evento_data.limite_ingressos_por_cpf,
        urgencia_modo=evento_data.urgencia_modo,
        parcelamento_habilitado=evento_data.parcelamento_habilitado,
        parcelamento_max=evento_data.parcelamento_max,
        repasse_parcelamento=evento_data.repasse_parcelamento,
        aceita_interesse=evento_data.aceita_interesse,
        lista_espera_habilitada=evento_data.lista_espera_habilitada,
        lista_espera_prazo_horas=evento_data.lista_espera_prazo_horas,
        checkin_token=gerar_checkin_token(),
    )

    db.add(novo_evento)
    db.flush()

    if evento_data.ingresso_lotes:
        itens = [l.model_dump() for l in evento_data.ingresso_lotes]
        substituir_lotes_evento(db, novo_evento, itens)
    else:
        criar_lotes_iniciais(db, novo_evento, float(evento_data.preco_ingresso))

    from app.services.evento_repasse import validar_publicacao_evento_pago
    from app.services.organizador_asaas import atualizar_status_repasse_organizador

    usuario_atual = atualizar_status_repasse_organizador(db, usuario_atual)
    validar_publicacao_evento_pago(db, usuario_atual, novo_evento, evento_data.publicado)

    if evento_data.galeria_urls is not None:
        from app.services.evento_galeria import substituir_galeria

        try:
            substituir_galeria(db, novo_evento, evento_data.galeria_urls)
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e)) from e

    db.commit()
    db.refresh(novo_evento)

    logger.info(f"Evento criado: {novo_evento.id} (slug: {novo_evento.slug})")
    registrar_acesso(db, request, "evento_criado", usuario_id=usuario_atual.id, referencia=novo_evento.id)
    if novo_evento.publicado:
        registrar_acesso(db, request, "evento_publicado", usuario_id=usuario_atual.id, referencia=novo_evento.id)

    from app.services.ingresso_lotes import evento_tem_venda_aberta
    from app.services.lista_interesse import deve_notificar_abertura, notificar_abertura_vendas

    if deve_notificar_abertura(
        novo_evento,
        era_publicado=False,
        tinha_venda_aberta=False,
        tem_venda_aberta=evento_tem_venda_aberta(db, novo_evento),
    ):
        notificar_abertura_vendas(db, novo_evento)

    return montar_evento_response(db, novo_evento)


@router.patch("/id/{evento_id}", response_model=EventoResponse)
async def atualizar_evento(
    evento_id: str,
    body: AtualizarEventoRequest,
    request: Request,
    usuario_atual: Usuario = Depends(get_usuario_atual),
    db: Session = Depends(get_db),
):
    """Atualiza dados do evento. Apenas o organizador dono. O slug (URL) não muda."""

    if usuario_atual.tipo != "organizador":
        raise HTTPException(status_code=403, detail="Apenas organizadores podem editar eventos")

    evento = db.get(Evento, evento_id)
    if not evento:
        raise HTTPException(status_code=404, detail="Evento não encontrado")
    if evento.organizador_id != usuario_atual.id:
        raise HTTPException(status_code=403, detail="Sem permissão para editar este evento")

    era_publicado = evento.publicado
    from app.services.ingresso_lotes import evento_tem_venda_aberta

    tinha_venda_aberta = evento_tem_venda_aberta(db, evento) if era_publicado else False

    evento.nome = body.nome
    evento.descricao = body.descricao
    evento.data_inicio = body.data_inicio
    evento.data_fim = body.data_fim or body.data_inicio
    evento.local = body.local
    evento.cidade = resolver_cidade(body.cidade, body.local)
    from app.utils.imagem_url import validar_imagem_url_se_alterada

    try:
        evento.imagem_url = validar_imagem_url_se_alterada(body.imagem_url, evento.imagem_url)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    evento.contato_telefone = body.contato_telefone
    evento.contato_email = body.contato_email
    evento.preco_ingresso = body.preco_ingresso
    evento.categoria = body.categoria.strip() or "Outros"
    evento.mensagem_confirmacao = body.mensagem_confirmacao
    if "classificacao_etaria" in body.model_fields_set:
        evento.classificacao_etaria = body.classificacao_etaria
    if "o_que_levar" in body.model_fields_set:
        evento.o_que_levar = body.o_que_levar
    if "estacionamento" in body.model_fields_set:
        evento.estacionamento = body.estacionamento
    if body.publicado is not None:
        evento.publicado = body.publicado
    if evento.publicado:
        exigir_evento_nao_suspenso(evento)
    if "limite_ingressos_por_cpf" in body.model_fields_set:
        evento.limite_ingressos_por_cpf = body.limite_ingressos_por_cpf

    if "urgencia_modo" in body.model_fields_set:
        evento.urgencia_modo = body.urgencia_modo
    if "parcelamento_habilitado" in body.model_fields_set:
        evento.parcelamento_habilitado = body.parcelamento_habilitado
    if "parcelamento_max" in body.model_fields_set:
        evento.parcelamento_max = body.parcelamento_max
    if "repasse_parcelamento" in body.model_fields_set:
        evento.repasse_parcelamento = body.repasse_parcelamento
    if "aceita_interesse" in body.model_fields_set:
        evento.aceita_interesse = body.aceita_interesse
    if "lista_espera_habilitada" in body.model_fields_set:
        desabilitou_espera = evento.lista_espera_habilitada and not body.lista_espera_habilitada
        evento.lista_espera_habilitada = body.lista_espera_habilitada
        if desabilitou_espera:
            from app.services.lista_espera import expirar_janelas_espera_ativas

            expirar_janelas_espera_ativas(db, evento.id)
    if "lista_espera_prazo_horas" in body.model_fields_set:
        evento.lista_espera_prazo_horas = body.lista_espera_prazo_horas

    if evento.data_fim < evento.data_inicio:
        raise HTTPException(
            status_code=400,
            detail="data_fim deve ser posterior ou igual a data_inicio",
        )

    if "ingresso_lotes" in body.model_fields_set and body.ingresso_lotes is not None:
        try:
            itens = [l.model_dump() for l in body.ingresso_lotes]
            substituir_lotes_evento(db, evento, itens)
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e)) from e

    if "galeria_urls" in body.model_fields_set and body.galeria_urls is not None:
        from app.services.evento_galeria import substituir_galeria

        try:
            substituir_galeria(db, evento, body.galeria_urls)
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e)) from e

    sincronizar_preco_ingresso_evento(db, evento)

    from app.services.evento_repasse import validar_publicacao_evento_pago
    from app.services.organizador_asaas import atualizar_status_repasse_organizador

    usuario_atual = atualizar_status_repasse_organizador(db, usuario_atual)
    validar_publicacao_evento_pago(db, usuario_atual, evento, bool(evento.publicado))

    db.commit()
    db.refresh(evento)
    logger.info("Evento %s atualizado por %s", evento.id, usuario_atual.id)
    if evento.publicado and not era_publicado:
        registrar_acesso(db, request, "evento_publicado", usuario_id=usuario_atual.id, referencia=evento.id)

    from app.services.lista_interesse import deve_notificar_abertura, notificar_abertura_vendas

    tem_venda_aberta = evento_tem_venda_aberta(db, evento)
    if deve_notificar_abertura(
        evento,
        era_publicado=era_publicado,
        tinha_venda_aberta=tinha_venda_aberta,
        tem_venda_aberta=tem_venda_aberta,
    ):
        notificar_abertura_vendas(db, evento)

    return montar_evento_response(db, evento)


@router.patch("/id/{evento_id}/publicado", response_model=EventoResponse)
async def atualizar_publicacao_evento(
    evento_id: str,
    body: EventoPublicadoUpdate,
    request: Request,
    usuario_atual: Usuario = Depends(get_usuario_atual),
    db: Session = Depends(get_db),
):
    """Publica ou pausa na vitrine sem revalidar imagem_url legada."""
    if usuario_atual.tipo != "organizador":
        raise HTTPException(status_code=403, detail="Apenas organizadores podem editar eventos")

    evento = db.get(Evento, evento_id)
    if not evento:
        raise HTTPException(status_code=404, detail="Evento não encontrado")
    if evento.organizador_id != usuario_atual.id:
        raise HTTPException(status_code=403, detail="Sem permissão para editar este evento")

    if body.publicado:
        exigir_evento_nao_suspenso(evento)
    era_publicado = evento.publicado
    from app.services.ingresso_lotes import evento_tem_venda_aberta

    tinha_venda_aberta = evento_tem_venda_aberta(db, evento) if era_publicado else False

    from app.services.evento_repasse import validar_publicacao_evento_pago
    from app.services.organizador_asaas import atualizar_status_repasse_organizador

    usuario_atual = atualizar_status_repasse_organizador(db, usuario_atual)
    validar_publicacao_evento_pago(db, usuario_atual, evento, body.publicado)
    evento.publicado = body.publicado

    db.commit()
    db.refresh(evento)
    logger.info(
        "Evento %s publicado=%s por %s",
        evento.id,
        body.publicado,
        usuario_atual.id,
    )
    if evento.publicado and not era_publicado:
        registrar_acesso(db, request, "evento_publicado", usuario_id=usuario_atual.id, referencia=evento.id)

    from app.services.lista_interesse import deve_notificar_abertura, notificar_abertura_vendas

    tem_venda_aberta = evento_tem_venda_aberta(db, evento)
    if deve_notificar_abertura(
        evento,
        era_publicado=era_publicado,
        tinha_venda_aberta=tinha_venda_aberta,
        tem_venda_aberta=tem_venda_aberta,
    ):
        notificar_abertura_vendas(db, evento)

    return montar_evento_response(db, evento)


@router.get("/meus", response_model=list[EventoResponse])
async def listar_meus_eventos(
    usuario_atual: Usuario = Depends(get_usuario_atual),
    db: Session = Depends(get_db),
    limit: int = Query(100, ge=1, le=200),
):
    """Lista eventos criados pelo organizador autenticado (publicados e pausados)."""

    if usuario_atual.tipo != "organizador":
        raise HTTPException(status_code=403, detail="Apenas organizadores possuem eventos próprios")

    eventos = (
        db.query(Evento)
        .options(selectinload(Evento.ingresso_lotes), selectinload(Evento.organizador))
        .filter(Evento.organizador_id == usuario_atual.id)
        .order_by(Evento.data_criacao.desc())
        .limit(limit)
        .all()
    )
    return _montar_lista_eventos(db, eventos)


@router.get("/stats-publicas")
async def stats_publicas(db: Session = Depends(get_db)):
    """Números agregados para prova social na home."""
    from sqlalchemy import func

    from app.models import Ingresso

    eventos = db.query(func.count(Evento.id)).filter(Evento.publicado.is_(True)).scalar() or 0
    ingressos = (
        db.query(func.count(Ingresso.id)).filter(Ingresso.status.in_(("pago", "usado"))).scalar() or 0
    )
    return {"eventos_publicados": int(eventos), "ingressos_confirmados": int(ingressos)}


@router.get("/cidades")
async def listar_cidades_eventos(
    db: Session = Depends(get_db),
    limit: int = Query(80, ge=1, le=200),
):
    """Cidades com eventos publicados (para filtro na vitrine)."""
    from sqlalchemy import func

    rows = (
        filtrar_vitrine_plataforma(db.query(Evento.cidade, func.count(Evento.id)).select_from(Evento))
        .filter(Evento.cidade.isnot(None), Evento.cidade != "")
        .group_by(Evento.cidade)
        .order_by(func.count(Evento.id).desc(), Evento.cidade.asc())
        .limit(limit)
        .all()
    )
    return [{"cidade": r[0], "total": int(r[1])} for r in rows if r[0]]


@router.get("", response_model=list[EventoResponse])
async def listar_eventos(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    q: str | None = Query(None, max_length=100, description="Busca por nome, descrição ou local"),
    categoria: str | None = Query(None, max_length=80),
    cidade: str | None = Query(None, max_length=120),
    de: datetime | None = Query(None, description="Data início mínima (inclusive)"),
    ate: datetime | None = Query(None, description="Data início máxima (inclusive)"),
    db: Session = Depends(get_db),
):
    """Lista eventos publicados na vitrine."""
    try:
        query = filtrar_vitrine_plataforma(
            db.query(Evento).options(selectinload(Evento.ingresso_lotes), selectinload(Evento.organizador))
        )
        if q:
            termo = f"%{q.strip()}%"
            query = query.filter(
                or_(
                    Evento.nome.ilike(termo),
                    Evento.descricao.ilike(termo),
                    Evento.local.ilike(termo),
                )
            )
        if categoria:
            query = query.filter(Evento.categoria == categoria.strip())
        if cidade:
            query = query.filter(Evento.cidade.ilike(cidade.strip()))
        if de is not None:
            query = query.filter(Evento.data_inicio >= de)
        if ate is not None:
            query = query.filter(Evento.data_inicio <= ate)

        eventos = (
            query.order_by(Evento.data_inicio.asc())
            .offset(skip)
            .limit(limit)
            .all()
        )
        eventos = [
            e
            for e in eventos
            if not evento_parece_teste(nome=e.nome, local=e.local, slug=e.slug or "")
        ]
        return _montar_lista_eventos(db, eventos)
    except Exception:
        logger.exception("Erro inesperado ao listar eventos públicos")
        raise HTTPException(status_code=500, detail=LISTA_EVENTOS_CLIENTE)


@router.get("/{slug}/relacionados", response_model=list[EventoResponse])
async def eventos_relacionados(slug: str, db: Session = Depends(get_db)):
    """Até 4 eventos relacionados (organizador, depois cidade+categoria)."""
    from app.services.eventos_relacionados import listar_eventos_relacionados

    evento = (
        db.query(Evento)
        .options(selectinload(Evento.ingresso_lotes), selectinload(Evento.organizador))
        .filter(Evento.slug == slug, Evento.publicado.is_(True))
        .first()
    )
    if not evento:
        raise HTTPException(status_code=404, detail="Evento não encontrado")
    return listar_eventos_relacionados(db, evento)


@router.get("/{slug}", response_model=EventoResponse)
async def obter_evento(
    slug: str,
    db: Session = Depends(get_db),
    usuario: Usuario | None = Depends(get_usuario_atual_opcional),
):
    """Obtém evento pelo slug. Evento pausado só é visível para o organizador autenticado."""

    evento = (
        db.query(Evento)
        .options(selectinload(Evento.ingresso_lotes), selectinload(Evento.organizador))
        .filter(Evento.slug == slug)
        .first()
    )

    if not evento:
        raise HTTPException(status_code=404, detail="Evento não encontrado")

    if not evento.publicado:
        if not usuario or usuario.id != evento.organizador_id:
            raise HTTPException(status_code=404, detail="Evento não encontrado")

    return montar_evento_response(db, evento)


def _evento_do_organizador(db: Session, evento_id: str, usuario: Usuario) -> Evento:
    if usuario.tipo != "organizador":
        raise HTTPException(status_code=403, detail="Apenas organizadores")
    evento = db.get(Evento, evento_id)
    if not evento or evento.organizador_id != usuario.id:
        raise HTTPException(status_code=404, detail="Evento não encontrado")
    return evento


@router.get("/id/{evento_id}", response_model=EventoResponse)
async def obter_evento_do_organizador(
    evento_id: str,
    usuario_atual: Usuario = Depends(get_usuario_atual),
    db: Session = Depends(get_db),
):
    """Detalhe do evento para o dono (inclui lotes, assentos e ocupação)."""
    _evento_do_organizador(db, evento_id, usuario_atual)
    evento = (
        db.query(Evento)
        .options(selectinload(Evento.ingresso_lotes), selectinload(Evento.organizador))
        .filter(Evento.id == evento_id)
        .first()
    )
    if not evento:
        raise HTTPException(status_code=404, detail="Evento não encontrado")
    return montar_evento_response(db, evento)


@router.post("/id/{evento_id}/pdv")
async def vender_pdv_presencial(
    evento_id: str,
    body: dict,
    usuario_atual: Usuario = Depends(get_usuario_atual),
    db: Session = Depends(get_db),
):
    """Registra venda presencial (PDV): ingresso pago sem Asaas/split."""
    from pydantic import BaseModel, Field

    from app.services.pdv_presencial import vender_ingresso_pdv

    class PdvBody(BaseModel):
        lote_id: str = Field(min_length=1, max_length=64)
        participante_nome: str = Field(min_length=1, max_length=200)
        participante_email: str = Field(min_length=1, max_length=255)
        participante_telefone: str | None = Field(default=None, max_length=20)
        forma_pagamento: str = Field(min_length=1, max_length=40)
        assento: str | None = Field(default=None, max_length=40)

    try:
        payload = PdvBody.model_validate(body)
    except Exception as e:
        raise HTTPException(status_code=422, detail=str(e)) from e

    evento = _evento_do_organizador(db, evento_id, usuario_atual)
    try:
        ingresso, email_destino, email_enviado_sync = vender_ingresso_pdv(
            db,
            evento=evento,
            organizador=usuario_atual,
            lote_id=payload.lote_id.strip(),
            participante_nome=payload.participante_nome,
            participante_email=payload.participante_email,
            participante_telefone=payload.participante_telefone,
            forma_pagamento=payload.forma_pagamento,
            assento=payload.assento,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e

    from app.services.ingresso_checkin import codigo_checkin

    codigo = codigo_checkin(ingresso.id, ingresso.codigo_versao or 0)
    return {
        "ok": True,
        "ingresso_id": ingresso.id,
        "status": ingresso.status,
        "assento": ingresso.assento,
        "canal_venda": ingresso.canal_venda,
        "forma_pagamento_pdv": ingresso.forma_pagamento_pdv,
        "valor": float(ingresso.valor or 0),
        "participante_nome": ingresso.participante_nome,
        "participante_email": email_destino,
        "email_enviado_sync": email_enviado_sync,
        "codigo_checkin": codigo,
        "qr_url": f"/ingresso/qr?c={codigo}",
    }


@router.get("/id/{evento_id}/pdv/vendas/buscar")
async def buscar_vendas_pdv(
    evento_id: str,
    q: str,
    usuario_atual: Usuario = Depends(get_usuario_atual),
    db: Session = Depends(get_db),
):
    """Busca ingressos do evento (nome, e-mail, telefone, CPF) para correção PDV."""
    from app.services.ingresso_busca import buscar_ingressos_evento

    evento = _evento_do_organizador(db, evento_id, usuario_atual)
    return {"resultados": buscar_ingressos_evento(db, evento.id, q)}


@router.patch("/id/{evento_id}/pdv/vendas/{ingresso_id}")
async def corrigir_venda_pdv(
    evento_id: str,
    ingresso_id: str,
    body: dict,
    usuario_atual: Usuario = Depends(get_usuario_atual),
    db: Session = Depends(get_db),
):
    """Corrige dados do participante e reassocia ingresso à conta do e-mail certo."""
    from pydantic import BaseModel, Field

    from app.services.pdv_correcao import corrigir_participante_ingresso, ingresso_editavel_organizador

    class CorrigirPdvBody(BaseModel):
        participante_nome: str = Field(min_length=1, max_length=200)
        participante_email: str = Field(min_length=1, max_length=255)
        participante_telefone: str | None = Field(default=None, max_length=20)

    try:
        payload = CorrigirPdvBody.model_validate(body)
    except Exception as e:
        raise HTTPException(status_code=422, detail=str(e)) from e

    evento = _evento_do_organizador(db, evento_id, usuario_atual)
    try:
        ingresso = ingresso_editavel_organizador(db, ingresso_id=ingresso_id, evento=evento)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    if ingresso is None:
        raise HTTPException(status_code=404, detail="Ingresso não encontrado")

    try:
        ingresso = corrigir_participante_ingresso(
            db,
            ingresso=ingresso,
            organizador=usuario_atual,
            participante_nome=payload.participante_nome,
            participante_email=payload.participante_email,
            participante_telefone=payload.participante_telefone,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e

    return {
        "ok": True,
        "ingresso_id": ingresso.id,
        "participante_nome": ingresso.participante_nome,
        "participante_email": ingresso.participante_email,
        "participante_telefone": ingresso.participante_telefone,
        "usuario_id": ingresso.usuario_id,
    }


@router.post("/id/{evento_id}/pdv/vendas/{ingresso_id}/reenviar-email")
async def reenviar_email_venda_pdv(
    evento_id: str,
    ingresso_id: str,
    request: Request,
    usuario_atual: Usuario = Depends(get_usuario_atual),
    db: Session = Depends(get_db),
):
    """Reenvia ingresso por e-mail (síncrono com fallback na fila)."""
    from app.services.pdv_correcao import ingresso_editavel_organizador, reenviar_email_ingresso

    rate_limit_pdv_reenviar(request, evento_id)

    evento = _evento_do_organizador(db, evento_id, usuario_atual)
    try:
        ingresso = ingresso_editavel_organizador(db, ingresso_id=ingresso_id, evento=evento)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    if ingresso is None:
        raise HTTPException(status_code=404, detail="Ingresso não encontrado")

    try:
        ok_sync, destino = reenviar_email_ingresso(
            db, ingresso, organizador=usuario_atual
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e

    return {
        "ok": True,
        "email_destino": destino,
        "email_enviado_sync": ok_sync,
        "message": (
            f"Ingresso enviado para {destino}."
            if ok_sync
            else f"Ingresso enfileirado para envio a {destino} (verifique também o spam)."
        ),
    }


@router.get("/id/{evento_id}/lista-interesse")
async def listar_lista_interesse(
    evento_id: str,
    usuario_atual: Usuario = Depends(get_usuario_atual),
    db: Session = Depends(get_db),
):
    """Inscritos na lista de interesse (organizador)."""
    from app.services.lista_interesse import listar_interesse

    evento = _evento_do_organizador(db, evento_id, usuario_atual)
    rows = listar_interesse(db, evento.id)
    return [
        {
            "email": r.email,
            "nome": r.nome,
            "data_criacao": r.data_criacao.isoformat() if r.data_criacao else None,
        }
        for r in rows
    ]


@router.get("/id/{evento_id}/lista-interesse/export")
async def exportar_lista_interesse(
    evento_id: str,
    usuario_atual: Usuario = Depends(get_usuario_atual),
    db: Session = Depends(get_db),
):
    """CSV de inscritos na lista de interesse."""
    from app.services.lista_interesse import exportar_interesse_csv

    evento = _evento_do_organizador(db, evento_id, usuario_atual)
    csv_data = exportar_interesse_csv(db, evento.id)
    return Response(
        content=csv_data,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="interesse-{evento.slug}.csv"'},
    )


@router.get("/id/{evento_id}/link-portaria")
async def link_portaria_evento(
    evento_id: str,
    usuario_atual: Usuario = Depends(get_usuario_atual),
    db: Session = Depends(get_db),
):
    """URL e token para colaboradores validarem ingressos (câmera ou digitação)."""
    evento = _evento_do_organizador(db, evento_id, usuario_atual)
    token = garantir_checkin_token(db, evento)
    return {
        "evento_id": evento.id,
        "evento_nome": evento.nome,
        "token": token,
        "url": url_portaria(evento.id, token),
        "token_em": evento.checkin_token_em.isoformat() if evento.checkin_token_em else None,
    }


@router.post("/id/{evento_id}/link-portaria/regenerar")
async def regenerar_link_portaria(
    evento_id: str,
    usuario_atual: Usuario = Depends(get_usuario_atual),
    db: Session = Depends(get_db),
):
    """Invalida o link anterior e gera um novo (se vazou o link antigo)."""
    evento = _evento_do_organizador(db, evento_id, usuario_atual)
    token = regenerar_checkin_token(db, evento)
    return {
        "evento_id": evento.id,
        "evento_nome": evento.nome,
        "token": token,
        "url": url_portaria(evento.id, token),
        "token_em": evento.checkin_token_em.isoformat() if evento.checkin_token_em else None,
    }


@router.get("/id/{evento_id}/cupons", response_model=list[CupomResponse])
async def listar_cupons_evento(
    evento_id: str,
    usuario_atual: Usuario = Depends(get_usuario_atual),
    db: Session = Depends(get_db),
):
    _evento_do_organizador(db, evento_id, usuario_atual)
    rows = (
        db.query(EventoCupom)
        .filter(EventoCupom.evento_id == evento_id)
        .order_by(EventoCupom.codigo.asc())
        .all()
    )
    return [CupomResponse.model_validate(c) for c in rows]


@router.post("/id/{evento_id}/cupons", response_model=CupomResponse)
async def criar_cupom_evento(
    evento_id: str,
    body: CupomWrite,
    usuario_atual: Usuario = Depends(get_usuario_atual),
    db: Session = Depends(get_db),
):
    _evento_do_organizador(db, evento_id, usuario_atual)
    existe = (
        db.query(EventoCupom)
        .filter(EventoCupom.evento_id == evento_id, EventoCupom.codigo == body.codigo)
        .first()
    )
    if existe:
        raise HTTPException(status_code=400, detail="Já existe cupom com este código neste evento")
    cupom = EventoCupom(
        evento_id=evento_id,
        codigo=body.codigo,
        tipo=body.tipo,
        valor=body.valor,
        max_usos=body.max_usos,
        ativo=body.ativo,
        valido_ate=body.valido_ate,
    )
    db.add(cupom)
    db.commit()
    db.refresh(cupom)
    return CupomResponse.model_validate(cupom)


@router.delete("/id/{evento_id}/cupons/{cupom_id}")
async def remover_cupom_evento(
    evento_id: str,
    cupom_id: str,
    usuario_atual: Usuario = Depends(get_usuario_atual),
    db: Session = Depends(get_db),
):
    _evento_do_organizador(db, evento_id, usuario_atual)
    cupom = db.get(EventoCupom, cupom_id)
    if not cupom or cupom.evento_id != evento_id:
        raise HTTPException(status_code=404, detail="Cupom não encontrado")
    db.delete(cupom)
    db.commit()
    return {"ok": True}


@router.get("/id/{evento_id}/promoters")
async def listar_promoters_evento(
    evento_id: str,
    usuario_atual: Usuario = Depends(get_usuario_atual),
    db: Session = Depends(get_db),
):
    """Lista códigos de divulgação e métricas agregadas (sem PII do comprador)."""
    from app.services.evento_promoters import listar_promoters_com_metricas

    evento = _evento_do_organizador(db, evento_id, usuario_atual)
    return {"promoters": listar_promoters_com_metricas(db, evento)}


@router.post("/id/{evento_id}/promoters")
async def criar_promoter_evento(
    evento_id: str,
    body: dict,
    usuario_atual: Usuario = Depends(get_usuario_atual),
    db: Session = Depends(get_db),
):
    from pydantic import BaseModel, Field

    from app.services.evento_promoters import criar_promoter

    class _Body(BaseModel):
        codigo: str | None = Field(default=None, max_length=32)
        rotulo: str | None = Field(default=None, max_length=120)

    payload = _Body.model_validate(body or {})
    evento = _evento_do_organizador(db, evento_id, usuario_atual)
    try:
        p = criar_promoter(db, evento, codigo=payload.codigo, rotulo=payload.rotulo)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    return {
        "id": p.id,
        "codigo": p.codigo,
        "rotulo": p.rotulo,
        "ativo": bool(p.ativo),
        "criado_em": p.criado_em.isoformat() if p.criado_em else None,
        "vendas": 0,
        "receita_bruta": 0.0,
    }


@router.patch("/id/{evento_id}/promoters/{promoter_id}")
async def atualizar_promoter_evento(
    evento_id: str,
    promoter_id: str,
    body: dict,
    usuario_atual: Usuario = Depends(get_usuario_atual),
    db: Session = Depends(get_db),
):
    from pydantic import BaseModel, Field

    from app.models import EventoPromoter
    from app.services.evento_promoters import atualizar_promoter, listar_promoters_com_metricas

    class _Body(BaseModel):
        rotulo: str | None = Field(default=None, max_length=120)
        ativo: bool | None = None

    payload = _Body.model_validate(body or {})
    _evento_do_organizador(db, evento_id, usuario_atual)
    p = db.get(EventoPromoter, promoter_id)
    if not p or p.evento_id != evento_id:
        raise HTTPException(status_code=404, detail="Divulgador não encontrado")
    atualizar_promoter(db, p, rotulo=payload.rotulo, ativo=payload.ativo)
    metricas = listar_promoters_com_metricas(db, db.get(Evento, evento_id))  # type: ignore[arg-type]
    for m in metricas:
        if m["id"] == p.id:
            return m
    return {
        "id": p.id,
        "codigo": p.codigo,
        "rotulo": p.rotulo,
        "ativo": bool(p.ativo),
        "criado_em": p.criado_em.isoformat() if p.criado_em else None,
        "vendas": 0,
        "receita_bruta": 0.0,
    }


@router.get("/id/{evento_id}/resumo")
async def resumo_evento_organizador(
    evento_id: str,
    usuario_atual: Usuario = Depends(get_usuario_atual),
    db: Session = Depends(get_db),
):
    """Indicadores simples para o painel do organizador."""
    from sqlalchemy import func

    from app.models import Ingresso

    evento = (
        db.query(Evento)
        .options(selectinload(Evento.ingresso_lotes), selectinload(Evento.organizador))
        .filter(Evento.id == evento_id, Evento.organizador_id == usuario_atual.id)
        .first()
    )
    if not evento:
        raise HTTPException(status_code=404, detail="Evento não encontrado")

    rows = (
        db.query(Ingresso.status, func.count(Ingresso.id))
        .filter(Ingresso.evento_id == evento_id)
        .group_by(Ingresso.status)
        .all()
    )
    por_status = {str(s): int(c) for s, c in rows}
    pagos = por_status.get("pago", 0) + por_status.get("usado", 0)
    pendentes = por_status.get("pendente", 0)
    checkins = por_status.get("usado", 0)

    receita = (
        db.query(func.coalesce(func.sum(Ingresso.valor), 0))
        .filter(Ingresso.evento_id == evento_id, Ingresso.status.in_(("pago", "usado")))
        .scalar()
    )

    return {
        "evento_id": evento.id,
        "publicado": evento.publicado,
        "ingressos_pagos": pagos,
        "ingressos_pendentes": pendentes,
        "checkins_realizados": checkins,
        "receita_bruta": float(receita or 0),
        "lotes_ativos": sum(1 for l in evento.ingresso_lotes if l.ativo),
        "tem_link_portaria": bool(evento.checkin_token),
    }


@router.post("/id/{evento_id}/duplicar", response_model=EventoResponse)
async def duplicar_evento(
    evento_id: str,
    usuario_atual: Usuario = Depends(get_usuario_atual),
    db: Session = Depends(get_db),
):
    """Cria cópia do evento (pausada) com os mesmos lotes."""
    from app.models import EventoIngressoLote

    evento = (
        db.query(Evento)
        .options(selectinload(Evento.ingresso_lotes), selectinload(Evento.organizador))
        .filter(Evento.id == evento_id, Evento.organizador_id == usuario_atual.id)
        .first()
    )
    if not evento:
        raise HTTPException(status_code=404, detail="Evento não encontrado")
    exigir_evento_nao_suspenso(evento)
    slug = _slug_unico(db, f"{evento.nome} copia")
    copia = Evento(
        nome=f"{evento.nome} (cópia)",
        descricao=evento.descricao,
        data_inicio=evento.data_inicio,
        data_fim=evento.data_fim,
        local=evento.local,
        cidade=evento.cidade,
        imagem_url=evento.imagem_url,
        preco_ingresso=evento.preco_ingresso,
        categoria=evento.categoria,
        mensagem_confirmacao=evento.mensagem_confirmacao,
        classificacao_etaria=getattr(evento, "classificacao_etaria", None),
        o_que_levar=getattr(evento, "o_que_levar", None),
        estacionamento=getattr(evento, "estacionamento", None),
        organizador_id=usuario_atual.id,
        asaas_wallet_id=usuario_atual.asaas_wallet_id,
        slug=slug,
        publicado=False,
        limite_ingressos_por_cpf=evento.limite_ingressos_por_cpf,
        urgencia_modo=getattr(evento, "urgencia_modo", "desligado"),
        parcelamento_habilitado=getattr(evento, "parcelamento_habilitado", False),
        parcelamento_max=getattr(evento, "parcelamento_max", 2),
        repasse_parcelamento=getattr(evento, "repasse_parcelamento", "comprador") or "comprador",
        aceita_interesse=getattr(evento, "aceita_interesse", True),
        lista_espera_habilitada=getattr(evento, "lista_espera_habilitada", False),
        lista_espera_prazo_horas=getattr(evento, "lista_espera_prazo_horas", 24),
        checkin_token=gerar_checkin_token(),
    )
    db.add(copia)
    db.flush()

    for lote in sorted(evento.ingresso_lotes, key=lambda x: (x.ordem, x.id)):
        db.add(
            EventoIngressoLote(
                evento_id=copia.id,
                nome=lote.nome,
                tipo=getattr(lote, "tipo", "padrao") or "padrao",
                preco=lote.preco,
                ordem=lote.ordem,
                quantidade_maxima=lote.quantidade_maxima,
                ativo=lote.ativo,
                vendas_inicio=lote.vendas_inicio,
                vendas_fim=lote.vendas_fim,
                assentos=getattr(lote, "assentos", None),
            )
        )

    db.commit()
    db.refresh(copia)
    logger.info("Evento %s duplicado como %s por %s", evento.id, copia.id, usuario_atual.id)
    return montar_evento_response(db, copia)


@router.delete("/id/{evento_id}")
async def deletar_evento(
    evento_id: str,
    usuario_atual: Usuario = Depends(get_usuario_atual),
    db: Session = Depends(get_db),
):
    """Remove o evento. Só o dono; bloqueado se houver ingresso pago, pendente ou usado (check-in)."""
    from sqlalchemy import func

    from app.models import Ingresso

    evento = _evento_do_organizador(db, evento_id, usuario_atual)
    bloqueantes = (
        db.query(func.count(Ingresso.id))
        .filter(
            Ingresso.evento_id == evento.id,
            Ingresso.status.in_(("pendente", "pago", "usado")),
        )
        .scalar()
        or 0
    )
    if int(bloqueantes) > 0:
        raise HTTPException(
            status_code=400,
            detail=(
                "Não é possível deletar este evento porque já existem ingressos "
                "pagos, pendentes ou com check-in (usados). Despublique (pause) o "
                "evento na vitrine se quiser interromper novas vendas."
            ),
        )
    db.delete(evento)
    db.commit()
    logger.info("Evento %s deletado por %s", evento_id, usuario_atual.id)
    return {"ok": True, "id": evento_id}
