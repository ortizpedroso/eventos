export type IngressoTipo = "inteira" | "meia" | "vip" | "cortesia";

export type IngressoLote = {
  id: string;
  nome: string;
  tipo?: IngressoTipo;
  preco: number;
  ordem: number;
  quantidade_maxima: number | null;
  ativo: boolean;
  vendas_inicio: string | null;
  vendas_fim: string | null;
  vendidos: number;
  elegivel_compra?: boolean;
  /** Assentos nomeados do lote (MVP). Vazio = compra só por quantidade. */
  assentos?: string[];
  assentos_disponiveis?: string[];
  assentos_ocupados?: string[];
};

export type Evento = {
  id: string;
  slug: string;
  nome: string;
  descricao: string;
  data_inicio: string;
  data_fim: string;
  local: string;
  cidade?: string | null;
  imagem_url?: string | null;
  contato_telefone?: string | null;
  contato_email?: string | null;
  /** Menor preço entre lotes ativos (sincronizado na API). */
  preco_ingresso: number;
  /** Preço do lote atualmente à venda; igual a `preco_ingresso` se só houver um lote elegível. */
  preco_compra?: number | null;
  /** Identificador do lote usado na compra (primeiro elegível por ordem). */
  lote_compra_id?: string | null;
  /** False quando lotes esgotados ou fora do período de vendas. */
  compra_disponivel?: boolean;
  motivo_compra_indisponivel?: string | null;
  compra_indisponivel_codigo?: "pre_venda" | "esgotado" | "encerrado" | "outro" | null;
  ingresso_lotes?: IngressoLote[];
  categoria: string;
  mensagem_confirmacao?: string | null;
  /** Ficha técnica opcional (livre | 12+ | 16+ | 18+). */
  classificacao_etaria?: string | null;
  o_que_levar?: string | null;
  estacionamento?: string | null;
  publicado: boolean;
  limite_ingressos_por_cpf?: number | null;
  data_criacao: string;
  /** Dono do evento (para exibir ação de editar) */
  organizador_id: string;
  organizador_nome?: string | null;
  organizador_pagina_url?: string | null;
  suspenso_motivo?: string | null;
  organizador_identificacao?: { nome: string; documento: string; endereco: string | null } | null;
  organizador_brand_primary_color?: string | null;
  organizador_brand_primary_color_dark?: string | null;
  urgencia_modo?: string;
  urgencia_badge?: string | null;
  urgencia_ativo?: boolean;
  parcelamento_habilitado?: boolean;
  parcelamento_max?: number;
  repasse_parcelamento?: "comprador" | "organizador";
  aceita_interesse?: boolean;
  lista_espera_habilitada?: boolean;
  lista_espera_prazo_horas?: number;
  espera_janela_exclusiva_ativa?: boolean;
  /** Fotos reais de edições anteriores (vazio = seção oculta na página pública). */
  galeria_urls?: string[];
};

export type Usuario = {
  id: string;
  email: string;
  nome: string;
  tipo: string;
  data_criacao: string;
  /** False em contas de compra rápida ou login social sem senha local. */
  tem_senha?: boolean;
  email_verificado?: boolean;
  aceita_comunicacao_email?: boolean;
  aceita_comunicacao_whatsapp?: boolean;
  telefone?: string | null;
  comunicacao_consentimento_em?: string | null;
  totp_ativado?: boolean;
  is_platform_admin?: boolean;
};

export type TokenResponse = {
  access_token: string | null;
  token_type: string;
  usuario: Usuario | null;
  pending_email_verification?: boolean;
  message?: string | null;
  email?: string | null;
};

/** Resposta do /api/auth/login quando a conta tem 2FA ativado (segunda etapa pendente). */
export type LoginTotpChallenge = {
  requires_2fa: true;
  login_token: string;
};

export type AsaasPixPayload = {
  encoded_image?: string;
  copia_cola?: string;
  expiration_date?: string;
};

export type CriarPagamentoResponse = {
  client_secret: string;
  ingresso_id: string;
  ingresso_ids?: string[];
  quantidade?: number;
  /** Provedor ativo: asaas */
  payment_provider?: "asaas";
  /** Asaas: reserva criada, aguarda POST /asaas/cobranca */
  aguardando_cobranca?: boolean;
  /** Quando a API está com pagamentos desativados (teste). */
  payments_disabled?: boolean;
  cortesia?: boolean;
  pix_disponivel?: boolean;
  pix?: AsaasPixPayload;
  invoice_url?: string;
  payment_id?: string;
  valor_centavos?: number;
  /** ISO 8601 UTC — prazo até quando a reserva é válida (35 min). */
  reservado_ate?: string | null;
};

export type RetomarPagamentoResponse = CriarPagamentoResponse & {
  ja_pago?: boolean;
  participante_nome?: string | null;
  participante_email?: string | null;
  valor_centavos?: number;
  evento_slug?: string;
};

export type IngressoListItem = {
  id: string;
  evento: {
    id?: string;
    slug?: string;
    nome: string;
    data: string;
    data_fim: string;
    local: string;
  };
  participante_nome: string | null;
  participante_email: string | null;
  /** Assento nomeado do lote (MVP), quando houver. */
  assento?: string | null;
  valor: number;
  status: string;
  data_compra: string;
  repassado_para_nome: string | null;
  repassado_para_email: string | null;
  repassado_em: string | null;
  /** ISO 8601 UTC — prazo da reserva pendente. Nulo quando já pago/cancelado. */
  reservado_ate: string | null;
  /** EBR1:… — código para digitar na portaria (só quando pago ou usado). */
  codigo_checkin?: string | null;
};

export type PagamentoListItem = {
  id: string;
  evento: {
    id: string;
    slug?: string;
    nome: string;
    data: string;
    data_fim: string;
    local: string;
    mensagem_confirmacao?: string | null;
  };
  participante_nome: string | null;
  participante_email: string | null;
  participante_cpf?: string | null;
  participante_telefone?: string | null;
  valor: number;
  status: string;
  data_compra: string;
  data_limite_cancelamento: string;
  /** Motivo quando o comprador já não pode desistir (prazo de 7 dias ou evento iniciado). */
  desistencia_negada?: string | null;
  reembolso_online?: boolean;
  reservado_ate?: string | null;
};

export type NotificacaoUsuario = {
  id: string;
  tipo: string;
  titulo: string;
  mensagem: string;
  link: string | null;
  lida: boolean;
  data_criacao: string;
};
