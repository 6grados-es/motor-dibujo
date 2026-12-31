"""Saca un vídeo de la edición boli blanco a partir de su guion visual (un .py con `monta()`, como los de `ejemplos/`).

  python montar.py ejemplos/200-euros.py salida.mp4 --audio mezcla.wav            el vídeo entero a 1080
  python montar.py ejemplos/200-euros.py tira.png --hoja 2.2 3.4 --cada 2        una hoja de fotogramas de un tramo

El fichero que se publica no sale de aquí: sale de `exporta.py`, que pinta en 4K, baja a 1080 y comprime una sola vez.
"""
import argparse
import importlib.util
import multiprocessing as mp
import re
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import ajustes  # noqa: E402
import motor as M  # noqa: E402


def modulo(ruta):
    """El guion. `VIDEO-h2.py` no es un fichero: es `VIDEO.py` con el hook 2, y así hasta el 5 (el cuerpo es el mismo código; solo cambia el arranque)."""
    import guia
    ruta, h = Path(ruta), re.search(ajustes.H, Path(ruta).stem)
    guia.HOOK = int(h[1]) if h and not ruta.exists() else 1
    ruta = ruta if guia.HOOK == 1 else ruta.with_name(ruta.stem[:h.start()] + ruta.suffix)
    s = importlib.util.spec_from_file_location("guion", ruta)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


def carga(ruta):
    return modulo(ruta).monta()


def con_sonido(ruta):
    """El vídeo y lo que devuelve su `sonido(v)`. En los hooks que no son el 1, los sucesos del cuerpo son los del hook 1, corridos lo que toca: los del guion solo cuentan hasta el empalme (`prueba_hooks.py`)."""
    mod = modulo(ruta)
    v = mod.monta()
    q = mod.sonido(v)
    g = getattr(v, "g", None)
    if getattr(g, "hook", 1) == 1:
        return v, q
    a = modulo(Path(ruta).with_name(re.sub(ajustes.H, "", Path(ruta).stem) + ".py"))
    a = a.sonido(a.monta())
    e = g.cuerpo + g.empalme / M.FPS
    cuerpo = [s for s in a["sucesos"] if s.t >= e - 1e-6]
    for s in cuerpo:
        s.t += g.dt
        if getattr(s, "mov", None):
            s.mov = tuple(x + g.dt for x in s.mov)
    q["sucesos"] = [s for s in q["sucesos"] if s.t < e + g.dt - 1e-6] + cuerpo
    if q.get("base"):
        q["base"]["hondo"] = [(x + g.dt, y + g.dt) for x, y in a["base"]["hondo"]]
    return v, q


_V = {}  # el vídeo ya montado en este proceso, para no cargarlo en cada trozo


def trozo(a):
    ruta, f0, f1, S, sal, tasa, entrega = a
    cv2.setNumThreads(2)
    M.DENSO = 2 if entrega else 1
    v = _V.get((ruta, entrega)) or carga(ruta)
    _V.clear()
    _V[ruta, entrega] = v
    M.escribe(v, f0, f1, S, sal, tasa, entrega)
    return sal


def pinta(guion, n, sal, S=1.0, tasa="12M", procesos=4):
    """El vídeo en trozos, a la vez. Devuelve la lista (para `ffmpeg -f concat`) y los trozos."""
    k = procesos * 3
    cortes = [round(n * i / k) for i in range(k + 1)]
    tar = [(guion, x, y, S, str(sal.with_name(f".{sal.stem}-{i:02d}.mp4")), tasa, False) for i, (x, y) in enumerate(zip(cortes, cortes[1:]))]
    with mp.get_context("spawn").Pool(procesos) as p:
        tz = p.map(trozo, tar, chunksize=1)
    lista = sal.with_name(f".{sal.stem}.txt")
    lista.write_text("".join(f"file '{t}'\n" for t in tz))
    return lista, tz


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("guion")
    ap.add_argument("salida")
    ap.add_argument("--audio")
    ap.add_argument("--escala", type=float, default=1.0, help="1 = 1080x1920; 0.5 para mirar rápido")
    ap.add_argument("--tasa", default="12M")
    ap.add_argument("--procesos", type=int, default=4)
    ap.add_argument("--hoja", nargs=2, type=float, metavar=("DESDE", "HASTA"))
    ap.add_argument("--cada", type=int, default=1)
    ap.add_argument("--ancho", type=int, default=216)
    ap.add_argument("--columnas", type=int, default=9)
    a = ap.parse_args()
    if a.hoja:
        cv2.setNumThreads(1)
        M.LIGERO = a.escala <= .5
        v = carga(a.guion)
        im = []
        for f in range(round(a.hoja[0] * M.FPS), round(a.hoja[1] * M.FPS) + 1, a.cada):
            q = cv2.resize(v.fotograma(f, a.escala), (a.ancho, a.ancho * 16 // 9), interpolation=cv2.INTER_AREA)
            cv2.putText(q, f"{f / M.FPS:.2f}", (4, 13), 0, .42, (0, 255, 255), 1, cv2.LINE_AA)
            im.append(q)
        while len(im) % a.columnas:
            im.append(im[0] * 0)
        cv2.imwrite(a.salida, np.vstack([np.hstack(im[k:k + a.columnas]) for k in range(0, len(im), a.columnas)]))
        raise SystemExit
    n = round(carga(a.guion).dura * M.FPS)
    sal = Path(a.salida)
    lista, tz = pinta(a.guion, n, sal, a.escala, a.tasa, a.procesos)
    o = ["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(lista)]
    if a.audio:
        o += ["-i", a.audio, "-map", "0:v", "-map", "1:a", "-c:a", "aac", "-b:a", "256k"]
    subprocess.run(o + ["-c:v", "copy", "-movflags", "+faststart", str(sal)], check=True)
    for t in tz + [str(lista)]:
        Path(t).unlink()
    print(sal, n, "fotogramas")
