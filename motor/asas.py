"""Qué asas necesita un guion: los fotogramas de antes o de después de una toma que se ven mientras la cámara pasa a otra.  python asas.py GUION.py

Sin ellas ese rato sale con la imagen parada. Con `./boli asas VIDEO` se sacan las que falten del bruto; `./boli saca` lo hace solo.
"""
import sys

import motor as M
import montar


def hacen_falta(v):
    o = set()
    for f in range(round(v.dura * M.FPS)):
        for P, _ in v.personas(f / M.FPS):
            i, n = P.donde(f)
            n, N = P.origen(i, n), P.tr[i].get("n0", P.tr[i]["n"])
            if n < 0 or n >= N:
                o.add(f"{i}{'a' if n < 0 else 'z'}")
    return sorted(o, key=lambda q: (int(q[:-1]), q[-1]))


if __name__ == "__main__":
    print(*hacen_falta(montar.carga(sys.argv[1])))
