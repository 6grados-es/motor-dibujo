"""El ÚNICO sitio con rutas. Todo lo demás las pide aquí, así que en un Mac nuevo no hay nada que tocar.

Todo va dentro de esta misma carpeta. Lo que pesa (los planos, la silueta, los vídeos) va a `taller/`: de 2 a 4 GB por vídeo. Si el disco del Mac va justo, se manda a un SSD con `ajustes.json`:

    {"taller": "/Volumes/MI-SSD/boli-blanco"}

    .venv/bin/python motor/ajustes.py      enseña lo que resuelve en este Mac
"""
import hashlib
import functools
import glob
import json
import os
import shutil
import subprocess
import sys
import threading
from pathlib import Path

MOTOR = Path(__file__).resolve().parent
AQUI = Path(os.environ.get("BOLI_RAIZ") or MOTOR.parent)  # la carpeta del motor. Un vídeo se monta con una copia guardada del código, y desde ella no se sabría
ZONA = AQUI / "zona-segura/zona.py"  # Instagram por encima del vídeo
CONFIG = AQUI / "ajustes.json"
try:
    CFG = json.loads(CONFIG.read_text())
except FileNotFoundError:
    CFG = {}
except ValueError as e:
    raise SystemExit(f"{CONFIG} no se puede leer ({e}): arréglalo o bórralo")

_ruta = lambda *v: next((Path(x).expanduser() for x in v if x), None)
CASA = _ruta(os.environ.get("BOLI_CASA"), CFG.get("taller"), AQUI / "taller")  # lo que pesa
VIDEOS = CASA / "videos"  # una carpeta por vídeo: planos, silueta, voz, palabras y versiones
ENTREGA = _ruta(os.environ.get("BOLI_ENTREGA"), CASA / "entrega")  # los ficheros que se publican
PY = AQUI / ".venv/bin/python"
WHISPER = AQUI / ".venv-oido/bin/python"  # el que escucha (mlx-whisper), aparte
CANCIONES = _ruta(CFG.get("canciones"), AQUI / "canciones")
SONIDOS = AQUI / "sonidos"  # los tuyos, si los hay: mandan sobre los que fabrica foley.py
FFMPEG = shutil.which("ffmpeg") or "/opt/homebrew/bin/ffmpeg"


# ── los ganchos de un vídeo ──
HOOKS = (1, 2, 3, 4, 5)  # el 1 va con el cuerpo; los demás, en VIDEO-h2, VIDEO-h3… Nadie más escribe cuántos hay ni qué letra lleva cada uno
LETRA = dict(zip(HOOKS, "ABCDE"))  # la versión que se publica con cada gancho
SIN_CANCION = "C"  # una versión no lleva música, y las demás, cada una la suya
CON_CANCION = [x for x in LETRA.values() if x != SIN_CANCION]
H = r"-h([2-5])$"  # cómo acaba el nombre de un gancho que no es el 1


def aspecto(h):
    """El aspecto (1, 2 o 3) del gancho `h`: el 4 se parece al 1 y el 5 al 2; el del 3 no se repite."""
    return h if h <= 3 else 1 if h % 2 == 0 else 2


def codigo():
    """Una huella del código: si no cambia, las pruebas que ya pasaron en este Mac valen."""
    return hashlib.sha1(b"".join(f.read_bytes() for c in ("motor", "corte", "ejemplos") for f in sorted((AQUI / c).glob("*.py")))).hexdigest()


def preparados(n):
    """Los ganchos de un vídeo, además del 1, que ya ha preparado `boli corta`."""
    return [h for h in HOOKS[1:] if (VIDEOS / f"{n}-h{h}/hook.json").exists()]


def junta(q, y="y"):
    """«la A, la B y la D»."""
    q = [str(x) for x in q]
    return f" {y} ".join([", ".join(q[:-1]), q[-1]] if len(q) > 1 else q)


# ── las canciones: las de quien edita. Ninguna viene con el motor, porque son de sus autores. Sin ellas el vídeo sale entero, solo con la voz y los efectos ──
def ficha():
    """`canciones/canciones.json` (opcional), algo más de cada una por su nombre de fichero:   {"mi-cancion": {"entra": [12.5], "favorita": true, "estilo": "clásica", "no": false}}"""
    f = CANCIONES / "canciones.json"
    return json.loads(f.read_text()) if f.exists() else {}


@functools.lru_cache(None)
def _dura(f, mt):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f], capture_output=True, text=True).stdout.strip() or 0)


def canciones():
    """([las que hay], [las que faltan])."""
    X, o = ficha(), []
    for f in sorted(q for q in CANCIONES.glob("*") if q.suffix.lower() in (".mp3", ".m4a", ".wav", ".aac")):
        q = X.get(f.stem, {})
        d = _dura(str(f), f.stat().st_mtime_ns)
        if d >= 20 and not q.get("no"):
            o.append(dict(id=f.stem, nombre=q.get("nombre", f.stem), artista=q.get("artista", ""), genero=q.get("estilo") or f.stem, familia=q.get("estilo") or f.stem, dur=d, mp3=str(f)))
    return o, []


def musica():
    return CANCIONES


def receta():
    """Las cinco recetas de las versiones y las cuentas de las canciones."""
    import receta_multiplicar as M
    return M


# ── los sonidos ──
def busca_sonido(nombre):
    """El tuyo con ese nombre, si lo has dejado en `sonidos/`. None: lo fabrica foley.py."""
    return next((SONIDOS / (nombre + e) for e in (".wav", ".mp3") if (SONIDOS / (nombre + e)).exists()), None)


# ── programas ──
def chrome():
    """Un Chrome para pintar sin ventana las pantallas de apps."""
    c = [os.environ.get("BOLI_CHROME") or ""] + [f"{a}/{n}" for a in ("/Applications", str(Path.home() / "Applications")) for n in (
        "Google Chrome.app/Contents/MacOS/Google Chrome", "Chromium.app/Contents/MacOS/Chromium", "Brave Browser.app/Contents/MacOS/Brave Browser", "Microsoft Edge.app/Contents/MacOS/Microsoft Edge")]
    for q in ("chromium_headless_shell-*/*/chrome-headless-shell", "chromium_headless_shell-*/*/headless_shell", "chromium-*/*/*.app/Contents/MacOS/*"):
        c += sorted(glob.glob(str(Path.home() / "Library/Caches/ms-playwright" / q)), reverse=True)
    return next((x for x in c if x and os.path.exists(x)), None)


def silueta():
    """El programa que saca la silueta y la cara, compilado una vez en este Mac (y otra si cambia su código)."""
    f, b = AQUI / "corte/silueta.swift", CASA / "bin/silueta"
    if not b.exists() or b.stat().st_mtime < f.stat().st_mtime:
        if not shutil.which("swiftc"):
            raise SystemExit("Falta swiftc: xcode-select --install")
        b.parent.mkdir(parents=True, exist_ok=True)
        t = b.with_name(f"silueta-{os.getpid()}-{threading.get_ident()}")  # varios planos a la vez pueden pedirla sin que esté
        subprocess.run(["swiftc", "-O", str(f), "-o", str(t)], check=True, capture_output=True)
        t.replace(b)
    return b


if __name__ == "__main__":
    if len(sys.argv) > 1:
        print(globals()[sys.argv[1]])
    else:
        for k in ("AQUI", "CASA", "VIDEOS", "ENTREGA", "PY", "WHISPER", "CANCIONES", "SONIDOS", "FFMPEG"):
            v = globals()[k]
            print(f"{k:10} {v}{'' if Path(v).exists() else '   (no está)'}")
