import type { Metadata } from "next";
import { AjudaArticle } from "@/components/ajuda-article";

export const metadata: Metadata = { title: "Reembolsos | Ajuda EventosBR" };

export default function AjudaReembolsosPage() {
  return (
    <AjudaArticle title="Reembolsos" current="/ajuda/reembolsos">
      <p>
        Você pode desistir da compra em <strong>Minha conta → Pagamentos</strong> em até 7 dias após a
        compra (direito de arrependimento), desde que seja antes do início do evento e que o ingresso não
        tenha sido usado. O reembolso é integral. Se o evento for cancelado ou adiado, você também tem
        direito ao reembolso.
      </p>
      <p>O reembolso é processado automaticamente pela plataforma de pagamentos.</p>
    </AjudaArticle>
  );
}
