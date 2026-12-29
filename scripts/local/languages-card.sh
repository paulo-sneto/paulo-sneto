#!/usr/bin/env bash
# Gera o card de linguagens a partir dos seus commits no repositório da empresa
# e publica o SVG na branch "cards" do repositório do perfil.
# Roda na sua máquina: o código da empresa não sai daqui, só a imagem com os totais.
#
# Uso:
#   scripts/local/languages-card.sh             # gera e publica
#   DRY_RUN=1 scripts/local/languages-card.sh   # só gera ./languages-preview.svg
set -euo pipefail

COMPANY_REPO="${COMPANY_REPO:-$HOME/devenv/projects/melhorenvio/repositories/melhorenvio}"
AUTHOR_EMAIL="${AUTHOR_EMAIL:-paulo.neto@melhorenvio.com}"
PROFILE_REMOTE="${PROFILE_REMOTE:-git@github.com:paulo-sneto/paulo-sneto.git}"
BRANCH="${BRANCH:-cards}"
LOG_FILE="${LOG_FILE:-$HOME/.cache/languages-card.log}"
DRY_RUN="${DRY_RUN:-0}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

mkdir -p "$(dirname "$LOG_FILE")"
log() { printf '%s %s\n' "$(date '+%F %T')" "$*" | tee -a "$LOG_FILE"; }
trap 'log "ERRO na linha $LINENO (comando: $BASH_COMMAND)"' ERR

work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT

log "iniciando"
git -C "$COMPANY_REPO" fetch -q origin

# Linhas alteradas por linguagem nos seus commits que já estão na main
stats="$(git -C "$COMPANY_REPO" log origin/main --author="$AUTHOR_EMAIL" --numstat --format= \
  | awk -F'\t' '$1 ~ /^[0-9]+$/ {
      f = $3
      if (f ~ /(composer\.lock|package-lock\.json|yarn\.lock)$/) next
      lang = "Outros"
      if      (f ~ /\.blade\.php$/)   lang = "Blade"
      else if (f ~ /\.php$/)          lang = "PHP"
      else if (f ~ /\.(js|mjs|cjs)$/) lang = "JavaScript"
      else if (f ~ /\.ts$/)           lang = "TypeScript"
      else if (f ~ /\.vue$/)          lang = "Vue"
      else if (f ~ /\.sql$/)          lang = "SQL"
      else if (f ~ /\.(yml|yaml)$/)   lang = "YAML"
      else if (f ~ /\.json$/)         lang = "JSON"
      else if (f ~ /\.md$/)           lang = "Markdown"
      else if (f ~ /\.(sh|bash)$/)    lang = "Shell"
      n[lang] += $1 + $2
    }
    END { for (l in n) printf "%s\t%d\n", l, n[l] }')"

if [ -z "$stats" ]; then
  log "ERRO: nenhum commit de $AUTHOR_EMAIL em origin/main"
  exit 1
fi

python3 "$SCRIPT_DIR/render_languages_card.py" > "$work/languages.svg" <<<"$stats"

if [ "$DRY_RUN" = 1 ]; then
  cp "$work/languages.svg" ./languages-preview.svg
  sort -t$'\t' -k2 -nr <<<"$stats"
  log "DRY_RUN: ./languages-preview.svg gerado, nada publicado"
  exit 0
fi

# Publica só o SVG, num clone temporário: seu repositório local não é tocado
repo="$work/repo"
if ! git clone -q --depth 1 --branch "$BRANCH" "$PROFILE_REMOTE" "$repo" 2>/dev/null; then
  log "branch $BRANCH não existe ainda; criando"
  git init -q "$repo"
  git -C "$repo" symbolic-ref HEAD "refs/heads/$BRANCH"
  git -C "$repo" remote add origin "$PROFILE_REMOTE"
fi

cp "$work/languages.svg" "$repo/languages.svg"
git -C "$repo" add languages.svg
if git -C "$repo" diff --cached --quiet; then
  log "sem mudanças; nada a publicar"
  exit 0
fi

git -C "$repo" -c user.name="Paulo Neto" -c user.email="$AUTHOR_EMAIL" \
  commit -q -m "chore(cards): atualizar card de linguagens"
git -C "$repo" push -q origin "$BRANCH"
log "publicado na branch $BRANCH"
