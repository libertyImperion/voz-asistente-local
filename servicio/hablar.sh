#!/bin/bash
# Lee en voz alta un texto con la voz fijada, o lo guarda en un WAV.
# Uso: hablar.sh archivo_texto [salida.wav]
#   Sin salida: habla mientras se genera (streaming). Con salida: solo guarda el audio y no suena nada.
# El servicio (servidor_voz.py) se abre solo si hace falta y se cierra tras 30 min sin uso.
# El reproductor $VOZ_DIR/bin/say es un enlace a ffplay con el nombre «say»: así `pkill -x say`
#   lo corta igual que a la voz de macOS, y al cortarse el reproductor el servicio deja de generar.
# Variables: VOZ_DIR, VOZ_AJUSTES, VOZ_CACHE (ver servidor_voz.py) y VOZ_RESPALDO_VOZ
#   (voz de `say` que habla si el servicio falla; si no se indica, la del sistema).
DIR="${VOZ_DIR:-$HOME/qwen-tts}"
TXT="$1"; OUT="$2"
[ -f "$TXT" ] || { echo "uso: hablar.sh archivo_texto [salida.wav]" >&2; exit 2; }
CLIENTE=("$DIR/venv/bin/python" -I "$DIR/cliente_voz.py" "$TXT")
FORMATO=(-f s16le -sample_rate 24000 -ch_layout mono -i pipe:0)

if [ -n "$OUT" ]; then
  FFMPEG="$(command -v ffmpeg || echo /opt/homebrew/bin/ffmpeg)"
  "${CLIENTE[@]}" | "$FFMPEG" -loglevel error -y "${FORMATO[@]}" "$OUT"
  [ "${PIPESTATUS[0]}" = 0 ] || { echo "el servicio de voz no dio audio" >&2; exit 1; }
  exit 0
fi

"${CLIENTE[@]}" | "$DIR/bin/say" -nodisp -autoexit -loglevel error "${FORMATO[@]}"
ESTADOS=("${PIPESTATUS[@]}")
# Habla la voz de respaldo si el servicio no dio audio (3) o si el cliente o el reproductor no pudieron
# ni arrancar (p. ej. 127). Si lo callaron (4, o 141 por la tubería cortada), no se habla.
case "${ESTADOS[0]}" in 0|4|141) RESPALDO=0 ;; *) RESPALDO=1 ;; esac
[ "${ESTADOS[1]}" = 127 ] && RESPALDO=1
if [ "$RESPALDO" = 1 ]; then
  if [ -n "$VOZ_RESPALDO_VOZ" ]; then /usr/bin/say -v "$VOZ_RESPALDO_VOZ" -f "$TXT"; else /usr/bin/say -f "$TXT"; fi
fi
exit 0
