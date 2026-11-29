"use client";

import Link from "next/link";
import { FormEvent, useCallback, useEffect, useState } from "react";

import { BrandColorPicker } from "@/components/brand-color-picker";
import { DominioProprioAssistente } from "@/components/dominio-proprio-assistente";
import { DominioProprioStatus, type AcessoDominio } from "@/components/dominio-proprio-status";
import { ImagemAssetField } from "@/components/imagem-asset-field";
import { TelefoneInput } from "@/components/telefone-input";
import { apiFetch } from "@/lib/api";

type PerfilPublico = {
  slug_publico: string | null;
  fiscal_documento: string | null;
  fiscal_nome: string | null;
  fiscal_endereco: string | null;
  bio: string | null;
  foto_url: string | null;
  social_instagram: string | null;
  social_whatsapp: string | null;
  social_site: string | null;
  brand_name: string | null;
  brand_logo_url: string | null;
  brand_cover_url: string | null;
  brand_favicon_url: string | null;
  brand_primary_color: string | null;
  brand_primary_color_dark: string | null;
  brand_subdomain: string | null;
  dominio_proprio?: string | null;
  dominio_proprio_cadastrado?: string | null;
  brand_tema_vitrine: "claro" | "escuro" | null;
  brand_rodape_texto: string | null;
  marketing_meta_pixel_id: string | null;
  marketing_ga4_id: string | null;
  marketing_google_ads_id: string | null;
  marketing_google_ads_label: string | null;
  dominio_proprio_acesso?: AcessoDominio;
};

const PLATFORM_DOMAIN = process.env.NEXT_PUBLIC_PLATFORM_DOMAIN?.trim() || "eventosbr.app.br";

export function PerfilPublicoOrganizador() {
  const [perfil, setPerfil] = useState<PerfilPublico | null>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [saved, setSaved] = useState(false);

  const [fiscalDocumento, setFiscalDocumento] = useState("");
  const [fiscalNome, setFiscalNome] = useState("");
  const [fiscalEndereco, setFiscalEndereco] = useState("");
  const [bio, setBio] = useState("");
  const [fotoUrl, setFotoUrl] = useState("");
  const [instagram, setInstagram] = useState("");
  const [whatsapp, setWhatsapp] = useState("");
  const [site, setSite] = useState("");
  const [brandName, setBrandName] = useState("");
  const [brandLogoUrl, setBrandLogoUrl] = useState("");
  const [brandCoverUrl, setBrandCoverUrl] = useState("");
  const [brandFaviconUrl, setBrandFaviconUrl] = useState("");
  const [temaVitrine, setTemaVitrine] = useState<"" | "claro" | "escuro">("");
  const [rodapeTexto, setRodapeTexto] = useState("");
  const [metaPixelId, setMetaPixelId] = useState("");
  const [ga4Id, setGa4Id] = useState("");
  const [googleAdsId, setGoogleAdsId] = useState("");
  const [googleAdsLabel, setGoogleAdsLabel] = useState("");
  const [brandColor, setBrandColor] = useState("");
  const [brandColorDark, setBrandColorDark] = useState("");
  const [brandSubdomain, setBrandSubdomain] = useState("");
  const [trocaSubdominio, setTrocaSubdominio] = useState<{ anterior: string; novo: string } | null>(null);

  const marketingLiberado = perfil?.dominio_proprio_acesso?.liberado ?? false;

  const carregar = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const p = await apiFetch<PerfilPublico>("/api/produtor/meu-perfil", { cache: "no-store" });
      setPerfil(p);
      setFiscalDocumento(p.fiscal_documento ?? "");
      setFiscalNome(p.fiscal_nome ?? "");
      setFiscalEndereco(p.fiscal_endereco ?? "");
      setBio(p.bio ?? "");
      setFotoUrl(p.foto_url ?? "");
      setInstagram(p.social_instagram ?? "");
      setWhatsapp(p.social_whatsapp ?? "");
      setSite(p.social_site ?? "");
      setBrandName(p.brand_name ?? "");
      setBrandLogoUrl(p.brand_logo_url ?? "");
      setBrandCoverUrl(p.brand_cover_url ?? "");
      setBrandFaviconUrl(p.brand_favicon_url ?? "");
      setTemaVitrine(p.brand_tema_vitrine ?? "");
      setRodapeTexto(p.brand_rodape_texto ?? "");
      setMetaPixelId(p.marketing_meta_pixel_id ?? "");
      setGa4Id(p.marketing_ga4_id ?? "");
      setGoogleAdsId(p.marketing_google_ads_id ?? "");
      setGoogleAdsLabel(p.marketing_google_ads_label ?? "");
      setBrandColor(p.brand_primary_color ?? "");
      setBrandColorDark(p.brand_primary_color_dark ?? "");
      setBrandSubdomain(p.brand_subdomain ?? "");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Não foi possível carregar o perfil público.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void carregar();
  }, [carregar]);

  function onSubmit(e: FormEvent) {
    e.preventDefault();
    const anterior = perfil?.brand_subdomain ?? "";
    const novo = brandSubdomain.trim().toLowerCase();
    if (anterior && novo !== anterior) {
      setTrocaSubdominio({ anterior, novo });
      return;
    }
    void salvar();
  }

  async function salvar() {
    setTrocaSubdominio(null);
    setSaving(true);
    setError(null);
    setSaved(false);
    try {
      const r = await apiFetch<{ ok: boolean; slug_publico: string }>("/api/produtor/meu-perfil", {
        method: "PATCH",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({
          fiscal_documento: fiscalDocumento.trim() || null,
          fiscal_nome: fiscalNome.trim() || null,
          fiscal_endereco: fiscalEndereco.trim() || null,
          bio: bio.trim() || null,
          foto_url: fotoUrl.trim() || null,
          social_instagram: instagram.trim() || null,
          social_whatsapp: whatsapp.trim() || null,
          social_site: site.trim() || null,
          brand_name: brandName.trim() || null,
          brand_logo_url: brandLogoUrl.trim() || null,
          brand_cover_url: brandCoverUrl.trim() || null,
          brand_favicon_url: brandFaviconUrl.trim() || null,
          brand_tema_vitrine: temaVitrine || null,
          brand_rodape_texto: rodapeTexto.trim() || null,
          ...(marketingLiberado
            ? {
                marketing_meta_pixel_id: metaPixelId.trim() || null,
                marketing_ga4_id: ga4Id.trim() || null,
                marketing_google_ads_id: googleAdsId.trim() || null,
                marketing_google_ads_label: googleAdsLabel.trim() || null,
              }
            : {}),
          brand_primary_color: brandColor.trim() || null,
          brand_primary_color_dark: brandColorDark.trim() || null,
          brand_subdomain: brandSubdomain.trim().toLowerCase() || null,
        }),
      });
      setPerfil((prev) => (prev ? { ...prev, slug_publico: r.slug_publico } : prev));
      setSaved(true);
      await carregar();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Erro ao salvar perfil público.");
    } finally {
      setSaving(false);
    }
  }

  if (loading) {
    return <p className="text-sm text-zinc-500">Carregando perfil público…</p>;
  }

  const slug = perfil?.slug_publico;

  return (
    <section className="rounded-lg border border-zinc-200 bg-zinc-50/50 p-4">
      <h2 className="text-lg font-semibold text-zinc-900">Página pública do organizador</h2>
      <p className="mt-1 text-sm text-zinc-600">
        Bio, foto, marca e redes exibidas em <code className="text-xs">/produtor/seu-slug</code>.
      </p>
      {perfil?.dominio_proprio && perfil.dominio_proprio_acesso ? (
        <DominioProprioStatus dominio={perfil.dominio_proprio} acesso={perfil.dominio_proprio_acesso} />
      ) : null}
      {perfil?.dominio_proprio_acesso ? (
        <div className="mt-3">
          <DominioProprioAssistente
            cadastrado={perfil.dominio_proprio_cadastrado ?? null}
            ativo={perfil.dominio_proprio ?? null}
            liberado={perfil.dominio_proprio_acesso.liberado}
            onAtualizado={(r) =>
              setPerfil((prev) =>
                prev
                  ? { ...prev, dominio_proprio: r.dominio_proprio, dominio_proprio_cadastrado: r.dominio_proprio_cadastrado }
                  : prev,
              )
            }
          />
        </div>
      ) : null}

      {slug ? (
        <p className="mt-2 text-sm">
          <Link href={`/produtor/${slug}`} className="font-medium text-emerald-700 underline">
            Ver página pública
          </Link>
          {brandSubdomain ? (
            <>
              {" · "}
              <span className="text-zinc-600">
                Subdomínio: <strong>{brandSubdomain}.{PLATFORM_DOMAIN}</strong>
              </span>
            </>
          ) : null}
        </p>
      ) : null}

      {error ? (
        <p className="mt-3 text-sm text-red-700" role="alert">
          {error}
        </p>
      ) : null}
      {saved ? (
        <p className="mt-3 text-sm text-emerald-700" role="status">
          Perfil público salvo.
        </p>
      ) : null}

      <form onSubmit={(e) => void onSubmit(e)} className="mt-4 space-y-4">
        <fieldset className="rounded-md border border-zinc-200 bg-white p-3" data-organizador-fiscal>
          <legend className="px-1 text-sm font-semibold text-zinc-900">Identificação para o comprador</legend>
          <p className="text-xs text-zinc-600">
            A lei exige que o comprador saiba quem vende o ingresso. Com CNPJ, razão social, CNPJ e endereço aparecem
            na página do evento. Com CPF, só o nome é público; CPF e endereço vão no e-mail do ingresso.
          </p>
          <div className="mt-3 grid gap-3 sm:grid-cols-2">
            <label className="grid gap-1 text-sm">
              <span className="font-medium text-zinc-800">CPF ou CNPJ</span>
              <input
                id="fiscal_documento"
                value={fiscalDocumento}
                onChange={(e) => setFiscalDocumento(e.target.value)}
                maxLength={18}
                inputMode="numeric"
                className="rounded-md border border-zinc-300 px-3 py-2 text-sm"
                placeholder="Somente números"
              />
            </label>
            <label className="grid gap-1 text-sm">
              <span className="font-medium text-zinc-800">Nome completo ou razão social</span>
              <input
                id="fiscal_nome"
                value={fiscalNome}
                onChange={(e) => setFiscalNome(e.target.value)}
                maxLength={200}
                className="rounded-md border border-zinc-300 px-3 py-2 text-sm"
              />
            </label>
            <label className="grid gap-1 text-sm sm:col-span-2">
              <span className="font-medium text-zinc-800">Endereço completo</span>
              <input
                id="fiscal_endereco"
                value={fiscalEndereco}
                onChange={(e) => setFiscalEndereco(e.target.value)}
                maxLength={300}
                className="rounded-md border border-zinc-300 px-3 py-2 text-sm"
                placeholder="Rua, número, bairro, cidade - UF, CEP"
              />
            </label>
          </div>
        </fieldset>
        <div>
          <label className="text-sm font-medium text-zinc-800" htmlFor="bio_publica">
            Bio curta
          </label>
          <textarea
            id="bio_publica"
            value={bio}
            onChange={(e) => setBio(e.target.value)}
            maxLength={2000}
            rows={3}
            className="mt-1 w-full rounded-md border border-zinc-300 px-3 py-2 text-sm"
            placeholder="Conte sobre você ou sua produtora"
          />
        </div>

        <ImagemAssetField
          id="foto_url_publica"
          label="Foto ou logo do perfil"
          hint="Quadrada ou próxima disso — usada no avatar da página pública."
          value={fotoUrl}
          onChange={setFotoUrl}
          uploadUrl="/api/organizador/assets/upload"
          larguraAlvo={400}
          alturaAlvo={400}
        />

        <div className="rounded-lg border border-zinc-200 bg-white p-4">
          <h3 className="text-sm font-semibold text-zinc-900">Marca (white-label)</h3>
          <p className="mt-1 text-xs text-zinc-600">
            Personalize cores e subdomínio na sua página pública.
          </p>
          <div className="mt-3 grid gap-3 sm:grid-cols-2">
            <div className="sm:col-span-2">
              <label className="text-sm font-medium text-zinc-800" htmlFor="brand_name">
                Nome da marca
              </label>
              <input
                id="brand_name"
                value={brandName}
                onChange={(e) => setBrandName(e.target.value)}
                className="mt-1 w-full rounded-md border border-zinc-300 px-3 py-2 text-sm"
                placeholder="Nome exibido na página pública"
              />
            </div>
            <div className="sm:col-span-2">
              <ImagemAssetField
                id="brand_logo_url"
                label="Logo da marca"
                hint="Logo horizontal (faixa). Qualquer proporção é aceita — redimensionamos para caber."
                value={brandLogoUrl}
                onChange={setBrandLogoUrl}
                uploadUrl="/api/organizador/assets/upload"
                larguraAlvo={480}
                alturaAlvo={120}
              />
            </div>
            <div className="sm:col-span-2">
              <ImagemAssetField
                id="brand_cover_url"
                label="Imagem de capa"
                hint="Faixa larga no topo da sua página pública (proporção 4:1, por exemplo 1600×400)."
                value={brandCoverUrl}
                onChange={setBrandCoverUrl}
                uploadUrl="/api/organizador/assets/upload"
                larguraAlvo={1600}
                alturaAlvo={400}
              />
            </div>
            <div className="sm:col-span-2">
              <ImagemAssetField
                id="brand_favicon_url"
                label="Favicon (ícone da aba do navegador)"
                hint="Imagem quadrada e simples. Aparece no seu domínio ou subdomínio. Sem favicon, usamos a foto do perfil."
                value={brandFaviconUrl}
                onChange={setBrandFaviconUrl}
                uploadUrl="/api/organizador/assets/upload"
                larguraAlvo={192}
                alturaAlvo={192}
              />
            </div>
            <BrandColorPicker
              primary={brandColor || "#10b981"}
              primaryDark={brandColorDark || "#047857"}
              primaryLabel="Cor principal"
              darkLabel="Cor escura (links)"
              onChange={(primary, dark) => {
                setBrandColor(primary);
                setBrandColorDark(dark);
              }}
            />
            <div className="sm:col-span-2">
              <label className="text-sm font-medium text-zinc-800" htmlFor="brand_tema_vitrine">
                Cores do topo e do rodapé
              </label>
              <select
                id="brand_tema_vitrine"
                value={temaVitrine}
                onChange={(e) => setTemaVitrine(e.target.value as "" | "claro" | "escuro")}
                className="mt-1 w-full max-w-xs rounded-md border border-zinc-300 px-3 py-2 text-sm"
              >
                <option value="">Padrão (topo claro, rodapé escuro)</option>
                <option value="claro">Tudo claro</option>
                <option value="escuro">Tudo escuro</option>
              </select>
            </div>
            <div className="sm:col-span-2">
              <label className="text-sm font-medium text-zinc-800" htmlFor="brand_rodape_texto">
                Texto do rodapé
              </label>
              <textarea
                id="brand_rodape_texto"
                value={rodapeTexto}
                onChange={(e) => setRodapeTexto(e.target.value)}
                maxLength={500}
                rows={2}
                className="mt-1 w-full rounded-md border border-zinc-300 px-3 py-2 text-sm"
                placeholder="Ex.: Agência do Vale · CNPJ 00.000.000/0001-00 · Rua X, 123, Lajeado/RS"
              />
              <p className="mt-1 text-xs text-zinc-500">Aparece no rodapé do seu domínio ou subdomínio.</p>
            </div>
            <div className="sm:col-span-2">
              <label className="text-sm font-medium text-zinc-800" htmlFor="brand_subdomain">
                Subdomínio
              </label>
              <div className="mt-1 flex items-center gap-1 text-sm">
                <input
                  id="brand_subdomain"
                  value={brandSubdomain}
                  onChange={(e) => setBrandSubdomain(e.target.value.toLowerCase())}
                  className="w-full max-w-xs rounded-md border border-zinc-300 px-3 py-2 font-mono"
                  placeholder="minha-produtora"
                />
                <span className="text-zinc-500">.{PLATFORM_DOMAIN}</span>
              </div>
              <p className="mt-1 text-xs text-zinc-500">
                Visitantes em <strong>{brandSubdomain || "sub"}.{PLATFORM_DOMAIN}</strong> verão sua página pública.
              </p>
            </div>
          </div>
        </div>

        <div className="grid gap-3 sm:grid-cols-2">
          <div>
            <label className="text-sm font-medium text-zinc-800" htmlFor="social_instagram">
              Instagram
            </label>
            <input
              id="social_instagram"
              value={instagram}
              onChange={(e) => setInstagram(e.target.value)}
              className="mt-1 w-full rounded-md border border-zinc-300 px-3 py-2 text-sm"
              placeholder="@seuperfil ou https://instagram.com/..."
            />
          </div>
            <div>
              <label className="text-sm font-medium text-zinc-800" htmlFor="social_whatsapp">
                WhatsApp
              </label>
              <div className="mt-1">
                <TelefoneInput
                  id="social_whatsapp"
                  value={whatsapp.replace(/\D/g, "")}
                  onChange={setWhatsapp}
                  className="w-full rounded-md border border-zinc-300 px-3 py-2 text-sm"
                  placeholder="(11) 99999-9999"
                />
              </div>
            </div>
        </div>
        <div>
          <label className="text-sm font-medium text-zinc-800" htmlFor="social_site">
            Site
          </label>
          <input
            id="social_site"
            value={site}
            onChange={(e) => setSite(e.target.value)}
            className="mt-1 w-full rounded-md border border-zinc-300 px-3 py-2 text-sm"
            placeholder="https://..."
          />
        </div>
        <div className="rounded-lg border border-zinc-200 bg-white p-4" data-marketing-organizador>
          <h3 className="text-sm font-semibold text-zinc-900">Marketing / anúncios</h3>
          <p className="mt-1 text-xs text-zinc-600">
            Seu Meta Pixel, Google Analytics 4 e Google Ads rodam só na sua vitrine (seu domínio ou subdomínio).
            Visitas, início de compra e compras vão para as suas contas; as tags da EventosBR não rodam lá.
          </p>
          {marketingLiberado ? (
            <div className="mt-3 grid gap-3 sm:grid-cols-2">
              <div>
                <label className="text-sm font-medium text-zinc-800" htmlFor="marketing_meta_pixel_id">
                  Meta Pixel ID
                </label>
                <input
                  id="marketing_meta_pixel_id"
                  value={metaPixelId}
                  onChange={(e) => setMetaPixelId(e.target.value)}
                  inputMode="numeric"
                  className="mt-1 w-full rounded-md border border-zinc-300 px-3 py-2 font-mono text-sm"
                  placeholder="123456789012345"
                />
              </div>
              <div>
                <label className="text-sm font-medium text-zinc-800" htmlFor="marketing_ga4_id">
                  Google Analytics 4
                </label>
                <input
                  id="marketing_ga4_id"
                  value={ga4Id}
                  onChange={(e) => setGa4Id(e.target.value.toUpperCase())}
                  className="mt-1 w-full rounded-md border border-zinc-300 px-3 py-2 font-mono text-sm"
                  placeholder="G-XXXXXXXXXX"
                />
              </div>
              <div>
                <label className="text-sm font-medium text-zinc-800" htmlFor="marketing_google_ads_id">
                  Google Ads
                </label>
                <input
                  id="marketing_google_ads_id"
                  value={googleAdsId}
                  onChange={(e) => setGoogleAdsId(e.target.value.toUpperCase())}
                  className="mt-1 w-full rounded-md border border-zinc-300 px-3 py-2 font-mono text-sm"
                  placeholder="AW-123456789"
                />
              </div>
              <div>
                <label className="text-sm font-medium text-zinc-800" htmlFor="marketing_google_ads_label">
                  Rótulo de conversão do Google Ads
                </label>
                <input
                  id="marketing_google_ads_label"
                  value={googleAdsLabel}
                  onChange={(e) => setGoogleAdsLabel(e.target.value.trim())}
                  className="mt-1 w-full rounded-md border border-zinc-300 px-3 py-2 font-mono text-sm"
                  placeholder="AbC-dEfGhIjK"
                />
                <p className="mt-1 text-xs text-zinc-500">Opcional. Conta cada compra como conversão no Google Ads.</p>
              </div>
            </div>
          ) : (
            <p className="mt-3 text-xs text-zinc-700">Pixel e Google próprios fazem parte do plano com mensalidade.</p>
          )}
        </div>

        {trocaSubdominio ? (
          <div role="alertdialog" aria-labelledby="troca-subdominio-titulo" className="rounded-md border border-amber-300 bg-amber-50 p-4 text-sm text-amber-950">
            <p id="troca-subdominio-titulo" className="font-semibold">
              {trocaSubdominio.novo
                ? `Você está trocando ${trocaSubdominio.anterior}.${PLATFORM_DOMAIN} por ${trocaSubdominio.novo}.${PLATFORM_DOMAIN}.`
                : `Você está removendo ${trocaSubdominio.anterior}.${PLATFORM_DOMAIN}.`}
            </p>
            <ul className="mt-2 list-disc space-y-1 pl-5">
              <li>
                Se o seu domínio próprio aponta para a plataforma por <strong>CNAME</strong>, não precisa fazer nada.
              </li>
              <li>
                Se você configurou um <strong>redirecionamento</strong> no seu provedor para o endereço antigo,
                atualize para o novo endereço.
              </li>
              <li>Links e QR Codes já divulgados com o endereço antigo deixam de funcionar.</li>
            </ul>
            <div className="mt-3 flex flex-wrap gap-2">
              <button type="button" onClick={() => void salvar()} className="btn-success px-4 py-2 text-sm">
                Confirmar troca
              </button>
              <button type="button" onClick={() => setTrocaSubdominio(null)} className="btn-outline px-4 py-2 text-sm">
                Cancelar
              </button>
            </div>
          </div>
        ) : (
          <button type="submit" disabled={saving} className="btn-success px-6 py-2 text-sm">
            {saving ? "Salvando…" : "Salvar perfil público"}
          </button>
        )}
      </form>
    </section>
  );
}
