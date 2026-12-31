#!/usr/bin/env bash
# Monta em dist/ só o que o jogador baixa. É o que o Cloudflare Pages publica.
#   Build command: bash ferramentas/publicar/montar.sh
#   Build output directory: dist
set -euo pipefail
cd "$(dirname "$0")/../.."
rm -rf dist
mkdir dist
cp -r index.html ROADMAP.html ROADMAP-equipe.html 404.html _redirects favicon.ico manifest.webmanifest sw.js assets mundo dist/
echo "dist/ pronta: $(find dist -type f | wc -l) arquivos, $(du -sh dist | cut -f1)"
