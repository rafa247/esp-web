#!/usr/bin/env sh
set -eu

cd "$(dirname "$0")/.."

python3 -m pip install -r requirements-build.txt

if [ "$(uname)" = "Darwin" ]; then
  NOMBRE="esp-macos"
else
  NOMBRE="esp-linux"
fi

python3 -m PyInstaller --noconfirm --clean --onefile --name "$NOMBRE" --add-data "interpretacion.py:." --add-data "traduccion.py:." inicio.py

printf '\nEjecutable creado: dist/%s\n' "$NOMBRE"
printf 'Copialo a web/descargas/%s antes de desplegar la web.\n' "$NOMBRE"
