import Link from "next/link";

/** Linha curta de reembolso na zona de compra (única menção ao lado do checkout). */
export function EventoPoliticaReembolso() {
  return (
    <p className="text-xs leading-relaxed text-zinc-600" aria-label="Política de reembolso">
      <span className="font-semibold text-emerald-800">Desistência em até 7 dias</span>
      {" — "}
      cancele em Minha conta → Pagamentos até 7 dias após a compra e antes do início do evento, com reembolso
      integral.{" "}
      <Link href="/termos" className="font-medium text-emerald-700 underline-offset-2 hover:underline">
        Termos
      </Link>
    </p>
  );
}
