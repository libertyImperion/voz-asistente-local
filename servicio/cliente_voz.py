"""Cliente del servicio de voz: lee un texto y escribe en stdout el audio PCM (16 bits, mono, 24 kHz).
Uso: python cliente_voz.py archivo_texto | reproductor
Si el servicio no está abierto, lo abre en su propia sesión, para que sobreviva a este proceso.
Códigos de salida: 0 bien; 3 falló antes de dar audio (conviene usar una voz de respaldo); 4 lo callaron.
Usa las mismas variables de entorno que servidor_voz.py (VOZ_DIR, VOZ_CACHE, VOZ_AJUSTES).
"""
import json, os, signal, socket, subprocess, sys, time

signal.signal(signal.SIGPIPE, signal.SIG_DFL)  # si el reproductor muere, salimos sin traza
DIR = os.path.expanduser(os.environ.get("VOZ_DIR", "~/qwen-tts"))
CACHE = os.path.expanduser(os.environ.get("VOZ_CACHE", "~/Library/Caches/voz-asistente-local"))
SOCK = os.path.join(CACHE, "voz.sock")
ARRANQUE_MAX = 90       # segundos para cargar el modelo la primera vez
PRIMER_AUDIO_MAX = 45

texto = open(sys.argv[1], encoding="utf-8").read().strip()
if not texto:
    sys.exit(0)


def conectar():
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    try:
        s.connect(SOCK)
        return s
    except OSError:
        s.close()
        return None


s = conectar()
if s is None:
    try:
        os.makedirs(CACHE, exist_ok=True)
        log = open(os.path.join(CACHE, "voz.log"), "a")
        proc = subprocess.Popen([os.path.join(DIR, "venv/bin/python"), "-I", os.path.join(DIR, "servidor_voz.py")],
                                stdin=subprocess.DEVNULL, stdout=log, stderr=log, start_new_session=True)
    except Exception:
        sys.exit(3)
    limite = time.time() + ARRANQUE_MAX
    while s is None and time.time() < limite:
        time.sleep(0.25)
        s = conectar()
        # Si el servicio se cayó al arrancar, no esperar en balde. (Código 0 = ya había otro arrancando.)
        if s is None and proc.poll() not in (None, 0):
            sys.exit(3)
    if s is None:
        sys.exit(3)

s.sendall((json.dumps({"texto": texto}, ensure_ascii=False) + "\n").encode("utf-8"))
s.settimeout(PRIMER_AUDIO_MAX)
dio_audio = False
salida = sys.stdout.buffer
try:
    while True:
        b = s.recv(65536)
        if not b:
            break
        if not dio_audio:
            dio_audio = True
            s.settimeout(30)
        salida.write(b)
        salida.flush()
except socket.timeout:
    pass
except BrokenPipeError:
    sys.exit(4)
sys.exit(0 if dio_audio else 3)
