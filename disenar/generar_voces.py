"""Crea voces nuevas a partir de descripciones escritas (Qwen3-TTS VoiceDesign). No usa audio de referencia
ni copia la voz de nadie.

Uso:
  python generar_voces.py [--voces voces_ejemplo.json] [--solo G_asistente_ironico ...]
                          [--texto "..."] [--idioma spanish] [--salida muestras/]

Cada voz del JSON: {"descripcion": "...", "semilla": 11}. La misma descripción, semilla, texto y versiones
(modelo y librerías) dan el mismo audio. Necesita el modelo de diseño: ./instalar.sh --diseno
"""
import argparse, json, os, sys, time, wave

import numpy as np
import mlx.core as mx
from mlx_audio.tts.utils import load_model

AQUI = os.path.dirname(os.path.abspath(__file__))
DIR = os.path.expanduser(os.environ.get("VOZ_DIR", "~/qwen-tts"))
TEXTO = ("Señor, detecto una anomalía en los sistemas de seguridad del nivel inferior. "
         "Iniciando protocolo de diagnóstico automático. "
         "Los sensores indican actividad inusual en el sector B. "
         "¿Desea que active los sistemas de defensa secundarios?")

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--voces", default=os.path.join(AQUI, "voces_ejemplo.json"))
ap.add_argument("--solo", nargs="*", help="genera solo estas voces del JSON")
ap.add_argument("--texto", default=TEXTO)
ap.add_argument("--idioma", default="spanish")
ap.add_argument("--salida", default="muestras")
ap.add_argument("--modelo", default=os.path.join(DIR, "modelos/VoiceDesign-8bit"))
a = ap.parse_args()

voces = json.load(open(a.voces, encoding="utf-8"))
if a.solo:
    voces = {k: v for k, v in voces.items() if k in a.solo}
if not voces:
    sys.exit("No hay voces que generar.")
os.makedirs(a.salida, exist_ok=True)

t0 = time.time()
modelo = load_model(a.modelo)
print(f"modelo cargado en {time.time() - t0:.1f} s", flush=True)

for nombre, v in voces.items():
    mx.random.seed(int(v.get("semilla", 7)))
    t = time.time()
    audio = np.concatenate([np.array(r.audio, dtype=np.float32) for r in modelo.generate_voice_design(
        text=a.texto, instruct=v["descripcion"], language=a.idioma)])
    pcm = (audio / (np.abs(audio).max() or 1) * 0.89 * 32767).astype(np.int16)
    ruta = os.path.join(a.salida, f"{nombre}.wav")
    with wave.open(ruta, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(modelo.sample_rate); w.writeframes(pcm.tobytes())
    print(f"{nombre}: {len(audio) / modelo.sample_rate:.1f} s de audio en {time.time() - t:.1f} s → {ruta}", flush=True)

print("\nPara fijar una voz: copia su WAV a voces/ y guarda al lado un .txt con el texto exacto que dice.")
