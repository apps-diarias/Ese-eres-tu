#!/bin/sh
# Pasa las pruebas por terminal con el Chrome o el Edge del ordenador, sin instalar nada
cd "$(dirname "$0")" || exit 1
for b in "/c/Program Files/Google/Chrome/Application/chrome.exe" "/c/Program Files (x86)/Microsoft/Edge/Application/msedge.exe" "$(command -v google-chrome)" "$(command -v chromium)"; do [ -x "$b" ] && break; done
ruta=$(cygpath -m "$PWD" 2>/dev/null || pwd); tmp=$(mktemp -d); perfil=$(cygpath -m "$tmp" 2>/dev/null || echo "$tmp")
sal=$("$b" --headless --disable-gpu --no-first-run --user-data-dir="$perfil" --allow-file-access-from-files --virtual-time-budget=15000 --dump-dom "file:///$ruta/index.html" 2>/dev/null | sed -n '/<pre id="sal">/,/<\/pre>/p' | sed 's/<[^>]*>//g')
rm -rf "$tmp"; echo "$sal"; case "$sal" in *"TODO BIEN"*) exit 0;; esac; exit 1
