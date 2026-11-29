"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useMemo, useState } from "react";

import { ContinuarPagamentoLink } from "@/components/continuar-pagamento-link";
import { ListaSkeleton } from "@/components/lista-skeleton";
import { apiFetch } from "@/lib/api";
import { urlPosCompraEvento } from "@/lib/checkout-return";
import { CONTA_CACHE_KEYS, readContaCache, writeContaCache } from "@/lib/conta-session-cache";
import { classeBadgeStatus, labelStatusIngresso } from "@/lib/ingresso-status";
import type { PagamentoListItem } from "@/lib/types";

type Props = {
  okParam?: string | null;
  ingressoParam?: string | null;
};

export function PagamentosClient({ okParam = null, ingressoParam = null }: Props) {
  const router = useRouter();
  const ok = okParam;
  const ingresso = ingressoParam;

  const [items, setItems] = useState<PagamentoListItem[] | null>(() =>
    readContaCache<PagamentoListItem[]>(CONTA_CACHE_KEYS.pagamentos) ?? null,
  );
  const [error, setError] = useState<string | null>(null);
  const [cancelMsg, setCancelMsg] = useState<{ texto: string; ok: boolean } | null>(null);

  const load = useCallback(async () => {
    setError(null);
    try {
      const data = await apiFetch<PagamentoListItem[]>("/api/pagamentos/meus", {
        cache: "no-store",
      });
      setItems(data);
      writeContaCache(CONTA_CACHE_KEYS.pagamentos, data);
    } catch (e) {
      setError(
        e instanceof Error ? e.message : "Não foi possível carregar pagamentos",
      );
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const destaque = useMemo(
    () =>
      items && ingresso
        ? items.find((i) => i.id === ingresso)
        : undefined,
    [items, ingresso],
  );

  useEffect(() => {
    if (ok !== "1" || !ingresso || !destaque?.evento.slug) return;
    router.replace(urlPosCompraEvento(destaque.evento.slug, ingresso));
  }, [ok, ingresso, destaque?.evento.slug, router]);

  async function cancelar(ingressoId: string, valor: number, reembolsoOnline: boolean) {
    const gratis = valor <= 0;
    const ok = window.confirm(
      gratis || !reembolsoOnline
        ? "Deseja cancelar este ingresso? Esta ação não pode ser desfeita."
        : "Deseja cancelar este ingresso e solicitar reembolso? Esta ação não pode ser desfeita.",
    );
    if (!ok) return;
    setCancelMsg(null);
    try {
      const resp = await apiFetch<{ mensagem: string }>("/api/pagamentos/cancelar", {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({ ingresso_id: ingressoId }),
      });
      setCancelMsg({
        ok: true,
        texto: resp.mensagem?.trim() || "Ingresso cancelado com sucesso.",
      });
      await load();
    } catch (e) {
      const msg =
        e instanceof Error && e.message.trim()
          ? e.message
          : "Não foi possível cancelar este ingresso. Tente novamente ou fale conosco.";
      setCancelMsg({ ok: false, texto: msg });
    }
  }

  const pendentes = useMemo(
    () => (items ?? []).filter((i) => i.status === "pendente" && i.reservado_ate),
    [items],
  );

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between gap-4">
        <h1 className="text-2xl font-semibold">Meus pagamentos</h1>
        <Link href="/eventos" className="text-sm text-zinc-600 hover:underline">
          ← Eventos
        </Link>
      </div>

      {pendentes.length > 0 ? (
        <div className="rounded-xl border border-amber-300 bg-amber-50 p-4 shadow-sm">
          <p className="font-semibold text-amber-950">
            {pendentes.length === 1
              ? "Você tem 1 pagamento pendente"
              : `Você tem ${pendentes.length} pagamentos pendentes`}
          </p>
          <p className="mt-1 text-sm text-amber-900">
            Conclua antes que a reserva expire — o ingresso não fica garantido após o prazo.
          </p>
          <ul className="mt-3 space-y-2">
            {pendentes.map((it) => (
              <li
                key={it.id}
                className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-amber-200 bg-white px-3 py-2 text-sm"
              >
                <span className="font-medium text-zinc-900">{it.evento.nome}</span>
                <ContinuarPagamentoLink
                  ingressoId={it.id}
                  eventoSlug={it.evento.slug}
                  reservadoAte={it.reservado_ate}
                  status={it.status}
                />
              </li>
            ))}
          </ul>
        </div>
      ) : null}

      {ok && ingresso && destaque?.evento.slug ? (
        <div className="rounded-md border border-emerald-200 bg-emerald-50 p-3 text-sm text-emerald-900">
          Pagamento confirmado! Redirecionando para seu ingresso…
        </div>
      ) : null}

      {ok && (!ingresso || !destaque?.evento.slug) ? (
        <div className="space-y-3">
          <div className="rounded-md border border-emerald-200 bg-emerald-50 p-3 text-sm text-emerald-900">
            Pagamento recebido! Seu ingresso será confirmado em instantes.{" "}
            {ingresso ? (
              <Link href={`/conta/ingressos/${ingresso}`} className="font-medium underline">
                Ver ingresso e QR Code
              </Link>
            ) : (
              <Link href="/conta/ingressos" className="font-medium underline">
                Ver meus ingressos
              </Link>
            )}
            .
          </div>
          {destaque?.evento.mensagem_confirmacao ? (
            <div className="rounded-md border border-emerald-600 bg-white p-4 text-sm shadow-sm ring-1 ring-emerald-600">
              <p className="font-semibold text-emerald-700">Confirmação de inscrição</p>
              <p className="mt-2 whitespace-pre-line text-zinc-800">
                {destaque.evento.mensagem_confirmacao}
              </p>
              {destaque.participante_nome ? (
                <p className="mt-3 text-xs text-zinc-600">
                  <span className="font-medium text-zinc-700">Participante: </span>
                  {destaque.participante_nome}
                  {destaque.participante_email ? (
                    <span> ({destaque.participante_email})</span>
                  ) : null}
                </p>
              ) : null}
            </div>
          ) : null}
        </div>
      ) : null}

      {cancelMsg ? (
        <div
          className={`rounded-md border p-3 text-sm ${
            cancelMsg.ok
              ? "border-emerald-200 bg-emerald-50 text-emerald-900"
              : "border-red-200 bg-red-50 text-red-800"
          }`}
          role="status"
        >
          {cancelMsg.texto}
        </div>
      ) : null}

      {error ? (
        <div className="rounded-md border border-red-200 bg-red-50 p-4 text-sm text-red-800">
          {error}
          <div className="mt-2">
            <Link href="/auth" className="underline">
              Fazer login
            </Link>
          </div>
        </div>
      ) : null}

      {items === null && !error ? <ListaSkeleton linhas={4} /> : null}

      {items && !items.length ? (
        <p className="text-sm text-zinc-600">Nenhum pagamento ainda.</p>
      ) : null}

      {items && items.length > 0 ? (
        <ul className="space-y-3">
          {items.map((it) => (
            <li
              key={it.id}
              className="rounded-lg border bg-white p-4 text-sm shadow-sm"
            >
              <div className="font-medium">{it.evento.nome}</div>
              <div className="mt-1 text-zinc-600">
                {new Date(it.evento.data).toLocaleString("pt-BR")} • {it.evento.local}
              </div>
              {it.participante_nome ? (
                <div className="mt-2 text-xs text-zinc-600">
                  <span className="font-medium text-zinc-800">Participante: </span>
                  {it.participante_nome}
                  {it.participante_email ? ` (${it.participante_email})` : ""}
                </div>
              ) : null}
              <div className="mt-2 flex flex-wrap items-center gap-2 text-xs">
                <span className="text-zinc-500">
                  Valor:{" "}
                  {it.valor.toLocaleString("pt-BR", {
                    style: "currency",
                    currency: "BRL",
                  })}
                </span>
                <span
                  className={`rounded-full px-2 py-0.5 font-medium ${classeBadgeStatus(it.status)}`}
                >
                  {labelStatusIngresso(it.status)}
                </span>
                <span className="text-zinc-500">
                  {it.valor > 0 && it.reembolso_online !== false ? (
                    <>
                      Prazo reembolso:{" "}
                      {new Date(it.data_limite_cancelamento).toLocaleDateString("pt-BR")}
                    </>
                  ) : (
                    <>
                      Prazo cancelamento:{" "}
                      {new Date(it.data_limite_cancelamento).toLocaleDateString("pt-BR")}
                    </>
                  )}
                </span>
              </div>
              <div className="mt-3 flex flex-wrap items-center gap-2">
                <ContinuarPagamentoLink
                  ingressoId={it.id}
                  eventoSlug={it.evento.slug}
                  reservadoAte={it.reservado_ate}
                  status={it.status}
                />
                {it.status === "pago" && it.desistencia_negada ? (
                  <span className="text-xs text-zinc-500" data-desistencia-negada>
                    {it.desistencia_negada}
                  </span>
                ) : null}
                {it.status === "pago" && !it.desistencia_negada ? (
                  <button
                    type="button"
                    onClick={() =>
                      void cancelar(it.id, it.valor, it.reembolso_online !== false)
                    }
                    className="rounded-md border border-red-200 bg-red-50 px-3 py-1.5 text-xs font-medium text-red-800 hover:bg-red-100"
                  >
                    {it.valor > 0 && it.reembolso_online !== false
                      ? "Cancelar e reembolsar"
                      : "Cancelar ingresso"}
                  </button>
                ) : null}
              </div>
            </li>
          ))}
        </ul>
      ) : null}
    </div>
  );
}
