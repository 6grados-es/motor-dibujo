"""Lo que el ojo deja pasar en una hoja: fotogramas en los que la línea o un trazo cruza la cara.

  python revisa.py ejemplos/200-euros.py

Mira los 30 fotogramas de cada segundo, en coordenadas de pantalla. Solo cuenta lo que va por delante de la persona. Una lupa
sobre la cara sale en la lista y está bien: es a propósito.
"""
import sys

import numpy as np

import montar
import motor as M
import trazo as T


def cruces(v):
    o = {}
    for f in range(round(v.dura * M.FPS)):
        t = f / M.FPS
        v_t = v.personas(t)
        if len(v_t) != 1 or v.paso(t):  # nadie, o la cámara a medio camino entre dos tomas
            continue
        P, m = v_t[0]
        c = P.cara(t)
        if c is None or P.luz(t) < .35:
            continue
        x0, y0, x1, y1 = M.aplica(m, c.reshape(2, 2)).ravel()
        dx, dy = (x1 - x0) * .1, (y1 - y0) * .1
        q = [(f"línea, figura {min(int(v.lin.cola(t)) // 2 + k, len(v.lin.f) - 1)}", p) for k, (p, d, *_) in enumerate(v.lin.trozos(t)) if not d]
        for i, s in enumerate(v.sue):
            u0, u1 = s.tramo(t)
            if s.detras or u1 <= 0 or u0 >= 1:
                continue
            w = v.tr(s.esp, t, s)
            w = w @ s.mov(t) if s.mov else w
            q += [(f"suelto {i}", T.corta(M.aplica(w, p), 0, 1)) for p in s.puntos(t)]
        for n, p in q:
            k = ((p > [x0 + dx, y0 + dy]) & (p < [x1 - dx, y1 - dy])).all(1).sum()
            if k > 2:
                o.setdefault(n, []).append((t, int(k)))
    return o


if __name__ == "__main__":
    v = montar.carga(sys.argv[1])
    r = cruces(v)
    for n, l in r.items():
        a = b = l[0][0]
        for t, _ in l[1:] + [(1e9, 0)]:
            if t > b + .05:
                print(f"{n}: {a:.2f} a {b:.2f} s")
                a = t
            b = t
    print("cruces con la cara:", sum(map(len, r.values())), "fotogramas")
    if getattr(getattr(v, "g", None), "gancho", None):
        import prueba_gancho
        a = prueba_gancho.avisos(v)
        print("gancho dibujado:", "bien" if not a else "".join(f"\n  AVISO: {x}" for x in a))
