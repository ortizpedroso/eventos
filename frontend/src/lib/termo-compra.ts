/** Versão do termo exibido no checkout — altere ao atualizar o texto legal. */
export const TERMO_COMPRA_VERSAO = "2026-11-v2";

export type ItemTermoCompra = {
  id: string;
  texto: string;
};

/** Termo de responsabilidade na compra (adaptado ao modelo EventosBR). */
export const ITENS_TERMO_COMPRA: ItemTermoCompra[] = [
  {
    id: "plataforma",
    texto:
      "A EventosBR é plataforma de venda de ingressos/inscrições on-line. Não organizamos, produzimos nem operamos o evento — a responsabilidade pela realização, conteúdo, alterações de data/local e cumprimento das regras do evento é do ORGANIZADOR.",
  },
  {
    id: "participacao",
    texto:
      "Participo deste evento por livre e espontânea vontade e conheço os riscos inerentes à modalidade e ao local. Isso não afasta os direitos que o Código de Defesa do Consumidor me garante.",
  },
  {
    id: "informacoes",
    texto:
      "É minha responsabilidade conferir data, horário, local, requisitos de idade, documentos e demais informações na página do evento antes de comprar.",
  },
  {
    id: "pagamento",
    texto:
      "O ingresso só é garantido após confirmação do pagamento. Reservas pendentes podem expirar e a vaga ser liberada se o pagamento não for concluído no prazo indicado.",
  },
  {
    id: "preco",
    texto:
      "O preço exibido na vitrine já inclui a taxa da plataforma EventosBR (sem acréscimo surpresa no checkout), salvo desconto por cupom válido informado pelo organizador.",
  },
  {
    id: "reembolso",
    texto:
      "Desistência: posso cancelar a compra em Minha conta → Pagamentos em até 7 dias após a compra, antes do início do evento e se o ingresso não tiver sido usado, com reembolso integral. O não comparecimento ao evento não gera reembolso. Se o evento for cancelado ou adiado, tenho direito ao reembolso.",
  },
  {
    id: "organizador",
    texto:
      "Alterações, cancelamento ou adiamento do evento pelo organizador seguem as regras divulgadas na página do evento e na legislação. A EventosBR atua como intermediária tecnológica de pagamentos quando aplicável.",
  },
  {
    id: "terceiros",
    texto:
      "Se comprar para outra pessoa, declaro ter autorização do participante, que conhece estes termos e o regulamento/descrição do evento, e garanto a veracidade dos dados informados.",
  },
  {
    id: "imagem",
    texto:
      "Autorizo o uso, pelo organizador e pela EventosBR, de imagens ou gravações da minha participação divulgadas no contexto do evento, salvo oposição feita diretamente ao organizador quando a lei permitir.",
  },
  {
    id: "comunicacao",
    texto:
      "Comunicações de marketing da EventosBR dependem de opt-in no meu perfil (LGPD). E-mails transacionais sobre a compra e o ingresso podem ser enviados conforme a Política de Privacidade.",
  },
  {
    id: "aceite",
    texto:
      "Li e concordo com este Termo de Compra, com o Regulamento/regras descritas na página deste evento, com os Termos de Uso e com a Política de Privacidade da EventosBR.",
  },
];
