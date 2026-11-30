import type { Metadata } from "next";
import Link from "next/link";
import type { ReactNode } from "react";

export const metadata: Metadata = {
  title: "Termos de uso | EventosBR",
  description:
    "Termos e condições de uso da plataforma EventosBR para organizadores, compradores e visitantes.",
};

const linkClasse = "font-medium text-emerald-700 underline-offset-2 hover:underline";
const EMAIL = "contato@eventosbr.app.br";
const emailLink = (
  <a href={`mailto:${EMAIL}`} className={linkClasse}>
    {EMAIL}
  </a>
);

type Secao = { titulo: string; abertura?: ReactNode; paragrafos?: ReactNode[]; itens?: ReactNode[] };

const SECOES: Secao[] = [
  {
    titulo: "1. O que é a EventosBR e como funcionam os pagamentos",
    paragrafos: [
      "1.1. A EventosBR é uma plataforma de tecnologia que atua como comercializadora primária e intermediadora tecnológica, fornecendo ferramentas para que organizadores criem páginas de eventos, comercializem ingressos e realizem o controle de acesso.",
      "1.2. A EventosBR não idealiza, produz, organiza ou executa os eventos anunciados. O responsável pela realização, programação, segurança e entrega do evento é o organizador devidamente identificado na página do evento e no comprovante de compra.",
      "1.3. Os pagamentos são processados pela Asaas Gestão Financeira Instituição de Pagamento S.A., instituição de pagamento autorizada pelo Banco Central do Brasil. Em cada venda, o valor pago pelo comprador é dividido automaticamente (split de pagamento): a parte do organizador é destinada à conta de recebimento dele, e a taxa de intermediação da EventosBR, que remunera a tecnologia e a intermediação prestadas, é descontada do valor do organizador. O comprador não paga taxa de serviço à parte; quando escolhe parcelar no cartão, os juros do parcelamento são informados antes da confirmação do pagamento.",
      "1.4. Segregação tributária: a EventosBR emite, por meio da Asaas, documento fiscal (NFS-e) exclusivamente sobre a taxa de intermediação que recebe. Cabe exclusivamente ao organizador a emissão de nota fiscal ou recibo ao comprador referente ao valor do ingresso e o recolhimento dos tributos incidentes sobre o evento.",
    ],
  },
  {
    titulo: "2. Conta, cadastro e capacidade civil",
    paragrafos: [
      "2.1. O cadastro e a contratação na EventosBR são permitidos apenas a pessoas físicas com 18 anos completos ou mais (ou legalmente emancipadas) e a pessoas jurídicas regularmente constituídas. Pais ou responsáveis legais podem adquirir ingressos em nome de menores sob sua responsabilidade, respeitada a classificação etária de cada evento.",
      "2.2. Os dados cadastrais informados devem ser verdadeiros, completos e atualizados. É proibido utilizar nome, CPF, CNPJ, e-mail ou meios de pagamento de terceiros sem autorização expressa.",
      "2.3. O usuário é responsável pelo sigilo de suas credenciais de acesso e por todas as operações realizadas em sua conta.",
      "2.4. Para prevenção a fraudes e segurança da plataforma, a EventosBR pode recusar cadastros, inclusive os realizados com e-mails temporários, limitar a quantidade de ingressos por CPF e exigir confirmação de identidade ou de titularidade bancária a qualquer momento.",
    ],
  },
  {
    titulo: "3. Obrigações e garantias do organizador",
    abertura: "Ao criar e publicar um evento na EventosBR, o organizador declara e garante que:",
    itens: [
      "a) Veracidade e transparência: todas as informações do evento (data, horário, local, atrações, preços, lotes, classificação etária, política de acessibilidade e regras de entrada) são verdadeiras, claras e completas;",
      "b) Identificação legal (Decreto 7.962/2013): fornece dados reais de identificação e canal de contato para atendimento aos compradores. Para organizadores pessoa jurídica, a razão social, o CNPJ e o endereço são exibidos na página do evento; para pessoa física, o nome e o canal de contato são exibidos na página pública, e o CPF e o endereço constam do comprovante enviado ao comprador, em conformidade com a LGPD;",
      "c) Regularidade e licenças: possui todos os alvarás, licenças e autorizações municipais, estaduais, federais e do Corpo de Bombeiros exigidos para a realização do evento, e responde integralmente por direitos autorais, de imagem e pelo recolhimento ao ECAD, quando aplicável;",
      "d) Cumprimento legal e meia-entrada: cumpre integralmente o Código de Defesa do Consumidor, o Estatuto da Criança e do Adolescente, a Lei da Meia-Entrada (Lei 12.933/2013) e o Decreto 13.108/2026, garantindo a cota legal de 40% de meia-entrada, sem confundi-la com descontos promocionais próprios, e fornecendo à plataforma, quando solicitado, os dados necessários para a divulgação do quantitativo total e do relatório pós-evento no prazo legal;",
      "e) Titularidade financeira e tributos: vincula conta de recebimento de sua própria titularidade junto à instituição de pagamento e responsabiliza-se integralmente pelos tributos e documentos fiscais referentes aos ingressos vendidos;",
      "f) Proteção de dados (LGPD): trata os dados pessoais dos compradores recebidos pela plataforma exclusivamente para a organização, o controle de acesso e a comunicação operacional do respectivo evento, nos termos da seção 13.",
    ],
  },
  {
    titulo: "4. Cancelamento, adiamento ou alteração relevante do evento",
    paragrafos: [
      "4.1. Caso o evento seja cancelado, adiado ou sofra alteração relevante (como mudança de data, local ou atração principal) sem culpa do comprador, o organizador deverá comunicar imediatamente a EventosBR e os compradores pelos canais da plataforma.",
      "4.2. Nessas hipóteses, nos termos dos artigos 20 a 22 do Decreto 13.108/2026, fica assegurado ao comprador o direito de escolha entre: (a) utilizar o ingresso na nova data definida; (b) converter o valor em crédito para evento futuro do mesmo organizador, se ofertado; ou (c) receber o reembolso integral do valor pago, sem qualquer multa ou retenção, preferencialmente pelo mesmo meio de pagamento utilizado na compra.",
      "4.3. O organizador é o responsável principal pelo custeio dos reembolsos de seus eventos e autoriza de forma irrevogável a EventosBR e a instituição de pagamento a estornarem diretamente as transações afetadas. Caso os valores já tenham sido repassados ou sacados, o organizador obriga-se a restituir integralmente a EventosBR em até 5 dias úteis após a notificação, sob pena de cobrança judicial e do exercício do direito de regresso.",
      "4.4. A EventosBR poderá comunicar diretamente os compradores sobre o cancelamento, o adiamento ou a suspensão do evento e orientá-los sobre o reembolso, independentemente de aviso prévio do organizador.",
    ],
  },
  {
    titulo: "5. Compra de ingressos, preços, meia-entrada e transferência",
    paragrafos: [
      "5.1. Transparência de preços: em conformidade com o Decreto 13.108/2026, o preço total do ingresso é exibido desde o primeiro contato e em todas as etapas da compra. Não há taxa de serviço cobrada do comprador além do preço do ingresso; eventuais juros de parcelamento escolhidos pelo comprador são exibidos antes da confirmação. Durante o prazo de reserva, o preço não sofre alteração, e nenhum serviço adicional é incluído sem concordância prévia e expressa do comprador.",
      "5.2. Entrega e validade: após a confirmação do pagamento, o ingresso digital com código único de rastreabilidade é enviado por e-mail e disponibilizado na área Minha conta. Ingressos adquiridos mediante fraude, com pagamento contestado (chargeback) ou comercializados em desacordo com estes Termos poderão ser cancelados e invalidados na portaria.",
      "5.3. Meia-entrada: o comprador que adquirir ingresso na modalidade meia-entrada (Lei 12.933/2013) deverá apresentar, na entrada do evento, o documento oficial comprobatório do benefício dentro da validade. A não comprovação sujeita o portador ao pagamento da diferença para o valor da inteira na bilheteria, se disponível, ou à recusa de acesso sem direito a reembolso.",
      "5.4. Transferência de titularidade: quando habilitada para o evento, a transferência de titularidade do ingresso pela plataforma é gratuita (artigo 17 do Decreto 13.108/2026), gera novo código de acesso com cancelamento do anterior, envia o ingresso ao novo titular e mantém registro rastreável da data e dos titulares, observada a LGPD.",
      "5.5. Combate ao cambismo: a EventosBR adota medidas técnicas para prevenir compras automatizadas (bots), permite limitar a quantidade de ingressos por CPF e coíbe a revenda especulativa não autorizada.",
      "5.6. Atendimento: dúvidas sobre conteúdo, programação, estrutura e realização do evento devem ser direcionadas ao organizador, cujo canal de contato consta na página do evento. A EventosBR presta suporte sobre o funcionamento da plataforma, pagamento, emissão, transferência e cancelamento de pedidos.",
    ],
  },
  {
    titulo: "6. Direito de arrependimento e política de reembolsos",
    paragrafos: [
      "6.1. Nos termos do artigo 49 do Código de Defesa do Consumidor e do artigo 16 do Decreto 13.108/2026, o comprador pode desistir da compra e solicitar o cancelamento com reembolso integral em até 7 dias corridos a contar da data da compra, de forma simples e direta na área Minha conta, desde que: (a) o ingresso não tenha sido utilizado; e (b) a solicitação seja realizada antes do início do evento.",
      "6.2. Para garantir a agilidade do processamento antes da abertura dos portões, recomenda-se que o pedido de cancelamento seja feito com pelo menos 48 horas de antecedência do início do evento. Essa recomendação tem caráter meramente operacional e não restringe o prazo legal de 7 dias para compras realizadas próximo à data do evento, observado o limite do início de sua realização.",
      "6.3. O não comparecimento do comprador ao evento (no-show) não gera direito a reembolso, ainda que o pedido seja feito dentro dos 7 dias corridos após a compra, pois o serviço foi disponibilizado na data contratada.",
      "6.4. Após o prazo legal de 7 dias corridos, aplicam-se as regras específicas de cancelamento definidas pelo organizador na página do evento e a legislação vigente.",
      "6.5. O reembolso é processado pelo mesmo meio de pagamento utilizado na compra (estorno no cartão de crédito conforme o fechamento da fatura pela operadora, ou devolução via PIX ou conta bancária nos prazos da instituição de pagamento).",
    ],
  },
  {
    titulo: "7. Conteúdo proibido",
    abertura:
      "É estritamente proibido publicar na EventosBR qualquer evento, texto, imagem, áudio, vídeo ou endereço externo que:",
    itens: [
      "a) seja fraudulento, enganoso, fictício ou criado para captar dinheiro ou dados de terceiros de forma ilícita;",
      "b) promova ou envolva exploração ou exposição sexual de crianças ou adolescentes, ou ofereça a menores produtos ou conteúdos proibidos por lei;",
      "c) pratique ou incite discriminação, racismo, ódio, violência ou terrorismo contra pessoas ou grupos, inclusive por raça, cor, etnia, religião, origem, gênero, orientação sexual ou deficiência;",
      "d) faça apologia de crime ou divulgue atividade ilegal;",
      "e) viole direitos autorais, marcas, direito de imagem, honra ou privacidade de terceiros;",
      "f) tente burlar mecanismos de segurança, pagamento, limite por CPF ou a integridade técnica da plataforma.",
    ],
  },
  {
    titulo: "8. Moderação, remoção de conteúdo, suspensão e recurso",
    paragrafos: [
      "8.1. Em observância ao Marco Civil da Internet e ao dever de cuidado na prevenção de ilícitos graves, a EventosBR poderá, a qualquer momento e independentemente de aviso prévio, retirar da vitrine, suspender ou remover eventos, cancelar vendas ou suspender contas quando identificar indícios concretos de fraude, ilegalidade ou violação destes Termos.",
      "8.2. A EventosBR removerá conteúdos ou contas inautênticas mediante ordem judicial ou notificação extrajudicial fundamentada que indique de forma clara a localização do conteúdo e a ilegalidade apontada, reservando-se o direito de manter o conteúdo publicado caso, após análise diligente, persista dúvida razoável sobre a ilicitude, hipótese em que a questão dependerá de decisão judicial. Indícios de crimes poderão ser comunicados às autoridades competentes.",
      "8.3. Em caso de suspensão ou remoção, o organizador será notificado por e-mail com a indicação do motivo. Enquanto suspenso, o evento não poderá ser comercializado ou republicado.",
      "8.4. Direito de recurso: o organizador poderá contestar a medida em até 5 dias úteis, respondendo ao e-mail de notificação ou pelo canal de atendimento, apresentando documentos comprobatórios. A EventosBR analisará o recurso de forma diligente e comunicará a decisão fundamentada por e-mail.",
    ],
  },
  {
    titulo: "9. Vitrine e autorização de divulgação",
    paragrafos: [
      "9.1. A exibição de eventos na vitrine pública, nas buscas e nos destaques da EventosBR depende do cumprimento de critérios editoriais e de segurança (como e-mail verificado, conta de recebimento validada e material gráfico adequado). Eventos não listados na vitrine permanecem acessíveis por endereço direto, salvo se suspensos.",
      "9.2. Enquanto o evento estiver ativo na plataforma, o organizador concede à EventosBR licença gratuita, não exclusiva e temporária para exibir e divulgar textos, imagens e marcas do evento na plataforma, em e-mails, redes sociais e campanhas promocionais destinadas à venda dos ingressos.",
    ],
  },
  {
    titulo: "10. Canal de denúncias",
    paragrafos: [
      <>
        10.1. Qualquer pessoa pode denunciar eventos ou condutas irregulares pelo link &quot;Denunciar este
        evento&quot;, na página do evento, ou pelo{" "}
        <Link href="/contato" className={linkClasse}>
          formulário de contato
        </Link>
        .
      </>,
      "10.2. Para viabilizar a análise diligente e a atuação da plataforma, a denúncia deverá conter, no mínimo: (i) a identificação ou o endereço específico do evento; (ii) a descrição objetiva do fato ou da ilegalidade apontada, acompanhada de eventuais evidências; e (iii) a identificação e o e-mail de contato do denunciante.",
      "10.3. Denúncias feitas de má-fé, com intuito meramente concorrencial ou fraudulento, sujeitam o denunciante à suspensão de conta e à responsabilização civil.",
    ],
  },
  {
    titulo: "11. Medidas preventivas, fraude e contestações (chargebacks)",
    paragrafos: [
      "11.1. Para proteger compradores, organizadores e a integridade da plataforma, a EventosBR e a instituição de pagamento podem recusar ou cancelar transações suspeitas, invalidar ingressos e bloquear contas preventivamente.",
      "11.2. Medidas preventivas: como os pagamentos são divididos automaticamente no momento da venda, a parte do organizador é creditada diretamente na conta de recebimento dele. Sempre que houver denúncias fundadas, indícios de fraude, suspeita de cancelamento, volume atípico de vendas ou índice elevado de contestações, a EventosBR poderá suspender as vendas do evento ou da conta do organizador até a regularização, sem prejuízo do disposto nos itens 4.3 e 11.3.",
      "11.3. O organizador responde integralmente por todas as contestações de pagamento (chargebacks), estornos e reembolsos vinculados aos seus eventos, inclusive quanto a valores já creditados em sua conta, e obriga-se a ressarcir a EventosBR por qualquer valor que ela venha a pagar por esses motivos, sob pena de cobrança, inclusive judicial.",
    ],
  },
  {
    titulo: "12. Indenização e direito de regresso (relação com o organizador)",
    paragrafos: [
      "O organizador obriga-se a indenizar e manter a EventosBR indene de quaisquer prejuízos, condenações judiciais ou administrativas, multas (inclusive aplicadas por Procons ou pela ANPD), custos de reembolso, chargebacks e honorários advocatícios decorrentes da realização, alteração ou cancelamento de seu evento, do conteúdo publicado ou do descumprimento destes Termos ou da lei. A EventosBR poderá exercer plenamente o direito de regresso contra o organizador por todo e qualquer valor que venha a despender em razão de responsabilidade solidária perante consumidores ou terceiros.",
    ],
  },
  {
    titulo: "13. Proteção de dados pessoais (LGPD) e registros de acesso",
    paragrafos: [
      <>
        13.1. O tratamento de dados pessoais realizado na plataforma observa a Lei Geral de Proteção de Dados Pessoais
        (Lei 13.709/2018) e é detalhado na{" "}
        <Link href="/privacidade" className={linkClasse}>
          Política de Privacidade
        </Link>
        .
      </>,
      "13.2. Papéis dos agentes de tratamento: (a) a EventosBR atua como controladora dos dados pessoais coletados para criação de conta, processamento de compras, prevenção a fraudes, emissão e transferência de ingressos, cumprimento de obrigações legais e suporte; (b) ao receber os dados pessoais dos compradores e participantes para gestão do evento, o organizador atua como controlador independente, assumindo integral responsabilidade pelo tratamento desses dados em conformidade com a LGPD (artigo 7º, inciso V); (c) caso o organizador utilize campos personalizados ou ferramentas próprias de comunicação dentro da plataforma, a EventosBR atuará, exclusivamente quanto a esses dados adicionais, como operadora sob as instruções lícitas do organizador.",
      "13.3. Vedação ao desvio de finalidade e incidentes: é proibido ao organizador vender, compartilhar indevidamente ou utilizar os dados dos compradores para envio de publicidade não autorizada (spam) ou finalidades alheias ao evento sem base legal própria. Em caso de incidente de segurança que envolva dados de participantes obtidos via EventosBR, o organizador deverá notificar a EventosBR em até 48 horas após a ciência do ocorrido.",
      "13.4. Registros de acesso (Marco Civil da Internet): a EventosBR mantém em sigilo os registros de acesso à aplicação (endereço IP, data e hora) pelo prazo mínimo legal de 6 meses (artigo 15 da Lei 12.965/2014), com descarte programado em até 190 dias, salvo ordem judicial ou administrativa de guarda por prazo superior ou necessidade de preservação para o exercício regular de direitos em processos, investigações de fraude ou chargebacks. O fornecimento desses registros a terceiros ocorre exclusivamente mediante ordem judicial ou nos casos previstos em lei.",
      <>
        13.5. Encarregado de dados (DPO): solicitações de titulares de dados (acesso, correção, eliminação ou revogação
        de consentimento) devem ser enviadas ao Encarregado pelo Tratamento de Dados Pessoais pelo e-mail {emailLink}.
      </>,
    ],
  },
  {
    titulo: "14. Limites de responsabilidade",
    paragrafos: [
      "14.1. Relação de consumo: perante os compradores, nenhuma disposição destes Termos exclui, limita ou afasta os direitos irrenunciáveis assegurados pelo Código de Defesa do Consumidor e pelo Decreto 13.108/2026.",
      "14.2. Disponibilidade e terceiros: a EventosBR emprega boas práticas de segurança e estabilidade, mas não garante funcionamento ininterrupto e livre de falhas decorrentes de caso fortuito, força maior (artigo 393 do Código Civil) ou indisponibilidades atribuíveis a terceiros (como a instituição de pagamento, bandeiras de cartão, operadoras de telecomunicações ou provedores de infraestrutura em nuvem).",
      "14.3. Relação empresarial: nas relações com organizadores, que possuem natureza estritamente empresarial, a responsabilidade civil da EventosBR por danos diretos comprovadamente causados por falha da plataforma fica limitada ao valor total das taxas de intermediação efetivamente pagas pelo organizador à EventosBR nos 12 meses anteriores ao fato, salvo em caso de dolo ou culpa grave, não abrangendo lucros cessantes ou danos indiretos.",
    ],
  },
  {
    titulo: "15. Propriedade intelectual",
    paragrafos: [
      "A marca EventosBR, o código-fonte, o layout, os bancos de dados e os demais conteúdos próprios da plataforma pertencem exclusivamente à EventosBR ou a seus licenciadores, sendo proibida sua cópia, engenharia reversa ou uso não autorizado. Os direitos sobre os conteúdos dos eventos permanecem com os respectivos organizadores.",
    ],
  },
  {
    titulo: "16. Alterações destes Termos",
    paragrafos: [
      "A EventosBR pode atualizar estes Termos para refletir melhorias tecnológicas ou alterações legislativas. Mudanças relevantes serão comunicadas na plataforma ou por e-mail antes de entrarem em vigor. Compras já concluídas permanecem regidas pelas regras vigentes na data da transação.",
    ],
  },
  {
    titulo: "17. Lei aplicável e foro",
    paragrafos: [
      "Estes Termos são regidos pelas leis da República Federativa do Brasil. Nas relações de consumo, fica assegurado ao comprador o foro de seu domicílio, nos termos do artigo 101, inciso I, do Código de Defesa do Consumidor. Para as demais relações, inclusive litígios envolvendo organizadores, fica eleito o foro da comarca da sede da Next Business, titular da EventosBR, com renúncia a qualquer outro.",
    ],
  },
  {
    titulo: "18. Contato",
    paragrafos: [
      <>
        Dúvidas sobre estes Termos, suporte sobre pedidos ou solicitações de atendimento podem ser encaminhadas pelo{" "}
        <Link href="/contato" className={linkClasse}>
          formulário de contato
        </Link>{" "}
        ou para o e-mail {emailLink}. Assuntos relacionados a dados pessoais devem ser dirigidos ao Encarregado (DPO)
        pelo mesmo e-mail.
      </>,
    ],
  },
];

export default function TermosPage() {
  return (
    <div className="pb-12 pt-6 sm:pb-16 sm:pt-8">
      <div className="mx-auto max-w-3xl px-4 sm:px-6">
        <p className="text-xs font-medium uppercase tracking-wide text-emerald-700">Documento legal</p>
        <h1 className="mt-2 text-3xl font-extrabold tracking-tight text-zinc-900 sm:text-4xl">
          Termos de uso
        </h1>
        <p className="mt-3 text-sm text-zinc-500">Última atualização: novembro de 2026.</p>

        <div className="mt-10 space-y-6 text-sm leading-relaxed text-zinc-600">
          <div className="space-y-3 rounded-2xl border border-zinc-200 bg-white p-6 shadow-sm sm:p-8">
            <p className="text-justify" data-termos-empresa>
              A plataforma EventosBR é operada pela Next Business, inscrita no CNPJ sob o número 46.634.095/0001-04,
              com e-mail de atendimento {emailLink}.
            </p>
            <p className="text-justify">
              Estes Termos de Uso regem o acesso e a utilização da plataforma por organizadores, compradores e
              visitantes. A{" "}
              <Link href="/privacidade" className={linkClasse}>
                Política de Privacidade
              </Link>{" "}
              e a{" "}
              <Link href="/ajuda/reembolsos" className={linkClasse}>
                Política de Reembolsos
              </Link>{" "}
              integram estes Termos para todos os fins legais. Ao criar uma conta, publicar um evento ou adquirir um
              ingresso, você declara ter lido e concordado com estas regras.
            </p>
          </div>

          {SECOES.map((secao) => (
            <section key={secao.titulo} className="rounded-2xl border border-zinc-200 bg-white p-6 shadow-sm sm:p-8">
              <h2 className="text-lg font-semibold text-zinc-900">{secao.titulo}</h2>
              {secao.abertura ? <p className="mt-3 text-justify">{secao.abertura}</p> : null}
              {secao.paragrafos?.map((p, i) => (
                <p key={i} className="mt-3 text-justify">
                  {p}
                </p>
              ))}
              {secao.itens ? (
                <ul className="mt-3 space-y-2 text-justify">
                  {secao.itens.map((item, i) => (
                    <li key={i}>{item}</li>
                  ))}
                </ul>
              ) : null}
            </section>
          ))}
        </div>

        <p className="mt-12 text-center text-sm text-zinc-500">
          <Link href="/" className="text-emerald-700 underline-offset-2 hover:underline">
            ← Voltar ao início
          </Link>
        </p>
      </div>
    </div>
  );
}
