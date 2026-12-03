#!/usr/bin/env bash
# ÚNICO script do VPS — atualiza código (main/Asaas), .env, Postgres e sobe o site.
#
# Uso (só isto):
#   cd /opt/eventosbr && bash scripts/atualizar-vps-agora.sh

set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
COMPOSE="docker-compose.prod.yml"
# Rede compartilhada com a borda (Caddy comum dos SaaS). Criada uma vez; o comando não muda nada se ela já existe.
docker network inspect borda >/dev/null 2>&1 || docker network create borda >/dev/null

# Fase 0: git pull + re-exec (reset não atualiza o bash já em execução).
if [ "${EVENTOSBR_VPS_REEXEC:-}" != "1" ]; then
  echo "==> Atualizando origin/main e reiniciando script..."
  export GIT_TERMINAL_PROMPT=0
  git fetch origin main
  git checkout -B main origin/main 2>/dev/null || true
  git reset --hard origin/main
  export EVENTOSBR_VPS_REEXEC=1
  export GIT_COMMIT="$(git rev-parse --short HEAD 2>/dev/null || echo dev)"
  exec bash "$ROOT/scripts/atualizar-vps-agora.sh" "$@"
fi

# shellcheck source=scripts/env-file-lib.sh
source "$ROOT/scripts/env-file-lib.sh"

echo "=============================================="
echo " EventosBR — deploy VPS (main / Asaas)"
echo "=============================================="

COMMIT="${GIT_COMMIT:-$(git rev-parse --short HEAD)}"
export GIT_COMMIT="$COMMIT"
echo "    Commit: $COMMIT ($(git log -1 --oneline))"
echo "    Última migração no disco: $(ls alembic/versions/*.py 2>/dev/null | xargs -n1 basename | sort | tail -1)"

if ! grep -q 'PAYMENT_PROVIDER' config/settings.py 2>/dev/null; then
  echo "ERRO: código inesperado (sem Asaas)." >&2
  exit 1
fi

_needs_bootstrap() {
  if [ ! -f .env ]; then
    return 0
  fi
  if grep -qiE '^STRIPE_' .env 2>/dev/null; then
    return 0
  fi
  if ! ./scripts/validate-env-production.sh 2>/dev/null; then
    return 0
  fi
  [ "$(env_get PAYMENT_PROVIDER .env 2>/dev/null || true)" = "asaas" ] || return 0
  return 1
}

echo ""
echo "[1/9] .env..."
if _needs_bootstrap; then
  # Trava de segurança: nunca reescrever silenciosamente um .env que já tem uma
  # ASAAS_API_KEY que parece real (chaves de produção do Asaas têm 100+ caracteres).
  # Incidente 25/07/2026: validate-env-production.sh falhou por um motivo não
  # relacionado ao Asaas, bootstrap-vps-env.sh rodou e apagou API key/wallet/senha
  # de e-mail reais, silenciosamente, sem qualquer confirmação.
  _current_asaas_key="$(env_get ASAAS_API_KEY .env 2>/dev/null || true)"
  if [ -f .env ] && [ "${#_current_asaas_key}" -gt 40 ] && [ "${EVENTOSBR_FORCE_BOOTSTRAP:-}" != "1" ]; then
    echo "" >&2
    echo "ERRO: .env atual já tem uma ASAAS_API_KEY que parece real (${#_current_asaas_key} chars)," >&2
    echo "mas alguma outra validação falhou (rode manualmente para ver qual):" >&2
    echo "  ./scripts/validate-env-production.sh" >&2
    echo "" >&2
    echo "Recusando reescrever o .env automaticamente para não apagar segredos reais." >&2
    echo "Corrija o campo específico que falhou acima, ou force a reescrita completa com:" >&2
    echo "  EVENTOSBR_FORCE_BOOTSTRAP=1 bash scripts/atualizar-vps-agora.sh" >&2
    echo "(faça isso só se tiver certeza — rode ./scripts/backup-prod-env.sh antes)." >&2
    exit 1
  fi
  ./scripts/bootstrap-vps-env.sh
elif [ -f .env.prod-backup ] || [ -f .env.asaas-prod-backup ]; then
  asaas_key="$(env_get ASAAS_API_KEY .env 2>/dev/null || true)"
  if env_is_placeholder "$asaas_key" || [ -z "$asaas_key" ]; then
    echo "  Restaurando produção a partir do backup..."
    ./scripts/sync-asaas-prod-from-backup.sh || true
  fi
fi

DOMAIN="$(env_get DOMAIN .env || echo eventosbr.app.br)"

# Garante variáveis do white-label / uploads (não sobrescreve valores existentes).
_ensure_env() {
  local key="$1" val="$2"
  if ! grep -q "^${key}=" .env 2>/dev/null; then
    set_env_var "$key" "$val" .env
    echo "  + .env: ${key}"
  fi
}
_ensure_env NEXT_PUBLIC_PLATFORM_DOMAIN "$DOMAIN"
_ensure_env PLATFORM_BASE_DOMAIN "$DOMAIN"
_ensure_env UPLOAD_DIR "/app/uploads"
_ensure_env UPLOAD_PUBLIC_BASE_URL "https://${DOMAIN}"

# Os containers têm restart unless-stopped, mas só voltam sozinhos após um reinício da VPS
# se o próprio Docker subir no boot.
if command -v systemctl >/dev/null 2>&1 && [ "$(systemctl is-enabled docker 2>/dev/null || true)" != "enabled" ]; then
  systemctl enable docker >/dev/null 2>&1 && echo "  + Docker habilitado para iniciar com a VPS"
fi

# Outro serviço na 443 de um IP específico (ex.: Tailscale) impede o Docker de publicar a porta
# em todos os endereços. Para antes de mexer em qualquer container, com o site atual no ar.
_outros_443="$(ss -ltnpH 'sport = :443' 2>/dev/null | grep -v docker-proxy || true)"
if [ -n "$_outros_443" ] && [ -z "$(env_get CADDY_BIND_IP .env 2>/dev/null || true)" ]; then
  echo "ERRO: outro programa já usa a porta 443:" >&2
  echo "$_outros_443" >&2
  echo "Defina CADDY_BIND_IP=<IP público da VPS> no .env para o Caddy escutar só nesse IP." >&2
  echo "Nada foi alterado; o site continua como estava." >&2
  exit 1
fi

echo ""
echo "[2/9] Postgres + Redis..."
docker compose -f "$COMPOSE" up -d db redis

echo ""
echo "[3/9] Sync senha Postgres com .env..."
./scripts/sync-postgres-password-vps.sh

LATEST_MIGRATION="$(ls alembic/versions/*.py | xargs -n1 basename | sort | tail -1)"
echo ""
echo "[4/9] Build API (--no-cache, commit ${COMMIT}, migração ${LATEST_MIGRATION})..."
docker compose -f "$COMPOSE" build --no-cache api

_verify_api_image() {
  docker compose -f "$COMPOSE" run --rm --no-deps --entrypoint sh api -c '
    test -f app/routes/assets.py &&
    test -f app/services/email_branding.py &&
    test -f alembic/versions/20260724_000040_organizer_brand.py
  ' >/dev/null 2>&1
}

if ! _verify_api_image; then
  echo "ERRO: imagem da API sem código white-label (assets/email_branding/migration 000040)." >&2
  echo "      git HEAD local: $(git rev-parse HEAD)" >&2
  exit 1
fi
echo "  OK  imagem da API contém código white-label + ${LATEST_MIGRATION}"

docker compose -f "$COMPOSE" up -d --force-recreate api

echo ""
echo "[5/9] Aguardando API healthy (até 4 min)..."
ok_api=0
for i in $(seq 1 48); do
  status="$(docker compose -f "$COMPOSE" ps api --format '{{.Health}}' 2>/dev/null || true)"
  if [ "$status" = "healthy" ]; then
    ok_api=1
    echo "  OK  API healthy"
    break
  fi
  if [ "$((i % 8))" -eq 0 ]; then
    docker compose -f "$COMPOSE" logs api --tail=15 2>/dev/null || true
  fi
  sleep 5
done
if [ "$ok_api" -ne 1 ]; then
  echo "ERRO: API unhealthy" >&2
  docker compose -f "$COMPOSE" logs api --tail=100 >&2
  exit 1
fi

echo ""
echo "[6/9] Verificar preços abaixo de R\$ 10 (dry-run)..."
docker compose -f "$COMPOSE" exec -T api python3 scripts/migrar_precos_minimo_r10.py 2>/dev/null || true

echo ""
echo "[7/9] Build frontend (5-15 min)..."
docker compose -f "$COMPOSE" build --no-cache web

echo ""
echo "[8/9] Web + Caddy..."
docker compose -f "$COMPOSE" up -d --force-recreate web caddy

CADDY_CID="$(docker compose -f "$COMPOSE" ps -q caddy 2>/dev/null || true)"
if [ -n "$CADDY_CID" ]; then
  docker exec "$CADDY_CID" caddy reload --config /etc/caddy/Caddyfile 2>/dev/null || true
fi

sleep 15
docker compose -f "$COMPOSE" ps

echo ""
echo "[9/9] Verificação..."
ok=0

if curl -fsS --max-time 20 "https://${DOMAIN}/ready" >/dev/null 2>&1; then
  echo "  OK  /ready"
else
  echo "  FALHA  /ready"
  ok=1
fi

_live_api_commit() {
  curl -fsS --max-time 20 "https://${DOMAIN}/api/public/version" 2>/dev/null \
    | python3 -c "import json,sys; print(json.load(sys.stdin).get('git_commit',''))" 2>/dev/null \
    || true
}

_live_web_commit() {
  curl -fsS --max-time 20 "https://${DOMAIN}/" 2>/dev/null \
    | grep -o 'data-eventosbr-build="[^"]*"' \
    | head -1 \
    | sed 's/data-eventosbr-build="//;s/"$//' \
    || true
}

_tenant_route_ok() {
  # 404 + JSON é resposta correta quando o subdomínio não existe (curl -f falharia no 404).
  local resp code body
  resp="$(curl -sS --max-time 20 -w $'\n%{http_code}' \
    "https://${DOMAIN}/api/public/tenant?host=deploy-check.invalid" 2>/dev/null)" || return 1
  code="${resp##*$'\n'}"
  body="${resp%$'\n'*}"
  [ "$code" = "404" ] && printf '%s' "$body" | grep -q 'Organizador não encontrado'
}

api_live="$(_live_api_commit)"
web_live="$(_live_web_commit)"
echo "  API commit: ${api_live:-?} (esperado: ${COMMIT})"
echo "  Web commit: ${web_live:-?} (esperado: ${COMMIT})"

if [ -z "$api_live" ] || [ "$api_live" = "unknown" ]; then
  echo "  FALHA  /api/public/version não respondeu ou commit desconhecido"
  ok=1
elif [ "$api_live" != "$COMMIT" ]; then
  echo "  FALHA  API ainda no commit antigo — container pode não ter sido recriado"
  ok=1
else
  echo "  OK  API na versão correta"
fi

if [ -z "$web_live" ]; then
  echo "  FALHA  build marker do frontend ausente"
  ok=1
elif [ "$web_live" != "$COMMIT" ]; then
  echo "  FALHA  frontend ainda no commit antigo"
  ok=1
else
  echo "  OK  frontend na versão correta"
fi

if _tenant_route_ok; then
  echo "  OK  rota white-label /api/public/tenant"
else
  echo "  FALHA  rota /api/public/tenant ausente ou resposta inesperada"
  ok=1
fi

_admin_proxy_nested_code="$(curl -sS --max-time 20 -o /dev/null -w '%{http_code}' \
  "https://${DOMAIN}/api/admin/proxy/marketing/contatos?limit=1&offset=0&formato=json&canal=qualquer" 2>/dev/null || echo 000)"
if [ "$_admin_proxy_nested_code" = "401" ]; then
  echo "  OK  proxy admin subcaminho → Next.js (401 sem auth)"
elif [ "$_admin_proxy_nested_code" = "404" ]; then
  echo "  FALHA  proxy admin subcaminho → 404 (Caddy desatualizado — recrie: docker compose -f $COMPOSE up -d --force-recreate caddy)"
  ok=1
else
  echo "  AVISO  proxy admin subcaminho respondeu ${_admin_proxy_nested_code} (esperado 401)"
fi

if [ -x ./scripts/verify-production.sh ]; then
  ./scripts/verify-production.sh || echo "  AVISO: verify-production retornou erro — revise manualmente"
fi

if [ -x ./scripts/verificar-roteamento-caddy.sh ]; then
  echo ""
  if ./scripts/verificar-roteamento-caddy.sh "$DOMAIN"; then
    echo "  OK  roteamento EventosBR vs SIGEP"
  else
    echo "  FALHA  roteamento EventosBR vs SIGEP (colisão DNS ou Caddy desatualizado)"
    ok=1
  fi
fi

if [ -x ./scripts/post-deploy-contato-admin.sh ]; then
  echo ""
  if ./scripts/post-deploy-contato-admin.sh; then
    echo "  OK  pós-deploy contato/admin"
  else
    echo "  FALHA  pós-deploy contato/admin"
    ok=1
  fi
fi

echo ""
if [ "$ok" -eq 0 ]; then
  echo "✅ SITE NO AR: https://${DOMAIN}"
  echo "   Admin → aba Configurações: upload de logo/favicon"
  echo "   Organizador → Perfil → seção Marca (white-label)"
else
  echo "❌ Deploy incompleto — versão em produção não bate com ${COMMIT}" >&2
  echo "   Logs API: docker compose -f $COMPOSE logs api --tail=60" >&2
  echo "   Logs Web: docker compose -f $COMPOSE logs web --tail=60" >&2
  exit 1
fi
