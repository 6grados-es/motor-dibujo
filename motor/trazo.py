"""La geometría de la edición boli blanco: figuras de un solo trazo, cifras a mano, temblor fijo y pintado con puntas afinadas.

Una figura es un array Nx2 de puntos en píxeles de un lienzo de 1080x1920, en el orden en que la mano la dibuja.
Las cifras y los iconos sueltos son una LISTA de esos arrays (la mano se levanta entre uno y otro).
"""
from __future__ import annotations

import math
import os
from typing import NamedTuple

import cv2
import numpy as np

from recetas import ESPEJO

SEMILLA = 977 * "ABCDE".index(os.environ.get("BOLI_VARIA") or "A")  # cada versión, con otro pulso (`varia.py`)

# ── utilidades ──────────────────────────────────────────────────────────────────────────────────────────────────────

def curva(pts, n: int = 14) -> np.ndarray:
    """Catmull-Rom que pasa por todos los puntos."""
    p = np.asarray(pts, float)
    if len(p) < 3:
        return remuestrea(p, 4)
    q = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    t = np.linspace(0, 1, n, endpoint=False)[:, None]
    out = []
    for i in range(1, len(q) - 2):
        a, b, c, d = q[i - 1], q[i], q[i + 1], q[i + 2]
        out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t**2 + (3 * b - a - 3 * c + d) * t**3))
    return np.vstack(out + [p[-1:]])


def une(*partes) -> np.ndarray:
    """Varios trozos seguidos en un solo trazo (con esquina entre uno y otro)."""
    return np.vstack([np.asarray(p, float) for p in partes])


def largos(p: np.ndarray) -> np.ndarray:
    return np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])


def remuestrea(p, paso: float = 5) -> np.ndarray:
    p = np.asarray(p, float)
    s = largos(p)
    if s[-1] < 1e-6:
        return p[:1]
    k = np.linspace(0, s[-1], max(2, int(s[-1] / paso) + 1))
    return np.column_stack([np.interp(k, s, p[:, 0]), np.interp(k, s, p[:, 1])])


def tiembla(p, amp: float = 3.0, onda: float = 70, semilla: int = 0) -> np.ndarray:
    """El pulso de la mano: un temblor suave y FIJO (no hierve de un fotograma a otro). `onda` es el largo de cada vaivén."""
    p = remuestrea(p, max(1.5, min(5, onda / 10)))
    s = largos(p)
    r = np.random.default_rng(abs(semilla) + SEMILLA)
    out = p.copy()
    for o, a in ((onda, 1.0), (onda * 2.7, 0.9)):
        nudos = np.arange(-o, s[-1] + 2 * o, o)
        for eje in (0, 1):
            v = r.normal(0, a * amp * 0.62, len(nudos))
            x = s / o + 1
            i = np.floor(x).astype(int)
            f = x - i
            f = f * f * (3 - 2 * f)
            i = np.clip(i, 0, len(v) - 2)
            out[:, eje] += v[i] * (1 - f) + v[i + 1] * f
    return out


# ── figuras de un solo trazo (para la línea) ────────────────────────────────────────────────────────────────────────

def marco(x, y, w, h, radio=36, vueltas=1, fuera=6, empieza="arriba-izq", semilla=1, amp=3.0, sep=11) -> np.ndarray:
    """Un rectángulo redondeado a mano. Con `vueltas=2` la segunda pasa un poco al lado, como el del reel."""
    out = []
    for v in range(vueltas):
        d = fuera + v * sep
        X, Y, W, H, r = x - d, y - d, w + 2 * d, h + 2 * d, radio + d * 0.5
        arco = lambda cx, cy, a0: np.array([[cx + r * math.cos(a), cy + r * math.sin(a)] for a in np.linspace(a0, a0 + math.pi / 2, 9)])
        lado = [np.array([[X + r, Y], [X + W - r, Y]]), arco(X + W - r, Y + r, -math.pi / 2), np.array([[X + W, Y + r], [X + W, Y + H - r]]),
                arco(X + W - r, Y + H - r, 0), np.array([[X + W - r, Y + H], [X + r, Y + H]]), arco(X + r, Y + H - r, math.pi / 2),
                np.array([[X, Y + H - r], [X, Y + r]]), arco(X + r, Y + r, math.pi)]
        g = {"arriba-izq": 0, "derecha": 2, "abajo": 4, "abajo-izq": 5, "izquierda": 6}[empieza]
        out += [remuestrea(q, 8) for q in lado[g:] + lado[:g]]
    cierre = out[0][: 4]
    return tiembla(np.vstack(out + [cierre]), amp, max(34, min(95, (w + h) / 22)), semilla)


def anillo(cx, cy, rx, ry, vueltas=1.25, desde=-2.2, semilla=2, amp=2.0, abre=0.05) -> np.ndarray:
    a = np.linspace(desde, desde + vueltas * 2 * math.pi, int(60 * vueltas))
    k = 1 + abre * (a - desde) / (2 * math.pi)
    return tiembla(np.column_stack([cx + rx * k * np.cos(a), cy + ry * k * np.sin(a)]), amp, 80, semilla)


def espiral(cx, cy, rx0, ry0, rx1, ry1, vueltas=3, desde=2.2, semilla=3, amp=5) -> np.ndarray:
    a = np.linspace(0, 1, int(70 * vueltas))
    th = desde + a * vueltas * 2 * math.pi
    return tiembla(np.column_stack([cx + (rx0 + (rx1 - rx0) * a) * np.cos(th), cy + (ry0 + (ry1 - ry0) * a) * np.sin(th)]), amp, 110, semilla)


def tachado(x, y, w, h, pasadas=5, semilla=4) -> np.ndarray:
    """Zigzag de lado a lado, de arriba abajo: tacha lo que haya debajo."""
    p = []
    for i in range(pasadas + 1):
        yy = y + h * i / pasadas
        p.append((x + (w if i % 2 else 0) + (-1) ** i * (i % 3) * 9, yy + (-14 if i % 2 else 8)))
    return tiembla(np.vstack([curva([p[i], ((p[i][0] + p[i + 1][0]) / 2, (p[i][1] + p[i + 1][1]) / 2 - 7), p[i + 1]]) for i in range(len(p) - 1)]), 3, 90, semilla)


def rayajo(x, y, w, h, picos=8, semilla=4) -> np.ndarray:
    """Tachar con rabia, como en el reel: zigzag de lado a lado y una raya de vuelta por encima, que acaba a la izquierda."""
    r = np.random.default_rng(abs(semilla))
    q = []
    for k in range(picos * 2 + 1):
        u = k / (picos * 2)
        q.append((x + w * u + h * .1 * (1 if k % 2 else -1), y + (h * r.uniform(.0, .1) if k % 2 else h * r.uniform(.9, 1.0))))
    q = np.vstack([np.linspace(a, b, 8)[:-1] for a, b in zip(q, q[1:])] + [[q[-1]]])
    raya = curva([(x + w * 1.03, y + h * .36), (x + w * .5, y + h * .52), (x - w * .05, y + h * .64)])
    return tiembla(une(q, raya), 3, 60, semilla)


def subrayado(x, y, w, doble=True, semilla=5) -> np.ndarray:
    ida = curva([(x, y), (x + w * 0.35, y - 9), (x + w * 0.7, y - 5), (x + w, y - 12)])
    if not doble:
        return tiembla(ida, 2.2, 90, semilla)
    vuelve = curva([(x + w, y - 12), (x + w + 16, y + 2), (x + w * 0.62, y + 17), (x + w * 0.12, y + 24), (x + w * 0.1, y + 31), (x + w * 0.5, y + 32), (x + w * 0.88, y + 27)])
    return tiembla(une(ida, vuelve), 2.2, 90, semilla)


def tablero(x, y, w, h, columnas=(3, 2, 1), semilla=6) -> np.ndarray:
    """Un CRM: la tabla con sus columnas y sus fichas, sin levantar la mano (pasa de ficha a ficha por su lado izquierdo)."""
    n = len(columnas)
    cw = w / n
    p = [marco(x, y, w, h, 22, 1, 0, semilla=semilla, amp=1.5)]
    m, fh = 16, min(58, (h - 30) / max(columnas) - 12)
    for i, k in enumerate(columnas):
        cx = x + i * cw
        if i:
            p.append([(cx, y), (cx + 2, y + h), (cx, y + h - 6), (cx, y + 2)])
        x0, y0 = cx + m, y + 20
        p.append([(x0, y)])
        for j in range(k):
            p.append(marco(x0, y0 + j * (fh + 13), cw - 2 * m, fh, 12, 1, 0, "izquierda", semilla + 10 * i + j, 1.2)[:-3])
        p.append([(x0, y)])
    return une(*p)


def cursor(x, y, h, semilla=7, desde_abajo=False) -> np.ndarray:
    """La flecha del ratón, con la punta en (x, y). `desde_abajo`: la mano entra por el rabo, para enlazar con algo que queda debajo."""
    u = [(0, 0), (0, .83), (.2, .66), (.34, .98), (.47, .92), (.33, .61), (.6, .6), (0, 0)]
    if desde_abajo:
        u = [(.47, .92), (.33, .61), (.6, .6), (0, 0), (0, .83), (.2, .66), (.34, .98), (.47, .92)]
    return tiembla(np.array([(x + a * h, y + b * h) for a, b in u]), 1.6, 60, semilla)


def monigote(x, y, h, brazo=0.0, semilla=8) -> np.ndarray:
    """Una persona de una sola línea, con los pies en y: entra por el pie izquierdo y sale por el derecho. `brazo` 0 caído, 1 arriba."""
    U = lambda *q: [(x + a * h, y - b * h) for a, b in q]
    r = 0.13
    cabeza = [(x + r * h * math.sin(a), y - 0.86 * h - r * h * math.cos(a) * -1) for a in np.linspace(0, 2 * math.pi, 26)]
    m = -0.02 + 0.45 * brazo
    p = une(U((-.17, 0), (-.1, .2), (0, .4), (0, .62)), U((-.13, .5), (-.24, .4 + m)), U((-.13, .5), (0, .66), (0, .73)), cabeza,
            U((0, .66), (.13, .52), (.24, .4 + m)), U((.13, .52), (0, .64), (0, .4), (.1, .2), (.17, 0)))
    return tiembla(p, 1.3, 60, semilla)


def hierve(p, tic: int, amp: float = 2.5, onda: float = 125, suelto: bool = False) -> np.ndarray:
    """El temblor vivo del reel: la raya se vuelve a trazar cada pocos fotogramas (`tic`) y cada vez sale un poco distinta.

    Medido en él: un dibujo nuevo cada 0,12 s, quieto entre uno y otro; 2,5 px de desvío medio y ondas de unos 125 px.
    El desvío depende del sitio y no del recorrido, así que no resbala mientras se dibuja ni separa dos pasadas por el mismo punto.
    `suelto`: los puntos son de muchos trazos a la vez y no se rellena entre ellos.
    """
    p = np.asarray(p, float)
    if len(p) < 2 or not amp:
        return p
    d = np.hypot(*np.diff(p, axis=0).T)
    if d.max() > 14 and not suelto:
        p = remuestrea(p, max(9, d.sum() / 5000))
    a = np.random.default_rng(7000 + tic + 9 * SEMILLA).uniform(0, 1, (4, 10))
    k = 2 * math.pi / onda * (.88 + .24 * a[0])
    g = (np.arange(10) + a[1]) * math.pi / 10
    f = p @ np.array([k * np.cos(g), k * np.sin(g)])
    return p + amp * math.sqrt(2 / 10) * np.column_stack([np.cos(f + 6.283 * a[2]).sum(1), np.cos(f + 6.283 * a[3]).sum(1)])


class Letras(list):
    """Los trazos de un texto. Con espejo se leen del derecho siempre, también si el guion los ha girado o movido a mano y por el camino han perdido la marca."""

    def __init__(self, tz=()):
        super().__init__(tz)
        if ESPEJO and self and all(isinstance(p, np.ndarray) and getattr(p, "grupo", None) is None for p in self):
            g = Grupo()
            self[:] = [marca(p, g) for p in self]


class Recto(np.ndarray):
    """Un trazo que se lee igual aunque el vídeo vaya en espejo. Los del mismo `grupo` giran juntos, sobre su `eje` (o sobre su propio centro).
    `dice`: el texto del que es parte, si es una letra de `escribe`. Lo conserva aunque el guion la agrande, la mueva o la junte con otras."""
    grupo = dice = None

    def __array_finalize__(self, o):
        self.grupo, self.dice = getattr(o, "grupo", None), getattr(o, "dice", None)


class Grupo:
    def __init__(self, eje=None):
        self.eje = eje


def marca(p, grupo, dice=None):
    q = np.asarray(p, float).view(Recto)
    q.grupo, q.dice = grupo, dice or getattr(p, "dice", None)
    return q


def pone(tz, t=0.0):
    """Lo que ponen unos trazos en `t`, si todos son letras de `escribe`, o None si es un dibujo."""
    q = [getattr(p(t) if callable(p) else p, "dice", None) for p in tz]
    return " ".join(dict.fromkeys(q)) if q and all(q) else None


def recto(tz, eje=None):
    """Lo que tiene que leerse del derecho: una marca de visto, un play, un signo. Un trazo, una lista (giran juntos) o una función del tiempo. `eje`: la x sobre la que gira, o
    una función del tiempo; sin decirlo, su centro."""
    g = Grupo(eje)
    if callable(tz):
        return lambda t: recto_en(tz(t), g)
    return recto_en(tz, g)


def recto_en(tz, g):
    return type(tz)(marca(p, g) for p in tz) if isinstance(tz, list) else marca(tz, g)


def endereza(tz, t=0.0):
    """Los trazos de `tz` como hay que dibujarlos para que, al voltear el vídeo, los marcados queden del derecho. Sin espejo, los mismos."""
    if not ESPEJO:
        return tz
    o, gr = list(tz), {}
    for i, p in enumerate(o):
        if getattr(p, "grupo", None) is not None and len(p):
            gr.setdefault(p.grupo, []).append(i)
    for g, k in gr.items():
        e = g.eje(t) if callable(g.eje) else g.eje
        if e is None:
            e = (min(o[i][:, 0].min() for i in k) + max(o[i][:, 0].max() for i in k)) / 2
        for i in k:
            p = np.array(o[i], float)
            p[:, 0] = 2 * e - p[:, 0]
            o[i] = p
    return o


class Muneco(NamedTuple):
    trazo: np.ndarray
    cara: np.ndarray  # el centro de la cabeza
    r: float
    contorno: np.ndarray  # la cabeza, para entrar por ella con un `Portal(recorte=…, vivo=True)`


def muneco(x, y, h, mano_i, mano_d, inclina=0.0, pies=.15, desde="pie") -> Muneco:
    """El monigote que explica, de una sola línea: entra por el pie izquierdo (o, con `desde="mano"`, por la derecha) y sale por el pie derecho.

    `mano_i`, `mano_d`: dónde está cada mano; el codo se calcula solo (si no llega, la mano se queda en el alcance del brazo).
    `inclina`: cuánto echa el cuerpo hacia un lado, en alturas.
    """
    r, br = .15 * h, .205 * h
    q = lambda a, b: np.array([x + (a + inclina * b) * h, y - b * h])
    cad, hom, cue, cab = q(0, .39), q(0, .64), q(0, .70), q(0, .70) - [0, r]

    def brazo(m, lado):
        m = np.asarray(m, float)
        d = np.hypot(*(m - hom))
        if d > 1.97 * br:
            m, d = hom + (m - hom) * 1.97 * br / d, 1.97 * br
        u = (m - hom) / max(d, 1e-6)
        n = np.array([-u[1], u[0]])
        n = n if n[0] * lado > 0 or (abs(n[0]) < .15 and n[1] > 0) else -n
        codo = (hom + m) / 2 + n * math.sqrt(max(0, br**2 - d**2 / 4))
        k = np.linspace(0, 1, 16)[:, None]
        return (1 - k) ** 2 * hom + 2 * (1 - k) * k * (1.55 * codo - .275 * (hom + m)) + k**2 * m  # pasa cerca del codo, sin esquina

    def pierna(lado):
        pie = np.array([x + lado * pies * h, y])
        k = np.linspace(0, 1, 14)[:, None]
        return (1 - k) ** 2 * cad + 2 * (1 - k) * k * ((cad + pie) / 2 + [lado * .035 * h, -.02 * h]) + k**2 * pie
    bi, bd = brazo(mano_i, -1), brazo(mano_d, 1)
    a = np.linspace(math.pi / 2, math.pi / 2 + 2 * math.pi, 40)
    cara = cab + r * np.column_stack([np.cos(a), np.sin(a)])
    if desde == "mano":
        t = une(bd[::-1], [hom, cue], cara, [cue, hom], bi, bi[::-1], [hom, cad], pierna(-1), pierna(-1)[::-1], pierna(1))
    else:
        t = une(pierna(-1)[::-1], [cad, hom], bi, bi[::-1], [hom, cue], cara, [cue, hom], bd, bd[::-1], [hom, cad], pierna(1))
    return Muneco(remuestrea(t, 6), cab, r, cara)


def gestos(cab, r, boca=0.0, mira=0.0, parpado=1.0):
    """Los ojos y la boca de un `muneco`: tres trazos. `boca` 0 cerrada, 1 abierta; `mira` -1 a la izquierda, 1 a la derecha."""
    x, y = cab
    dx = .16 * r * mira
    ojo = lambda k: remuestrea([(x + dx + k * .3 * r, y - .16 * r - .13 * r * parpado), (x + dx + k * .3 * r, y - .16 * r + .13 * r * parpado)], 2)
    a = np.linspace(math.pi, 3 * math.pi, 30)
    w, h = .24 * r, .025 * r + .2 * r * boca
    sube = .1 * r * (1 - .6 * boca) * np.cos(a) ** 2  # las comisuras hacia arriba, sobre todo callado
    return [ojo(-1), ojo(1), np.column_stack([x + dx + w * np.cos(a), y + .4 * r + h * np.sin(a) - sube])]


def pin(x, y, h, semilla=9) -> np.ndarray:
    """El marcador de un mapa con la punta en (x, y), y su círculo dentro."""
    r = 0.33 * h
    cy = y - h + r
    a = np.linspace(math.pi * 0.86, math.pi * 2.14, 34)
    globo = [(x + r * math.cos(t), cy + r * math.sin(t)) for t in a]
    b = np.linspace(math.pi * 0.5, math.pi * 2.6, 24)
    ojo = [(x + r * .4 * math.cos(t), cy + r * .4 * math.sin(t)) for t in b]
    return tiembla(une(curva([(x, y), (x - r * .55, y - h * .36), globo[0]], 8), globo, curva([globo[-1], (x + r * .55, y - h * .36), (x, y)], 8), curva([(x, y), (x + 4, y - h * .3), ojo[0]], 6), ojo), 1.5, 60, semilla)


def reloj(x, y, r, semilla=10) -> np.ndarray:
    """La esfera; las agujas van aparte (`agujas`), que giran."""
    return anillo(x, y, r, r, 1.04, -math.pi / 2, semilla, 1.8, 0.01)


def agujas(x, y, r, v=0.0) -> np.ndarray:
    a, b = -math.pi / 2 + v * 2 * math.pi, -math.pi / 2 + 1.05 + v * 2 * math.pi / 6
    return remuestrea([(x + .72 * r * math.cos(a), y + .72 * r * math.sin(a)), (x, y), (x + .46 * r * math.cos(b), y + .46 * r * math.sin(b))], 4)


def lupa(x, y, r, semilla=11) -> np.ndarray:
    """La lupa con el centro del cristal en (x, y); acaba en el mango."""
    a0 = math.pi / 4
    c = math.cos(a0)
    return une(anillo(x, y, r, r, 1.0, a0, semilla, 2.0, 0.0), tiembla([(x + r * c, y + r * c), (x + r * 2.05 * c, y + r * 2.05 * c), (x + r * 2.1 * c + 9, y + r * 2.0 * c), (x + r * 1.1 * c + 9, y + r * 1.0 * c)], 1.5, 60, semilla + 1))


def bocadillo(x, y, w, h, lineas=2, semilla=12) -> np.ndarray:
    """Un mensaje con su pico abajo a la izquierda y sus renglones dentro (la mano entra por el lado izquierdo)."""
    r = 46
    arco = lambda cx, cy, a0: [(cx + r * math.cos(a), cy + r * math.sin(a)) for a in np.linspace(a0, a0 + math.pi / 2, 9)]
    y1 = y + h / (lineas + 1)
    fuera = une([(x, y1)], arco(x + r, y + r, math.pi), arco(x + w - r, y + r, -math.pi / 2), arco(x + w - r, y + h - r, 0),
                [(x + w * .36, y + h), (x + w * .15, y + h * 1.28), (x + w * .2, y + h), (x + r, y + h)], arco(x + r, y + h - r, math.pi / 2)[1:], [(x, y1)])
    ren = []
    for i in range(lineas):
        yy = y + h * (i + 1) / (lineas + 1)
        xx = np.linspace(x + w * .14, x + w * (.84 if i < lineas - 1 or i % 2 else .6), 44)
        if i % 2:
            xx = xx[::-1]
        ren.append(np.column_stack([xx, yy + 8 * np.sin((xx - x) / 17)]))
    return une(tiembla(fuera, 1.8, 80, semilla), curva(np.vstack(ren)[::2], 4))


def engranaje(x, y, r, dientes=9, giro=0.0, semilla=13, ojo=.36) -> np.ndarray:
    p = []
    for i in range(dientes + 1):
        a = giro + i * 2 * math.pi / dientes
        q = 2 * math.pi / dientes
        for k, rr in ((0, .8), (.2, 1.0), (.48, 1.0), (.66, .8), (.9, .8)):
            if i == dientes and k > 0:
                break
            p.append((x + r * rr * math.cos(a + k * q), y + r * rr * math.sin(a + k * q)))
    d = np.linspace(giro, giro + 2.15 * math.pi, 26)
    if not ojo:
        return remuestrea(p, 5)
    return une(remuestrea(p, 5), [(x + r * ojo * math.cos(t), y + r * ojo * math.sin(t)) for t in d])


def grafica(x, y, w, h, barras=(.3, .5, .72, 1.0), semilla=14) -> np.ndarray:
    """Barras que suben, de una vez, y la flecha que las remonta de vuelta."""
    n = len(barras)
    bw = w / (n * 1.45)
    p = [(x, y + h)]
    for i, b in enumerate(barras):
        bx = x + i * w / n
        p += [(bx, y + h), (bx, y + h * (1 - b * .8)), (bx + bw, y + h * (1 - b * .8)), (bx + bw, y + h)]
    p.append((x + w, y + h))
    return tiembla(p, 1.6, 70, semilla)


def play(x, y, w, h, semilla=15) -> np.ndarray:
    m = marco(x, y, w, h, 16, 1, 0, "izquierda", semilla, 1.2)[:-3]
    cx, cy, r = x + w / 2, y + h / 2, w * .24
    return une(m, [(x, cy), (cx - r * .8, cy), (cx - r * .8, cy - r), (cx + r, cy), (cx - r * .8, cy + r), (cx - r * .8, cy - 4)])


def flecha(p0, p1, comba=0.2, punta=34, semilla=16) -> np.ndarray:
    a, b = np.array(p0, float), np.array(p1, float)
    n = np.array([-(b - a)[1], (b - a)[0]]) * comba
    c = curva([a, (a + b) / 2 + n, b])
    d = c[-1] - c[-6]
    ang = math.atan2(d[1], d[0])
    q = lambda s: b + punta * np.array([math.cos(ang + math.pi + s), math.sin(ang + math.pi + s)])
    return une(tiembla(c, 2, 80, semilla), [q(.5), b, q(-.5)])


def contorno(mate: np.ndarray, m: np.ndarray | None = None, liso: int = 9, desde_y: float | None = None) -> np.ndarray:
    """El perfil de una persona a partir de su silueta (0-255): entra por abajo a la izquierda, sube por la cabeza y sale por la derecha."""
    H, W = mate.shape
    b = (cv2.GaussianBlur(mate, (0, 0), 2) > 127).astype(np.uint8)
    lim = int(H if desde_y is None else desde_y * H)
    c = max(cv2.findContours(b[:lim], cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0], key=cv2.contourArea)[:, 0, :].astype(float)
    dentro = (c[:, 0] > 2) & (c[:, 0] < W - 3) & (c[:, 1] < lim - 3)
    # el tramo más largo que no toca el borde de la imagen es el perfil
    idx = np.flatnonzero(~dentro)
    if len(idx):
        c, dentro = np.roll(c, -idx[0], 0), np.roll(dentro, -idx[0])
    mejor, ini = (0, 0), None
    for i, d in enumerate(np.append(dentro, False)):
        if d and ini is None:
            ini = i
        if not d and ini is not None:
            if i - ini > mejor[1] - mejor[0]:
                mejor = (ini, i)
            ini = None
    q = c[mejor[0]: mejor[1]]
    if q[0, 0] > q[-1, 0]:
        q = q[::-1]
    k = np.ones(liso) / liso
    q = np.column_stack([np.convolve(np.pad(q[:, e], liso // 2, "edge"), k, "valid") for e in (0, 1)])
    if m is not None:
        q = q @ m[:, :2].T + m[:, 2]
    return remuestrea(q, 6)


# ── cifras, letras y signos a mano (para los trazos sueltos) ────────────────────────────────────────────────────────────────
# Caja de alto 1; cada signo es (ancho, [trazos]); cada trazo, una lista de tramos curvos que se unen en esquina.
_S = {
    "0": (.64, [[[(.36, .0), (.12, .16), (.03, .52), (.14, .9), (.34, 1.0), (.55, .84), (.61, .46), (.5, .1), (.3, -.01), (.2, .06)]]]),
    "1": (.42, [[[(.04, .27), (.2, .15), (.31, .0)], [(.31, .0), (.3, .5), (.31, 1.0)]]]),
    "2": (.66, [[[(.06, .26), (.16, .06), (.38, -.01), (.58, .12), (.56, .36), (.34, .66), (.03, .97)], [(.03, .97), (.3, .94), (.64, .97)]]]),
    "3": (.62, [[[(.07, .1), (.3, -.01), (.52, .1), (.5, .33), (.22, .46)], [(.22, .46), (.52, .55), (.58, .78), (.36, 1.0), (.04, .9)]]]),
    "4": (.7, [[[(.4, .0), (.2, .36), (.03, .66)], [(.03, .66), (.36, .64), (.68, .65)]], [[(.5, .34), (.48, .7), (.49, 1.02)]]]),
    "5": (.62, [[[(.56, .01), (.36, .02), (.14, .03)], [(.14, .03), (.12, .22), (.1, .43)], [(.1, .43), (.34, .35), (.56, .5), (.57, .77), (.34, 1.0), (.03, .9)]]]),
    "6": (.62, [[[(.5, .02), (.2, .26), (.04, .66), (.16, .95), (.42, .98), (.57, .76), (.42, .52), (.18, .56), (.06, .74)]]]),
    "7": (.64, [[[(.03, .05), (.3, .03), (.61, .02)], [(.61, .02), (.4, .46), (.24, 1.0)]]]),
    "8": (.62, [[[(.52, .14), (.3, -.01), (.1, .16), (.24, .42), (.5, .62), (.5, .9), (.28, 1.0), (.07, .86), (.14, .6), (.42, .38), (.53, .14)]]]),
    "9": (.6, [[[(.54, .22), (.32, -.01), (.07, .16), (.1, .42), (.34, .5), (.54, .22)], [(.54, .22), (.5, .64), (.36, 1.0)]]]),
    "€": (.74, [[[(.7, .15), (.48, .0), (.24, .12), (.13, .5), (.25, .88), (.5, 1.0), (.72, .86)]], [[(.0, .39), (.28, .37), (.56, .37)]], [[(.01, .6), (.26, .58), (.5, .58)]]]),
    "$": (.62, [[[(.55, .2), (.34, .08), (.1, .2), (.16, .42), (.46, .56), (.54, .78), (.3, .93), (.05, .82)]], [[(.32, -.06), (.3, .5), (.3, 1.07)]]]),
    ".": (.2, [[[(.08, .96), (.11, .99), (.07, 1.0)]]]),
    "+": (.6, [[[(.04, .55), (.3, .54), (.56, .55)]], [[(.3, .28), (.3, .56), (.3, .82)]]]),
    "×": (.56, [[[(.06, .34), (.28, .57), (.5, .82)]], [[(.5, .34), (.26, .58), (.05, .82)]]]),
    "%": (.8, [[[(.24, .06), (.07, .2), (.2, .4), (.35, .22), (.22, .06)]], [[(.68, .02), (.4, .5), (.12, 1.0)]], [[(.6, .6), (.44, .76), (.57, .97), (.72, .78), (.58, .6)]]]),
    "I": (.4, [[[(.2, .0), (.21, .5), (.2, 1.0)]], [[(.02, .02), (.2, .0), (.39, .015)]], [[(.01, 1.0), (.2, .985), (.4, 1.0)]]]),
    "A": (.76, [[[(.02, 1.0), (.18, .5), (.36, .0)], [(.36, .0), (.54, .5), (.72, 1.0)]], [[(.13, .66), (.36, .63), (.6, .65)]]]),
    " ": (.32, []),
    # mayúsculas, anchas y de palo redondo como las del titular del reel
    "B": (.66, [[[(.08, .0), (.07, .5), (.08, 1.0)]], [[(.04, .02), (.34, .0), (.55, .12), (.52, .36), (.3, .47), (.1, .48)], [(.1, .48), (.42, .47), (.63, .62), (.58, .9), (.34, 1.0), (.03, .98)]]]),
    "C": (.74, [[[(.7, .17), (.52, .02), (.28, .04), (.08, .28), (.06, .64), (.24, .93), (.5, 1.0), (.72, .86)]]]),
    "D": (.74, [[[(.08, .0), (.07, .5), (.08, 1.0)]], [[(.02, .02), (.36, .02), (.64, .22), (.7, .52), (.58, .84), (.32, .98), (.03, .98)]]]),
    "E": (.62, [[[(.58, .03), (.32, .02), (.07, .03)], [(.07, .03), (.06, .5), (.07, .98)], [(.07, .98), (.34, .97), (.6, .97)]], [[(.08, .49), (.3, .48), (.5, .49)]]]),
    "F": (.6, [[[(.58, .03), (.32, .02), (.07, .03)], [(.07, .03), (.06, .5), (.07, 1.0)]], [[(.08, .5), (.3, .49), (.5, .5)]]]),
    "G": (.78, [[[(.71, .16), (.52, .02), (.28, .04), (.08, .28), (.06, .64), (.24, .93), (.5, 1.0), (.72, .86)], [(.72, .86), (.73, .7), (.72, .56)], [(.72, .56), (.6, .55), (.46, .56)]]]),
    "H": (.72, [[[(.07, .0), (.06, .5), (.07, 1.0)]], [[(.08, .5), (.36, .48), (.65, .5)]], [[(.65, .0), (.66, .5), (.65, 1.0)]]]),
    "J": (.6, [[[(.52, .0), (.53, .4), (.5, .8), (.3, 1.0), (.1, .92), (.03, .74)]]]),
    "K": (.68, [[[(.07, .0), (.06, .5), (.07, 1.0)]], [[(.62, .01), (.36, .3), (.09, .54)], [(.09, .54), (.3, .66), (.65, 1.0)]]]),
    "L": (.58, [[[(.08, .0), (.07, .5), (.07, .97)], [(.07, .97), (.3, .98), (.56, .96)]]]),
    "M": (.92, [[[(.05, 1.0), (.09, .5), (.14, .0)], [(.14, .0), (.3, .34), (.45, .68)], [(.45, .68), (.6, .34), (.77, .0)], [(.77, .0), (.82, .5), (.87, 1.0)]]]),
    "N": (.76, [[[(.07, 1.0), (.06, .5), (.07, .0)], [(.07, .0), (.36, .5), (.68, 1.0)], [(.68, 1.0), (.69, .5), (.68, .0)]]]),
    "Ñ": (.76, [[[(.07, 1.0), (.06, .5), (.07, .0)], [(.07, .0), (.36, .5), (.68, 1.0)], [(.68, 1.0), (.69, .5), (.68, .0)]], [[(.2, -.14), (.32, -.22), (.44, -.14), (.56, -.22)]]]),
    "O": (.84, [[[(.44, .01), (.2, .06), (.05, .32), (.07, .7), (.28, .97), (.56, .98), (.77, .72), (.78, .32), (.62, .06), (.38, .0), (.26, .05)]]]),
    "P": (.64, [[[(.08, .0), (.07, .5), (.08, 1.0)]], [[(.03, .03), (.36, .0), (.59, .15), (.55, .42), (.32, .55), (.09, .56)]]]),
    "Q": (.84, [[[(.44, .01), (.2, .06), (.05, .32), (.07, .7), (.28, .97), (.56, .98), (.77, .72), (.78, .32), (.62, .06), (.38, .0), (.26, .05)]], [[(.52, .74), (.66, .9), (.8, 1.06)]]]),
    "R": (.68, [[[(.08, .0), (.07, .5), (.08, 1.0)]], [[(.03, .03), (.36, .0), (.59, .14), (.55, .4), (.32, .52), (.1, .53)], [(.1, .53), (.34, .72), (.65, 1.0)]]]),
    "S": (.64, [[[(.57, .16), (.42, .02), (.2, .03), (.07, .2), (.16, .42), (.42, .55), (.58, .74), (.48, .94), (.24, 1.0), (.04, .86)]]]),
    "T": (.7, [[[(.02, .03), (.34, .01), (.68, .03)]], [[(.35, .02), (.35, .5), (.34, 1.0)]]]),
    "U": (.74, [[[(.07, .0), (.06, .4), (.09, .78), (.3, 1.0), (.52, .96), (.67, .74), (.68, .4), (.67, .0)]]]),
    "V": (.74, [[[(.03, .0), (.18, .5), (.37, 1.0)], [(.37, 1.0), (.55, .5), (.71, .0)]]]),
    "W": (1.04, [[[(.03, .0), (.14, .5), (.27, 1.0)], [(.27, 1.0), (.4, .6), (.52, .2)], [(.52, .2), (.64, .6), (.76, 1.0)], [(.76, 1.0), (.9, .5), (1.01, .0)]]]),
    "X": (.7, [[[(.04, .0), (.34, .48), (.66, 1.0)]], [[(.64, .0), (.36, .48), (.04, 1.0)]]]),
    "Y": (.7, [[[(.04, .0), (.2, .28), (.35, .52)], [(.35, .52), (.5, .28), (.67, .0)]], [[(.35, .52), (.35, .76), (.34, 1.0)]]]),
    "Z": (.68, [[[(.05, .03), (.34, .02), (.63, .03)], [(.63, .03), (.34, .5), (.04, .97)], [(.04, .97), (.34, .97), (.66, .96)]]]),
    "?": (.54, [[[(.04, .2), (.18, .02), (.4, .02), (.51, .2), (.42, .42), (.27, .54), (.26, .72)]], [[(.25, .96), (.29, .99), (.25, 1.0)]]]),
    "¿": (.54, [[[(.28, .26), (.27, .44), (.12, .56), (.03, .78), (.14, .97), (.36, .98), (.5, .8)]], [[(.27, -.01), (.31, .02), (.27, .03)]]]),
    "!": (.2, [[[(.1, .0), (.1, .36), (.09, .7)]], [[(.08, .96), (.12, .99), (.08, 1.0)]]]),
    "/": (.46, [[[(.42, -.02), (.24, .5), (.04, 1.04)]]]),
    "-": (.42, [[[(.04, .53), (.2, .52), (.38, .53)]]]),
    "=": (.56, [[[(.04, .4), (.28, .39), (.52, .4)]], [[(.04, .66), (.28, .65), (.52, .66)]]]),
    ":": (.2, [[[(.08, .36), (.11, .39), (.07, .4)]], [[(.08, .9), (.11, .93), (.07, .94)]]]),
    ",": (.2, [[[(.12, .92), (.12, 1.04), (.03, 1.16)]]]),
}
for _l, _x in (("AÁ", .36), ("EÉ", .32), ("IÍ", .2), ("OÓ", .42), ("UÚ", .36)):  # las tildes
    _S[_l[1]] = (_S[_l[0]][0], _S[_l[0]][1] + [[[(_x - .03, -.11), (_x + .06, -.2), (_x + .15, -.28)]]])


def escribe(texto: str, x: float, y: float, h: float, ancla: str = "centro", aire: float = 0.13, semilla: int = 20, inclina: float = -0.05):
    """Un texto a mano (cifras y mayúsculas, sin tildes), con la caja de arriba en `y` y alto `h`. Devuelve (trazos, cajas de cada signo)."""
    anchos = [_S[c][0] * h + aire * h for c in texto]
    total = sum(anchos) - aire * h
    x0 = x - total / 2 if ancla == "centro" else x
    trazos, cajas, junto = [], [], Grupo()
    for i, c in enumerate(texto):
        sube = (-1) ** i * h * 0.012
        for j, t in enumerate(_S[c][1]):
            q = np.vstack([curva(k) for k in t])
            p = np.column_stack([x0 + (q[:, 0] + inclina * (q[:, 1] - .5)) * h, y + sube + q[:, 1] * h])
            trazos.append(marca(tiembla(p, h * 0.008, h * .4, semilla + 7 * i + j), junto, texto))
        cajas.append((x0, y, _S[c][0] * h, h))
        x0 += anchos[i]
    return Letras(trazos), cajas


# ── pintar ──────────────────────────────────────────────────────────────────────────────────────────────────────────

def pinta(mascara: np.ndarray, p: np.ndarray, grosor: float, afina_ini: bool = True, afina_fin: bool = True, cola: float = 3.2) -> None:
    """Un trazo en una máscara de 8 bits: cuerpo redondo y puntas que adelgazan."""
    if len(p) < 2:
        return
    F = 16
    s = largos(p)
    L = min(cola * grosor, s[-1] * .45)
    a, b = (L if afina_ini else 0), s[-1] - (L if afina_fin else 0)
    medio = p[(s >= a) & (s <= b)]
    if len(medio) > 1:
        cv2.polylines(mascara, [np.round(medio * F).astype(np.int32)], False, 255, max(1, int(round(grosor))), cv2.LINE_AA, 4)
    for hace, u0, u1 in ((afina_ini, 0, a), (afina_fin, s[-1], b)):
        if hace and L > 0:
            for k in np.linspace(0, 1, max(3, int(L / max(1.0, grosor * .16)))):
                u = u0 + (u1 - u0) * k
                r = grosor / 2 * (.36 + .64 * math.sqrt(k))
                c = (int(np.interp(u, s, p[:, 0]) * F), int(np.interp(u, s, p[:, 1]) * F))
                cv2.circle(mascara, c, int(r * F), 255, -1, cv2.LINE_AA, 4)


def corta(p: np.ndarray, u0: float, u1: float) -> np.ndarray:
    """El trozo entre las fracciones u0 y u1 de su largo."""
    if u1 <= u0 or len(p) < 2:
        return p[:0]
    if u0 <= 0 and u1 >= 1:
        return p
    s = largos(p)
    a, b = u0 * s[-1], u1 * s[-1]
    en = lambda v: np.array([[np.interp(v, s, p[:, 0]), np.interp(v, s, p[:, 1])]])
    return np.vstack([en(a), p[(s > a) & (s < b)], en(b)])
