"""Direito de arrependimento do comprador (CDC art. 49 e Decreto 13.108/2026, art. 16)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from app.models import Evento, Ingresso

# Data e hora do evento são cadastradas no horário de Brasília.
_BRASILIA = timezone(timedelta(hours=-3))

PRAZO_EXPIRADO = "O prazo de 7 dias para desistir desta compra terminou."
EVENTO_INICIADO = "O evento já começou: a desistência só vale até o início do evento."


def inicio_evento_utc(evento: Evento) -> datetime | None:
    if evento.data_inicio is None:
        return None
    return evento.data_inicio.replace(tzinfo=_BRASILIA).astimezone(timezone.utc).replace(tzinfo=None)


def motivo_desistencia_negada(ingresso: Ingresso, evento: Evento, agora_utc: datetime) -> str | None:
    """None quando o comprador ainda pode desistir; senão, o motivo para mostrar a ele."""
    if ingresso.data_limite_cancelamento is None or agora_utc > ingresso.data_limite_cancelamento:
        return PRAZO_EXPIRADO
    inicio = inicio_evento_utc(evento)
    if inicio is not None and agora_utc >= inicio:
        return EVENTO_INICIADO
    return None
