# Voz asistente local

Voz natural en español para tu asistente, **100 % local en un Mac con Apple Silicon**: sin internet, sin enviar texto ni audio a ningún servidor. Funciona con [Qwen3-TTS](https://huggingface.co/Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign) sobre MLX.

- **Crea una voz desde una descripción escrita**, por ejemplo «voz masculina madura, barítono, serena y cortés». No hace falta audio de nadie.
- **La fija** para que suene igual en todas las respuestas.
- **Es ligero:** el servicio se abre solo cuando hace falta, empieza a hablar en menos de 1 s y se cierra tras 30 min sin uso.
- **Se puede callar al instante**, y se integra con **Claude Code** para que lea sus respuestas en voz alta.

🎧 Escucha la voz incluida: [`voces/voz1.wav`](voces/voz1.wav)

[English summary below.](#english-summary)

## Requisitos
- Mac con Apple Silicon (M1 o posterior). Probado en un M1 Pro con 16 GB.
- [Homebrew](https://brew.sh) con Python 3.11 o superior y ffmpeg:
  ```bash
  brew install python@3.12 ffmpeg
  ```
- Unos 2,4 GB libres: el modelo de voz ocupa 1,7 GB y el entorno de Python unos 600 MB. Para crear voces nuevas hacen falta 2,9 GB más.

## Instalación
```bash
git clone https://github.com/libertyImperion/voz-asistente-local.git
cd voz-asistente-local
./instalar.sh            # servicio de voz (modelo Base 0.6B, 4 bits)
./instalar.sh --diseno   # opcional: también el modelo para crear voces
```
Se instala en `~/qwen-tts`; puedes elegir otra carpeta con `VOZ_DIR`. Los modelos se bajan de Hugging Face en una revisión fijada y se comprueban con sha256 (ver [`modelos.json`](modelos.json)).

## Uso
```bash
echo "Buenos días. Tiene dos mensajes nuevos." > /tmp/t.txt
~/qwen-tts/hablar.sh /tmp/t.txt            # habla
~/qwen-tts/hablar.sh /tmp/t.txt salida.wav # solo guarda el audio
pkill -x say                               # la calla
```

## Crear tu propia voz
1. `./instalar.sh --diseno`
2. Escribe descripciones en [`disenar/voces_ejemplo.json`](disenar/voces_ejemplo.json). Mejor en inglés, que el modelo las entiende mejor; la voz habla en el idioma que indiques.
3. Genera las muestras:
   ```bash
   ~/qwen-tts/venv/bin/python disenar/generar_voces.py --salida muestras
   ```
4. Mídelas si quieres comparar. Necesitas el WAV a 16 kHz y su texto:
   ```bash
   ffmpeg -i muestras/X.wav -ar 16000 -ac 1 x16.wav
   python3 medir/medir_voz.py x16.wav "texto"
   ```
5. Copia la elegida a `~/qwen-tts/voces/mivoz.wav` y guarda al lado `mivoz.txt` con **el texto exacto** que dice.
6. Indícala en `~/qwen-tts/ajustes.json`:
   ```json
   { "qwen_voz": "~/qwen-tts/voces/mivoz.wav" }
   ```
7. Comprueba que se mantiene en frases distintas:
   ```bash
   ~/qwen-tts/venv/bin/python medir/estabilidad.py --voz ~/qwen-tts/voces/mivoz.wav
   ```

## Ajustes (`~/qwen-tts/ajustes.json`, todos opcionales)
| Clave | Por defecto | Qué es |
|---|---|---|
| `qwen_modelo` | `~/qwen-tts/modelos/Base-0.6B-4bit` | Modelo Base que repite la voz |
| `qwen_voz` | `~/qwen-tts/voces/voz1.wav` | Voz de referencia (con su `.txt`) |
| `qwen_temperatura` | `0.6` | Más baja, más estable; con 0.9 la voz a veces cambia de tono |
| `qwen_idioma` | `spanish` | También english, french, german, italian, portuguese… |

Variables de entorno:
- `VOZ_DIR`: carpeta de instalación.
- `VOZ_AJUSTES`: otro archivo de ajustes.
- `VOZ_CACHE`: dónde van el socket y el registro.
- `VOZ_INACTIVIDAD_MIN`: minutos sin uso antes de cerrarse (30 por defecto).
- `VOZ_RESPALDO_VOZ`: voz de `say` si falla, por ejemplo `Mónica`.

## Cómo funciona
```
texto ─► hablar.sh ─► cliente_voz.py ──socket──► servidor_voz.py (modelo cargado en memoria)
                         │   abre el servicio            │ genera a trozos (streaming)
                         ▼   si no está                  ▼
                 bin/say (ffplay) ◄────── audio PCM 24 kHz
```
- El servicio carga el modelo una vez, atiende peticiones y se cierra solo tras 30 min sin uso.
- Si el reproductor se corta, porque lo callas o llega otra respuesta, el servicio deja de generar en el acto.
- El reproductor es un enlace a ffplay llamado `say`, para que `pkill -x say` lo calle igual que a la voz de macOS.

Mediciones y decisiones de diseño en [`docs/mediciones-y-decisiones.md`](docs/mediciones-y-decisiones.md).

## Integración con Claude Code
Ver [`integracion/claude-code/`](integracion/claude-code/). Es un hook `Stop` que lee en voz alta un resumen de cada respuesta cuando activas la voz.

## Estructura
```
instalar.sh            instala o actualiza en ~/qwen-tts
descargar_modelos.py   descarga los modelos de modelos.json y comprueba su sha256
servicio/              servidor_voz.py, cliente_voz.py y hablar.sh
disenar/               crear voces desde descripciones (VoiceDesign)
medir/                 medir tono, ritmo y pausas; comprobar la estabilidad de una voz
integracion/           hook para Claude Code
voces/                 voz1.wav + voz1.txt (voz creada desde una descripción)
docs/                  mediciones y decisiones
```

## Uso responsable
No uses este proyecto para imitar o clonar la voz de una persona real sin su permiso. La voz incluida se creó desde una descripción escrita y no imita a nadie.

## Licencias
- **Código:** MIT (ver [`LICENSE`](LICENSE)).
- **Modelos:** Qwen3-TTS de Alibaba Qwen, con licencia Apache 2.0. Se usan las conversiones a MLX de [mlx-community](https://huggingface.co/mlx-community). No se redistribuyen aquí: se descargan de Hugging Face.
- **`voces/voz1.wav`:** generada con Qwen3-TTS VoiceDesign para este proyecto; misma licencia que el código.

---

## English summary
Natural-sounding, **fully local** text-to-speech for macOS on Apple Silicon, built on Qwen3-TTS + MLX:
- Design a voice from a text description (no reference audio), then pin it with the Base model so it sounds the same every time.
- A small on-demand service streams audio in under 1 s, unloads itself after 30 idle minutes and stops instantly with `pkill -x say`.
- Includes a Claude Code `Stop` hook.

Install with `./instalar.sh`. Models are fetched from Hugging Face at a pinned revision and verified by sha256.
