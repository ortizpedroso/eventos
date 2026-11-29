from sqlalchemy import Column, String, Float, DateTime, ForeignKey, Integer
from sqlalchemy.orm import relationship
from datetime import datetime, timedelta, timezone
import uuid
from config.database import Base

# Direito de arrependimento (CDC art. 49 e Decreto 13.108/2026, art. 16).
PRAZO_DESISTENCIA = timedelta(days=7)


class Ingresso(Base):
    __tablename__ = "ingressos"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    evento_id = Column(String, ForeignKey("eventos.id"))
    usuario_id = Column(String, ForeignKey("usuarios.id"))

    # Quem vai ao evento (pode ser diferente do responsável financeiro = usuario_id).
    participante_nome = Column(String(200), nullable=True)
    participante_email = Column(String(255), nullable=True)
    participante_cpf = Column(String(14), nullable=True)
    participante_telefone = Column(String(20), nullable=True)

    # Pagamento externo (Asaas)
    asaas_payment_id = Column(String, index=True)
    # Quando a cobrança/QR PIX atual foi gerada — usado para expirar e regenerar o QR após 10min.
    asaas_payment_criado_em = Column(DateTime, nullable=True)

    valor = Column(Float)
    status = Column(String, default="pendente")  # pendente, pago, cancelado, usado

    # Ledger financeiro (valores efetivos no split Asaas no momento da venda)
    liquido_repassado = Column(Float, nullable=True)
    taxa_plataforma_aplicada = Column(Float, nullable=True)
    desconto_parcelamento_organizador = Column(Float, nullable=True)
    parcelas_cobranca = Column(Integer, nullable=True)
    plano_tarifa_venda = Column(String(16), nullable=True)
    valor_cobrado = Column(Float, nullable=True)

    lote_id = Column(String, ForeignKey("evento_ingresso_lotes.id"), nullable=True, index=True)
    # Assento nomeado do lote (MVP — não é mapa visual).
    assento = Column(String(40), nullable=True)
    # online (checkout) | pdv (venda presencial manual)
    canal_venda = Column(String(20), nullable=False, default="online")
    forma_pagamento_pdv = Column(String(40), nullable=True)
    cupom_id = Column(String, ForeignKey("evento_cupons.id", ondelete="SET NULL"), nullable=True)
    cortesia_responsavel = Column(String(200), nullable=True)

    # Prazo da reserva: enquanto pendente, a vaga está bloqueada até este timestamp.
    # Após o prazo, o job de limpeza cancela o ingresso e libera a vaga.
    reservado_ate = Column(DateTime, nullable=True)

    lembrete_enviado_em = Column(DateTime, nullable=True)
    # Lembrete único de carrinho abandonado (transacional; ≠ lembrete do dia do evento)
    carrinho_lembrete_enviado_em = Column(DateTime, nullable=True, index=True)

    # Atribuição de promoter / link ?ref= (sem comissão nesta fase)
    promoter_id = Column(
        String, ForeignKey("evento_promoters.id", ondelete="SET NULL"), nullable=True, index=True
    )
    promoter_codigo = Column(String(32), nullable=True)

    # Repasse / transferência para outro participante
    repassado_para_nome = Column(String(200), nullable=True)
    repassado_para_cpf = Column(String(14), nullable=True)
    repassado_para_email = Column(String(255), nullable=True)
    repassado_para_telefone = Column(String(20), nullable=True)
    repassado_para_data_nascimento = Column(String(10), nullable=True)
    # Sobe a cada repasse: o código de entrada anterior deixa de valer.
    codigo_versao = Column(Integer, nullable=False, default=0, server_default="0")
    repassado_em = Column(DateTime, nullable=True)

    # Check-in na portaria
    checkin_em = Column(DateTime, nullable=True)
    checkin_por_id = Column(String, ForeignKey("usuarios.id"), nullable=True)

    # Aceite do termo de compra no checkout (auditoria)
    termo_compra_aceito_em = Column(DateTime, nullable=True)
    termo_compra_versao = Column(String(32), nullable=True)

    # Datas
    pago_em = Column(DateTime, nullable=True, index=True)
    estornado_em = Column(DateTime, nullable=True, index=True)
    data_compra = Column(DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None))
    data_limite_cancelamento = Column(DateTime)

    # Relacionamentos
    evento = relationship("Evento", back_populates="ingressos")
    usuario = relationship(
        "Usuario",
        back_populates="ingressos",
        foreign_keys=[usuario_id],
    )
    checkin_por = relationship("Usuario", foreign_keys=[checkin_por_id])
    lote = relationship("EventoIngressoLote", back_populates="ingressos")
    cupom = relationship("EventoCupom", back_populates="ingressos")
    promoter = relationship("EventoPromoter", back_populates="ingressos")
    cancelamento = relationship("Cancelamento", back_populates="ingresso", uselist=False, cascade="all, delete-orphan")

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        if not getattr(self, 'data_compra', None):
            self.data_compra = datetime.now(timezone.utc).replace(tzinfo=None)
        if not self.data_limite_cancelamento:
            self.data_limite_cancelamento = self.data_compra + PRAZO_DESISTENCIA

    def __repr__(self):
        return f"<Ingresso {self.id}>"
