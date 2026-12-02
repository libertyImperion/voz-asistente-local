#!/bin/bash
# Hook «Stop» de Claude Code: lee en voz alta un resumen de la última respuesta con la voz local.
# Solo habla si existe ~/.claude/voz-activada (actívalo con `touch ~/.claude/voz-activada`, apágalo con `rm`).
# Lee unos 600 caracteres limpios de markdown y, si la respuesta acaba en pregunta, también la pregunta.
/usr/bin/python3 -c '
import json, os, re, subprocess, sys, tempfile

if not os.path.exists(os.path.expanduser("~/.claude/voz-activada")):
    sys.exit(0)
try:
    datos = json.load(sys.stdin)
except Exception:
    sys.exit(0)


def ultimo_turno(ruta):
    """Textos del asistente desde el último mensaje real del usuario."""
    textos = []
    try:
        for linea in open(ruta, encoding="utf-8"):
            try:
                e = json.loads(linea)
            except Exception:
                continue
            cont = (e.get("message") or {}).get("content")
            if e.get("type") == "user" and (isinstance(cont, str) or (isinstance(cont, list) and any(
                    isinstance(c, dict) and c.get("type") == "text" for c in cont))):
                textos = []
            elif e.get("type") == "assistant" and isinstance(cont, list):
                textos += [c["text"] for c in cont if isinstance(c, dict) and c.get("type") == "text" and c.get("text", "").strip()]
    except Exception:
        pass
    return textos[-1] if textos else ""


def limpiar(t):
    t = re.sub(r"```.*?```", " ", t, flags=re.S)
    t = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", t)
    t = re.sub(r"https?://\S+", "", t)
    t = re.sub(r"`([^`]*)`", r"\1", t)
    lineas = []
    for l in t.splitlines():
        s = l.strip()
        if not s or re.fullmatch(r"[|\-: ]+", s):
            continue
        if s.startswith("|"):
            s = " ".join(c.strip() for c in s.strip("|").split("|") if c.strip())
        s = re.sub(r"^#+\s*", "", s)
        s = re.sub(r"^([-*•]|\d+[.)])\s+", "", s)
        s = s.replace("**", "").replace("__", "").replace("*", "")
        if s and s[-1] not in ".:?!;,":
            s += "."
        lineas.append(s)
    return lineas


texto = datos.get("last_assistant_message") or ultimo_turno(datos.get("transcript_path", ""))
lineas = limpiar(texto if isinstance(texto, str) else "")
if not lineas:
    sys.exit(0)
pregunta = lineas[-1] if lineas[-1].endswith("?") else ""
cuerpo = " ".join(lineas[:-1] if pregunta else lineas)
if len(cuerpo) > 600:
    corte = max(cuerpo.rfind(". ", 0, 600), cuerpo.rfind("? ", 0, 600), cuerpo.rfind(": ", 0, 600))
    cuerpo = cuerpo[:corte + 1] if corte > 150 else cuerpo[:600]
hablar = (cuerpo + " " + pregunta).strip() if pregunta and pregunta not in cuerpo else cuerpo

subprocess.run(["/usr/bin/pkill", "-x", "say"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)  # corta la anterior
fd, ruta = tempfile.mkstemp(prefix="respuesta-", suffix=".txt")
with os.fdopen(fd, "w", encoding="utf-8") as f:
    f.write(hablar)
voz_dir = os.path.expanduser(os.environ.get("VOZ_DIR", "~/qwen-tts"))
subprocess.Popen(["/bin/bash", "-c", "\"$0\" \"$1\"; rm -f \"$1\"", os.path.join(voz_dir, "hablar.sh"), ruta],
                 stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
'
exit 0
