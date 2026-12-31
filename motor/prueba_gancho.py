"""¿Cumple el gancho dibujado lo medible de `docs/GANCHOS.md`?      `./boli revisa VIDEO` lo dice de un guion; `./boli prueba` y `./boli comprueba`, si esto sigue funcionando

  el título, siete palabras como mucho, y puesto desde el fotograma 0
  del fotograma 0 a que entra la persona, nunca más de 0,3 s con la imagen parada

Solo mira los guiones con gancho dibujado (`gancho.opcion`): en los demás no hay nada que decir. Avisa, no para nada.

  python prueba_gancho.py               monta los dos ganchos de `ejemplos/gancho-dibujado.py` con una persona inventada y dos hechos mal a propósito
"""
import json
import os
import sys
import tempfile
from pathlib import Path

import cv2
import numpy as np

import caras
import gancho as G
import motor as M

PALABRAS, PARADO = 7, .3
S, CADA = .15, 3  # se mira en pequeño y cada tres fotogramas
CAMBIA = .004  # qué parte de la pantalla tiene que ser distinta para que sea un cambio: el 0,4 %, un cuadro de unos 90 píxeles de lado


def entrada(v):
    """El segundo en que la cámara empieza a ir hacia la persona."""
    return next((q.t0 for q in v.pasos if q.n == "gancho"), None) or next((p.mueve[0][1] for p in v.por if p.n == "gancho"), None)


def parados(v, fin):
    """[(desde, hasta)…]: los ratos de más de `PARADO` segundos sin cambios antes de `fin`. El temblor de la línea no cuenta como cambio, ni los subtítulos."""
    antes, M.LIGERO = M.LIGERO, True
    vivo, pal, mu, v.vivo, v.pal, v.muestras, caras.HERVOR = v.vivo, v.pal, v.muestras, 0, [], 3, False
    try:
        o, ref, desde = [], None, 0.0
        for f in [*range(0, int(fin * M.FPS), CADA), round(fin * M.FPS)]:
            t, im = f / M.FPS, v.fotograma(f, S).astype(int)
            if ref is None or (np.abs(im - ref).max(2) > 40).mean() > CAMBIA:
                if t - desde > PARADO + 1.01 * CADA / M.FPS:  # el cambio pudo ser justo después de la mirada anterior
                    o.append((desde, t))
                ref, desde = im, t
        if fin - desde > PARADO + .01:
            o.append((desde, fin))
        return o
    finally:
        M.LIGERO, v.vivo, v.pal, v.muestras, caras.HERVOR = antes, vivo, pal, mu, True
        for e in v.esc.values():  # que nadie siga pintando con el plano pequeño
            if isinstance(e, M.Persona):
                e.cap = e.cap_i = e.cap_n = e.f = None


def avisos(v):
    """Lo que hay que mirar del gancho dibujado de este vídeo; vacío si está bien o si no lleva."""
    q = getattr(getattr(v, "g", None), "gancho", None)
    if not q:
        return []
    o, n, t = [], sum(len(s.split()) for s in q["titulo"]), entrada(v)
    if not n:
        o.append("el gancho no tiene título: va con `g.titular_centro(…)`, desde el fotograma 0")
    if n > PALABRAS:
        o.append(f"el título del gancho tiene {n} palabras y el máximo son {PALABRAS}: {' '.join(q['titulo'])}")
    if t is None:
        return o + ["no encuentro por dónde entra la persona: usa `pum`, `asoma` o `cae` de gancho.py"]
    return o + [f"el gancho se queda parado de {a:.1f} a {b:.1f} s: algo tiene que cambiar cada {PARADO:.1f} s".replace(".", ",") for a, b in parados(v, t)]


def inventa(A, n=120):
    """Una carpeta de vídeo sin vídeo: una toma, una cabeza y unos hombros (como en `prueba_zona.py`)."""
    for d in ("mate", "planos", "ligeros", "audio"):
        (A / d).mkdir(parents=True)
    y, x = np.mgrid[:960, :540]
    a = (((x - 270) / 92) ** 2 + ((y - 300) / 128) ** 2 < 1) | (((x - 270) / 230) ** 2 + ((y - 760) / 300) ** 2 < 1)
    (np.uint8(a) * 255).tofile(A / "mate/00.gray")
    q = np.where(a[::2, ::2, None], np.uint8([150, 175, 205]), np.uint8([95, 80, 70]))
    pl = cv2.VideoWriter(str(A / "ligeros/00.mp4"), cv2.VideoWriter_fourcc(*"mp4v"), 30, (270, 480))
    for _ in range(n):
        pl.write(q)
    pl.release()
    (A / "mate/00.txt").write_text("0.3667 0.2521 0.6333 0.4354")
    (A / "tramos.json").write_text(json.dumps([dict(ini=0.0, fin=n / 30, n=n, t=0)]))
    (A / "palabras.json").write_text(json.dumps([dict(t=.1 + .5 * i, f=.55 + .5 * i, p="palabra") for i in range(n // 15)]))


def quieto(g, abre, golpe):
    """Mal a propósito: una cara que no hace nada y un título larguísimo."""
    g.esc["negro"] = caras.Gente()
    g.esc["negro"].cara(3, 540, 500, 200)
    golpe(g, abre)
    g.titular_centro(("ESTE TITULO TIENE", "MUCHAS MAS PALABRAS", "DE LAS SIETE"), abre, caja=(900, 1300))


if __name__ == "__main__":
    import guia
    import montar
    mal = []

    def di(bien, que):
        print(f"  {'bien ' if bien else 'MAL  '} {que}")
        if not bien:
            mal.append(que)

    with tempfile.TemporaryDirectory() as d:
        A = Path(d) / "inventado"
        inventa(A)
        mod = montar.modulo(__import__("ajustes").AQUI / "ejemplos/gancho-dibujado.py")
        mod.VIDEO = str(A)
        for op in (1, 2):
            os.environ["BOLI_OPCION"] = str(op)
            v = mod.monta()
            a = avisos(v)
            di(v.g.gancho["opcion"] == op and not a, f"el gancho de modelo {op}, sin avisos" + "".join(f"\n          {x}" for x in a))
            di(not v.encajado, f"el título del {op}, dentro de la zona segura sin que haya que moverlo")
        del os.environ["BOLI_OPCION"]
        for como, golpe in {"pum": G.pum, "cae": G.cae, "asoma": lambda g, t: G.asoma(g, t, M.redondeado(400, 300, 280, 400, 30), (300, 200, 500), desde=t - .1)}.items():
            g = guia.Guia(str(A))
            g.persona([1.0])
            G.opcion(g, {1: 1})
            quieto(g, 1.4, golpe)
            a = avisos(g.video("negro"))
            di(len(a) == 2 and "9 palabras" in a[0] and "de 0,0 a 1,4" in a[1], f"uno mal hecho, con `{como}`: avisa del título y de que está parado" + "".join(f"\n          {x}" for x in a))
        g = guia.Guia(str(A))
        g.persona([1.0])
        di(G.opcion(g, {2: 1}) == 0 and avisos(g.video("prota")) == [], "un hook sin gancho dibujado: ni se mira")
    print("EL GANCHO DIBUJADO FUNCIONA" if not mal else f"FALLA: {len(mal)}")
    sys.exit(bool(mal))
