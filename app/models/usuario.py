from sqlalchemy import Column, String, DateTime, Boolean, Integer, Text
from sqlalchemy.orm import relationship
from datetime import datetime, timezone
import uuid
from config.database import Base

class Usuario(Base):
    __tablename__ = "usuarios"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    email = Column(String, unique=True, index=True)
    nome = Column(String)
    senha_hash = Column(String, nullable=True)
    # email | google | apple
    auth_provider = Column(String(20), default="email", nullable=False)
    auth_provider_id = Column(String(255), nullable=True, index=True)
    tipo = Column(String)  # "cliente" ou "organizador"

    # Asaas (motor invisível de repasses)
    asaas_customer_id = Column(String, nullable=True)
    asaas_wallet_id = Column(String, nullable=True)
    asaas_account_id = Column(String, nullable=True)
    asaas_subaccount_api_key = Column(String, nullable=True)
    # pending | awaiting_approval | approved | rejected | manual
    asaas_repasse_status = Column(String(32), nullable=True)
    asaas_repasse_status_em = Column(DateTime, nullable=True)
    asaas_repasse_detalhes = Column(Text, nullable=True)
    # CPF/CNPJ informado na abertura da conta de repasses (validação Pix) — cifrado em
    # repouso (encrypt_at_rest), Text para acomodar o formato enc:v2.
    asaas_repasse_cpf_cnpj = Column(Text, nullable=True)
    # Opt-in antecipação automática no cartão (espelho da config Asaas)
    asaas_anticipacao_cartao = Column(Boolean, nullable=True)
    # Chave PIX padrão do organizador para saques
    pix_chave_salva = Column(String(120), nullable=True)
    pix_tipo_salvo = Column(String(20), nullable=True)

    # plano_tarifa: padrao | assinatura (taxa por ingresso no split)
    plano_tarifa = Column(String(16), default="padrao", nullable=False)
    assinatura_valida_ate = Column(DateTime, nullable=True)
    assinatura_ultimo_payment_id = Column(String(64), nullable=True)
    assinatura_aviso_expiracao_enviado_em = Column(DateTime, nullable=True)
    assinatura_renovacao_payment_id = Column(String(64), nullable=True)
    # Quando a cobrança/QR PIX da renovação atual foi gerada — expira e regenera após 10min.
    assinatura_renovacao_criado_em = Column(DateTime, nullable=True)
    onboarding_conta_email_event = Column(String(32), nullable=True)
    assinatura_tracker_status = Column(String(32), nullable=True)
    assinatura_tracker_falha_motivos = Column(Text, nullable=True)
    ativo = Column(Boolean, default=True)
    # Incrementado ao desativar conta ou alterar senha — invalida JWTs antigos.
    token_version = Column(Integer, default=0, nullable=False)

    # Marketing EventosBR (opt-in LGPD)
    aceita_comunicacao_email = Column(Boolean, default=False, nullable=False)
    aceita_comunicacao_whatsapp = Column(Boolean, default=False, nullable=False)
    telefone = Column(String(20), nullable=True)

    # Identificação do organizador para o comprador (Decreto 7.962/2013): CPF ou CNPJ, nome e endereço.
    fiscal_documento = Column(String(14), nullable=True)
    fiscal_nome = Column(String(200), nullable=True)
    fiscal_endereco = Column(String(300), nullable=True)
    comunicacao_consentimento_em = Column(DateTime, nullable=True)

    # Recuperação de senha (token único, expira em 1 h)
    senha_reset_token = Column(String(64), nullable=True, index=True)
    senha_reset_expires = Column(DateTime, nullable=True)

    # Perfil público (/produtor/[slug])
    slug_publico = Column(String, unique=True, index=True, nullable=True)
    bio = Column(Text, nullable=True)
    foto_url = Column(Text, nullable=True)
    social_instagram = Column(String, nullable=True)
    social_whatsapp = Column(String, nullable=True)
    social_site = Column(String, nullable=True)

    # White-label do organizador (marca na página pública e subdomínio)
    brand_name = Column(String(120), nullable=True)
    brand_logo_url = Column(Text, nullable=True)
    brand_cover_url = Column(Text, nullable=True)
    brand_favicon_url = Column(Text, nullable=True)
    brand_tema_vitrine = Column(String(10), nullable=True)
    brand_rodape_texto = Column(String(500), nullable=True)
    marketing_meta_pixel_id = Column(String(32), nullable=True)
    marketing_ga4_id = Column(String(32), nullable=True)
    marketing_google_ads_id = Column(String(32), nullable=True)
    marketing_google_ads_label = Column(String(64), nullable=True)
    brand_primary_color = Column(String(7), nullable=True)
    brand_primary_color_dark = Column(String(7), nullable=True)
    brand_subdomain = Column(String(63), unique=True, index=True, nullable=True)
    brand_custom_domain = Column(String(253), unique=True, index=True, nullable=True)
    brand_custom_domain_ativo_em = Column(DateTime, nullable=True)
    whitelabel_cortesia_ate = Column(DateTime, nullable=True)

    # Verificação de e-mail (compra rápida / reenvio)
    email_verificado = Column(Boolean, default=True, nullable=False)
    email_verificacao_token = Column(String(64), nullable=True, index=True)
    email_verificacao_expires = Column(DateTime, nullable=True)

    # 2FA (TOTP) — disponível para organizadores; totp_secret cifrado em repouso.
    totp_secret = Column(Text, nullable=True)
    totp_ativado = Column(Boolean, default=False, nullable=False)
    totp_ativado_em = Column(DateTime, nullable=True)
    # JSON com hashes bcrypt dos códigos de recuperação de uso único.
    totp_recovery_codes = Column(Text, nullable=True)
    # Papel de administrador da plataforma — independente de `tipo` (cliente/organizador).
    # Acesso ao painel admin via sessão normal exige is_platform_admin=True E totp_ativado=True
    # (ver app/deps/platform_admin.py e specs/admin-integrado-usuario.md).
    is_platform_admin = Column(Boolean, default=False, nullable=False)

    # Datas
    data_criacao = Column(DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None))
    data_atualizacao = Column(DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None), onupdate=lambda: datetime.now(timezone.utc).replace(tzinfo=None))

    # Relacionamentos
    eventos = relationship("Evento", back_populates="organizador")
    ingressos = relationship(
        "Ingresso",
        back_populates="usuario",
        foreign_keys="Ingresso.usuario_id",
    )
    notificacoes = relationship(
        "UsuarioNotificacao",
        back_populates="usuario",
        cascade="all, delete-orphan",
    )
    lista_espera = relationship("EventoListaEspera", back_populates="usuario")

    def __repr__(self):
        return f"<Usuario {self.email}>"

    @property
    def tem_senha(self) -> bool:
        return bool(self.senha_hash)
