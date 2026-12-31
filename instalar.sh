#!/usr/bin/env bash
# Deja este Mac listo. Una vez; se puede repetir, lo que ya está lo salta. No pide claves ni cuentas ni pagos.      ./boli instala
set -uo pipefail
cd "$(dirname "$0")" || exit 1
bien()  { printf '  bien       %s\n' "$*"; }
aviso() { printf '  aviso      %s\n' "$*"; }
mal()   { printf '\n  FALTA      %s\n\n' "$*"; exit 1; }
export PATH="/opt/homebrew/bin:$PATH" PYTHONDONTWRITEBYTECODE=1
echo "Preparo este Mac para el motor de dibujo"
[ "$(uname -sm)" = "Darwin arm64" ] || mal "solo funciona en un Mac con chip de Apple (M1 o más nuevo)"
[ "$(sw_vers -productVersion | cut -d. -f1)" -ge 14 ] || mal "hace falta macOS 14 o más nuevo. Se actualiza en Ajustes, General, Actualización de software"
if ! [ -x .venv-oido/bin/python ]; then
  [ "$(df -g . | tail -1 | awk '{print $4}')" -ge 12 ] || mal "hacen falta unos 12 GB libres para instalar, y de 3 a 5 más por vídeo"
fi
xcode-select -p >/dev/null 2>&1 || { xcode-select --install 2>/dev/null; mal "las herramientas de Apple. Se ha abierto una ventana: pulsa Instalar, espera a que acabe y repite ./boli instala"; }
bien "las herramientas de Apple"
conbrew() { command -v brew >/dev/null || mal "Homebrew, el instalador de programas gratuitos, que hace falta para poner $1. Abre la web https://brew.sh, copia la línea que sale arriba, pégala en la app Terminal y pulsa Intro. Te pedirá la contraseña de tu Mac: escríbela tú, no se la des a nadie. Al acabar, repite ./boli instala"; }
for p in ffmpeg python@3.12; do
  o=${p/@/}; command -v "$o" >/dev/null && continue
  conbrew "$p"; aviso "instalo $p"; brew install -q "$p" || mal "$p no se ha instalado: brew install $p"
done
bien "ffmpeg y Python"
if .venv/bin/python -c 'import cv2, numpy, scipy, PIL' 2>/dev/null; then bien "las cuentas de imagen y sonido"
else
  aviso "monto su Python (unos 80 MB)"
  python3.12 -m venv .venv && .venv/bin/python -m pip install -q --disable-pip-version-check -r requisitos.txt || mal "no se han instalado los requisitos. ¿Hay internet?"
  bien "las cuentas de imagen y sonido"
fi
CASA="$(.venv/bin/python motor/ajustes.py CASA)"; mkdir -p "$CASA/videos" canciones sonidos guiones/mios || mal "no puedo escribir en $CASA. ¿El disco está conectado?"
bien "la carpeta de trabajo, en $CASA"
.venv/bin/python -c 'import sys; sys.path.insert(0, "motor"); import ajustes; ajustes.silueta()' && bien "la silueta de la persona" || mal "no compila corte/silueta.swift: xcode-select --install"
OYE='from huggingface_hub import snapshot_download as s; import mlx_whisper; [s(m, local_files_only=True) for m in ("mlx-community/whisper-large-v3-mlx", "mlx-community/whisper-large-v3-turbo")]'
if HF_HUB_OFFLINE=1 .venv-oido/bin/python -I -c "$OYE" >/dev/null 2>&1; then bien "el oído"
else
  aviso "bajo el oído, que es lo que permite cortar sin fallos (unos 4,7 GB, solo esta vez; puede tardar)"
  [ -x .venv-oido/bin/python ] || python3.12 -m venv .venv-oido
  .venv-oido/bin/python -m pip install -q --disable-pip-version-check mlx-whisper && .venv-oido/bin/python -I -c "${OYE//, local_files_only=True/}" >/dev/null 2>&1 || mal "el oído no se ha bajado. ¿Hay internet? Repite ./boli instala, sigue por donde iba"
  bien "el oído"
fi
echo; exec .venv/bin/python -B comprobar.py
