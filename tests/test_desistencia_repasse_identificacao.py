"""Regras dos Termos: desistência em 7 dias antes do evento, código novo no repasse e identificação do organizador."""

from __future__ import annotations

import uuid
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import pytest

from app.main import app
from app.models import Evento, Ingresso, Usuario, get_db
from app.services.desistencia import EVENTO_INICIADO, PRAZO_EXPIRADO, motivo_desistencia_negada
from app.services.identificacao_organizador import linha_comprovante
from app.services.ingresso_checkin import CODIGO_SUBSTITUIDO, codigo_checkin, realizar_checkin
from tests import test_api

CNPJ = "46634095000104"
CPF = "52998224725"


@contextmanager
def _db():
    gen = app.dependency_overrides[get_db]()
    db = next(gen)
    try:
        yield db
    finally:
        db.close()


def _registrar(tipo: str) -> tuple[dict[str, str], str]:
    reg = test_api.client.post(
        "/api/auth/registrar",
        json={"email": f"{tipo}-{uuid.uuid4().hex[:8]}@test.com", "nome": "Pessoa", "senha": "senha12345", "tipo": tipo},
    )
    assert reg.status_code == 200, reg.text
    return {"Authorization": f"Bearer {reg.json()['access_token']}"}, reg.json()["usuario"]["id"]


def _evento(org_auth: dict[str, str], inicio: datetime) -> str:
    r = test_api.client.post(
        "/api/eventos/criar",
        headers=org_auth,
        json={
            "nome": f"Show {uuid.uuid4().hex[:6]}",
            "descricao": "Show ao vivo",
            "data_inicio": inicio.isoformat(timespec="seconds"),
            "data_fim": (inicio + timedelta(hours=3)).isoformat(timespec="seconds"),
            "local": "Porto Alegre",
            "preco_ingresso": 0,
            "categoria": "Outros",
            "contato_telefone": "51999990000",
            "contato_email": "c@show.com",
            "publicado": True,
            "ingresso_lotes": [{"nome": "Geral", "preco": 0, "ordem": 1, "ativo": True, "tipo": "cortesia"}],
        },
    )
    assert r.status_code == 200, r.text
    return r.json()["id"]


def _ingresso_pago(evento_id: str, usuario_id: str, comprado_em: datetime | None = None) -> str:
    with _db() as db:
        ing = Ingresso(
            evento_id=evento_id,
            usuario_id=usuario_id,
            participante_nome="Titular",
            participante_email="titular@test.com",
            valor=0,
            status="pago",
            data_compra=comprado_em or datetime.now(timezone.utc).replace(tzinfo=None),
        )
        db.add(ing)
        db.commit()
        return ing.id


def test_prazo_de_desistencia_e_de_7_dias():
    agora = datetime(2027, 1, 10, 12, 0)
    ing = Ingresso(data_compra=agora)
    assert ing.data_limite_cancelamento == agora + timedelta(days=7)


@pytest.mark.parametrize(
    ("agora_utc", "esperado"),
    [
        (datetime(2027, 1, 12, 22, 30), None),
        (datetime(2027, 1, 12, 23, 0), EVENTO_INICIADO),
        (datetime(2027, 1, 10, 12, 0), None),
    ],
)
def test_desistencia_vale_ate_o_inicio_do_evento_no_horario_de_brasilia(agora_utc, esperado):
    evento = Evento(data_inicio=datetime(2027, 1, 12, 20, 0))
    ing = Ingresso(data_compra=datetime(2027, 1, 9, 12, 0))
    assert motivo_desistencia_negada(ing, evento, agora_utc) == esperado


def test_desistencia_negada_depois_de_7_dias():
    evento = Evento(data_inicio=datetime(2027, 3, 1, 20, 0))
    ing = Ingresso(data_compra=datetime(2027, 1, 1, 12, 0))
    assert motivo_desistencia_negada(ing, evento, datetime(2027, 1, 8, 12, 1)) == PRAZO_EXPIRADO


def test_api_recusa_cancelar_depois_que_o_evento_comecou():
    org_auth, _ = _registrar("organizador")
    cli_auth, cli_id = _registrar("cliente")
    evento_id = _evento(org_auth, datetime(2027, 5, 1, 20, 0))
    ing_id = _ingresso_pago(evento_id, cli_id)
    with _db() as db:
        db.get(Evento, evento_id).data_inicio = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=1)
        db.commit()

    r = test_api.client.post("/api/pagamentos/cancelar", headers=cli_auth, json={"ingresso_id": ing_id})
    assert r.status_code == 400
    assert r.json()["detail"] == EVENTO_INICIADO

    meus = test_api.client.get("/api/pagamentos/meus", headers=cli_auth).json()
    assert next(i for i in meus if i["id"] == ing_id)["desistencia_negada"] == EVENTO_INICIADO


def test_repasse_troca_o_codigo_e_envia_o_ingresso_ao_novo_titular():
    org_auth, org_id = _registrar("organizador")
    cli_auth, cli_id = _registrar("cliente")
    evento_id = _evento(org_auth, datetime(2027, 5, 1, 20, 0))
    ing_id = _ingresso_pago(evento_id, cli_id)
    codigo_antigo = codigo_checkin(ing_id)

    with patch("app.services.ticket_email.enqueue_ticket_email") as enviar:
        r = test_api.client.post(
            f"/api/ingressos/{ing_id}/repassar",
            headers=cli_auth,
            json={
                "nome": "Novo Titular",
                "cpf": CPF,
                "email": "novo@test.com",
                "telefone": "51988887777",
                "data_nascimento": "1990-01-01",
            },
        )
    assert r.status_code == 200, r.text
    enviar.assert_called_once_with(ing_id)

    codigo_novo = test_api.client.get(f"/api/ingressos/{ing_id}/codigo-checkin", headers=cli_auth).json()
    assert codigo_novo["codigo_checkin"] != codigo_antigo

    with _db() as db:
        organizador = db.get(Usuario, org_id)
        with pytest.raises(ValueError, match=CODIGO_SUBSTITUIDO):
            realizar_checkin(db, organizador, codigo_antigo)
        assert realizar_checkin(db, organizador, codigo_novo["codigo_checkin"])["ok"] is True


def test_organizador_com_cnpj_aparece_identificado_na_pagina_do_evento():
    org_auth, _ = _registrar("organizador")
    r = test_api.client.patch(
        "/api/produtor/meu-perfil",
        headers=org_auth,
        json={"fiscal_documento": "46.634.095/0001-04", "fiscal_nome": "Agência Exemplo Ltda", "fiscal_endereco": "Rua A, 1, Centro, Estrela - RS"},
    )
    assert r.status_code == 200, r.text
    evento_id = _evento(org_auth, datetime(2027, 5, 1, 20, 0))
    ev = test_api.client.get(f"/api/eventos/id/{evento_id}").json()
    assert ev["organizador_identificacao"] == {
        "nome": "Agência Exemplo Ltda",
        "documento": "46.634.095/0001-04",
        "endereco": "Rua A, 1, Centro, Estrela - RS",
    }


def test_organizador_pessoa_fisica_tem_cpf_so_no_comprovante():
    org_auth, org_id = _registrar("organizador")
    r = test_api.client.patch(
        "/api/produtor/meu-perfil",
        headers=org_auth,
        json={"fiscal_documento": CPF, "fiscal_nome": "Maria Silva", "fiscal_endereco": "Rua B, 2, Boa Vista - RR"},
    )
    assert r.status_code == 200, r.text
    evento_id = _evento(org_auth, datetime(2027, 5, 1, 20, 0))
    assert test_api.client.get(f"/api/eventos/id/{evento_id}").json()["organizador_identificacao"] is None
    with _db() as db:
        assert linha_comprovante(db.get(Usuario, org_id)) == "Maria Silva · CPF 529.982.247-25 · Rua B, 2, Boa Vista - RR"


def test_documento_invalido_e_recusado():
    org_auth, _ = _registrar("organizador")
    r = test_api.client.patch("/api/produtor/meu-perfil", headers=org_auth, json={"fiscal_documento": "11111111111"})
    assert r.status_code == 422
