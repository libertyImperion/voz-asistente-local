#!/bin/bash
# Instala la voz local en VOZ_DIR (por defecto ~/qwen-tts). Se puede volver a ejecutar para actualizar.
# Uso: ./instalar.sh            servicio de voz con el modelo Base 0.6B 4 bits (1,7 GB)
#      ./instalar.sh --diseno   además el modelo para crear voces nuevas (VoiceDesign 1.7B 8 bits, 2,9 GB)
set -euo pipefail
REPO="$(cd "$(dirname "$0")" && pwd)"
DIR="${VOZ_DIR:-$HOME/qwen-tts}"
MODELOS=(base)
[ "${1:-}" = "--diseno" ] && MODELOS+=(diseno)

[ "$(uname -s)-$(uname -m)" = "Darwin-arm64" ] || { echo "Hace falta un Mac con Apple Silicon (M1 o posterior)."; exit 1; }

PY=""
for c in python3.13 python3.12 python3.11; do
  for p in "/opt/homebrew/bin/$c" "$(command -v "$c" 2>/dev/null || true)"; do
    if [ -n "$p" ] && [ -x "$p" ]; then PY="$p"; break 2; fi
  done
done
[ -n "$PY" ] || { echo "Falta Python 3.11 o superior. Instálalo con: brew install python@3.12"; exit 1; }

FFPLAY="$(command -v ffplay 2>/dev/null || true)"
[ -z "$FFPLAY" ] && [ -x /opt/homebrew/bin/ffplay ] && FFPLAY=/opt/homebrew/bin/ffplay
[ -n "$FFPLAY" ] || { echo "Falta ffmpeg (con ffplay). Instálalo con: brew install ffmpeg"; exit 1; }

echo "→ Entorno de Python en $DIR/venv"
mkdir -p "$DIR/modelos" "$DIR/voces" "$DIR/bin"
[ -x "$DIR/venv/bin/python" ] || "$PY" -m venv "$DIR/venv"
"$DIR/venv/bin/pip" install -q --upgrade pip
"$DIR/venv/bin/pip" install -q -r "$REPO/requirements.txt"

echo "→ Modelos (versión fijada y comprobada con sha256)"
"$DIR/venv/bin/python" -I "$REPO/descargar_modelos.py" "$REPO/modelos.json" "$DIR/modelos" "${MODELOS[@]}"

echo "→ Servicio y voces"
cp "$REPO/servicio/servidor_voz.py" "$REPO/servicio/cliente_voz.py" "$REPO/servicio/hablar.sh" "$DIR/"
chmod +x "$DIR/hablar.sh"
for v in "$REPO"/voces/*; do
  [ -e "$DIR/voces/$(basename "$v")" ] || cp "$v" "$DIR/voces/"   # no pisa voces que ya tengas
done
ln -sf "$FFPLAY" "$DIR/bin/say"
# Si el servicio estaba abierto, se cierra para que la próxima vez arranque con el código nuevo.
pkill -f "$DIR/servidor_voz.py" 2>/dev/null || true

cat <<EOF

Listo. Prueba:
  echo "Hola, ya tengo voz propia." > /tmp/prueba.txt && "$DIR/hablar.sh" /tmp/prueba.txt
La primera vez tarda unos segundos en cargar el modelo; después empieza a hablar en menos de 1 s.
EOF
