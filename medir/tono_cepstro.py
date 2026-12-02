"""Tono medio por cepstro (más robusto ante errores de octava). Uso: tono_cepstro.py a.wav [b.wav ...]"""
import sys, wave, numpy as np
for ruta in sys.argv[1:]:
    with wave.open(ruta) as w:
        sr = w.getframerate(); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    if w.getnchannels() > 1: x = x[::w.getnchannels()]
    n, hop = int(0.05 * sr), int(0.01 * sr); f0 = []
    rms = [np.sqrt(np.mean(x[i:i+n]**2)) for i in range(0, len(x)-n, hop)]; um = max(rms) * 0.1
    for k, i in enumerate(range(0, len(x)-n, hop)):
        if rms[k] < um: continue
        s = x[i:i+n] * np.hanning(n)
        c = np.fft.irfft(np.log(np.abs(np.fft.rfft(s, 4*n)) + 1e-9))
        lo, hi = int(sr/300), int(sr/60); q = lo + np.argmax(c[lo:hi])
        if c[q] > 0.08: f0.append(sr / q)
    f0 = np.array(f0)
    print(f"{ruta.split('/')[-1]:>14}: {np.median(f0):.0f} Hz (p25 {np.percentile(f0,25):.0f} · p75 {np.percentile(f0,75):.0f}, {len(f0)} tramos)")
