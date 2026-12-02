"""Comprueba si la voz fijada suena igual en frases distintas: genera varias frases con el modelo Base
y mide el tono medio de cada una (por cepstro). Útil al cambiar de voz, de modelo o de temperatura.

Uso: python estabilidad.py [--voz voces/voz1.wav] [--temperaturas 0.9 0.6 0.4] [--semillas 11 23]
Una voz estable da tonos parecidos entre sí y al de la referencia (la voz 1 ronda los 115 Hz).
"""
import argparse, os, wave

import numpy as np
import mlx.core as mx
from mlx_audio.tts.utils import load_model

DIR = os.path.expanduser(os.environ.get("VOZ_DIR", "~/qwen-tts"))
FRASES = [
    "Buenos días. Tiene dos mensajes nuevos y una cita mañana a las diez.",
    "Listo. He guardado el documento en la carpeta de proyectos.",
    "¡Hecho! La lectura en voz alta está apagada.",
    "Hay un problema: con otros textos, la voz no se mantiene igual.",
    "Te he abierto la carpeta del Escritorio. Selecciona un archivo y pulsa la barra espaciadora.",
]


def tono(x, sr):
    n, hop = int(0.05 * sr), int(0.01 * sr)
    rms = [np.sqrt(np.mean(x[i:i + n] ** 2)) for i in range(0, len(x) - n, hop)]
    umbral, f0 = max(rms) * 0.1, []
    for k, i in enumerate(range(0, len(x) - n, hop)):
        if rms[k] < umbral:
            continue
        c = np.fft.irfft(np.log(np.abs(np.fft.rfft(x[i:i + n] * np.hanning(n), 4 * n)) + 1e-9))
        lo, hi = int(sr / 300), int(sr / 60)
        q = lo + int(np.argmax(c[lo:hi]))
        if c[q] > 0.08:
            f0.append(sr / q)
    return float(np.median(f0))


ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--modelo", default=os.path.join(DIR, "modelos/Base-0.6B-4bit"))
ap.add_argument("--voz", default=os.path.join(DIR, "voces/voz1.wav"))
ap.add_argument("--temperaturas", nargs="+", type=float, default=[0.9, 0.6, 0.4])
ap.add_argument("--semillas", nargs="+", type=int, default=[11, 23])
ap.add_argument("--idioma", default="spanish")
a = ap.parse_args()

texto_ref = open(os.path.splitext(a.voz)[0] + ".txt", encoding="utf-8").read().strip()
m = load_model(a.modelo)
with wave.open(a.voz) as w:  # la referencia es un WAV mono de 16 bits
    ref = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    print(f"referencia: {tono(ref, w.getframerate()):.0f} Hz")
for temp in a.temperaturas:
    tonos = []
    for f in FRASES:
        for semilla in a.semillas:
            mx.random.seed(semilla)
            audio = np.concatenate([np.array(r.audio, np.float32) for r in m.generate(
                text=f, ref_audio=a.voz, ref_text=texto_ref, lang_code=a.idioma, temperature=temp)])
            tonos.append(tono(audio, m.sample_rate))
    t = np.array(tonos)
    print(f"temperatura {temp}: {' '.join(f'{v:.0f}' for v in t)} Hz | media {t.mean():.0f} · desviación {t.std():.0f}", flush=True)
