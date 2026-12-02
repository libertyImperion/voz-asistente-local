"""Descarga los modelos de modelos.json en su revisión exacta de Hugging Face y comprueba sus sha256.
Uso: python descargar_modelos.py modelos.json carpeta_destino base [diseno]
Si los archivos ya están, no se vuelven a bajar; solo se comprueban.
"""
import hashlib, json, os, sys

from huggingface_hub import snapshot_download

conf = json.load(open(sys.argv[1], encoding="utf-8"))
destino = os.path.expanduser(sys.argv[2])

for clave in sys.argv[3:]:
    m = conf[clave]
    carpeta = os.path.join(destino, m["carpeta"])
    print(f"  {m['repo']} @ {m['revision'][:10]} → {carpeta}", flush=True)
    snapshot_download(m["repo"], revision=m["revision"], local_dir=carpeta)
    for archivo, esperado in m["sha256"].items():
        h = hashlib.sha256()
        with open(os.path.join(carpeta, archivo), "rb") as f:
            for bloque in iter(lambda: f.read(8 << 20), b""):
                h.update(bloque)
        if h.hexdigest() != esperado:
            sys.exit(f"  ✗ {archivo}: el sha256 no coincide; borra la carpeta y vuelve a instalar")
        print(f"  ✓ {archivo}", flush=True)
