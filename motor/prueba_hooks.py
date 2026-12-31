"""Antes de sacar los demás hooks: ¿el hook 1 sigue igual que cuando se aprobó, y dónde se empalma cada hook con el cuerpo sin que se note?

  ./boli hooks VIDEO [vN]          vN: la versión aprobada del hook 1

1. El hook 1 con este código contra el código guardado de la versión aprobada, en fotogramas repartidos por todo el vídeo: si no se ha arreglado nada
   a propósito tiene que salir idéntico, y si se ha arreglado algo, cambiar solo ahí.
2. En cada hook, el primer fotograma del cuerpo desde el que los 16 siguientes salen idénticos a los del hook 1. Se apunta en su `hook.json` (`empalme`): hasta ahí manda el
   guion de ese hook; desde ahí, `exporta.py` pone los fotogramas del hook 1, que solo se pintan una vez. Si no hay ninguno en los cuatro primeros segundos, avisa:
   casi siempre es un segundo escrito a mano sin `g.c(…)`, o un `math.sin(t)` que pide `t - g.dt`.
"""
import argparse
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

from ajustes import CASA, VIDEOS, preparados

SEGUIDOS = 16
SACA = """
import sys, json, numpy as np, cv2
sys.path.insert(0, sys.argv[1]); cv2.setNumThreads(1)
import montar, motor as M
v = montar.carga(sys.argv[2]); M.LIGERO = True
np.save(sys.argv[4], np.array([v.fotograma(f, .25) for f in json.loads(sys.argv[3])]))
"""


def saca(codigo, guion, fs, sal):
    r = subprocess.run([sys.executable, "-c", SACA, str(codigo), str(guion), json.dumps(fs), str(sal)], capture_output=True, text=True, cwd=codigo)
    assert r.returncode == 0, f"{guion}\n{r.stderr[-1500:]}"
    return np.load(sal).astype(np.int16)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("guion", type=Path)
    ap.add_argument("aprobado", type=Path, nargs="?")
    ap.add_argument("--hooks", nargs="*", type=int, help="por defecto, los que estén preparados")
    ap.add_argument("--fotogramas", type=int, default=30)
    ap.add_argument("--tmp", type=Path, default=CASA / "tmp")
    a = ap.parse_args()
    G, aqui = a.guion.resolve(), Path(__file__).resolve().parent
    a.tmp.mkdir(parents=True, exist_ok=True)
    B = VIDEOS / G.stem
    a.hooks = a.hooks or preparados(G.stem)
    if not a.hooks and not a.aprobado:
        raise SystemExit(f"{G.stem} no tiene más hooks preparados que el 1: ./boli corta")
    tr = json.loads((B / "tramos.json").read_text())
    fs = [int(q) for q in np.linspace(3, max(q["t"] + q["n"] for q in tr) - 2, a.fotogramas)]
    t, mal = (lambda k: a.tmp / f"{G.stem}-{k}.npy"), 0
    H = {k: B.with_name(f"{B.name}-h{k}") / "hook.json" for k in a.hooks}
    J = {k: json.loads(f.read_text()) for k, f in H.items()}
    with ThreadPoolExecutor(4) as e:
        o = {}
        if a.aprobado:
            C = a.aprobado.resolve()
            o = {"antes": e.submit(saca, C, C / G.name, fs, t("antes")), "ahora": e.submit(saca, aqui, G, fs, t("ahora"))}
        if H:
            c = next(iter(J.values()))["cuerpo"]
            tramo = range(c, c + 120 + SEGUIDOS)
            o[1] = e.submit(saca, aqui, G, [*tramo], t("h1"))
        for k, j in J.items():
            o[k] = e.submit(saca, aqui, G.with_name(f"{G.stem}-h{k}.py"), [f - j["cuerpo"] + j["empieza"] for f in tramo], t(f"h{k}"))
        o = {k: q.result() for k, q in o.items()}
    if a.aprobado:
        d = np.abs(o["antes"] - o["ahora"]).reshape(len(fs), -1).max(1)
        print("  " if not d.any() else "· ", f"hook 1 contra el aprobado: {len(fs)} fotogramas,", "idénticos" if not d.any() else f"cambia en los segundos {[round(f / 30, 2) for f, q in zip(fs, d) if q]}: ¿es lo que has tocado?")
    for k, j in J.items():
        d = np.abs(o[1] - o[k]).reshape(len(tramo), -1).max(1)
        ok = next((i for i in range(120) if not d[i:i + SEGUIDOS].any()), None)
        if ok is None:
            mal += 1
            print("✗ ", f"hook {k}: no se empalma en los cuatro primeros segundos del cuerpo; siguen distintos {int((d > 0).sum())} fotogramas de {len(d)}")
            continue
        H[k].write_text(json.dumps({**j, "empalme": ok}))
        print("  ", f"hook {k}: empieza el cuerpo en {j['empieza'] / 30:.2f} s y se empalma {ok} fotogramas después, en {(j['empieza'] + ok) / 30:.2f} s")
    print("BIEN" if not mal else "A MIRAR")
    raise SystemExit(bool(mal))
