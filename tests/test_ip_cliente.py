from starlette.requests import Request

from app.deps import rate_limit


def _request(headers: dict[str, str], host: str = "172.18.0.5") -> Request:
    return Request(
        {
            "type": "http",
            "method": "GET",
            "path": "/",
            "headers": [(k.lower().encode(), v.encode()) for k, v in headers.items()],
            "client": (host, 5000),
        }
    )


def test_x_real_ip_mandado_pelo_cliente_e_ignorado(monkeypatch):
    monkeypatch.setattr(rate_limit.settings, "TRUST_FORWARDED_HEADERS", True)
    req = _request({"X-Real-IP": "1.2.3.4", "X-Forwarded-For": "200.10.20.30"})
    assert rate_limit.client_ip_from_request(req) == "200.10.20.30"


def test_sem_x_forwarded_for_usa_a_conexao_e_nao_o_x_real_ip(monkeypatch):
    monkeypatch.setattr(rate_limit.settings, "TRUST_FORWARDED_HEADERS", True)
    req = _request({"X-Real-IP": "1.2.3.4"})
    assert rate_limit.client_ip_from_request(req) == "172.18.0.5"


def test_sem_proxy_fidedigno_cabecalhos_nao_contam(monkeypatch):
    monkeypatch.setattr(rate_limit.settings, "TRUST_FORWARDED_HEADERS", False)
    req = _request({"X-Real-IP": "1.2.3.4", "X-Forwarded-For": "200.10.20.30"})
    assert rate_limit.client_ip_from_request(req) == "172.18.0.5"
