"""Servicio de voz local (Qwen3-TTS en MLX).

- Carga el modelo una sola vez y lo deja listo. Se cierra solo tras VOZ_INACTIVIDAD_MIN minutos sin uso.
- Escucha en un socket Unix. Cada conexión envía una línea JSON {"texto": "..."} y recibe
  audio PCM de 16 bits, mono, a 24 kHz a medida que se genera (streaming).
- Si el cliente se va (lo han callado o llega otra petición), deja de generar en el acto.
- Todo el trabajo de MLX ocurre en el hilo principal; un hilo aparte solo acepta conexiones.

Variables de entorno (todas opcionales):
  VOZ_DIR              carpeta de instalación (por defecto ~/qwen-tts)
  VOZ_AJUSTES          archivo JSON de ajustes (por defecto $VOZ_DIR/ajustes.json)
  VOZ_CACHE            carpeta del socket, el candado y el registro (por defecto ~/Library/Caches/voz-asistente-local)
  VOZ_INACTIVIDAD_MIN  minutos sin uso antes de cerrarse (por defecto 30)

Ajustes del JSON (todos opcionales):
  qwen_modelo       carpeta del modelo Base (por defecto $VOZ_DIR/modelos/Base-0.6B-4bit)
  qwen_voz          WAV de referencia de la voz; su texto exacto va en un .txt con el mismo nombre
  qwen_temperatura  0.6 por defecto: con 0.9 la voz a veces cambia de tono entre frases
  qwen_idioma       "spanish" por defecto (también english, french, german, italian, portuguese...)
"""
import fcntl, json, os, queue, socket, sys, threading, time

DIR = os.path.expanduser(os.environ.get("VOZ_DIR", "~/qwen-tts"))
CACHE = os.path.expanduser(os.environ.get("VOZ_CACHE", "~/Library/Caches/voz-asistente-local"))
SOCK = os.path.join(CACHE, "voz.sock")
INACTIVIDAD_MIN = float(os.environ.get("VOZ_INACTIVIDAD_MIN", "30"))
os.makedirs(CACHE, exist_ok=True)


def ajustes():
    d = {"qwen_modelo": os.path.join(DIR, "modelos/Base-0.6B-4bit"),
         "qwen_voz": os.path.join(DIR, "voces/voz1.wav"),
         "qwen_temperatura": 0.6,
         "qwen_idioma": "spanish"}
    ruta = os.path.expanduser(os.environ.get("VOZ_AJUSTES", os.path.join(DIR, "ajustes.json")))
    try:
        d.update(json.load(open(ruta, encoding="utf-8")))
    except Exception:
        pass
    return (os.path.expanduser(d["qwen_modelo"]), os.path.expanduser(d["qwen_voz"]),
            float(d["qwen_temperatura"]), d["qwen_idioma"])


# Una sola instancia: el candado se suelta solo si el proceso muere.
candado = open(os.path.join(CACHE, "voz.lock"), "w")
try:
    fcntl.flock(candado, fcntl.LOCK_EX | fcntl.LOCK_NB)
except OSError:
    sys.exit(0)

import numpy as np
import mlx.core as mx
from mlx_audio.tts.utils import load_model

ruta_modelo, ruta_voz, temperatura, idioma = ajustes()
texto_voz = open(os.path.splitext(ruta_voz)[0] + ".txt", encoding="utf-8").read().strip()
mx.set_cache_limit(256 * 1024 * 1024)  # no acumular memoria de sobra entre respuestas
t0 = time.time()
modelo = load_model(ruta_modelo)
assert modelo.sample_rate == 24000, "el cliente reproduce a 24 kHz"


def generar(texto, enviar):
    """Genera y va enviando trozos; para en cuanto enviar() devuelve False."""
    mx.random.seed(11)
    try:
        for r in modelo.generate(text=texto, ref_audio=ruta_voz, ref_text=texto_voz, lang_code=idioma,
                                 temperature=temperatura, stream=True, streaming_interval=1.0):
            a = np.clip(np.array(r.audio, dtype=np.float32), -1, 1)
            if not enviar((a * 32767 * 0.9).astype(np.int16).tobytes()):
                return False
        return True
    finally:
        mx.clear_cache()


# Calentamiento: compila los kernels y codifica la voz de referencia (queda en caché).
generar("Listo.", lambda b: True)
print(f"listo en {time.time() - t0:.1f} s ({os.path.basename(ruta_modelo)})", flush=True)

pendientes = queue.Queue()
try:
    os.unlink(SOCK)
except FileNotFoundError:
    pass
srv = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
srv.bind(SOCK)
os.chmod(SOCK, 0o600)
srv.listen(4)


def aceptar():
    while True:
        try:
            c, _ = srv.accept()
        except OSError:
            return
        pendientes.put(c)


threading.Thread(target=aceptar, daemon=True).start()
ultimo_uso = time.time()

while True:
    try:
        con = pendientes.get(timeout=min(30, INACTIVIDAD_MIN * 60))
    except queue.Empty:
        if time.time() - ultimo_uso > INACTIVIDAD_MIN * 60:
            break
        continue
    # Si hay varias esperando, solo cuenta la más reciente.
    while not pendientes.empty():
        con.close()
        con = pendientes.get()
    ultimo_uso = time.time()
    try:
        con.settimeout(5)
        peticion = json.loads(con.makefile("r", encoding="utf-8").readline() or "{}")
        if peticion.get("ping"):
            con.sendall(b"ok\n")
            continue
        texto = (peticion.get("texto") or "").strip()
        if not texto:
            continue
        con.settimeout(None)

        def enviar(b):
            if not pendientes.empty():  # llegó otra petición: esta se abandona
                return False
            try:
                con.sendall(b)
                return True
            except OSError:  # el cliente se fue (lo callaron)
                return False

        generar(texto, enviar)
    except Exception as e:
        print("error:", e, flush=True)
    finally:
        con.close()
        ultimo_uso = time.time()

srv.close()
try:
    os.unlink(SOCK)
except FileNotFoundError:
    pass
print("cerrado por inactividad", flush=True)
