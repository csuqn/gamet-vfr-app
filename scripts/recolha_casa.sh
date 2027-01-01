#!/usr/bin/env bash
# Uma volta da recolha em casa. Corre de 15 em 15 min (cron) — ver
# docs/recolha-em-casa.md. Traz o código do main e os dados do ramo `dados`,
# recolhe com o scripts/recolher_gamet.py (o mesmo do GitHub Actions) e envia.
# Cada volta com resposta do IPMA grava também o sinal de vida
# (recolha/casa.json), que a app lê.
set -u
cd "$(dirname "$0")/.." || exit 1
RAMO_DADOS=dados

# Nunca duas voltas ao mesmo tempo (onde houver flock)
if command -v flock >/dev/null; then
  exec 9>.git/recolha-casa.lock
  flock -n 9 || { echo "Já há uma recolha a correr."; exit 0; }
fi

git pull -q --ff-only || echo "Código não actualizado nesta volta."
if [ ! -d dados/.git ]; then
  git clone -q --depth 50 -b "$RAMO_DADOS" "$(git remote get-url origin)" dados || exit 1
fi
git -C dados config user.name  "recolha-gamet-casa"
git -C dados config user.email "recolha-gamet@users.noreply.github.com"

# Como no workflow: em conflito vale o ramo, e a volta seguinte recolhe o que
# faltar. Sem rede, o que está por enviar fica como estava.
alinhar() {
  git -C dados pull -q --rebase --autostash && return 0
  git -C dados rebase --abort 2>/dev/null || true
  git -C dados fetch -q origin "$RAMO_DADOS" || return 1
  git -C dados reset -q --hard "origin/$RAMO_DADOS"
}

alinhar || echo "Não foi possível alinhar com o ramo dados."
GAMET_DIR=dados/gamets RECOLHA_ORIGEM=casa python3 scripts/recolher_gamet.py \
  || echo "Sem resposta do IPMA nesta volta (código $?)."
git -C dados add -A .
git -C dados diff --cached --quiet \
  || git -C dados commit -q -m "Recolha (casa) $(date -u +%Y-%m-%dT%H:%MZ)"
# Também envia o que uma volta anterior não conseguiu enviar
if [ -n "$(git -C dados log --oneline "origin/$RAMO_DADOS..HEAD")" ]; then
  alinhar && git -C dados push -q || { echo "Não foi possível enviar; fica para a próxima."; exit 1; }
fi
