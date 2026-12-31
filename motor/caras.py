"""Gente dibujada con el trazo del motor: cada semilla, una persona distinta (cabeza, pelo, gafas, barba, gorro, edad, ropa) y un gesto. Hecho para pintar cientos a la vez.

  c = cara(7, "enfadado", busto=True)      un dibujo en su caja: el centro de la cabeza en (0, 0) y su radio, 1. c.trazos, en el orden en que se dibujan; c.tapa, su silueta
  g.pinta(pon(c, x, y, r), a, .3)          una sola, en los trazos sueltos de siempre

  esc = Gente()                            una lámina negra (como `gancho.Lamina`, con sus `foto` y `logo`) que además lleva gente y dibujos
  esc.cara(semilla, x, y, r, a=…, dura=…, gesto=…, b=…, mov=…)
  esc.dibujo(trazos, x, y, h, a=…, …)      cualquier dibujo de `dibujos.BANCO` (por su nombre) o una lista de trazos en su caja

`a`: cuándo empieza a dibujarse; `dura`: lo que tarda (con .1 va a hipervelocidad); `b`: cuándo desaparece; `mov`: t → matriz, sobre su propio centro y ya en la lámina.
Lo que se pone después tapa a lo de antes. Los dibujos hierven solos, como la línea.

  multitud, bombilla, cachos, mano         piezas hechas de los ganchos aprobados: gente que llena la pantalla, un objeto enorme, sus pedazos y dedos que señalan

  python caras.py hoja.jpg                 una hoja de muestra
"""
from __future__ import annotations

import math
from typing import NamedTuple

import cv2
import numpy as np

import dibujos as D
import motor as M
import trazo as T
from gancho import Lamina, explota, rota, ruta

GESTOS = ("contento", "risa", "enfadado", "furioso", "dudando", "sorprendido", "serio", "triste")
L, C, arco = D.L, D.C, D.arco
TINTAS = [tuple(int(c[i:i + 2], 16) for i in (5, 3, 1)) for c in ("#E8734F", "#F2B01E", "#4C8DFF", "#2FB57C", "#E8609F", "#9B6BF2", "#FAF9F5")]  # rotuladores para el pelo, los gorros y la ropa (en BGR)


ROJO, AMARILLO, NARANJA, AZUL, VERDE, ROSA, MORADO = COLORES = ((61, 74, 255), (46, 200, 255), (51, 140, 255), (255, 141, 76), (124, 181, 47), (159, 96, 232), (242, 107, 155))  # los de los objetos (en BGR)
HERVOR = True  # sin él los dibujos no tiemblan: así mide `prueba_gancho.py` si de verdad cambia algo
pulso = lambda t: int(t / .12) if HERVOR else 0


class Cara(NamedTuple):
    trazos: list
    tapa: list
    lleno: list  # lo que va relleno a rotulador (pelo, gorro): polígonos


def _ondas(x, y, rx, ry, a, b, n, alto):
    """Un arco de bucles: rizos, lana, barba de nube."""
    o = []
    for i in range(n):
        u, v = (math.radians(a + (b - a) * (i + k) / n) for k in (0, 1))
        p, q = np.array([x + rx * math.cos(u), y + ry * math.sin(u)]), np.array([x + rx * math.cos(v), y + ry * math.sin(v)])
        m = (p + q) / 2
        f = (m - [x, y]) / max(1e-6, np.hypot(*(m - [x, y])))
        k = np.linspace(0, 1, 7)[:, None]
        o.append((1 - k) ** 2 * p + 2 * (1 - k) * k * (m + f * alto * 2) + k ** 2 * q)
    return np.vstack(o)


def _picos(x, y, rx, ry, a, b, n, alto, r):
    o = []
    for i in range(2 * n + 1):
        u = math.radians(a + (b - a) * i / (2 * n))
        k = 1 + (alto * r.uniform(.75, 1.25) if i % 2 else 0)
        o.append((x + rx * k * math.cos(u), y + ry * k * math.sin(u)))
    return L(*o)


def cara(semilla: int, gesto: str | None = None, busto: bool = False) -> Cara:
    r = np.random.default_rng(5000 + semilla)
    gesto = gesto or GESTOS[int(r.integers(len(GESTOS)))]
    ella, mayor = r.random() < .5, r.random() < .25
    # la cabeza: ancho, alto y cuánta mandíbula
    rx, ry, man = r.uniform(.74, .96), r.uniform(.94, 1.12), r.uniform(-.1, .22) - (.1 if ella else 0)
    t = np.linspace(-math.pi / 2, 1.5 * math.pi, 40)
    x = rx * np.cos(t) * (1 + man * np.clip(np.sin(t), 0, 1) * (1 - np.abs(np.sin(t)) ** 6))
    cab = np.column_stack([x, ry * np.sin(t)])
    tz, atras, tapa, lleno = [cab], [], [cab], []
    macizo = r.random() < .5
    gorro = r.choice(["", "", "", "", "gorra", "lana", "ala", "capucha"])
    pelo = r.choice(["melena", "mono", "coleta", "tazon", "rizos", "trenzas", "lado", "corto"] if ella else ["punta", "corto", "lado", "calvo", "coronilla", "rizos", "tupe", "corto", "melena"], p=None)
    if mayor and not ella and r.random() < .6:
        pelo = "coronilla"
    oreja = pelo not in ("melena", "tazon") and gorro != "capucha"
    if oreja:
        for s in (-1, 1):
            tz.append(arco(s * (rx + .07), .02, .13, .2, -95 if s > 0 else 275, 95 if s > 0 else 85, 9))
            if ella and r.random() < .5:
                tz.append(arco(s * (rx + .1), .34, .07, n=9))
    # el pelo
    dentro = lambda *p: tz.append(C(*p))
    lado = -1 if r.random() < .5 else 1
    if gorro == "gorra":
        dentro((-rx, -.38), (-rx * .92, -.95), (0, -1.3), (rx * .92, -.95), (rx, -.38))
        tz.append(T.une(L((-rx, -.38), (rx, -.38)), C((rx * lado, -.4), (1.35 * lado, -.42), (1.62 * lado, -.26), (rx * lado * .8, -.3))))
        tz.append(arco(0, -.8, .16, n=10))
        tapa.append(tz[-3])
    elif gorro == "lana":
        dentro((-rx * 1.04, -.4), (-rx * .95, -1.05), (0, -1.42), (rx * .95, -1.05), (rx * 1.04, -.4))
        copa = tz[-1]
        tz.append(D.caja(-rx * 1.1, -.62, rx * 2.2, .28, .1))
        tz += [L((k * rx, -.6), (k * rx, -.38)) for k in (-.7, -.35, 0, .35, .7)] + [arco(0, -1.52, .16, n=12)]
        tapa.append(L((-rx * 1.1, -.36), (-rx, -1.05), (0, -1.6), (rx, -1.05), (rx * 1.1, -.36)))
    elif gorro == "ala":
        tz.append(arco(0, -.5, 1.55, .2, 0, 360, 34))
        dentro((-rx * .85, -.6), (-rx * .75, -1.25), (0, -1.12), (rx * .75, -1.25), (rx * .85, -.6))
        tz.append(C((-rx * .83, -.74), (0, -.62), (rx * .83, -.74)))
        tapa += [arco(0, -.5, 1.55, .2, 0, 360, 24), L((-rx * .85, -.5), (-rx * .75, -1.25), (rx * .75, -1.25), (rx * .85, -.5))]
    elif gorro == "capucha":
        q = C((-.72, 1.25), (-1.22, .5), (-1.2, -.55), (0, -1.45), (1.2, -.55), (1.22, .5), (.72, 1.25))
        atras.append(q)
        tapa.append(q)
        dentro((-rx * .9, -.4), (-.3, -.75), (0, -.62), (.35, -.76), (rx * .9, -.4))
    elif pelo == "punta":
        tz.append(_picos(0, -.02, rx, ry, 196, 344, int(r.integers(5, 8)), .3, r))
        tapa.append(tz[-1])
        lleno = [np.vstack([tz[-1], C((rx * .9, -.3), (.3, -.62), (-.3, -.62), (-rx * .9, -.3))])]
    elif pelo == "tupe":
        tz.append(T.une(C((-rx, -.3), (-rx * 1.02, -.85), (-.4 * lado, -1.4), (.7 * lado, -1.42), (.95 * lado, -1.05), (.4 * lado, -.78)), C((.4 * lado, -.78), (0, -.7), (-rx * lado * .8, -.55), (-rx * lado, -.3))))
        tapa.append(tz[-1])
        lleno = [tz[-1]]
    elif pelo == "corto":
        dentro((-rx * 1.03, -.1), (-rx * 1.06, -.8), (0, -1.24), (rx * 1.06, -.8), (rx * 1.03, -.1))
        dentro((-rx * .98, -.3), (-.45, -.66), (0, -.56), (.45, -.68), (rx * .98, -.3))
        tapa.append(tz[-2])
        lleno = [np.vstack([tz[-2], tz[-1][::-1]])]
    elif pelo == "lado":
        dentro((-rx * lado * 1.02, .05), (-rx * lado * 1.12, -.8), (-.1 * lado, -1.28), (rx * lado * 1.1, -.85), (rx * lado * 1.03, -.1))
        dentro((-.35 * lado, -1.2), (.1 * lado, -.75), (.6 * lado, -.55), (rx * lado, -.4))
        dentro((-.35 * lado, -1.2), (-.6 * lado, -.75), (-rx * lado * .98, -.35))
        tapa.append(tz[-3])
        lleno = [np.vstack([tz[-3], tz[-2][::-1], tz[-1]])]
    elif pelo == "coronilla":
        for s in (-1, 1):
            tz.append(_ondas(s * rx * .97, -.1, .16, .4, -100 if s > 0 else 280, 80 if s > 0 else 100, 4, .07))
        if r.random() < .6:
            tz += [C((-.2, -ry), (-.05, -ry - .22), (.18, -ry - .12)), C((.02, -ry), (.18, -ry - .16), (.36, -ry - .03))]
    elif pelo == "rizos":
        n, k = int(r.integers(9, 13)), r.uniform(1.06, 1.3)
        q = _ondas(0, -.12, rx * k, ry * k, 158 if ella else 186, 382 if ella else 354, n, .13)
        tz += [q, _ondas(0, -.2, rx * .8, ry * .55, 200, 340, 5, -.07)]
        tapa.append(q)
    elif pelo == "tazon":
        dentro((-rx * 1.12, .35), (-rx * 1.24, -.6), (0, -1.32), (rx * 1.24, -.6), (rx * 1.12, .35))
        tz.append(T.une(L((-rx * 1.12, .35), (-rx * .84, .3), (-rx * .84, -.36)), L((-rx * .84, -.36), (rx * .84, -.36)), L((rx * .84, .3), (rx * 1.12, .35))))
        tapa.append(tz[-2])
        lleno = [np.vstack([tz[-2], L((rx * .84, .3), (rx * .84, -.36), (-rx * .84, -.36), (-rx * .84, .3))])]
    elif pelo in ("melena", "coleta", "mono", "trenzas"):
        dentro((-rx * 1.04, 0), (-rx * 1.1, -.8), (0, -1.26), (rx * 1.1, -.8), (rx * 1.04, 0))
        tapa.append(tz[-1])
        if r.random() < .5:
            dentro((-.05, -1.22), (-.45, -.7), (-rx * .98, -.25))
            dentro((-.05, -1.22), (.45, -.7), (rx * .98, -.25))
        else:
            dentro((-rx * .98, -.4), (-.5, -.5), (0, -.44), (.5, -.52), (rx * .98, -.4))
        if pelo == "melena":
            la = r.uniform(.9, 1.6)
            q = C((-rx * .9, -.95), (-rx * 1.36, -.2), (-rx * 1.3, .7), (-rx * 1.5, la), (-rx * .75, la - .06))
            z = C((rx * .75, la - .06), (rx * 1.5, la), (rx * 1.3, .7), (rx * 1.36, -.2), (rx * .9, -.95))
            atras += [q, z]
            tapa.append(np.vstack([q, z]))
        elif pelo == "mono":
            tz += [arco(0, -1.5, .36, .32, n=16), C((-.18, -1.6), (.04, -1.42), (.2, -1.56))]
            tapa.append(arco(0, -1.5, .36, .32, n=16))
        elif pelo == "coleta":
            q = C((.75 * lado, -1.02), (1.5 * lado, -1.2), (1.72 * lado, -.3), (1.35 * lado, .55), (1.3 * lado, -.35), (.98 * lado, -.72))
            atras.append(q)
            tapa.append(q)
        else:
            for s in (-1, 1):
                atras += [arco(s * (rx + .2), .42 + .34 * i, .17 - .015 * i, .2, n=11) for i in range(4)]
    # lo que tapan el gorro o el pelo del cráneo, no se dibuja
    if len(tapa) > 1 and gorro != "capucha" and pelo not in ("coronilla", "calvo") or gorro in ("gorra", "lana", "ala"):
        q = np.vstack([cab[20:-1], cab[:20]])  # empieza por la barbilla
        fuera = np.array([all(cv2.pointPolygonTest((k * 1000).astype(np.float32).reshape(-1, 1, 2), (float(u * 1000), float(v * 1000)), False) < 0 for k in tapa[1:2]) for u, v in q])
        if 6 < fuera.sum() < len(q):
            i = int(np.argmax(~fuera))
            j = len(fuera) - int(np.argmax(~fuera[::-1]))
            tz[0] = np.vstack([q[j:], q[:i]])
    if gorro in ("gorra", "lana"):
        lleno = [copa if gorro == "lana" else tapa[1]]
    elif gorro == "ala":
        lleno = tapa[1:3]
    elif gorro:
        lleno = []
    elif pelo == "rizos":
        lleno = [np.vstack([tz[-2], tz[-1][::-1]])] if ella or macizo else []
    elif not macizo and pelo not in ("tazon", "tupe", "punta"):
        lleno = []
    # la barba y el bigote
    barba = "" if ella or pelo == "melena" else r.choice(["", "", "", "nube", "perilla", "bigote", "larga", "tres"])
    if barba == "nube":
        tz.append(_ondas(0, .1, rx * 1.0, ry * .98, 12, 168, 9, .1))
        dentro((-rx * .88, .15), (-.5, .3), (0, .24), (.5, .3), (rx * .88, .15))
        tapa.append(tz[-2])
    elif barba == "larga":
        tz.append(T.une(C((-rx * .98, .15), (-rx * .8, 1.1), (0, 1.75)), C((0, 1.75), (rx * .8, 1.1), (rx * .98, .15))))
        tz += [C((k, 1.0), (k * .8, 1.3), (k * .3, 1.55)) for k in (-.35, .02, .35)]
        tapa.append(tz[-4])
    elif barba == "perilla":
        dentro((-.22, .8), (-.16, 1.12), (0, 1.3), (.16, 1.12), (.22, .8))
    elif barba == "tres":
        tz += [L((a, b), (a + .03, b + .09)) for a, b in ((-.5, .55), (-.36, .74), (-.14, .84), (.1, .86), (.33, .76), (.5, .56))]
    if barba in ("bigote", "perilla", "larga"):
        tz.append(T.une(C((0, .34), (-.2, .28), (-.42, .42)), C((-.42, .42), (-.16, .42), (0, .36), (.16, .42), (.42, .42)), C((.42, .42), (.2, .28), (0, .34))))
    # los ojos
    ex, ey, eo = r.uniform(.3, .4), r.uniform(-.14, -.04) + (.13 if gorro in ("gorra", "lana", "ala") else 0), r.uniform(.8, 1.25)
    ojo = "o" if gesto == "sorprendido" else "feliz" if gesto == "risa" else r.choice(["raya", "raya", "punto", "almendra"])
    for s in (-1, 1):
        if ojo == "raya":
            tz.append(L((s * ex, ey - .1 * eo), (s * ex, ey + .1 * eo)))
        elif ojo == "punto":
            tz.append(arco(s * ex, ey, .05, n=8))
        elif ojo == "almendra":
            tz += [C((s * ex - .15, ey + .03), (s * ex, ey - .09), (s * ex + .15, ey + .03)), arco(s * ex, ey + .02, .045, n=8)]
        elif ojo == "o":
            tz += [arco(s * ex, ey, .15, .18, n=14), arco(s * ex, ey, .035, n=7)]
        else:
            tz.append(C((s * ex - .15, ey + .06), (s * ex, ey - .1), (s * ex + .15, ey + .06)))
        if ella and ojo != "o" and r.random() < .6:
            tz.append(L((s * (ex + .13), ey - .06), (s * (ex + .24), ey - .14)))
    gaf = r.choice(["", "", "", "redondas", "cuadradas", "sol"]) if ojo != "o" else ""
    if gaf:
        for s in (-1, 1):
            tz.append(arco(s * .37, ey, .27, n=18) if gaf == "redondas" else D.caja(s * .37 - .29, ey - .2, .58, .42, .1))
            tz.append(L((s * .65, ey - .04), (s * rx, ey - .1)))
            if gaf == "sol":
                tz += [L((s * .37 - .2 + .13 * i, ey + .14), (s * .37 - .08 + .13 * i, ey - .14)) for i in range(2)]
        tz.append(C((-.1, ey - .03), (0, ey - .09), (.1, ey - .03)))
    # las cejas, la nariz y la boca: el gesto
    c = {"contento": (.02, -.1), "risa": (0, -.16), "enfadado": (.16, .0), "furioso": (.24, .02), "dudando": (0, -.05), "sorprendido": (-.04, -.24), "serio": (0, 0), "triste": (-.15, -.06)}[gesto]
    by = ey - .3 - (.06 if gaf else 0) + c[1]
    for s in (-1, 1):
        alza = -.16 if gesto == "dudando" and s == lado else 0
        tz.append(C((s * (ex - .17), by + c[0] + alza), (s * ex, by - .04 + alza * 1.2), (s * (ex + .19), by - c[0] * .8 + alza)))
    nz = r.integers(4)
    tz.append([C((.0, .02), (.12 * lado, .24), (-.02 * lado, .28)), C((-.09, .2), (0, .28), (.09, .2)), C((.02 * lado, -.05), (.2 * lado, .22), (.02 * lado, .27)), arco(0, .16, .11, .09, n=11)][nz])
    bw, y = r.uniform(.26, .38), .56
    boca = {
        "contento": [C((-bw, y - .06), (0, y + .1), (bw, y - .06))],
        "risa": [T.une(L((-bw, y - .08), (bw, y - .08)), C((bw, y - .08), (bw * .6, y + .2), (0, y + .26), (-bw * .6, y + .2), (-bw, y - .08)))],
        "enfadado": [C((-bw, y + .1), (0, y - .06), (bw, y + .1))],
        "furioso": [D.caja(-bw, y - .1, 2 * bw, .27, .09), L((-bw, y + .035), (bw, y + .035)), *[L((k * bw, y - .1), (k * bw, y + .17)) for k in (-.5, 0, .5)]],
        "dudando": [C((-bw, y + .05), (-bw * .4, y - .05), (.05, y + .05), (bw * .8, y - .06))],
        "sorprendido": [arco(0, y + .05, .13, .18, n=14)],
        "serio": [L((-bw * .9, y), (bw * .9, y))],
        "triste": [C((-bw * .8, y + .1), (0, y - .02), (bw * .8, y + .1))],
    }[gesto]
    tz += boca
    if mayor:
        tz += [C((s * (ex + .04), .24), (s * (ex + .12), .34), (s * (ex + .1), .46)) for s in (-1, 1)] + [C((-.25, -.62), (0, -.66), (.25, -.62))] * (not gorro and pelo in ("calvo", "coronilla"))
    elif r.random() < .16:
        tz += [arco(s * (.5 + .1 * i), .28 + .09 * (i % 2), .012, n=5) for s in (-1, 1) for i in range(2)]
    if busto:
        an, hy = r.uniform(1.35, 1.75) * (.88 if ella else 1), 1.42
        cu = [L((-.3, .95), (-.32, 1.3)), L((.3, .95), (.32, 1.3))]
        ho = T.une(C((-an, 2.5), (-an * .97, 1.75), (-an * .68, hy + .05), (-.32, 1.3)), C((-.32, 1.3), (0, 1.52), (.32, 1.3)), C((.32, 1.3), (an * .68, hy + .05), (an * .97, 1.75), (an, 2.5)))
        ropa = r.choice(["traje", "camisa", "sudadera", "lisa", "rayas"])
        mas = {"traje": [L((-.32, 1.32), (0, 2.1), (.32, 1.32)), L((-.09, 1.56), (.09, 1.56), (.13, 2.0), (0, 2.14), (-.13, 2.0), (-.09, 1.56))],
               "camisa": [L((-.32, 1.3), (-.2, 1.72), (0, 1.52), (.2, 1.72), (.32, 1.3)), L((0, 1.56), (0, 2.5))],
               "sudadera": [L((-.14, 1.5), (-.14, 1.95)), L((.14, 1.5), (.14, 1.9)), C((-.55, 1.42), (0, 1.86), (.55, 1.42))],
               "lisa": [], "rayas": [C((-an * .93, v), (0, v + .12), (an * .93, v)) for v in (1.85, 2.1, 2.35)]}[ropa]
        atras += cu * (barba != "larga")
        tz += [ho, *mas]
        tapa.append(ho)
    return Cara([np.asarray(q, float) for q in atras + tz], tapa, lleno)


def pon(c: Cara, x, y, r, amp=1.2, semilla=3):
    return [T.tiembla(q * r + [x, y], amp, 70, semilla + 5 * i) for i, q in enumerate(c.trazos)]


class _Dib:
    """Un dibujo ya preparado: todos sus puntos seguidos, en tres pulsos que se van turnando, y cuánto recorrido lleva cada uno."""

    def __init__(self, trazos, tapa, x, y, r, g, a, dura, b, mov, color, semilla, lleno=(), tinta=None):
        paso, tr = 4.2 / r, []
        for q in trazos:
            q = np.asarray(q, float)
            tr.append(T.remuestrea(q, paso) if T.largos(q)[-1] > paso else q)
        self.n = np.cumsum([0] + [len(q) for q in tr])
        p = np.vstack(tr) * r
        self.v = [T.hierve(p + [x, y], k + semilla % 5, min(1.5, .02 * r + .35), 90, suelto=True) for k in range(3)]
        d = np.concatenate([np.concatenate([[0], np.hypot(*np.diff(q, axis=0).T)]) if len(q) > 1 else np.zeros(len(q)) for q in tr])
        self.u = np.cumsum(d) / max(1e-9, d.sum())
        self.tapa = [np.asarray(k, float) * r + [x, y] for k in tapa or ()]
        self.tinta, self.crece = tinta or color, 1.0
        self.lleno = [np.asarray(k, float) * r + [x, y] for k in lleno]
        self.c, self.g, self.a, self.dura, self.b, self.mov, self.color, self.s = (x, y), g, a, dura, b, mov, color, semilla

    def pinta(self, dst, m, t, bgr):
        if not self.a <= t < self.b:
            return
        if self.mov:
            x, y = self.c
            m = m @ M.afin(1, x, y) @ self.mov(t) @ M.afin(1, -x, -y)
        e = float(np.hypot(m[0, 0], m[1, 0]))
        q = M.aplica(m, self.v[(pulso(t) + self.s) % 3])
        hh, ww = dst.shape[:2]
        if e < .004 or q[:, 0].max() < -9 or q[:, 1].max() < -9 or q[:, 0].min() > ww + 9 or q[:, 1].min() > hh + 9:
            return
        for k in self.tapa:
            cv2.fillPoly(dst, [np.round(M.aplica(m, k) * 16).astype(np.int32)], bgr, cv2.LINE_AA, 4)
        fin = len(q) if self.dura <= 0 or t >= self.a + self.dura else int(np.searchsorted(self.u, (t - self.a) / self.dura)) + 1
        z = np.round(q * 16).astype(np.int32)
        o = [z[i:min(j, fin)] for i, j in zip(self.n[:-1], self.n[1:]) if i + 1 < fin]
        if t >= self.a + .6 * self.dura:
            for k in self.lleno:
                cv2.fillPoly(dst, [np.round(M.aplica(m, k) * 16).astype(np.int32)], self.tinta, cv2.LINE_AA, 4)
        if o:
            cv2.polylines(dst, o, False, self.color, max(1, int(round(self.g * e ** self.crece))), cv2.LINE_AA, 4)


class Vivo:
    """Un dibujo que cambia de forma: `f(t)` da, por orden, piezas (tipo, puntos, color en BGR, grosor). "l", una raya; "p", un relleno; "r", un relleno con su raya blanca; "t", un tubo de color con su borde (brazos, dedos)."""

    def __init__(self, f, amp=1.6, a=-9.0, b=9e9):
        self.f, self.amp, self.a, self.b = f, amp, a, b

    def pinta(self, dst, m, t, bgr):
        if not self.a <= t < self.b:
            return
        e, k = float(np.hypot(m[0, 0], m[1, 0])), pulso(t) % 3
        for q in self.f(t):
            tipo, p, col, g = q
            p = np.asarray(p, float)
            if len(p) < 2:
                continue
            if self.amp:
                p = T.hierve(p, k, self.amp, 90, suelto=True)
            z = np.round(np.clip(M.aplica(m, p), -9000, 9000) * 16).astype(np.int32)
            an = lambda v: max(1, int(round(v * e)))
            if tipo in "pr":
                cv2.fillPoly(dst, [z], col, cv2.LINE_AA, 4)
            if tipo == "r":
                cv2.polylines(dst, [z], True, BLANCO, an(g), cv2.LINE_AA, 4)
            if tipo == "l":
                cv2.polylines(dst, [z], False, col, an(g), cv2.LINE_AA, 4)
            if tipo == "t":
                cv2.polylines(dst, [z], False, BLANCO, an(g + 14), cv2.LINE_AA, 4)
                cv2.polylines(dst, [z], False, col, an(g), cv2.LINE_AA, 4)


BLANCO, NEGRO = (250, 249, 245)[::-1], (17, 13, 14)


class Gente(Lamina):
    """Una lámina con gente y dibujos. Lo que se pone después va encima (las fotos también)."""

    def __init__(self, bgr=(17, 13, 14)):
        super().__init__(bgr)
        self.cosas = []

    def foto(self, *a, **k):
        r = super().foto(*a, **k)
        self.cosas.append(self.it.pop())
        return r

    def cara(self, semilla, x, y, r, a=-9.0, dura=.12, gesto=None, busto=False, g=None, b=9e9, mov=None, color=(250, 249, 245), tinta=None):
        """`tinta`: el rotulador del pelo o el gorro (BGR); sin decirlo, uno de `TINTAS` según la semilla. Con `color`, igual a la raya, todo blanco."""
        c = cara(semilla, gesto, busto)
        self.cosas.append(_Dib(c.trazos, c.tapa, x, y, r, g or max(1.6, min(9, .046 * r + .9)), a, dura, b, mov, color, semilla, c.lleno, tinta or TINTAS[semilla * 5 % 7]))
        return self.cosas[-1]

    def vivo(self, f, **k):
        self.cosas.append(Vivo(f, **k))
        return self.cosas[-1]

    def dibujo(self, d, x, y, h, a=-9.0, dura=.3, g=8, b=9e9, mov=None, tapa=True, color=(250, 249, 245), semilla=1):
        """`d`: un nombre del banco (pies en (x, y), alto h) o una lista de trazos en su caja; entonces `tapa` puede ser una lista de polígonos."""
        q = D.BANCO[d] if isinstance(d, str) else d
        k = [D.TAPA[d]] if isinstance(d, str) and tapa is True and d in D.TAPA else tapa if isinstance(tapa, list) else None
        self.cosas.append(_Dib(T.endereza(list(q)), k, x, y, h, g, a, dura, b, mov, color, semilla))
        return self.cosas[-1]

    def pinta(self, dst, m, t):
        dst[:] = self.bgr
        for c in self.cosas:
            if isinstance(c, (_Dib, Vivo)):
                c.pinta(dst, m, t, self.bgr)
            else:
                self.it = [c]
                self._una(dst, m, t)
        self.it = []

    def _una(self, dst, m, t):
        niv, (x, y, w, h), r, a, b, mov = self.it[0]
        if not a <= t < b:
            return
        A = m @ mov(t) if mov else m
        q = M.aplica(A, M.redondeado(x, y, w, h, r))
        z = np.zeros(dst.shape[:2], np.uint8)
        cv2.fillPoly(z, [np.round(q * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)
        e = float(np.hypot(A[0, 0], A[1, 0])) * w / niv[0].shape[1]
        im = niv[int(np.clip(np.floor(np.log2(max(1.0, 1 / max(e, 1e-6))) + .3), 0, len(niv) - 1))]
        B = A @ M.afin(1, x, y) @ np.diag([w / im.shape[1], h / im.shape[0], 1.0])
        x0, y0, bw, bh = cv2.boundingRect(z)
        if bw < 2 or bh < 2:
            return
        v = cv2.warpAffine(im, (M.afin(1, -x0, -y0) @ B)[:2], (bw, bh), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        d = dst[y0:y0 + bh, x0:x0 + bw].copy()
        M.mezcla(d, v, z[y0:y0 + bh, x0:x0 + bw])
        dst[y0:y0 + bh, x0:x0 + bw] = d


# ── piezas hechas, de los ganchos aprobados ──

def multitud(esc, sem, sitio, abre, cx, cy, paso=128, gestos=("enfadado", "furioso"), crece=.6):
    """Gente que llena la pantalla menos donde `sitio(x, y)` diga que no. Botan y gritan, cada uno a lo suyo."""
    r, f, y, i = np.random.default_rng(sem), 0, 78, 0
    while y < 1900:
        n = 8 if f % 2 else 9
        for j in range(n):
            x = 540 + (j - (n - 1) / 2) * paso + r.uniform(-8, 8)
            i += 1
            if sitio(x, y) and 40 < x < 1040:
                k, v, w = r.uniform(43, 51), r.uniform(9, 14), r.uniform(0, 6)
                sale = explota(x, y, abre, cx, cy)
                esc.cara(sem * 1000 + i, x, y, k, a=-1, g=3.6, gesto=gestos[i % len(gestos)],
                         mov=ruta(x, y, k, lambda t, k=k, v=v, w=w, sale=sale: (lambda p, h: (p[0], p[1] - 24 * h, k * (1 + .13 * h + 3 * max(0, t - abre))))(sale(t), abs(math.sin(v * t / 1.6 + w))))).crece = crece
        y, f = y + 117, f + 1


def bombilla(x, y, r, giro=0.0, roto=0.0, col=AMARILLO):
    """Una bombilla de radio `r`, con su luz de color. `roto`, de 0 a 1: cuántas grietas lleva."""
    a = np.linspace(.72 * math.pi, 2.28 * math.pi, 40)
    v = np.vstack([np.column_stack([np.cos(a), np.sin(a)]), [(.42, 1.25), (-.42, 1.25)]])
    pon_ = lambda p: rota(p, giro, r, x, y)
    o = [("r", pon_(v), col, max(5, r * .06)), ("r", pon_(M.redondeado(-.42, 1.25, .84, .5, .12)), (150, 146, 140), max(5, r * .055))]
    o += [("l", pon_([(-.42, 1.25 + h), (.42, 1.33 + h)]), NEGRO, r * .05) for h in (.1, .24)]
    o += [("l", pon_([(-.2, 1.2), (-.26, .3), (-.12, .05), (0, .3), (.12, .05), (.26, .3), (.2, 1.2)]), NEGRO, max(4, r * .05))]
    q = np.random.default_rng(4)
    for i in range(int(round(14 * roto))):
        w, u = 2.4 * i, .1
        p = [(0, -.1)]
        while u < .98:
            u, w = u + .2, w + q.uniform(-.35, .35)
            p.append((min(u, .97) * math.cos(w), min(u, .97) * math.sin(w)))
        o.append(("l", pon_(p), NEGRO, max(4, r * .04)))
    return o


def cachos(x, y, r, t0, col=AMARILLO, n=26, v=2600):
    """La bombilla hecha pedazos: de `t0` en adelante, cada cacho vuela hacia fuera, gira y se acerca."""
    q = np.random.default_rng(8)
    L = []
    for i in range(n):
        w, d = 2 * math.pi * i / n + q.uniform(-.1, .1), q.uniform(.2, .95)
        m = int(q.integers(3, 5))
        forma = np.array([(math.cos(2 * math.pi * j / m + q.uniform(-.4, .4)), math.sin(2 * math.pi * j / m + q.uniform(-.4, .4))) for j in range(m)]) * r * q.uniform(.2, .36)
        L.append((w, d * r, forma, q.uniform(.45, 1.15) * v, q.uniform(-9, 9)))

    def f(t):
        u = t - t0
        return [("r", rota(fo, gi * u, 1 + 3.2 * u, x + math.cos(w) * (d + ve * u), y + math.sin(w) * (d + ve * u) + 1500 * u * u), col, 8) for w, d, fo, ve, gi in L] if u >= 0 else []
    return f


def mano(x, y, w, z, col):
    """Una mano que señala, con la punta del dedo en (x, y), y su manga de color hasta fuera de la pantalla."""
    pon_ = lambda p: rota(p, w, z, x, y)
    return [("r", pon_([(-1.95, -.62), (-9, -.78), (-9, .82), (-1.95, .66)]), col, 9),
            ("r", pon_(M.redondeado(-2.05, -.72, .34, 1.46, .1)), BLANCO, 9),
            ("r", pon_(C((-1.75, -.5), (-1.2, -.52), (-.95, -.3), (-.2, -.24), (0, -.06), (-.2, .13), (-.85, .13), (-.74, .3), (-.86, .5), (-1.1, .62), (-1.75, .56), (-1.75, -.5))), NEGRO, 9),
            ("l", pon_(C((-.86, .13), (-1.15, .15), (-1.22, .3), (-1.0, .33), (-.76, .31))), BLANCO, 8),
            ("l", pon_(C((-.9, .5), (-1.12, .47), (-1.16, .36))), BLANCO, 8),
            ("l", pon_(C((-1.5, -.5), (-1.2, -.2), (-1.0, -.02))), BLANCO, 8)]


if __name__ == "__main__":
    import sys
    import time
    esc = Gente()
    for i in range(96):
        esc.cara(i, 130 + 160 * (i % 12), 150 + 170 * (i // 12), 52)
    for i, q in enumerate(GESTOS):
        esc.cara(200 + i, 170 + 226 * i, 1580, 66, gesto=q, busto=True)
    im = np.empty((1780, 1960, 3), np.uint8)
    s = time.time()
    esc.pinta(im, np.eye(3), 5.0)
    print("104 caras en", round(1000 * (time.time() - s)), "ms")
    cv2.imwrite(sys.argv[1], im, [cv2.IMWRITE_JPEG_QUALITY, 90])
