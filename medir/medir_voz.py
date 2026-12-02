"""Mide rasgos de una voz en un WAV mono de 16 kHz.
Uso: python medir_voz.py archivo.wav "texto transcrito"
Saca: tono medio (Hz), variación de tono (semitonos), brillo, sílabas por segundo y pausas.
"""
import sys, wave, re
import numpy as np

ruta, texto = sys.argv[1], sys.argv[2]
with wave.open(ruta) as w:
    sr = w.getframerate()
    x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768

frame, hop = int(0.04 * sr), int(0.01 * sr)
rms_all = np.array([np.sqrt(np.mean(x[i:i + frame] ** 2)) for i in range(0, len(x) - frame, hop)])
umbral = max(rms_all.max() * 0.06, 1e-4)
voz = rms_all > umbral

f0 = []
lo, hi = int(sr / 300), int(sr / 60)
for k, i in enumerate(range(0, len(x) - frame, hop)):
    if not voz[k]:
        continue
    s = x[i:i + frame] - x[i:i + frame].mean()
    ac = np.correlate(s, s, "full")[frame - 1:]
    if ac[0] <= 0:
        continue
    ac = ac / ac[0]
    lag = lo + int(np.argmax(ac[lo:hi]))
    if ac[lag] > 0.45:
        f0.append(sr / lag)
f0 = np.array(f0)
# quitar saltos de octava sueltos
med = np.median(f0)
f0 = f0[(f0 > med / 1.7) & (f0 < med * 1.7)]
semitonos = 12 * np.log2(f0 / np.median(f0))

spec = np.abs(np.fft.rfft(x * np.hanning(len(x))))
freqs = np.fft.rfftfreq(len(x), 1 / sr)
centroide = float((spec * freqs).sum() / spec.sum())
agudos = float((spec[freqs > 3000] ** 2).sum() / (spec ** 2).sum())

hablado = voz.sum() * hop / sr
silabas = len(re.findall(r"[aeiouáéíóúü]+", texto.lower()))
# pausas: tramos de silencio de más de 0,2 s dentro del audio
pausas, cuenta = [], 0
for v in voz:
    if not v:
        cuenta += 1
    else:
        if cuenta * hop / sr >= 0.2:
            pausas.append(cuenta * hop / sr)
        cuenta = 0

print(f"tono medio {np.median(f0):.0f} Hz | variación (p10-p90) {np.percentile(semitonos,10):+.1f}/{np.percentile(semitonos,90):+.1f} st"
      f" | centroide {centroide:.0f} Hz | energía >3 kHz {agudos*100:.1f}% | {silabas/hablado:.1f} síl/s"
      f" | pausas {len(pausas)} (media {np.mean(pausas) if pausas else 0:.2f} s)")
