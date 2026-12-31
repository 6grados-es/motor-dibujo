"""Coloca cada cosa dentro de la zona segura de Instagram antes de pintar el vídeo. Lo llama `motor.Video` al montarse: ningún guion tiene que acordarse de la zona.
Todo se mide en el vídeo que sale, ya volteado si la versión va en espejo, que es donde están los botones.

Lo que ya está dentro no se toca, ni un píxel. Lo que se sale (letras a mano, una ventana, un dibujo) se mueve lo justo y, si aun así no cabe, encoge lo justo:
  juntas     lo que se toca se mueve a la vez: la ventana con su marco, su rótulo y lo dibujado encima; las líneas de un titular; el subrayado con su palabra
  sin tapar  no se mete en la cara ni en el subtítulo, no queda detrás del pelo ni pisa lo que ya había. Si arriba no queda sitio, baja (o se aparta) la persona, y con ella lo que va pegado a su cara
  sin él     en una pantalla sin la persona detrás (un muro, una app, un lienzo) no se mueve cada cosa: se encuadra la pantalla entera (`pantalla.py`)
  la cámara  al meterse por una ventana movida se endereza por el camino, así que la pantalla de dentro llega entera a su sitio

`segura.py` comprueba después el resultado. Lo que no haya cabido lo dice `./boli segura`, y con eso `./boli saca` y `./boli exporta` se paran.
Para dejar algo donde lo pone el guion a propósito: `quieto = True` en la ventana o en el trazo, o `coloca=False` en `g.video(…)`.
"""
import copy
import math
import os

import cv2
import numpy as np

import motor as M
import pantalla as PA
import recetas as RE
import segura as Z
import trazo as T
from segura import ESQUINAS, VA, quieta

VER = os.environ.get("BOLI_VER")
AIRE = 34  # a menos de esto, dos cosas van juntas
ROCE = np.array([-16.0, -16, 16, 16])  # el trazo es gordo: a menos de esto de una letra, la toca
PASO = 3  # cada cuántos fotogramas se mira
ESCALAS = (1.0, .97, .94, .91, .88, .85, .82, .79, .76, .73, .7, .67, .64, .61, .58)
INF = 1e5
LEJOS = (-INF, -INF, 1 - INF, 1 - INF)
PELO = 14  # lo que pesa que la cabeza tape algo que va por detrás
QUIETO = (1.0, 0.0, 0.0)  # la persona, donde estaba: zoom, x, y
ZOOMS = (1.0, .94, .88, 1.05, 1.1, 1.15)  # lo que se puede alejar, si a su plano le sobra, para hacer sitio, o acercar, para tener de dónde tirar…
ACERCA = 4  # … y lo que cuesta
MURO = 112  # lo que puede bajar más allá de su plano: arriba se ve la pared en espejo, a la altura de la hora del móvil
# por dónde no se puede pasar cada cosa: arriba, abajo, izquierda, derecha, y desde qué altura mandan los botones y hasta dónde dejan
LEE = (Z.ARRIBA, Z.ABAJO, Z.IZQ, Z.DER, Z.BOTONES, Z.DER_B)
VENTANA = (Z.ARRIBA - 10, Z.ABAJO + 10, Z.VE_X[0] + 4, Z.VE_X[1] - 4, INF, INF)
CUERPO = (-INF, INF, -INF, INF, Z.BOTONES + 40, 906)
CON_EL = (-INF, INF, Z.VE_X[0], Z.VE_X[1], INF, INF)  # una ventana con la persona: que Reels no la corte por los lados
DIBUJO = (174, 1700, Z.VE_X[0], Z.VE_X[1], INF, INF)  # 174: donde empieza la cabecera de Reels
HUECO = 24  # del marco de una ventana a lo escrito fuera de ella: lo que ocupa el trazo
ORLA = 12  # por dentro del borde de una ventana, hasta donde puede ir una línea sin tachar lo que se lee en ella
CABECERA = 236  # hasta donde baja lo escrito en ella
RAYA = (174, 1676, Z.VE_X[0], Z.VE_X[1], INF, INF)  # un subrayado, una flecha: finos, bajo el nombre de la cuenta ya no se ven
BOT = np.array([905.0, Z.BOTONES, M.W, 1830])
MARCO = (80, 1866, Z.VE_X[0] + 12, Z.VE_X[1] - 12, INF, INF)


class Cosa:
    """Algo que se dibuja: un `Suelto`, una figura de la línea o un `Portal`.

    `ve`: {fotograma: su caja en pantalla}. `partes`: {fotograma: sus trozos (n, 4)}; de un dibujo, por dónde pasa el trazo. `C(f)`: dónde está el espacio en el que se dibuja.
    `cuerpo`: {fotograma: la parte derecha de una ventana}, la que puede quedar bajo los botones (el pico de un globo, a la izquierda, no cuenta).
    `lee`: hay que leerlo o verlo (letras, ventanas). `per`: una ventana con la persona. `paso`: solo se ve de pasada: va con los suyos, pero no manda.
    `parte`: es un trozo de un dibujo grande (la rueda de un coche): no se mira sola. `todo`: por dónde pasa entero cuando más grande se ve, y su caja. `foto`: lo escrito dentro de una foto de un muro. `base`: lo que la ha movido su marco (`asienta`).
    `en`: {pantalla: {fotograma: su caja, sus trozos…}}, todas aquellas en las que se ve; `casa`: de cuál es (`aloja`). `cola`: (la persona, los fotogramas) encima de la que sigue un momento lo que era de otra.
    `sobre`: lo que lleva puesto, si es una repisa (`repisas`). `encima`: los fotogramas en que el guion ha puesto el texto encima de su cara o del subtítulo. `sangra`: Reels le corta un lado y así se queda (`sangran`).
    `trazos`: cuáles de los suyos son, si el guion ha pintado de una vez un dibujo y una palabra (un cartel): entonces son dos cosas, la palabra y lo demás, que van siempre juntas.
    `deco`: un marco o un fondo que ocupa la pantalla entera, o algo que la cruza de lado a lado (el agua, un suelo): ni se mira ni junta a los demás.
    """

    def __init__(self, tipo, k, q, lee, per=False, trazos=None):
        self.tipo, self.k, self.q, self.lee, self.per, self.trazos = tipo, k, q, lee, per, trazos
        self.cuerpo, self.casa, self.ve, self.partes, self.finas, self.enteras, self.paso, self.C, self.fija, self.A, self.ref, self.suyo = {}, None, {}, {}, {}, {}, False, None, True, None, None, True
        self.base, self.vistas, self.parte, self.deco, self.sobre, self.foto, self.todo, self.encima, self.sangra, self.en, self.cola = None, {}, False, False, [], False, None, set(), False, {}, None
        self.fotos = {}  # de una ventana con varios huecos, los trozos de cada uno
        self.trazo = {}  # {fotograma: todos sus trozos, las rayas rectas también partidas}: lo que puede tachar el subtítulo

    def __repr__(self):
        return f"{self.tipo}:{self.k}"


def caja(p):
    (x0, y0), (x1, y1) = p.min(0), p.max(0)
    return float(x0), float(y0), float(x1), float(y1)


def trozos(ps, lee, todos=False, finos=False):
    """Las cajas de lo que ocupa: entera si se lee; si es un dibujo, por dónde pasa el trazo (unas catorce, o `todos` los trozos). `finos`: para saber qué cruza, con lo de en medio de las rayas rectas, que son dos o tres puntos."""
    if lee:
        return np.array([caja(np.vstack(ps))])
    o = []
    for p in ps:
        d = np.hypot(*np.diff(p, axis=0).T)
        if finos and len(d) and d.max() > 40:
            l = np.r_[0, d.cumsum()]
            p = np.stack([np.interp(np.linspace(0, l[-1], math.ceil(l[-1] / 10) + 1), l, x) for x in p.T], 1)
        n = max(1, math.ceil(d.sum() / 110))
        o += [caja(q) for q in np.array_split(p, min(n, len(p))) if len(q)]
    if not todos and len(o) > 27:  # repartidos, no uno de cada tantos: en una pila de fichas caería siempre en el mismo lado de cada una
        o = [o[i] for i in np.linspace(0, len(o) - 1, 14).round().astype(int)]
    return gruesa(np.array(o))


def area(p):
    return abs(np.dot(p[:, 0], np.roll(p[:, 1], 1)) - np.dot(p[:, 1], np.roll(p[:, 0], 1))) / 2


def fotos(p):
    """Los trozos del borde de cada hueco de la ventana `p`, si tiene varios (una red de caras): cada foto cuenta por sí sola."""
    b = p.min(0) - 8
    m = np.zeros(np.ceil((p.max(0) + 8 - b) / 4).astype(int)[::-1], np.uint8)
    m = cv2.morphologyEx(cv2.fillPoly(m, [((p - b) / 4).round().astype(np.int32)], 1), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))  # sin el hilo por el que pasa de uno a otro
    o = [q[:, 0] * 4.0 + b for q in cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0] if min(np.ptp(q[:, 0], axis=0)) > 12]
    return [trozos([q], False) for q in o] if len(o) > 1 else []


def voltea(b):
    """Una caja de la composición, donde acaba en el vídeo: con espejo, en el otro lado. Todo se mide en el vídeo, que es donde están los botones."""
    return (M.W - b[2], b[1], M.W - b[0], b[3]) if RE.ESPEJO else tuple(b)


def hogar(v, esp, cur, t):
    if esp == "pantalla":
        return cur
    lado, n = esp.split(":")
    if lado == "fuera" and v.pp[n].dentro == cur and v.pp[n].p(t) > .98 and np.abs(v.pp[n].cam(t) - M.I3).max() < 1e-3:  # el cartel del final: ya está puesto encima de él antes de que su plano se haga pequeño
        return cur
    if lado in ("en", "lienzo"):  # dibujado en la pantalla de al lado (la negra de debajo), pero en el trozo que asoma en esta: un tique que luego se cae a ella
        return cur if n != cur and n in v.sitios and cur in v.sitios else n
    return v.pp[n].fuera if lado == "fuera" else v.pp[n].dentro


def espacio(v, c):
    """(dónde está en cada fotograma el espacio en el que se dibuja, si es fijo en la pantalla)."""
    if c.tipo == "por":
        p = c.q
    elif c.tipo in ("vel", "cri"):
        p = None
    else:
        lado, _, n = c.q.esp.partition(":")
        if lado in ("en", "lienzo") and n != c.casa:  # el de la pantalla de al lado
            return (lambda f: v.lugar(n, f / M.FPS) @ (v.esc[n].cam(f / M.FPS) if lado == "lienzo" else M.I3)), False
        if lado == "lienzo":
            return (lambda f: v.esc[n].cam(f / M.FPS)), False
        if lado in ("dentro", "tira"):
            return (lambda f: v.tr(c.q.esp, f / M.FPS)), True
        p = v.pp[n] if lado == "fuera" else None
    if p is not None and p.pega is not None and not p.viaja:
        return (lambda f: v.esc[p.fuera].cam(f / M.FPS) @ np.linalg.inv(p.pega)), False
    return (lambda f: M.I3), True


def en_video(v, c, x):
    """Los trazos de una cosa en el segundo `x`, donde se ven en el vídeo."""
    q = c.q
    if c.tipo == "fig":
        o = [v.lin.fig(c.k, x)]
    elif c.tipo == "por":
        o = [M.aplica(v.pegado(q, x), v.hueco(q, x))]
    elif c.tipo == "cri":
        o = [M.aplica(v.tr(f"en:{q.de}", x, q), q.borde(x))]
    elif c.tipo == "vel":
        z = q.q if isinstance(q, M.Velo) else M.redondeado(*q.c, q.r)
        o = [M.aplica(v.tr(q.esp, x, q), np.asarray(z(x) if callable(z) else z, float))]
    else:
        m = v.tr(q.esp, x, q)
        m = m @ q.mov(x) if q.mov else m
        o = [M.aplica(m, p) for k, p in enumerate(q.puntos(x)) if len(p) and (c.trazos is None or k in c.trazos)]
    return [M.espejo(p) for p in Z.a_la_vista([p for p in o if len(p)])]


def aloja(v, c):
    """De qué pantalla es una cosa que se ve en varias (`en`), y qué fotogramas suyos cuentan. Con la persona delante manda la suya: allí se coloca y así se queda. Pero si es de otra
    (el reparto pintado en el panel negro) y encima de él solo sigue un momento, hasta que la cámara acaba de volver, es de la otra: colocarla para él la separaría de sus fotos."""
    suyos = [n for n in c.en if isinstance(v.esc[n], M.Persona)]
    el = max(suyos, key=lambda n: len(c.en[n]), default=None)  # con dos planos suyos, en el que más se ve
    donde = lambda n: np.median([b for b, *_ in c.en[n].values()], 0)
    igual = {n for n in suyos if np.abs(donde(n) - donde(el)).max() < 40}  # y los otros, si allí sigue en el mismo sitio; lo que solo asoma por el borde antes de llegar, no cuenta
    antes = sum(len(c.en[n]) for n in list(c.en)[:list(c.en).index(el)] if n not in suyos) if el else 0
    if 2 * len(c.en.get(el, ())) < antes and len(c.en[el]) * PASO / M.FPS < .5:
        c.cola = el, sorted(c.en[el])
        el = None
    n = list(c.en)
    for n in [*(x for x in n[:n.index(el)] if x not in suyos), *(x for x in suyos if x != el and x in igual), el] if el else n:
        q = c.en[n]
        if c.cola and n == c.cola[0]:
            continue
        for f, (b, partes, finas, todo, trazo, cuerpo) in q.items():
            if c.todo is None or (b[2] - b[0]) * (b[3] - b[1]) > 1.05 * (c.todo[1][2] - c.todo[1][0]) * (c.todo[1][3] - c.todo[1][1]):
                c.todo = todo, b
            c.casa, c.ve[f], c.partes[f], c.finas[f], c.enteras[f], c.trazo[f] = n, b, partes, finas, todo, trazo
            if cuerpo:
                c.cuerpo[f] = cuerpo
    c.ve, c.partes, c.finas, c.enteras, c.trazo = (dict(sorted(q.items())) for q in (c.ve, c.partes, c.finas, c.enteras, c.trazo))


def cosas(v):
    """Todo lo que se dibuja, con dónde está en cada fotograma en que se ve quieto."""
    o = []
    for k, s in enumerate(v.sue):
        q = {x: {i for i, y in enumerate(s.lee) if y == x} for x in set(s.lee)}  # un cartel pintado de una vez: por un lado lo que pone y por otro su caja
        o += [Cosa("sue", k, s, x, trazos=i if len(q) > 1 else None) for x, i in sorted(q.items())]
    o += [Cosa("fig", k, F, False) for k, F in enumerate(v.lin.f)]
    o += [Cosa("por", p.n, p, True, isinstance(v.esc[p.dentro], M.Persona)) for p in v.por]
    o += [Cosa("vel", k, q, False) for k, q in enumerate(v.velos + v.pan)] + [Cosa("cri", k, q, False) for k, q in enumerate(v.cris)]
    fin = [min(F.borra[0] if F.borra else 9e9, F.hasta if F.hasta is not None and F.recoge else 9e9, v.lin.q[k + 1] if k + 1 < len(v.lin.f) else 9e9) for k, F in enumerate(v.lin.f)]  # hasta cuándo se ve entera cada figura; desde que va por la mitad ya se ve lo que es
    fs = range(v.corrido % PASO, round(v.dura * M.FPS), PASO)
    donde = {f: (quieta(v, f / M.FPS), v.vista(f / M.FPS)[0]) for f in fs}

    def apunta(c, f, cur, suelto=False):
        ps = en_video(v, c, f / M.FPS)
        if not ps:
            return
        b = caja(np.vstack(ps))
        hueca = c.tipo == "por" and area(ps[0]) < .55 * (b[2] - b[0]) * (b[3] - b[1])  # una ventana con forma de corro: lo que ocupa es su borde
        if b[2] < 0 or b[0] > M.W or b[3] < 0 or b[1] > M.H or c.tipo == "por" and Z.llena(*b) and not hueca:
            return
        if (c.tipo == "por" or c.tipo == "sue" and c.q.mov) and not suelto and (luego := en_video(v, c, (f + 1) / M.FPS)) and np.abs(np.subtract(caja(np.vstack(luego)), b)).max() > VA:
            return
        if c.tipo == "por" and (q := fotos(ps[0])):
            c.fotos[f] = q
        c.en.setdefault(cur, {})[f] = b, trozos(ps, c.lee and not hueca), trozos(ps, c.lee and not hueca, finos=True), trozos(ps, False, True), None if c.lee else trozos(ps, False, True, True), caja(ps[0][ps[0][:, 0] >= b[2] - .4 * (b[2] - b[0])]) if c.tipo == "por" else None
    for f, (cur, vista) in donde.items():
        t = f / M.FPS
        if cur is None:
            continue
        for c in o:
            q = c.q
            if c.tipo == "sue":
                u0, u1 = q.tramo(t)
                bien = u1 >= .95 and u0 <= .05 and (not q.recorte or v.pp[q.recorte].p(t) > .97) and hogar(v, q.esp, cur, t) == cur
            elif c.tipo == "fig":
                bien = (q.a + q.b) / 2 <= t < fin[c.k] and hogar(v, q.esp, cur, t) == cur
            elif c.tipo == "cri":
                bien = q.a <= t < q.b and q.de == cur
            elif c.tipo == "vel":
                bien = (q.op(t) > .02 if isinstance(q, M.Velo) else q.a <= t < q.b) and hogar(v, q.esp, cur, t) == cur
            else:
                bien = q.fuera == cur and q.se_ve(t) and q.p(t) <= .02 and q.escala(t) >= .98
            if bien:
                apunta(c, f, cur)
    for c in o:  # lo que nunca llega a verse entero y quieto (un anillo que se recoge según se cierra, una ventana que no para) también tiene que ir con los suyos
        if not c.en and c.tipo in ("sue", "fig", "por"):
            a, b = (0, v.dura) if c.tipo == "por" else (c.q.a, max(c.q.b, min(fin[c.k], c.q.b + .3))) if c.tipo == "fig" else (c.q.a, c.q.a + c.q.dur + .3)
            for f, (cur, vista) in donde.items():
                if a - .1 <= f / M.FPS <= b + .1 and (c.q.fuera == vista and c.q.se_ve(f / M.FPS) and c.q.p(f / M.FPS) <= .02 if c.tipo == "por" else hogar(v, c.q.esp, vista, f / M.FPS) == vista):
                    apunta(c, f, vista, True)
            c.paso = True
    o = [c for c in o if c.en]
    for c in o:
        aloja(v, c)
        c.suyo = isinstance(v.esc[c.casa], M.Persona)  # sobre una app, un muro de fotos o un escenario, lo dibujado es parte de la imagen: ahí se queda
        if c.lee and c.tipo == "sue" and isinstance(v.esc[c.casa], M.Rejilla) and max(b[2] - b[0] for b in c.ve.values()) < 330:
            c.lee, c.foto = False, True  # lo escrito dentro de una foto del muro es de la foto
        c.ve0, c.deco = dict(c.ve), decorado(c)  # `ve0`: como lo puso el guion
        c.tarde, f = 0, max(c.ve0, default=0) + PASO
        while c.lee and c.tipo == "sue" and c.tarde < 2 and donde.get(f, (0,))[0] is None and (u := c.q.tramo(f / M.FPS))[0] <= .05 and u[1] >= .95:  # la cámara ya sale, y sigue escrito
            c.tarde, f = c.tarde + 1, f + PASO
        c.encima = {f for f, b in c.ve.items() if c.lee and c.tipo == "sue" and c.suyo and Z.tapa(v, c.casa, f / M.FPS, b, c.q.detras)}
        C, c.fija = espacio(v, c)
        c.C = (lambda f, C=C: M.VUELTA @ C(f)) if RE.ESPEJO else C
    return o


def decorado(c):
    """¿Es un marco o un fondo de pantalla entera? La línea que baja por un lado y luego rodea una ventana ocupa lo mismo, pero no es un marco: no va por los dos lados."""
    p, (x0, y0, x1, y1) = c.todo
    if x0 < 2 and x1 > M.W - 2:
        return True
    if x1 - x0 <= 900 or y1 - y0 <= 1400:
        return False
    d = .25 * (x1 - x0)
    lado = lambda q: len({int(y // 200) for a, b in q[:, [1, 3]] for y in np.arange(a, b + 1, 50)}) * 200 > .7 * (y1 - y0)
    return c.tipo == "por" or c.lee or lado(p[p[:, 0] < x0 + d]) and lado(p[p[:, 2] > x1 - d])


def en_su_perfil(v, c):
    """¿Es el dibujo `c` el perfil de la persona, calcado de su silueta? Casi todo él va por el borde de ella."""
    P = v.esc[c.casa]
    x0, y0, x1, y1 = c.todo[1]
    if c.tipo not in ("sue", "fig") or c.lee or c.paso or not isinstance(P, M.Persona) or min(x1 - x0, y1 - y0) < 300:
        return False
    for f in sorted({min(c.ve), sorted(c.ve)[len(c.ve) // 2]}):
        i, n = P.donde(f)
        try:
            a = (P.mate(i, n) > 100).astype(np.uint8)
        except OSError:
            return False
        m = P.lleva(i, n) @ np.diag([3.2, 3.2, 1.0])
        lejos = cv2.distanceTransform(1 - cv2.morphologyEx(a, cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8)), cv2.DIST_L2, 5) * m[0, 0]
        p = np.vstack([T.remuestrea(q, 12) if len(q) > 1 else q for q in en_video(v, c, f / M.FPS)])
        p = M.aplica(np.linalg.inv(m), M.espejo(p)).round().astype(int)
        p = p[(p >= 0).all(1) & (p[:, 0] < a.shape[1]) & (p[:, 1] < a.shape[0])]
        if len(p) > 20 and (lejos[p[:, 1], p[:, 0]] < 26).mean() > .7:
            return True
    return False


def orilla(c):
    """¿Una línea que cruza la pantalla de lado a lado (el agua, un suelo)? No se aparta con lo demás: movida o encogida, se le verían las puntas."""
    return c.deco and c.tipo in ("sue", "fig") and c.todo[1][0] < 2 and c.todo[1][2] > M.W - 2


def repisas(cs):
    """Un dibujo que cruza la pantalla de lado a lado pero lleva cosas puestas en él (una escalera con un rótulo en cada peldaño) no es un fondo: va con ellas."""
    for c in cs:
        x0, y0, x1, y1 = next(iter(c.ve.values()))
        marcas = lambda: sum(dibujo(d) and any(se_tocan(c.ve[k], d.ve[l], 0) and d.ve[l][3] - d.ve[l][1] < 160 for k, l in a_la_vez(c, d)) for d in cs if d is not c)
        if c.deco and c.tipo in ("sue", "fig") and x0 < 2 and x1 > M.W - 2 and y1 - y0 < 900 and (y1 - y0 > 120 or marcas() >= 3):  # una raya, solo si lleva sus marcas encima: una línea de tiempo
            c.sobre = [d for d in cs if d is not c and not d.deco and d.tipo == "sue" and any(se_tocan(c.ve[k], d.ve[l], 40) and y0 - 40 < d.ve[l][1] and d.ve[l][3] < y1 + 120 for k, l in a_la_vez(c, d))]
            if sum(d.lee for d in c.sobre) >= 3 or marcas() >= 3:
                c.deco = False
            else:
                c.sobre = []


def limite(c, b):
    """Los límites de una cosa que estaba en la caja `b`, o None si no los tiene. Por donde ya se salía de la pantalla, se salía a propósito."""
    if c.paso or c.tipo in ("vel", "cri"):
        return None
    if c.tipo == "por" and Z.asoma(*b):
        return None
    if c.tipo == "por":
        L = CON_EL if c.per else VENTANA
    elif c.lee:
        L = LEE if b[3] - b[1] >= Z.LETRA else None
    else:
        L = MARCO if c.deco else RAYA if b[3] - b[1] < 60 else DIBUJO
    x, y = (k * (b[2] - b[0]), k * (b[3] - b[1])) if (k := .12 if c.tipo == "por" else .25 if c.lee else 0) else (2, 2)
    if L is None or c.lee and c.tipo == "sue" and c.suyo or not (b[0] < -x or b[2] > M.W + x or b[1] < -y or b[3] > M.H + y):  # un titular encima de él se lee entero: cortado por el borde, es un fallo del guion
        return L
    return -INF if b[1] < -y else L[0], INF if b[3] > M.H + y else L[1], -INF if b[0] < -x else L[2], *((INF, INF, INF) if b[2] > M.W + x else L[3:])


def tapado(c, f):
    """Qué parte de un dibujo queda debajo de la interfaz de Instagram o fuera de lo que enseña. Por donde se sale de la pantalla, se sale a propósito: eso no cuenta."""
    p, L = c.enteras[f], limite(c, c.ve0[f])
    x, y = (p[:, 0] + p[:, 2]) / 2, (p[:, 1] + p[:, 3]) / 2
    return float(((x < L[2]) | (x > L[3]) | (y < Z.ARRIBA) & (L[0] > -INF) | (y > Z.ABAJO) & (L[1] < INF) | (x > 911) & (y > Z.BOTONES) & (L[3] < INF)).mean())


def corta(b):
    """Qué parte de un dibujo que en el vídeo cabe entero le corta Reels por un lado: de cada borde, los 52 píxeles que no enseña."""
    return max(0, Z.VE_X[0] - b[0], b[2] - Z.VE_X[1]) / max(1, b[2] - b[0]) if b[0] > -2 and b[2] < M.W + 2 else 0.0


def fuera(c, f):
    """¿Se sale en `f`, tal como la puso el guion? Con el mismo margen con que avisa `segura.py`. Un dibujo puede asomar bajo la interfaz: se mueve si no se le ve más de la mitad, o si Reels le corta un lado (un vaso sin su borde)."""
    x0, y0, x1, y1 = b = c.ve0[f]
    L = limite(c, b)
    if L is None:
        return False
    if f in c.encima:  # cabe, pero encima de su cara o del subtítulo
        return True
    if c.tipo == "por":
        if x0 < L[2] - 10 or x1 > L[3] + 10:
            return True
        return not c.per and (y0 < L[0] - 30 or c.cuerpo[f][3] > Z.BOTONES + 40 and 911 < x1 <= M.W + 2 or y1 > L[1] + 10)
    if c.lee:
        return y0 < L[0] - 8 or y1 > L[1] + 8 or x0 < L[2] - 8 or x1 > (min(L[3], L[5]) if y1 > L[4] else L[3]) + 8
    if c.deco:
        return x0 < L[2] - 22 or x1 > L[3] + 22
    if not c.suyo:  # la cámara se ha parado a enseñarlo: si está casi entero bajo la cabecera o bajo el nombre de la cuenta, no se ve
        return 120 < max(x1 - x0, y1 - y0) < 700 and x0 > 0 and y0 > 0 and x1 < M.W and y1 < M.H and not Z.ARRIBA <= (y0 + y1) / 2 <= Z.ABAJO and tapado(c, f) > .7
    return not c.parte and (tapado(c, f) > .5 or corta(b) > .1 and not c.sangra)


def sangran(cs, G):
    """Los dibujos que Reels corta por un lado y así se quedan: lo están solo un momento (el marco que sigue a su foto por el muro) o algo de lo suyo se sale del vídeo por ese lado, que es como lo quiso el guion (una pila de cajas)."""
    for idx in G.todos().values():
        for c in (cs[i] for i in idx if cs[i].tipo in ("sue", "fig") and not cs[i].lee):
            m = [f for f, b in c.ve0.items() if corta(b) > .1]
            if not m:
                continue
            izq = np.median([Z.VE_X[0] - c.ve0[f][0] - c.ve0[f][2] + Z.VE_X[1] for f in m]) > 0
            suyos = [cs[i].ve0[f] for i in idx for f in m if f in cs[i].ve0 and not cs[i].deco]
            c.sangra = len(m) < .5 * len(c.ve0) or any(b[0] <= -2 if izq else b[2] >= M.W + 2 for b in suyos)


def perdido(c):
    """¿Un dibujo al que casi no se le ve en más de medio segundo (la excavadora debajo del nombre de la cuenta, la línea por donde Reels no enseña)? Entonces no es que asome: cuenta como lo que se lee."""
    m = malas(c)
    return len(m) * PASO / M.FPS >= .6 and c.tipo in ("sue", "fig") and not c.lee and float(np.median([tapado(c, f) for f in m])) > .7


def malas(c):
    """Los fotogramas en que se sale, si son bastantes para verlo."""
    m = [f for f in c.ve0 if fuera(c, f)]
    if m and c.lee and c.tipo == "sue" and max(m) == max(c.ve0) and min(m) / M.FPS < c.q.a + c.q.dur + .1 and len(m) + c.tarde >= 3:  # mal puesta desde que aparece y la cámara arranca enseguida: `segura` también la cuenta
        return m
    return m if len(m) * PASO / M.FPS >= (.19 if c.tipo == "sue" and c.lee else .35 if c.tipo == "por" else .3) else []


# ── qué va con qué ──────────────────────────────────────────────────────────────────────────────────────────────────

class Grupos:
    def __init__(self, cs):
        self.p, self.pegados = list(range(len(cs))), []  # pegados: las parejas que no se separan ni para arrimar solo una

    def r(self, i):
        while self.p[i] != i:
            self.p[i] = self.p[self.p[i]]
            i = self.p[i]
        return i

    def une(self, i, j):
        self.p[self.r(j)] = self.r(i)

    def separa(self, idx, fuera):
        """Saca de su grupo `idx` a las cosas `fuera`."""
        for q in ([i for i in idx if i not in fuera], fuera):
            for i in q:
                self.p[i] = q[0]

    def todos(self):
        o = {}
        for i in range(len(self.p)):
            o.setdefault(self.r(i), []).append(i)
        return o


def se_tocan(a, b, aire):
    return a[0] < b[2] + aire and b[0] < a[2] + aire and a[1] < b[3] + aire and b[1] < a[3] + aire


def fila(p, q, aire):
    """¿Están en el mismo renglón, a menos de `aire` veces lo que mide la más baja?"""
    alto = min(p[3] - p[1], q[3] - q[1])
    return min(p[3], q[3]) - max(p[1], q[1]) > .5 * alto and max(p[0], q[0]) - min(p[2], q[2]) < aire * alto


def a_lo_ancho(p, q):
    """Qué parte de la más estrecha queda encima o debajo de la otra."""
    return (min(p[2], q[2]) - max(p[0], q[0])) / max(1, min(p[2] - p[0], q[2] - q[0]))


def juntos(a, b, p, q):
    """¿Van juntas dos cosas que hay que leer? Las palabras de un renglón, las líneas de un texto, una ventana con lo escrito encima y el rótulo que lleva pegado."""
    if a.deco or b.deco:
        return False
    if "por" not in (a.tipo, b.tipo):
        alto = min(p[3] - p[1], q[3] - q[1])
        return fila(p, q, 1.3) or se_tocan(p, q, AIRE) or a_lo_ancho(p, q) > .3 and max(p[1], q[1]) - min(p[3], q[3]) < (.95 if min(abs(p[0] - q[0]), abs(p[0] + p[2] - q[0] - q[2]) / 2) < 30 else .6) * alto
    if a.tipo == b.tipo:
        return se_tocan(p, q, 0)
    (w, l) = (p, q) if a.tipo == "por" else (q, p)
    suyo = w[0] - AIRE < (l[0] + l[2]) / 2 < w[2] + AIRE and l[2] - l[0] < 1.3 * (w[2] - w[0])
    return se_tocan(w, l, 48 if suyo else 0)


def dibujo(c):
    return c.tipo == "sue" and not (c.lee or c.deco or c.paso)


def trazado(c):
    """Un dibujo, aunque lo haga la propia línea y se vaya con ella."""
    return dibujo(c) or c.tipo == "fig" and not (c.lee or c.deco or c.paso)


def en_serie(p, q):
    """¿Son dos de una serie? Del mismo tamaño y uno al lado del otro, a una rendija: las tarjetas de una pila, las casillas de una fila. Si se mueve una, se mueven todas."""
    w, h = p[2] - p[0], p[3] - p[1]
    if min(w, h) < 40 or abs(q[2] - q[0] - w) > .06 * w + 4 or abs(q[3] - q[1] - h) > .06 * h + 4:
        return False
    x, y = max(p[0], q[0]) - min(p[2], q[2]), max(p[1], q[1]) - min(p[3], q[3])
    return abs(p[0] - q[0]) < 12 and -12 < y < 24 or abs(p[1] - q[1]) < 12 and -12 < x < 24


def en_columna(p, q):
    """¿Es uno del otro? Dos dibujos recogidos de un ancho parecido, uno justo debajo del otro y centrados: la moneda que le cae a un monigote. Lo que le rodea a él (un puesto que se apoya en una ventana) no, ni una raya (el capó de un coche, debajo de sus retrovisores)."""
    p, q = sorted((p, q), key=lambda b: b[1])
    w = p[2] - p[0], q[2] - q[0]
    return all(compacto(np.array([b])) for b in (p, q)) and -12 < q[1] - p[3] < AIRE and abs(p[0] + p[2] - q[0] - q[2]) < 40 and min(w) > max(40, .6 * max(w))


def a_su_altura(p, q):
    """¿Es `q` el nombre de una raya de la escala `p`? Pegado a su lado, por fuera, y a una altura de las suyas: -1 o 1, según el lado, o 0."""
    x, cerca = (q[0] - p[2], p[0] - q[2]), max(48, 1.5 * (q[3] - q[1]))
    return int(0 <= x[0] < cerca) - int(0 <= x[1] < cerca) if p[1] - 12 < (q[1] + q[3]) / 2 < p[3] + 12 and p[3] - p[1] > 2.2 * (q[3] - q[1]) else 0


def palabras(l):
    """Las palabras de un renglón, sacadas de las cajas de sus letras: hay otra donde queda un hueco de más de lo que miden de alto."""
    l = l[l[:, 0].argsort()]
    corte = np.flatnonzero(l[1:, 0] - np.maximum.accumulate(l[:, 2])[:-1] > (l[:, 3] - l[:, 1]).max()) + 1
    return [caja(q.reshape(-1, 2)) for q in np.split(l, corte)]


def columnas(P, L):
    """Las columnas del dibujo `P` que tienen justo debajo, centrada, una palabra de `L`: sus centros."""
    x = []
    for w in palabras(L):
        alto, m = w[3] - w[1], (w[0] + w[2]) / 2
        q = P[(P[:, 3] < w[1] + .5 * alto) & (P[:, 3] > w[1] - max(48, 1.5 * alto))]  # su pie
        a, b, antes = m - 12, m + 12, None
        while (a, b) != antes:  # y lo que lo sigue a los lados, de trazo en trazo
            antes, t = (a, b), q[(q[:, 0] < b + 12) & (q[:, 2] > a - 12)]
            a, b = min([a, *t[:, 0]]), max([b, *t[:, 2]])
        if b - a > 40 and abs((a + b) / 2 - m) < max(24, .5 * alto) and b - a < max(2.5 * (w[2] - w[0]), 5 * alto):
            x.append(m)
    return x


def al_pie(p, L):
    """¿Son los renglones `L`, a la misma altura, los nombres de debajo del dibujo `p`? Dos o más, repartidos por él."""
    L = [q for q in L if q[1] - p[3] < max(48, 1.5 * (q[3] - q[1])) and q[1] > p[3] - .5 * (q[3] - q[1]) and p[0] - 24 < (q[0] + q[2]) / 2 < p[2] + 24]
    m = [(q[0] + q[2]) / 2 for q in L]
    return len(L) > 1 and max(m) - min(m) > .4 * (p[2] - p[0])


def renglones(B):
    """Los renglones de una tabla sin rayas: parejas de textos `B` ({cosa: caja}) a la misma altura que repiten sus dos columnas en otro renglón cercano: [(texto, texto)]."""
    medio = lambda i, k: (B[i][k] + B[i][k + 2]) / 2
    alto = lambda i: B[i][3] - B[i][1]
    p = [(i, j) for i in B for j in B if medio(i, 0) < medio(j, 0) and abs(medio(i, 1) - medio(j, 1)) < .25 * min(alto(i), alto(j)) and abs(alto(i) - alto(j)) < .25 * max(alto(i), alto(j)) + 4 and B[j][0] > B[i][2]]
    misma = lambda i, j: min(abs(B[i][0] - B[j][0]), abs(medio(i, 0) - medio(j, 0)), abs(B[i][2] - B[j][2])) < 16
    return [(a, b) for a, b in p if any(x not in (a, b) and y not in (a, b) and misma(a, x) and misma(b, y) and alto(a) < abs(medio(a, 1) - medio(x, 1)) < 3 * max(alto(a), alto(x)) for x, y in p)]


def tiras(B, lee, ventanas=()):
    """Las listas y las filas que hay en las cajas `B` ({cosa: caja}): tres o más del mismo tamaño, alineadas y a la misma distancia: [(0 si van de lado a lado o 1 si van una debajo de otra, [cosas])]. `lee`: las que son letra. `ventanas`: las que son una ventana."""
    o = []
    for e in (0, 1):  # e: el lado por el que avanzan; d: el otro
        d, vistas = 1 - e, set()
        medio, mide = (lambda i, k: (B[i][k] + B[i][k + 2]) / 2), (lambda i, k: B[i][k + 2] - B[i][k])
        casi = lambda a, b, x: abs(a - b) < x * max(a, b) + 4

        def pareja(i, j):
            if (i in lee) != (j in lee) or medio(j, e) <= medio(i, e):
                return False
            alto, hueco = min(mide(i, 1), mide(j, 1)), B[j][e] - B[i][e + 2]
            if i in lee:
                en_linea = casi(mide(i, 1), mide(j, 1), .25) and (min(abs(B[i][0] - B[j][0]), abs(medio(i, 0) - medio(j, 0)), abs(B[i][2] - B[j][2])) < 16 if e else abs(medio(i, 1) - medio(j, 1)) < .25 * alto)
                return en_linea and -.3 * alto < hueco < (1.6 if e else 5) * alto
            iguales = casi(mide(i, 0), mide(j, 0), .08)
            alineadas = iguales and casi(mide(i, 1), mide(j, 1), .08) and abs(medio(i, d) - medio(j, d)) < 14 or not e and iguales and abs(B[i][3] - B[j][3]) < 10  # o las barras de una gráfica: de pie en la misma raya
            return alineadas and min(mide(i, 0), mide(i, 1)) > 16 and -12 < hueco < 1.2 * max(mide(i, e), mide(j, e)) + 60
        for i in sorted(B, key=lambda i: medio(i, e)):
            for j in sorted((j for j in B if pareja(i, j)), key=lambda j: medio(j, e))[:3]:
                q, paso = [i, j], medio(j, e) - medio(i, e)
                if paso < 24 or (i, j) in vistas:
                    continue
                while (k := next((k for k in B if k not in q and pareja(q[-1], k) and abs(medio(k, e) - medio(q[-1], e) - paso) < .2 * paso), None)) is not None:
                    q.append(k)
                if len(q) > 2 or i not in lee and i in ventanas and j in ventanas and casi(mide(i, 1), mide(j, 1), .08) and (not e or B[j][e] - B[i][e + 2] < 90):  # dos fotos iguales, una al lado de la otra, ya son una fila, aunque la persona quede en medio
                    vistas.update(zip(q, q[1:]))
                    o.append((e, q))
    return o


def alinea(cs, G):
    """Lo que el guion ha puesto en orden sigue en orden: los renglones de una lista, una fila de fotos, las columnas de una tabla, cada nombre con su casilla. Se mueve todo a la vez."""
    hay = [i for i, c in enumerate(cs) if c.suyo and c.tipo in ("sue", "por") and not (c.paso or c.deco or c.parte)]
    hilos = [i for i, c in enumerate(cs) if c.suyo and c.tipo in ("sue", "fig") and not (c.lee or c.paso or c.deco or c.parte)
             and any(b[2] > Z.VE_X[0] and b[0] < Z.VE_X[1] for b in c.ve0.values())]  # la que el guion lleva por fuera de lo que enseña Reels no va con nadie
    for f in sorted({sorted(cs[i].ve)[k * (len(cs[i].ve) - 1) // 2] for i in hay for k in (1, 2)}):
        for casa in {cs[i].casa for i in hay}:
            B = {i: cs[i].ve[f] for i in hay if cs[i].casa == casa and f in cs[i].ve and cs[i].ve[f][3] - cs[i].ve[f][1] < GRANDE}
            letra = {i for i in B if cs[i].lee and cs[i].tipo == "sue"}
            for i, j in renglones({i: B[i] for i in letra}):
                G.une(i, j)
                G.pegados.append((i, j))
            L = tiras(B, letra, {i for i in B if cs[i].tipo == "por"})
            for _, q in L:
                for i, j in zip(q, q[1:]):
                    G.une(i, j)
                    G.pegados.append((i, j))
                for r in hilos:  # y la línea que los va uniendo, por larga que sea
                    if f in cs[r].ve and cs[r].casa == casa and sum(any(se_tocan(t, B[i], 40) for t in cs[r].partes[f]) for i in q) > 2:
                        G.une(q[0], r)
                        G.pegados.append((q[0], r))
            for n, (e, p) in enumerate(L):
                for u, q in L[n + 1:]:
                    if u != e or set(p) & set(q):
                        continue
                    m = [[(B[i][e] + B[i][e + 2]) / 2 for i in x] for x in (p, q)]
                    if sum(min(abs(a - b) for b in m[1]) < .2 * abs(m[0][1] - m[0][0]) for a in m[0]) >= max(3, .7 * min(len(p), len(q))):  # una tabla: con sus rayas
                        G.une(p[0], q[0])
                        G.pegados.append((p[0], q[0]))
                        x0, y0, x1, y1 = caja(np.array([B[i] for i in p + q]).reshape(-1, 2))
                        for r in B:
                            if dibujo(cs[r]) and min(B[r][2] - B[r][0], B[r][3] - B[r][1]) < 60 and pisa(gruesa(np.array([B[r]]))[0], np.array((x0 - 90, y0 - 90, x1 + 90, y1 + 90))) > .8:
                                G.une(p[0], r)
                                G.pegados.append((p[0], r))


def roce(a, b):
    """¿Solo coinciden un momento? La línea que se va cuando ya entra lo siguiente no hace que lo siguiente sea de lo de antes."""
    n = len(a.ve.keys() & b.ve.keys())
    return 0 < n * PASO / M.FPS < .35 and n < .35 * min(len(a.ve), len(b.ve))


def acompaña(d, l):
    """¿El dibujo `d` va con el texto `l`? Su subrayado, el icono de su renglón, el que lo tiene de rótulo o la flecha que sale de él."""
    w, h, alto = d[2] - d[0], d[3] - d[1], l[3] - l[1]
    if h < 60 and w > 2.5 * h:
        return a_lo_ancho(d, l) > .6 and w < 1.6 * (l[2] - l[0]) and max(d[1], l[1]) - min(d[3], l[3]) < 1.1 * alto or fila(d, l, 1.0) and max(d[0], l[0]) - min(d[2], l[2]) < 90
    rotulo = max(d[1], l[1]) - min(d[3], l[3]) < .9 * alto and (h < 9 * alto or w < 5 * alto) and abs(d[0] + d[2] - l[0] - l[2]) < .3 * max(w, l[2] - l[0])
    return rotulo or h < 2.2 * alto and fila(d, l, 1.0) and max(d[0], l[0]) - min(d[2], l[2]) < 90


def corona(d, q):
    """¿Está el dibujo `d` puesto justo encima o debajo de la ventana `q`, centrado con ella y más pequeño? La bombilla de una foto."""
    w, h = q[2] - q[0], q[3] - q[1]
    return d[2] - d[0] < .8 * w and d[3] - d[1] < .6 * h and abs(d[0] + d[2] - q[0] - q[2]) < .3 * w and -12 < max(d[1], q[1]) - min(d[3], q[3]) < 60


def a_la_vez(a, b):
    """Los momentos (fotograma de cada una) en que se ven juntas: el primero, el de en medio y el último."""
    if a.casa != b.casa:
        return ()
    f = [k for k in a.ve if k in b.ve]
    if f:
        return tuple((k, k) for k in (f[0], f[len(f) // 2], f[-1]))
    if a.paso or b.paso:
        d, i, j = min((abs(i - j), i, j) for i in (min(a.ve), max(a.ve)) for j in (min(b.ve), max(b.ve)))
        return ((i, j),) if d <= 9 else ()
    return ()


def enmarca(ps, q):
    """¿Los trozos `ps` de un dibujo son el marco de la ventana `q`? La tocan por tres lados: un puesto que se apoya en ella solo la toca por arriba."""
    lados = set()
    for p in ps:
        if se_tocan(p, q, 12):
            x, y = (p[0] + p[2]) / 2, (p[1] + p[3]) / 2
            lados.add(min((abs(y - q[1]), 0), (abs(y - q[3]), 1), (abs(x - q[0]), 2), (abs(x - q[2]), 3))[1])
    return len(lados) > 2


def rodea(ps, q):
    """¿Está la caja `q` dentro del dibujo de trozos `ps`, con él por tres lados al menos? El título de la pantalla de un móvil, lo escrito en un bocadillo."""
    x = (ps[:, 0] < q[2]) & (ps[:, 2] > q[0])
    y = (ps[:, 1] < q[3]) & (ps[:, 3] > q[1])
    d, h = .1 * (q[2] - q[0]), .1 * (q[3] - q[1])
    return sum(k.any() for k in (x & (ps[:, 3] < q[1] + h), x & (ps[:, 1] > q[3] - h), y & (ps[:, 2] < q[0] + d), y & (ps[:, 0] > q[2] - d))) > 2


def bajo(ps, q):
    """¿Pasa el dibujo por debajo del renglón `q`, subrayándolo?"""
    h = q[3] - q[1]
    return sum(max(0, min(p[2], q[2]) - max(p[0], q[0])) for p in ps if p[3] - p[1] < 40 and q[3] - .2 * h < (p[1] + p[3]) / 2 < q[3] + .8 * h) > .6 * (q[2] - q[0]) and not rodea(ps, q)


def cuelga(ps, q):
    """¿Baja el dibujo pegado a un lado de la ventana `q`? El cable de un bocadillo que sale de una foto. Un puesto que se apoya en ella solo la toca por arriba."""
    return any(sum(max(0, min(p[3], q[3]) - max(p[1], q[1])) for p in ps if p[2] - p[0] < 60 and abs((p[0] + p[2]) / 2 - x) < 30) > .5 * (q[3] - q[1]) for x in (q[0], q[2]))


GRANDE = 760  # un dibujo más alto que esto (un coche, un reloj alrededor de él) no es de un texto: el texto está en él


def enlaza(v, cs):
    """Primero, lo que se lee entre sí. Después cada dibujo se va con su texto o con lo que más toca, sin hacer de puente entre dos cosas, salvo que las tenga dentro (una tabla) o las una (una flecha)."""
    G = Grupos(cs)
    juntas = lambda i, j, si: G.r(i) != G.r(j) and any(si(cs[i].ve[k], cs[j].ve[l]) for k, l in a_la_vez(cs[i], cs[j]))
    for i, a in enumerate(cs):
        for j in range(i + 1, len(cs)):
            b = cs[j]
            ga = getattr(a.q, "grupo", None)
            if a.q is b.q or dibujo(a) and dibujo(b) and any(en_serie(a.ve[k], b.ve[l]) or en_columna(a.ve[k], b.ve[l]) for k, l in a_la_vez(a, b)):
                G.une(i, j), G.pegados.append((i, j))
            elif ga is not None and ga is getattr(b.q, "grupo", None) or a.lee and b.lee and juntas(i, j, lambda p, q: juntos(a, b, p, q)):
                G.une(i, j)
    sigue(v, cs, G)
    puentes(cs, G)
    sitio = {id(c): i for i, c in enumerate(cs)}
    for i, c in enumerate(cs):
        for d in c.sobre:
            G.une(i, sitio[id(d)])
    con, sin = {i for i, c in enumerate(cs) if c.lee and not c.paso}, [i for i, c in enumerate(cs) if c.paso or not c.lee]
    grandes = [i for i in sin if cs[i].tipo not in ("vel", "cri") and (b := next(iter(cs[i].ve0.values())))[3] - b[1] > GRANDE and not cs[i].deco]
    for i in list(sin):  # lo que es de un dibujo grande (las ruedas y los faros de un coche) se va con él, no con el texto que toque, salvo su marco o su subrayado. Y el marco de una ventana es de ella. Una línea larga que pasa y se va no es el coche
        if i in grandes or grandes and any(cs[j].tipo == "por" and juntas(i, j, lambda p, q: np.abs(np.subtract(p, q)).max() < 40) for j in con) or grandes and any(cs[j].tipo == "sue" and juntas(i, j, lambda p, q: acompaña(p, q) and p[3] - p[1] < 3 * (q[3] - q[1]) and p[2] - p[0] < 1.8 * (q[2] - q[0])) for j in con):
            continue
        for g in grandes:
            if (max(cs[g].ve) >= max(cs[i].ve) or 2 * len(cs[g].ve.keys() & cs[i].ve.keys()) >= len(cs[i].ve)) and any(se_tocan(p, q, 12) and max(pisa(np.array(q), np.array(p)), a_lo_ancho(p, q) * (q[2] - q[0] < p[2] - p[0])) > .8 for p, q in ((cs[g].ve[k], cs[i].ve[l]) for k, l in a_la_vez(cs[g], cs[i]))):  # aunque ya vayan juntos por otra cosa
                G.une(g, i)
                cs[i].parte = True
                sin.remove(i)
                break
    marcos = {i: j for i, c in enumerate(cs) if dibujo(c) for j, d in enumerate(cs) if d.tipo == "por" and juntas(i, j, lambda p, q: np.abs(np.subtract(p, q)).max() < 60)}  # el marco de una ventana es suyo: ni es una escala ni una gráfica, ni va con el dibujo que tenga al lado
    for i, j in marcos.items():
        if i in sin and j in con:
            G.une(j, i)
            sin.remove(i), con.add(i)
    for i in list(sin):
        b = next(iter(cs[i].ve.values()))
        if cs[i].deco or b[3] - b[1] > GRANDE or cs[i].tipo in ("vel", "cri"):
            continue
        suyos = [j for j in con if cs[j].tipo == "sue" and juntas(i, j, corona if j in marcos else acompaña)]
        dentro = [j for j in con if cs[j].tipo in ("sue", "por") and any(pisa(np.array(cs[j].ve[l]), np.array(cs[i].ve[k])) > .8 for k, l in a_la_vez(cs[i], cs[j]))]
        if (b[3] - b[1] < 60 or b[2] - b[0] < 60) and suyos:  # una flecha también lleva a la caja a la que apunta
            suyos += [j for j in sin if j != i and juntas(i, j, lambda p, q: q[3] - q[1] < GRANDE and not cs[j].deco and se_tocan(p, q, 24))]
        for j in suyos + (dentro if len(dentro) > 1 else []):
            G.une(j, i)
        if suyos or len(dentro) > 1:
            sin.remove(i), con.add(i)
    for i in (i for i, c in enumerate(cs) if not (i in marcos or c.parte)):  # una pila o una barra con dos nombres o más a su lado, uno encima de otro y repartidos por ella, es una escala: sin ellos no dice nada. Un titular que le queda al lado, no
        lados = {}
        for j in con if dibujo(cs[i]) or cs[i].tipo == "fig" and not (cs[i].paso or cs[i].deco) else ():
            if cs[j].tipo == "sue" and cs[j].lee and (x := next((x for k, l in a_la_vez(cs[i], cs[j]) if (x := a_su_altura(cs[i].ve[k], cs[j].ve[l]))), 0)):
                lados.setdefault(x, []).append(j)
        for q in lados.values():
            q.sort(key=lambda j: next(iter(cs[j].ve.values()))[1])
            alto = lambda b: b[3] - b[1]
            if len(q) > 1 and max(cs[j].ve0[max(cs[j].ve0)][3] for j in q) - min(cs[j].ve0[max(cs[j].ve0)][1] for j in q) > .4 * max(alto(b) for b in cs[i].ve0.values()) and all(next(iter(cs[a].ve.values()))[3] < next(iter(cs[b].ve.values()))[1] for a, b in zip(q, q[1:])):
                q += [j for j, c in enumerate(cs) if j != i and j not in q and (dibujo(c) or c.lee and c.tipo == "sue") and juntas(i, j, lambda a, b: pisa(gruesa(np.array([b]))[0], np.array(a)) > .9)]  # y lo que hay dentro de sus ejes
                for j in q:
                    G.une(j, i)
                    G.pegados.append((i, j))
                    if j in sin:
                        sin.remove(j), con.add(j)
                if i in sin:
                    sin.remove(i), con.add(i)
    pies = {}  # y una gráfica: dos columnas o más, cada una con su nombre debajo. Da igual que el guion las pinte de una vez o de una en una
    for i in (i for i, c in enumerate(cs) if trazado(c) and i not in marcos):
        for j in (j for j in con if cs[j].tipo == "sue" and cs[j].lee):
            if x := max((columnas(cs[i].enteras[k], cs[j].enteras[l]) for k, l in a_la_vez(cs[i], cs[j])), key=len, default=()):
                pies[j, i] = x
    graficas = set()
    for j in {j for j, _ in pies}:
        q = [(a, i) for a, i in pies if a == j or any(fila(cs[a].ve[k], cs[j].ve[l], INF) for k, l in a_la_vez(cs[a], cs[j]))]
        x = np.sort(np.hstack([pies[y] for y in q]))
        if (np.diff(x) > 40).any():
            for a, i in q:
                graficas.add(i)
                G.une(a, i), G.une(j, a)
                G.pegados += [(i, a), (j, a)]
                if i in sin:
                    sin.remove(i), con.add(i)
    for i in (i for i, c in enumerate(cs) if trazado(c) and i not in marcos):  # o las columnas pintadas de una vez, aunque no tengan raya por debajo
        q = [j for j in con if cs[j].tipo == "sue" and cs[j].lee and any(j2 != j and cs[j2].tipo == "sue" and cs[j2].lee and any(k in cs[i].ve and l in cs[j2].ve and fila(cs[j].ve[l], cs[j2].ve[l], INF) and al_pie(cs[i].ve[k], [cs[j].ve[l], cs[j2].ve[l]]) for k, l in a_la_vez(cs[i], cs[j])) for j2 in con)]
        q += [j for j in con if (q or i in graficas) and j not in q and cs[j].tipo == "sue" and cs[j].lee and juntas(i, j, lambda a, b: b[2] - b[0] < .5 * (a[2] - a[0]) and a[0] < (b[0] + b[2]) / 2 < a[2] and se_tocan(a, b, 1.1 * (b[3] - b[1])))]  # y las cifras de encima
        for j in q:
            G.une(j, i)
            G.pegados.append((i, j))
            if i in sin:
                sin.remove(i), con.add(i)
    for i in grandes:  # si lo que se sale es el dibujo grande (un móvil que ocupa la pantalla), lo que tiene dentro va con él. Una línea que lo rodea y sigue su camino, no
        for j in [j for j in con if malas(cs[i]) and 2 * len(cs[i].ve.keys() & cs[j].ve.keys()) >= len(cs[j].ve) and juntas(i, j, lambda p, q: pisa(np.array(q), np.array(p)) > .98) and any(rodea(cs[i].enteras[k], cs[j].ve[l]) for k, l in a_la_vez(cs[i], cs[j]))]:
            G.une(i, j)
    rayas = {i for i in sin if any(cs[j].lee and cs[j].tipo == "sue" and any(bajo(cs[i].enteras[k], cs[j].ve[l]) for k, l in a_la_vez(cs[i], cs[j])) for j in con)}  # la línea que subraya un titular y luego sube por el lado de una ventana es del titular
    partes = {i for i, c in enumerate(cs) if c.parte}  # lo que toca una pieza de un dibujo grande va con él
    for i in partes:  # y lo escrito dentro de ella (el letrero de un puesto), también
        for j in [j for j in con if cs[j].tipo == "sue" and cs[j].lee and juntas(i, j, lambda p, q: pisa(np.array(q), np.array(p)) > .9)]:
            G.une(i, j)
    while True:
        nuevo = []
        for i in sin:
            m = (0.0, None)
            for j in sorted(con | {j for j in partes if G.r(i) != G.r(j)}):  # las suyas no cuentan: se quedaría sin su ventana
                de_paso = roce(cs[i], cs[j])
                for k, l in a_la_vez(cs[i], cs[j]):
                    p, q = cs[i].ve[k], cs[j].ve[l]
                    if cs[i].deco or cs[j].deco or not se_tocan(p, q, 12) or de_paso and np.abs(np.subtract(p, q)).max() > 40:
                        continue
                    P, Q = np.array(p), np.array(q)
                    if p[3] - p[1] > GRANDE and pisa(P, Q) < .2 and (cs[j].tipo != "por" or not (enmarca(cs[i].partes[k], q) or i not in rayas and cuelga(cs[i].enteras[k], q))):  # salvo que sea el marco de esa ventana, o salga de ella
                        continue
                    m = max(m, (.01 + max(pisa(P, Q), pisa(Q, P)), j), key=lambda x: x[0])
            if m[1] is not None:
                nuevo.append((i, m[1]))
        for i, j in nuevo:
            G.une(j, i)
            con.add(i), sin.remove(i)
        if not nuevo:
            break
    for i in sin:  # los dibujos sueltos, entre ellos
        for j in sin:
            if i < j and not cs[i].deco and not cs[j].deco and any(se_tocan(cs[i].ve[k], cs[j].ve[l], 12) for k, l in a_la_vez(cs[i], cs[j])):
                G.une(i, j)
    alinea(cs, G)
    return G


def puentes(cs, G):
    """Una flecha que va de una cosa a otra que se lee las lleva juntas: si se mueve una, se mueven las tres."""
    hay = [i for i, c in enumerate(cs) if not c.paso and c.tipo in ("sue", "por")]
    for i, c in enumerate(cs):
        if c.lee or c.paso or c.tipo in ("por", "vel", "cri"):
            continue
        toca = {}
        for j in hay:
            for k, l in a_la_vez(c, cs[j]) if j != i else ():
                p, q = c.ve[k], cs[j].ve[l]
                w, h = p[2] - p[0], p[3] - p[1]
                if 36 <= max(w, h) <= 260 and min(w, h) <= 130 and not cs[j].deco and se_tocan(p, q, 34) and pisa(np.array(p), np.array(q)) < .3:
                    toca[j] = (0 if (p[0] + p[2]) / 2 < (q[0] + q[2]) / 2 else 1) if w >= h else 2 if (p[1] + p[3]) / 2 < (q[1] + q[3]) / 2 else 3
        for j in toca:
            for k in toca:
                if cs[j].lee and {toca[j], toca[k]} in ({0, 1}, {2, 3}):  # una a cada punta
                    G.une(i, j), G.une(i, k)


def sigue(v, cs, G):
    """Lo mismo dibujado dos veces seguidas (en la pantalla y, al irse la persona a una ventana, dentro de ella) es una sola cosa."""
    S = [(i, c) for i, c in enumerate(cs) if c.tipo == "sue"]
    for i, a in S:
        if not a.q.quita:
            continue
        for j, b in S:
            if i != j and abs(b.q.a - a.q.quita[0]) < .07 and len(a.q.tz) == len(b.q.tz) and G.r(i) != G.r(j):
                p, q = a.ve[max(a.ve)], b.ve[min(b.ve)]
                if np.abs(np.subtract(p, q)).max() < 8:
                    G.une(i, j)


# ── dónde cabe ──────────────────────────────────────────────────────────────────────────────────────────────────────

def pisa(B, F):
    """Qué parte de cada caja `B` (…, 4) cae dentro de la caja `F` (…, 4)."""
    w = np.minimum(B[..., 2], F[..., 2]) - np.maximum(B[..., 0], F[..., 0])
    h = np.minimum(B[..., 3], F[..., 3]) - np.maximum(B[..., 1], F[..., 1])
    a = np.maximum(1, (B[..., 2] - B[..., 0]) * (B[..., 3] - B[..., 1]))
    return np.maximum(0, w) * np.maximum(0, h) / a


def tapan(B, F):
    """Cuánto se pisan dos cajas, mirado desde la que sale peor."""
    return np.maximum(pisa(B, F), pisa(F, B))


def gruesa(p):
    """Los trozos de una línea, con algo de alto y de ancho: una raya del todo recta no los tiene, y no pisaría nada."""
    return np.concatenate([p[:, :2], np.maximum(p[:, 2:], p[:, :2] + 2)], 1)


def largo(p):
    """Lo que mide cada trozo de una línea, en trozos de los normales (80 px): una raya recta puede ser uno solo de lado a lado."""
    return (p[:, 2:] - p[:, :2]).max(1) / 80


def compacto(p):
    """¿Es un dibujo recogido (un diploma, una caja) y no una línea que cruza la pantalla? Por sus trozos."""
    a, b = p[:, :2].min(0), p[:, 2:].max(0)
    return max(b - a) < 520 and min(b - a) > 60


def redonda(b, pelo=True):
    """La cabeza es redonda: en su caja, arriba, a los lados no hay nada. En dos cajas: el casco, más estrecho, y el resto."""
    if not pelo:
        return [b]
    x0, y0, x1, y1 = b
    m, h = .14 * (x1 - x0), .25 * (y1 - y0)
    return [np.array([x0 + m, y0, x1 - m, y0 + h]), np.array([x0, y0 + h, x1, y1])]


def encima(p, h):
    """¿Va puesto en la cabeza `h` el dibujo de trozos `p`? Un birrete, unas gafas: casi todo él en ella o a un dedo, y de su tamaño."""
    (w, d), b = (h[2] - h[0], h[3] - h[1]), (*p[:, :2].min(0), *p[:, 2:].max(0))
    x, y = (p[:, 0] + p[:, 2]) / 2, (p[:, 1] + p[:, 3]) / 2
    dentro = ((x > h[0] - .25 * w) & (x < h[2] + .25 * w) & (y > h[1] - .35 * d) & (y < h[3])).mean()
    return dentro > .75 and b[2] - b[0] > .4 * w and pisa(np.array(b), h) > .3


def subraya(p, q):
    """¿Es `p` la raya de un renglón que está en `q`, por debajo o por encima de las letras?"""
    return p[3] - p[1] < 60 and p[2] - p[0] > 4 * (p[3] - p[1]) and min(p[2], q[2]) - max(p[0], q[0]) > .6 * min(p[2] - p[0], q[2] - q[0]) and q[1] < (p[1] + p[3]) / 2 < q[3] + .8 * (q[3] - q[1])


def es_raya(c, d):
    """¿Es el dibujo `c` la raya del texto `d`, aunque luego siga hacia otro sitio?"""
    return d.lee and d.tipo == "sue" and any(subraya(c.ve0[k], d.ve0[l]) or bajo(c.enteras[k], d.ve0[l]) for k, l in a_la_vez(c, d))


def viste(E, G):
    """Lo que él lleva puesto (unos cascos, con su micro) va con su cabeza, no con lo que tenga al lado (el móvil al que le habla): sale de ese grupo, y al moverse la persona se va con ella. A lo demás le estorba como la cabeza."""
    cs, o = E.cs, set()
    toca = lambda i, j: any(se_tocan(cs[i].ve0[k], cs[j].ve0[l], 12) for k, l in a_la_vez(cs[i], cs[j]))
    mide = lambda i: float(np.prod(np.subtract((b := next(iter(cs[i].ve0.values())))[2:], b[:2])))
    for idx in list(G.todos().values()):
        q = [i for i in idx if i in E.puestas]
        otros = [j for j in idx if j not in q]
        q += [j for j in otros if cs[j].tipo in ("sue", "fig") and not (cs[j].paso or cs[j].deco) and any(toca(i, j) and mide(j) < .5 * mide(i) for i in q) and not any(k != j and (cs[k].lee or cs[k].tipo == "por") and (toca(j, k) or es_raya(cs[j], cs[k])) for k in otros)]
        q += [j for j in otros if j not in q and cs[j].lee and cs[j].tipo == "sue" and any(pisa(np.array(cs[j].ve0[l]), np.array(cs[i].ve0[k])) > .9 for i in q for k, l in a_la_vez(cs[i], cs[j]))]  # y lo que pone en ello (una gorra con su nombre)
        if q and not any(malas(cs[i]) for i in q):
            if len(q) < len(idx):
                G.separa(idx, q)
            o.update(q)
    return o


def unicas(q, n, paso=8):
    """Las filas distintas de una lista de cajas."""
    if not len(q):
        return np.zeros((0, n))
    q = np.asarray(q, float).reshape(len(q), -1)
    return q[np.unique(np.round(q / paso), axis=0, return_index=True)[1]]


def unos(fs, n):
    """Hasta `n` fotogramas repartidos, con el primero y el último."""
    return sorted(set(fs[::max(1, len(fs) // n)] + fs[-1:]))


class Sitio:
    """Busca el movimiento más pequeño que mete un grupo en la zona. El movimiento: (escala, dx, dy) alrededor de su centro; y (px, py), lo que además se aparta la persona.

    Se compara siempre con cómo lo puso el guion: lo que ya tapaba algo puede seguir tapándolo igual, pero no más. Menos un texto encima de la cara o del subtítulo: eso se quita.
    Cada fila es (caja, cómo está la cámara respecto al fotograma de referencia: zoom, x, y; y con qué se compara).
    """

    def __init__(self, E, idx, ks=None, sin=()):
        cs, dentro = E.cs, {*idx, *sin}  # `sin`: lo que se va a colocar después de esto: como si no estuviera
        mal = sorted(f for i in idx for f in malas(cs[i])) or sorted(f for i in idx for f in cs[i].ve0)
        self.f0 = mal[len(mal) // 2]
        duras, contra, cara, sub, tacha, cruza, bot, alto, puestas = [], [], {}, [], {}, {}, [], [], []
        casa = {cs[i].casa for i in idx}
        todos = unos(sorted({f for i in idx for f in cs[i].ve0}), 36)
        va = lambda fs: np.array([E.v.sub_y(f / M.FPS) if callable(E.v.sub_y) else E.v.sub_y for f in fs]) * M.H
        ys = [float(np.median(va(mal)))]
        for y in sorted(q := va(todos)):  # si cambia de altura mientras se ve, en todas las que tiene un rato
            if min(abs(y - x) for x in ys) > 24 and (abs(q - y) < 12).mean() > .12:
                ys.append(float(y))
        self.bandas = [(np.array([90, y - 52, 990, y + 52]), np.array([330, y - 34, 750, y + 34])) for y in sorted(ys)]  # donde caen casi todos los subtítulos
        pocos, solo, malo = set(unos(todos, 12)), not any(cs[i].lee for i in idx), {id(cs[i]): malas(cs[i]) for i in idx}
        # hasta dónde llega el subtítulo a cada lado mientras se ve cada dibujo: lo que mide la más larga de las palabras que se dicen
        raya = lambda c, f: not c.lee and any(cs[j].lee and cs[j].tipo == "sue" and f in cs[j].ve0 and (subraya(c.ve0[f], cs[j].ve0[f]) or bajo(c.enteras[f], cs[j].ve0[f])) for j in idx)
        dicho = {i: max((len(w["p"]) for w in E.v.pal or () if w["t"] <= max(cs[i].ve0) / M.FPS and w["f"] > min(cs[i].ve0) / M.FPS), default=12) * .31 * E.v.cuerpo + 24 for i in idx}
        for f in todos:
            otras = [(c.finas[f], c.trozos(f), c.lee) for j, c in enumerate(cs) if j not in dentro and j not in E.viste and f in c.ve0 and c.casa in casa and not c.paso and c.tipo not in ("vel", "cri")]
            hay = f in E.caras and f in pocos and (ks is None or E.de[f] in ks)
            for i, c in ((i, cs[i]) for i in idx if f in cs[i].ve0):
                b, d, L = c.ve0[f], c.vista(f, self.f0), limite(c, c.ve0[f])
                if L and not c.lee and not solo and not c.deco and not malo[id(c)]:  # un dibujo que va con un texto puede seguir asomando como estaba, si se le ve: manda el texto. Ni bajo la cabecera, si no lo estaba, ni por los lados: Reels lo cortaría
                    L = (min(CABECERA, b[1]) if L[0] > 0 else L[0], max(L[1], b[3]), *L[2:])
                if L:
                    duras.append((*b, *d, *L))
                if L is VENTANA:
                    duras.append((*c.cuerpo[f], *d, *CUERPO))
                if c.deco or c.paso or c.lee and not L or c.tipo in ("vel", "cri"):
                    continue
                if c.tipo == "sue" and c.lee:
                    alto.append(b[3] - b[1])
                if c.lee or b[3] - b[1] <= GRANDE:
                    sub.append((*b, *d, 8 if c.lee else 1.5, not c.encima))
                if not c.lee and b[3] - b[1] <= GRANDE:
                    bot.append((*b, *d))
                if not c.lee and f in pocos:
                    q = [(*p, *d, dicho[i]) for p in c.trazo[f]]
                    tacha.setdefault(np.round(np.array(q) / 12).astype(int).tobytes(), q)
                if c.lee:
                    for o0, o, lee in otras:
                        contra += [(*b, *d, *n, *m, lee) for m, n in zip(o0, o)]
                if solo and not c.lee and f in pocos:  # y un dibujo suelto, tampoco con otro (un diploma encima de otro)
                    contra += [(*b, *d, *np.r_[o[:, :2].min(0), o[:, 2:].max(0)], *np.r_[o0[:, :2].min(0), o0[:, 2:].max(0)], 0) for o0, o, lee in otras if not lee and compacto(o0)]
                if not c.lee and (solo or i in E.marcos or i in E.libres) and f in pocos:  # un dibujo suelto, o el marco de una ventana, no se cruza con un texto
                    contra += [(*p, *d, *n, *m, 0) for p in c.finas[f] for o0, o, lee in otras if lee for m, n in zip(o0 + ROCE, o + ROCE)]
                elif not c.lee and f in pocos:  # la línea que sale de un texto: que no tache lo que hay que leer al lado (por el borde sí puede ir)
                    for o0, o, lee in otras:
                        o0, o = (m + [ORLA, ORLA, -ORLA, -ORLA] for m in (o0, o))
                        if lee and (o[:, 2] - o[:, 0] > 40).all() and (o[:, 3] - o[:, 1] > 40).all():
                            q = [(*p, *d, *n) for p in gruesa(c.finas[f]) for n in o]
                            cruza.setdefault(np.round(np.array(q) / 12).astype(int).tobytes(), (q, float(sum((pisa(gruesa(c.finas[f]), m) * largo(c.finas[f])).sum() for m in o0))))
                if hay and c.lee:  # lo que lleva puesto, estorba; y se mueve con él
                    for j in E.viste:
                        if f in cs[j].ve0 and cs[j].casa == c.casa:
                            q = [(*b, *d, *p, *p0, 9, len(cs[j].finas[f]), 1) for p, p0 in zip(E.va(j, f), cs[j].finas[f])]
                            cara.setdefault(np.round(np.array(q) / 12).astype(int).tobytes(), q)
                if hay and i in E.puestas:
                    h0, h = E.caras0[f][4:], E.caras[f][4:]
                    puestas.append((*b, *d, (h[0] + h[2]) / 2, (h[1] + h[3]) / 2, (b[0] + b[2] - h0[0] - h0[2]) / 2, (b[1] + b[3] - h0[1] - h0[3]) / 2))
                if hay:
                    detras = getattr(c.q, "detras", False)
                    for k, w in ((0, 0 if detras else 8), (4, (2 if raya(c, f) else PELO) if detras else 3)):  # la raya de un titular que pasa por detrás de la cabeza se sigue entendiendo: no lo encoge por eso
                        if w:
                            for ps in c.fotos.get(f) or [c.finas[f]]:
                                q = [(*p, *d, *F, *(LEJOS if c.encima else F0), w, len(ps), c.lee) for F, F0 in zip(redonda(E.caras[f][k:k + 4], k), redonda(E.caras0[f][k:k + 4], k)) for p in ps]
                                cara.setdefault(np.round(np.array(q) / 12).astype(int).tobytes(), q)
        for c in (cs[i] for i in idx if cs[i].lee and cs[i].tipo == "sue" and not cs[i].paso):  # mientras se abre el recuadro lo de dentro va más arriba o más abajo: que tampoco pase por el subtítulo
            sub += [(*b, *d, 1, 1) for b, d in E.abriendo(c, self.f0)]
        self.duras, self.contra, self.cara, self.sub = unicas(duras, 13), unicas(contra, 16), np.array([p for q in cara.values() for p in q]).reshape(-1, 18), unicas(sub, 9)
        self.alto, self.puestas = min(alto, default=200), unicas(puestas, 11)
        self.bot, self.encoge = unicas(bot, 7), (2, 20) if any(cs[i].tipo == "por" for i in idx) else (1, 9)
        q = np.vstack([self.duras[:, :4], [[0, 0, M.W, M.H]] if not len(self.duras) else np.zeros((0, 4))])
        self.cen = np.array([(q[:, 0].min() + q[:, 2].max()) / 2, (q[:, 1].min() + q[:, 3].max()) / 2])
        self.b_cara = tapan(self.cara[:, :4], self.cara[:, 11:15])
        self.suma, self.suma_t, self.suma_c = (np.repeat(np.eye(len(d)), [len(q) for q in d.values()], 0) if d else np.zeros((0, 0)) for d in (cara, tacha, {k: q[0] for k, q in cruza.items()}))  # qué trozos son de cada cosa
        if cruza:
            self.suma_c = self.suma_c * largo(np.array([p[:4] for q, _ in cruza.values() for p in q]))[:, None]
        self.cruza, self.b_cruza = np.array([p for q, _ in cruza.values() for p in q]).reshape(-1, 11), np.array([k for _, k in cruza.values()])
        self.tacha = np.array([p for q in tacha.values() for p in q]).reshape(-1, 8)
        x = self.tacha[:, 7:]  # el trazo es gordo: que no roce las letras. Una palabra muy larga, aparte: si no hay cómo librarla, que al menos no tache las demás
        self.roza = [(w * (x[:, 0] > de), np.hstack([540 - np.minimum(a, x), 0 * x + y[1] - 14, 540 + np.minimum(a, x), 0 * x + y[3] + 14])) for _, y in self.bandas for w, de, a in ((2.5, 0, 210), (1.5, 211, 450)) if (x > de).any()]
        self.b_tacha = [pisa(self.tacha[:, :4], q) @ self.suma_t for _, q in self.roza]
        self.peso = np.minimum(1, 3 / np.maximum(1, self.cara[:, 16]))
        self.deja = np.select([(self.cara[:, 15] == PELO) & (self.cara[:, 17] > 0), self.cara[:, 15] == PELO, self.cara[:, 15] == 3], [.02, .06, .08], .015)  # lo que se perdona: rozar el pelo se ve bien
        self.b_sub, self.b_bot = self.pisa_sub(self.sub[:, :4]) * self.sub[:, 8], pisa(self.bot[:, :4], BOT)
        b, o = self.contra[:, :4], self.contra[:, 11:15]
        self.b_contra = tapan(b, o)
        x, y = (np.minimum(b[:, k + 2], o[:, k + 2]) - np.maximum(b[:, k], o[:, k]) for k in (0, 1))  # cuánto comparten a lo ancho y a lo alto
        lee = self.contra[:, 15] > 0
        self.orden = [lee & (x > 0) & (y <= 6) & (b[:, 1] < o[:, 1]), lee & (x > 0) & (y <= 6) & (b[:, 1] > o[:, 1]), lee & (y > 0) & (x <= 6) & (b[:, 0] < o[:, 0]), lee & (y > 0) & (x <= 6) & (b[:, 0] > o[:, 0])]
        self.g = None

    def pisa_sub(self, B):
        """Cuánto se mete en el subtítulo: qué parte de la cosa cae en su franja y qué parte del texto queda debajo de ella. Por separado: lo que estaba en la franja, a un lado de lo que se dice, no se le echa encima."""
        return np.stack([q for banda, texto in self.bandas for q in (pisa(B, banda), pisa(np.broadcast_to(texto, B.shape), B))])

    def mueve(self, B, s, dx, dy):
        """Las cajas de las filas `B` (n, 7…) movidas por cada candidato (m): (m, n, 4)."""
        k = B[:, 4]
        o = []
        for e, d in ((0, dx), (1, dy)):
            c = k * self.cen[e] + B[:, 5 + e]
            o.append(s[:, None, None] * (B[:, [e, e + 2]] - c[:, None])[None] + c[None, :, None] + (k[None] * d[:, None])[..., None])
        return np.stack([o[0][..., 0], o[1][..., 0], o[0][..., 1], o[1][..., 1]], -1)

    def sale(self, s, dx, dy):
        """Cuántos píxeles se sale el peor borde con cada candidato."""
        if not len(self.duras):
            return np.zeros(len(s))
        b, L = self.mueve(self.duras, s, dx, dy), self.duras[:, 7:].T
        tope = np.where(b[..., 3] > L[4], np.minimum(L[5], L[3]), L[3])
        return np.maximum(0, np.maximum.reduce([L[0] - b[..., 1], b[..., 3] - L[1], L[2] - b[..., 0], b[..., 2] - tope]).max(1))

    def choque(self, s, dx, dy):
        """Lo que pisa de más a las cosas de alrededor, o lo que se las salta."""
        if not len(self.contra):
            return np.zeros(len(s))
        b, o = self.mueve(self.contra, s, dx, dy), self.contra[None, :, 7:11]
        k = np.maximum(0, tapan(b, o) - self.b_contra - .02)
        for q, salto in zip(self.orden, (b[..., 3] - o[..., 1], o[..., 3] - b[..., 1], b[..., 2] - o[..., 0], o[..., 2] - b[..., 0])):
            k = np.maximum(k, q * np.maximum(0, salto - 8) / 300)
        return k.max(1)

    def fijo(self, s, dx, dy):
        """Lo que cuesta un movimiento sin contar la cara: moverse, poco; encoger un poco, poco, y mucho, bastante (una ventana, más: dentro se lee pequeño); pisar lo de alrededor, taparle el subtítulo o tacharlo con un trazo, lo que más. Un dibujo también cuesta si acaba debajo de los botones."""
        k = .0035 * np.hypot(dx, dy) + self.encoge[0] * (1 - s) + self.encoge[1] * (1 - s) ** 2 + .03 * (np.maximum(0, 75 - self.alto * s) - max(0, 75 - self.alto)) + 9 * self.choque(s, dx, dy)
        if len(self.sub):
            k = k + (self.sub[:, 7] * np.maximum(0, self.pisa_sub(self.mueve(self.sub, s, dx, dy)) - self.b_sub[:, None] - .015).max(0)).max(1)
        if len(self.tacha):
            m = self.mueve(self.tacha, s, dx, dy)
            k = k + sum(((w @ self.suma_t > 0) * w.max() * np.minimum(1, np.maximum(0, pisa(m, q) @ self.suma_t - b - .1))).max(1) for (w, q), b in zip(self.roza, self.b_tacha))
        if len(self.cruza):
            k = k + .7 * np.clip(pisa(self.mueve(self.cruza, s, dx, dy), self.cruza[None, :, 7:11]) @ self.suma_c - self.b_cruza - 1, 0, 4).max(1)
        if len(self.bot):
            k = k + 5 * np.maximum(0, pisa(self.mueve(self.bot, s, dx, dy), BOT) - self.b_bot - .05).max(1)
        return k

    def valora(self, g):
        """Los candidatos que caben (o los 50 que menos se salen), del que menos cuesta al que más, sin contar la cara."""
        sale = np.concatenate([self.sale(*q.T) for q in np.array_split(g, max(1, len(g) // 4000))])
        q = np.flatnonzero(sale <= .5) if (sale <= .5).any() else np.argsort(sale)[:50]
        g, sale = g[q], sale[q]
        k = np.concatenate([self.fijo(*q.T) for q in np.array_split(g, max(1, len(g) // 1000))]) + sale * .05
        q = np.argsort(k)
        return g[q], sale[q], k[q], {}

    def rejilla(self):
        """Los sitios que se prueban: con cada escala, pegado a cada borde de la zona, donde estaba, y de 16 en 16 píxeles entre medias."""
        if self.g is None:
            o = [[1.0, 0, 0]]
            for s in ESCALAS:
                ejes = []
                for e, lejos in ((0, 416), (1, 640)):
                    lo, hi = -lejos, lejos
                    if len(self.duras):
                        b, k, L = self.mueve(self.duras, np.array([s]), np.zeros(1), np.zeros(1))[0], self.duras[:, 4], self.duras[:, 7:]
                        lo, hi = max(lo, ((L[:, 2 - 2 * e] - b[:, e]) / k).max()), min(hi, ((L[:, 3 - 2 * e] - b[:, e + 2]) / k).min())
                    if lo > hi + 1:
                        lo = hi = (lo + hi) / 2
                    ejes.append(np.unique([lo, hi, min(max(0, lo), hi), *np.arange(math.ceil(lo / 16) * 16, hi, 16)]))
                o += [[s, x, y] for x in ejes[0] for y in ejes[1]]
            self.g = self.valora(np.array(o, float))
        return self.g

    def busca(self, per=(1.0, 0.0, 0.0), cerca=None, tope=1e9):
        """(cuesta, escala, dx, dy, lo que se sale) del mejor sitio que cueste menos de `tope`, o None. Aquí entra lo que cuesta meterse en la cara, o quedar detrás de la cabeza, con la persona apartada: `per` = (zoom, x, y)."""
        if cerca is None:
            q = self.rejilla()
        else:
            s0, x0, y0 = cerca
            pasos = np.arange(-15, 16, 3)
            q = self.valora(np.stack(np.meshgrid(np.unique(np.clip([s0 - .015, s0, s0 + .015], .5, 1)), x0 + pasos, y0 + pasos, indexing="ij"), -1).reshape(-1, 3))
        g, sale, k, movidas = q
        mejor, a, n = None, 0, 32
        P, C, cara = self.puestas, self.cara, (per[0] * self.cara[None, :, 7:11] + [per[1], per[2], per[1], per[2]]).astype(np.float32)
        while a < len(k) and k[a] < tope:  # de menos a más: en cuanto lo fijo ya cuesta más que lo mejor, se acaba
            z = k[a:a + n]
            if len(C):
                if (a, n) not in movidas:
                    movidas[a, n] = self.mueve(C, *g[a:a + n].T).astype(np.float32)
                z = z + (C[:, 15] * np.minimum(1, np.maximum(0, tapan(movidas[a, n], cara) - self.b_cara - self.deja) * self.peso) @ self.suma).max(1)
            if len(P):  # lo que lleva puesto en la cabeza (un birrete, unas gafas) no se le separa
                q = self.mueve(P, *g[a:a + n].T)
                z = z + .01 * np.maximum(0, np.hypot(*((q[..., k] + q[..., k + 2]) / 2 - per[0] * P[:, 7 + k] - per[1 + k] - P[:, 9 + k] for k in (0, 1))) - 25).max(1)
            i = int(z.argmin())
            if z[i] < tope:
                tope, mejor = float(z[i]), (float(z[i]), *map(float, g[a + i]), float(sale[a + i]))
            a, n = a + n, min(2 * n, 512)
        return mejor


# ── colocarlo todo ──────────────────────────────────────────────────────────────────────────────────────────────────

def _vista(c, f, f0):
    """Cómo está en `f` el espacio de la cosa respecto a `f0`: (zoom, x, y)."""
    if c.fija:
        return 1.0, 0.0, 0.0
    k = (f, f0)
    if k not in c.vistas:
        d = c.C(f) @ np.linalg.inv(c.C(f0))
        c.vistas[k] = float(d[0, 0]), float(d[0, 2]), float(d[1, 2])
    return c.vistas[k]


def _lleva(c, f):
    """El movimiento de la cosa, tal como se ve en `f`."""
    if c.A is None:
        return M.I3
    d = M.afin(*c.vista(f, c.ref))
    return d @ c.A @ np.linalg.inv(d)


Cosa.vista, Cosa.lleva = _vista, _lleva
Cosa.trozos = lambda c, f, de="finas": getattr(c, de)[f] if c.A is None else M.aplica(c.lleva(f), getattr(c, de)[f].reshape(-1, 2)).reshape(-1, 4)


class Estado:
    """Dónde está cada cosa ahora, y dónde la puso el guion (`ve0`, `caras0`)."""

    def __init__(self, v, cs):
        self.v, self.cs, self.caras0 = v, cs, {}
        for f in sorted({f for c in cs for f in c.ve}):
            P = v.esc[v.vista(f / M.FPS)[0]]
            if isinstance(P, M.Persona) and (F := P.cara(f / M.FPS)) is not None:
                self.caras0[f] = F
        self.tomas, self.clavadas, self.libres, self.viste = {}, set(), set(), set()  # viste: lo que lleva puesto. libres: los dibujos que no van con ningún texto. Aunque luego se muevan con otra cosa, siguen sin cruzarse con lo escrito
        self.moviendo = [f for f in range(0, round(v.dura * M.FPS), PASO) if v.pal and (p := v.vista(f / M.FPS)[1]) and isinstance(v.esc[p.dentro], M.Persona)]
        self.abren = {}
        for f in self.caras0:
            n = v.vista(f / M.FPS)[0]
            self.tomas.setdefault((n, *v.esc[n].tramo(f)), []).append(f)
        for (n, *_), fs in self.tomas.items():  # la cabeza se mide en unos pocos fotogramas de cada toma y sigue a la cara
            pelo = {f: (v.esc[n].cabeza(f / M.FPS) - self.caras0[f]) / (self.caras0[f][3] - self.caras0[f][1]) for f in unos(fs, 6)}
            normal = np.median(list(pelo.values()), 0)  # un fotograma en que la mano se junta con el pelo no es una cabeza más grande
            pelo = {f: np.clip(q, normal - [.12, .05, .12, .05], normal + [.12, .05, .12, .05]) for f, q in pelo.items()}
            for f in fs:
                F, h = self.caras0[f], self.caras0[f][3] - self.caras0[f][1]
                self.caras0[f] = np.array([F[0], F[1] - .2 * h, F[2], F[3], *(F + h * pelo[min(pelo, key=lambda x: abs(x - f))])])
        if RE.ESPEJO:
            self.caras0 = {f: np.array([*voltea(q[:4]), *voltea(q[4:])]) for f, q in self.caras0.items()}
        self.caras, self.corre = dict(self.caras0), {}  # corre: {(escena, toma, tramo): lo que se ha apartado la persona}
        self.de = {f: k for k, fs in self.tomas.items() for f in fs}
        dibujos = [(i, c) for i, c in enumerate(cs) if c.tipo in ("sue", "fig") and not (c.lee or c.paso or c.deco)]
        self.marcos = {i for i, c in dibujos if any(p.tipo == "por" and any(np.abs(np.subtract(c.ve0[k], p.ve0[l])).max() < 40 for k, l in a_la_vez(c, p)) for p in cs)}  # los marcos de las ventanas
        self.puestas = {i for i, c in dibujos if i not in self.marcos and any(encima(c.partes[f], self.caras0[f][4:]) for f in unos(sorted(set(c.ve0) & set(self.caras0)), 3)) and not any(p.tipo == "por" and any(enmarca(c.partes[k], p.ve0[l]) for k, l in a_la_vez(c, p)) or es_raya(c, p) for p in cs)}  # lo que lleva puesto en la cabeza. El marco de una ventana o la raya de un titular, aunque le pasen por delante, no

    def va(self, j, f):
        """Por dónde pasa ahora lo que lleva puesto: por donde vaya su cabeza."""
        z, x, y = self.corre.get(self.de.get(f), QUIETO)
        return z * self.cs[j].finas[f] + [x, y, x, y]

    def foto(self):
        return [(c.ve, c.A, c.ref) for c in self.cs], self.caras, self.corre

    def vuelve(self, q):
        for c, x in zip(self.cs, q[0]):
            c.ve, c.A, c.ref = x
        self.caras, self.corre = q[1:]

    def abriendo(self, c, f0):
        """Dónde está un texto en los fotogramas en que se abre o se cierra la ventana de la persona, y cómo está su espacio respecto a `f0`: [(caja, (zoom, x, y))]. Va con ella: sube, baja o crece."""
        if c.k not in self.abren:
            o, lado = [], c.q.esp.partition(":")[0]
            for f in self.moviendo if lado in ("dentro", "en") else ():
                t, p = f / M.FPS, self.v.vista(f / M.FPS)[1]
                u0, u1 = c.q.tramo(t)
                if u1 < .5 or u0 > .05 or p.dentro != c.casa or not any(q["t"] <= t < q["f"] for q in self.v.pal) or not (ps := en_video(self.v, c, t)):
                    continue
                b, h = caja(np.vstack(ps)), caja(M.espejo(M.aplica(self.v.pegado(p, t), self.v.hueco(p, t))))
                if h[1] < (b[1] + b[3]) / 2 < h[3]:  # si no, el recorte aún lo tapa
                    o.append((b, f))
            self.abren[c.k] = o
        o = []
        for b, f in self.abren[c.k]:
            C = [M.VUELTA @ self.v.tr(c.q.esp, k / M.FPS) if RE.ESPEJO else self.v.tr(c.q.esp, k / M.FPS) for k in (f, f0)]
            d = C[0] @ np.linalg.inv(C[1])
            if abs(d[0, 1]) < 1e-6:
                o.append((b, (float(d[0, 0]), float(d[0, 2]), float(d[1, 2]))))
        return o

    def donde_va(self, idx):
        """Las tomas en que se ve de verdad el grupo: en las que solo asoma un momento, ni se mira la cara ni se mueve a la persona."""
        n = {}
        for f in {f for i in idx if not self.cs[i].paso for f in self.cs[i].ve0 if f in self.de}:
            n[self.de[f]] = n.get(self.de[f], 0) + 1
        return sorted(k for k, x in n.items() if x * PASO / M.FPS > .25) or sorted(n)

    def resuelve(self, idx, persona=True, libre=False, sin=()):
        """El mejor sitio de un grupo tal como está lo demás: (cuesta, su matriz, (escala, dx, dy), lo que se aparta la persona, lo que se sale, lo que pisa, el fotograma en que se mide)."""
        ks = self.donde_va(idx)
        S = Sitio(self, idx, ks, sin)
        if libre:  # como si alrededor no hubiera nada
            S.contra = S.contra[:0]
        mejor, per = S.busca(), QUIETO
        if persona and ks and len(S.cara) and mejor[0] > .3 and not self.clavadas.intersection(ks):
            mejor, per = self.aparta(S, idx, ks, mejor)
        fino = S.busca(per, cerca=mejor[1:4]) or mejor
        extra = self.precio(idx, ks, per) if per != QUIETO else 0
        k, s, dx, dy, sale = min((fino[0] + extra, *fino[1:]), mejor, key=lambda q: (q[4] > .5, q[0]))
        s, dx, dy = round(s, 3), round(dx), round(dy)
        if s > .994 and max(abs(dx), abs(dy)) < 4 and per == QUIETO:  # no se nota: no se toca
            s, dx, dy = 1.0, 0, 0
        q = lambda x: np.array([float(x)])
        return k, M.afin(s, S.cen[0] * (1 - s) + dx, S.cen[1] * (1 - s) + dy), (s, dx, dy), (per, ks), sale, float(S.choque(q(s), q(dx), q(dy))[0]), S.f0

    def aplica(self, idx, r):
        _, A, _, (per, ks), _, _, f0 = r
        for i in idx:
            c = self.cs[i]
            c.A, c.ref = A, f0
            c.ve = {f: tuple(M.aplica(c.lleva(f), np.array(b).reshape(2, 2)).ravel()) for f, b in c.ve0.items()}
        if per != QUIETO:
            z, x, y = per
            self.caras, self.corre = dict(self.caras), dict(self.corre)
            for k in ks:
                z0, x0, y0 = self.corre.get(k, QUIETO)
                self.corre[k] = z * z0, z * x0 + x, z * y0 + y
                for f in self.tomas[k]:
                    self.caras[f] = z * self.caras[f] + [x, y] * 4

    def pisadas(self, idx):
        """Las cosas de fuera del grupo a las que ahora pisa (o se salta) y antes no."""
        o, dentro, solo = set(), set(idx), not any(self.cs[i].lee for i in idx)
        for i in idx:
            c = self.cs[i]
            if (solo or i in self.marcos or i in self.libres) and not c.paso and c.tipo not in ("vel", "cri"):  # un dibujo suelto, o un marco: que no se cruce con un texto
                for f in unos(sorted(c.ve), 6):
                    for j, d in enumerate(self.cs):
                        if j not in dentro and d.lee and f in d.ve and d.casa == c.casa and not d.paso and (tapan(c.trozos(f)[:, None], d.trozos(f)[None] + ROCE) > tapan(c.finas[f][:, None], d.finas[f][None] + ROCE) + .03).any():
                            o.add(j)
            elif not c.lee and not c.paso and not c.deco and c.tipo not in ("vel", "cri"):  # la línea que va con un texto, por el borde de lo que hay que leer al lado; por encima, no (la raya de un titular que tacha el nombre de un chat)
                for f in unos(sorted(c.ve), 6):
                    for j, d in enumerate(self.cs):
                        if j not in dentro and d.lee and f in d.ve and d.casa == c.casa and not d.paso and any((pisa(gruesa(c.trozos(f)), m) * largo(c.trozos(f))).sum() > (pisa(gruesa(c.finas[f]), m0) * largo(c.finas[f])).sum() + .4 for m0, m in zip(d.finas[f] + [ORLA, ORLA, -ORLA, -ORLA], d.trozos(f) + [ORLA, ORLA, -ORLA, -ORLA]) if m[2] - m[0] > 40 and m[3] - m[1] > 40):
                            o.add(j)
            if not c.lee or c.paso or c.deco:
                continue
            for f in unos(sorted(c.ve), 10):
                b0, b = np.array(c.ve0[f]), np.array(c.ve[f])
                for j, d in enumerate(self.cs):
                    if j in dentro or j in o or j in self.viste or f not in d.ve or d.casa != c.casa or d.paso or d.tipo in ("vel", "cri") or orilla(d):
                        continue
                    q0, q = d.finas[f], d.trozos(f)
                    if (tapan(b, q) > tapan(b0, q0) + .03).any():
                        o.add(j)
                    elif d.lee:
                        q0, q = q0[0], q[0]
                        x, y = (min(b0[k + 2], q0[k + 2]) - max(b0[k], q0[k]) for k in (0, 1))
                        if x > 0 and y <= 6 and (b[3] > q[1] + 12 if b0[1] < q0[1] else q[3] > b[1] + 12) or y > 0 and x <= 6 and (b[2] > q[0] + 12 if b0[0] < q0[0] else q[2] > b[0] + 12):
                            o.add(j)
        return o

    def imagen(self, ks):
        """Dónde está ahora la imagen de la persona en esas tomas: (x, y, ancho, alto)."""
        o = []
        for k in ks:
            P, (z, x, y) = self.v.esc[k[0]], self.corre.get(k, QUIETO)
            for f in (self.tomas[k][0], self.tomas[k][-1]):
                m = P.lleva(*P.donde(f))
                izq = M.W - m[0, 2] - 1728 * m[0, 0] if RE.ESPEJO else m[0, 2]
                o.append((z * izq + x, z * m[1, 2] + y, z * m[0, 0] * 1728, z * m[0, 0] * 3072))
        return np.array(o).T

    def alrededor(self, idx, ks):
        """Lo demás que hay en esas tomas, contra la cara de ahora y contra la del guion."""
        dentro, o = set(idx), []
        for k in ks:
            otras = [(j, c) for j, c in enumerate(self.cs) if j not in dentro and j not in self.viste and not c.paso and c.tipo not in ("vel", "cri") and not c.deco and sum(f in c.ve for f in self.tomas[k]) > 1]  # lo de la toma de antes, que se va en el corte, no cuenta
            for f in unos(self.tomas[k], 12):
                for j, c in otras:
                    if f in c.ve:
                        h = 4 if getattr(c.q, "detras", False) else 0
                        o += [(*b, *self.caras[f][h:h + 4], *a, *self.caras0[f][h:h + 4]) for a, b in zip(c.finas[f], c.trozos(f))]
                        if c.lee:  # ni lo que lleva puesto se les echa encima
                            o += [(*b, *p, *a, *p0) for w in self.viste if f in self.cs[w].ve0 for a, b in zip(c.finas[f], c.trozos(f)) for p, p0 in zip(self.va(w, f), self.cs[w].finas[f])]
        q = unicas(o, 16)
        return q, tapan(q[:, 8:12], q[:, 12:])

    def precio(self, idx, ks, per, q=None):
        """Lo que cuesta apartar a la persona: poco, si lo demás de la toma no acaba encima de su cara. Acercarla para tener de dónde tirar, algo más."""
        q, (z, x, y) = q or self.alrededor(idx, ks), per
        c = np.mean([self.caras[self.tomas[k][0]][:4] for k in ks], 0)
        k = .0025 * math.hypot((z - 1) * (c[0] + c[2]) / 2 + x, (z - 1) * (c[1] + c[3]) / 2 + y) + ACERCA * abs(z - 1)
        return k + 8 * np.maximum(0, tapan(q[0][:, :4], z * q[0][:, 4:8] + [x, y, x, y]) - q[1] - .015).max() if len(q[0]) else k

    def aparta(self, S, idx, ks, mejor):
        """¿Sale mejor si la persona baja o se aparta un poco? Si a su imagen no le queda por dónde moverse, se acerca un poco: con eso ya tiene."""
        X, Y, A, B = self.imagen(ks)
        q = self.alrededor(idx, ks)
        cx, cy = np.mean([[(c[0] + c[2]) / 2, (c[1] + c[3]) / 2] for c in (self.caras[self.tomas[k][0]] for k in ks)], 0)
        cabs = [np.array([self.caras[f] for f in self.tomas[k]]) for k in ks]
        barba = max(np.percentile(c[:, 3] - (c[:, 3] - c[:, 1]) / 12, 80) for c in cabs)  # la caja de la cara baja un poco más que la barbilla; manda la toma en que está más baja
        cab = np.vstack(cabs)
        izq, der = cab[:, 4].min(), cab[:, 6].max()
        muro = MURO if (cab[:, 5].min() - Y.max()) > 1.5 * MURO else 1  # con la cabeza pegada al borde de su plano, en el espejo saldría el pelo
        mio, per, donde, vistos = mejor, QUIETO, (1.0, 0, 0), set()

        def prueba(cand):
            nonlocal mio, per, donde
            for d, z, px, py in sorted((.0025 * math.hypot(px, py) + ACERCA * abs(z - 1), z, px, py) for z, px, py in {*cand} - vistos):
                if d >= mio[0]:
                    break
                vistos.add((z, px, py))
                x, y = px + cx * (1 - z), py + cy * (1 - z)
                sobra = (z * Y + y).max()  # lo que le falta de pared por arriba
                if (z * X + x).max() > 1 or sobra > muro or (z * (X + A) + x).min() < M.W - 1 or (z * (Y + B) + y).min() < M.H - 1:
                    continue
                baja = z * barba + y - S.bandas[0][0][1]  # la barbilla, contra el subtítulo: que no lo toque
                if baja > max(8, barba - S.bandas[0][0][1]):
                    continue
                corta = max(0, min(45, izq) - (z * izq + x)) + max(0, z * der + x - max(M.W - 45, der))  # la cabeza, sin cortarla por los lados
                extra = self.precio(idx, ks, (z, x, y), q) + .01 * max(0, baja - max(-20, barba - S.bandas[0][0][1])) + .025 * corta + (.25 + .002 * sobra) * (sobra > 1)
                if extra < mio[0]:
                    r = S.busca((z, x, y), tope=mio[0] - extra)
                    if r:
                        mio, per, donde = (r[0] + extra, *r[1:]), (float(z), float(x), float(y)), (z, px, py)
        topes = lambda z: [math.floor(m - z * Y.max() - cy * (1 - z)) for m in {1, muro}] + [math.floor(S.bandas[0][0][1] - cy * (1 - z) - z * barba)]  # lo más que puede bajar: lo que da su plano, con la pared en espejo, o hasta el subtítulo
        lados = range(-144, 145, 48)
        prueba((z, px, py) for z in ZOOMS for px in lados for py in {*range(-96, 265, 48), *(t for t in topes(z) if 0 < t < 264)} if z != 1 or px or py)
        if mio[0] > .9:  # sigue saliendo caro: se mira más fino
            prueba((z, px, py) for z in ZOOMS for px in range(-144, 145, 24) for py in {*range(-96, 265, 24), *(t for t in topes(z) if 0 < t < 264)} if z != 1 or px or py)
        prueba((donde[0], donde[1] + a, donde[2] + b) for a in (-24, 0, 24) for b in (-24, 0, 24) if a or b)
        return mio, per


def desplaza(P, i, j, z1, dx, dy):
    """Mueve (y acerca) a la persona en el tramo `j` de la toma `i`, en píxeles del vídeo, encima de su encuadre: su zoom y su empujón lento siguen siendo los suyos."""
    D = M.afin(z1, dx, dy)
    P.aparte[i, j] = M.VUELTA @ D @ M.VUELTA if RE.ESPEJO else D
    P.muro.pop((i, j), None)
    n = max(0, P.enc[i][j][0]) if isinstance(P.enc[i], list) else 0
    e, P.aparte[i, j] = P.aparte[i, j], M.afin(1, 0, 0)
    y = max(P.lleva(i, k)[1, 2] for k in (n, max(n, P.ultimo(i, j))))  # si el plano se aleja, al final es cuando menos imagen le queda por arriba
    P.aparte[i, j] = e
    P.muro[i, j] = min(MURO, max(0, z1 * y + dy))  # si baja más de lo que da su plano, arriba va la pared en espejo


def viaje(v, c):
    """Lo que viene de otro sitio o se va a otro (una foto que se mete en una tienda) solo está movido mientras está quieto: por el camino lo va soltando, y sale de donde salía y acaba donde acababa.
    Devuelve cuánto lleva en cada momento, o None si no viaja."""
    q, p = c.q, v.pp.get(c.q.esp[6:]) if c.tipo in ("sue", "fig") and c.q.esp.startswith("fuera:") else None
    if p is not None:  # el marco de una ventana, con ella
        c, q = next((d for d in v.cosas_ if d.q is p), None), p
    if c is None or not c.ve0 or c.paso or not (c.tipo == "por" or c.tipo == "sue" and q.mov):
        return None
    if c.tipo == "por":
        a, b, medio = q.abre[0], q.cierra[1], lambda t: v.hueco(q, t)
    else:
        a, b, medio = q.a, sum(q.quita) if q.quita else v.dura, lambda t: M.aplica(q.mov(t), np.vstack([p for p in q.puntos(t) if len(p)] or [np.zeros((1, 2))]))
    f0, f1 = min(c.ve0), max(c.ve0)
    fs = np.arange(max(0, math.ceil(a * M.FPS)), min(math.floor(b * M.FPS), round(v.dura * M.FPS) - 1) + 1)
    xy = {f: np.array(caja(medio(f / M.FPS))) for f in {*fs, f0, f1}}
    k = np.ones(len(fs))
    for lado, f2 in ((fs < f0, f0), (fs > f1, f1)):
        if lado.any():
            d = np.array([np.hypot(*(xy[f][:2] + xy[f][2:] - xy[f2][:2] - xy[f2][2:])) / 2 for f in fs[lado]])
            en = all((xy[f][2:] - xy[f][:2] < 2).all() or (xy[f][:2] > xy[f2][:2] - 8).all() and (xy[f][2:] < xy[f2][2:] + 8).all() for f in fs[lado])  # se abre o se cierra en su sitio, por partes: no va a ninguna parte
            if d.max() > 200 and not en:
                k[lado] = 1 - d / d.max()
    return None if k.min() > .99 else lambda t: float(np.interp(t * M.FPS, fs, k))


def pon(v, c, A, ref):
    """Le da a una cosa su movimiento, con dónde estaba su espacio al medirlo."""
    if c.base:
        d = M.afin(*c.vista(ref, c.base[1]))
        A = A @ d @ c.base[0] @ np.linalg.inv(d)
    C = c.C(sorted(c.ve0)[len(c.ve0) // 2] if c.fija else ref)
    c.q.sitio_ = (*((M.VUELTA @ C, M.VUELTA @ A @ M.VUELTA) if RE.ESPEJO else (C, A)), viaje(v, c))  # se ha medido en el vídeo y se dibuja en la composición


def encoge(c, A, f0):
    """La cosa, movida con su marco: desde ahora, es ahí donde la puso el guion."""
    c.A, c.ref = A, f0
    c.partes, c.finas, c.enteras, c.trazo = ({f: c.trozos(f, de) for f in c.partes if getattr(c, de)[f] is not None} for de in ("partes", "finas", "enteras", "trazo"))
    c.fotos = {f: [M.aplica(c.lleva(f), p.reshape(-1, 2)).reshape(-1, 4) for p in q] for f, q in c.fotos.items()}
    c.ve0, c.cuerpo = ({f: tuple(M.aplica(c.lleva(f), np.array(b).reshape(2, 2)).ravel()) for f, b in q.items()} for q in (c.ve0, c.cuerpo))
    c.ve, c.base, c.A, c.ref = dict(c.ve0), (A, f0), None, None


def asienta(cs):
    """Un marco que Reels corta por los lados (una casa, un escaparate, una hoja) se encoge con todo lo que lleva dentro, y desde ahí se coloca lo demás."""
    for m in [c for c in cs if c.tipo in ("sue", "fig") and c.deco and malas(c)]:
        ms = malas(m)
        if not ms:  # ya lo ha arreglado otro marco de la misma escena
            continue
        f0 = ms[len(ms) // 2]
        x0, y0, x1, y1 = m.ve0[f0]
        izq, der = (-INF if x0 < -2 else MARCO[2]), (INF if x1 > M.W + 2 else MARCO[3])
        s = min(1.0, (min(der, M.W) - max(izq, 0)) / (x1 - x0))
        dx = min(max(0, izq - ((x0 + x1) / 2 - s * (x1 - x0) / 2)), der - ((x0 + x1) / 2 + s * (x1 - x0) / 2))
        A = M.afin(s, (x0 + x1) / 2 * (1 - s) + dx, (y0 + y1) / 2 * (1 - s))
        for c in cs:
            fs = [f for f in c.ve0 if f in m.ve0]
            if c.base or c.casa != m.casa or not fs:
                continue
            b = c.ve0[fs[len(fs) // 2]]
            if c is m or pisa(np.array(b), np.array(m.ve0[fs[len(fs) // 2]])) > .75 and b[0] > -2 and b[2] < M.W + 2:
                encoge(c, A, f0)
        for w in [c for c in cs if c.base and c.tipo == "por"]:  # y lo que se dibuja después dentro de una de esas ventanas
            d = M.afin(*w.vista(max(w.ve0), w.base[1]))
            antes = np.linalg.inv(d @ w.base[0] @ np.linalg.inv(d))
            for c in cs:
                fs = [f for f in c.ve0 if f in w.ve0]
                if fs and not c.base and c.casa == w.casa and pisa(np.array(c.ve0[fs[0]]), M.aplica(antes, np.array(w.ve0[fs[0]]).reshape(2, 2)).ravel()) > .75:
                    encoge(c, *w.base)


def suelta(E, G, idx):
    """Si de un grupo solo se sale un dibujo (el subrayado de un titular que ya está bien), se arrima él solo, si con un poco le basta: (lo que se mueve, lo decidido) o None."""
    cs = E.cs
    igual = lambda i, j: min((abs(a - b), np.abs(np.subtract(cs[i].ve0[a], cs[j].ve0[b])).max()) for a in (min(cs[i].ve0), max(cs[i].ve0)) for b in (min(cs[j].ve0), max(cs[j].ve0)))[1] < 40
    solas = [i for i in idx if malas(cs[i])]
    while (mas := {j for q in G.pegados for i, j in (q, q[::-1]) if i in solas and j not in solas} or {j for j in idx if j not in solas and not cs[j].lee and any(igual(i, j) for i in solas)}):  # la pila entera, no solo la tarjeta que se sale; y la línea que la ha dibujado
        solas += mas
    solas += [j for j in idx if j not in solas and any(pisa(np.array(cs[j].ve0[l]), np.array(cs[i].ve0[k])) > .9 for i in solas for k, l in a_la_vez(cs[i], cs[j]))]  # y lo que lleva dentro (la medalla de un diploma)
    quedan = [i for i in idx if i not in solas and not (cs[i].lee and cs[i].tipo == "sue") and not cs[i].paso]
    if len(solas) == len(idx) or any(pisa(np.array(cs[j].ve0[k]), np.array(cs[i].ve0[l])) > .9 for j in solas for i in quedan for k, l in a_la_vez(cs[j], cs[i])):  # lo que está dentro de otro dibujo no se va sin él
        return None
    r = E.resuelve(solas, False)
    antes = E.foto()
    E.aplica(solas, r)
    bien = r[4] <= .5 and r[0] <= .8 and r[5] < .02 and r[2][0] > .85 and math.hypot(*r[2][1:]) < 120 and not E.pisadas(solas)
    bien = bien and not any(tapan(np.array(cs[j].ve[k]), np.array(cs[i].ve[l])) > tapan(np.array(cs[j].ve0[k]), np.array(cs[i].ve0[l])) + .1 for j in solas for i in quedan for k, l in a_la_vez(cs[j], cs[i]))  # ni se les mete encima (la palanca de una máquina)
    E.vuelve(antes)
    return (solas, r) if bien else None


def reparte(E, G, puesto, idx, toca):
    """Lo que estorba, colocado alrededor: (cuesta, cabe todo, {grupo: lo decidido}, cómo queda). Se prueba a colocar primero lo uno y primero lo otro."""
    antes, yo, o = E.foto(), G.r(idx[0]), []
    q = {yo: idx, **{h: G.todos()[h] for h in toca}}
    for orden in ([yo, *sorted(toca)], [*sorted(toca), yo]):
        E.vuelve(antes)
        r = {}
        for vuelta in range(3):
            for k, h in enumerate(orden):
                r[h] = E.resuelve(q[h], sin=[] if vuelta else [i for x in orden[k + 1:] for i in q[x]])
                E.aplica(q[h], r[h])
            bien = all(x[4] <= .5 for x in r.values()) and not any(E.pisadas(x) for x in q.values())
            if bien:
                break
        o.append((sum(x[0] for x in r.values()) - sum(puesto[h][0] for h in toca if puesto.get(h)), bien, r, E.foto()))
    E.vuelve(antes)
    return min(o, key=lambda x: (not x[1], x[0]))


def junta(E, G, puesto, idx, toca):
    """Lo que estorba, movido a la vez: (cuesta, cabe todo, todo lo que se junta, lo decidido, cómo queda)."""
    antes, todos, toca = E.foto(), list(idx), set(toca)
    for _ in range(8):
        E.vuelve(antes)
        todos = sorted({i for h in {G.r(i) for i in todos} | toca for i in G.todos()[h]})
        r = E.resuelve(todos)
        E.aplica(todos, r)
        mas = {G.r(j) for j in E.pisadas(todos)}
        if not mas:
            break
        toca |= mas
    ahora = E.foto()
    E.vuelve(antes)
    return r[0] - sum(puesto[h][0] for h in toca if puesto.get(h)), r[4] <= .5 and not mas, todos, r, ahora


def cierres(v, cs):
    """Los recuadros que se cierran sobre la persona (el del final) y los titulares de fuera, que ya se veían encima de ella: [(ventana, su segundo más cerrada, [(titular, su caja)])]."""
    o = []
    for p in v.por:
        if p.rec is None or p.z1 > 1.01 or not isinstance(v.esc[p.dentro], M.Persona):
            continue
        t = min((f / M.FPS for f in range(round(v.dura * M.FPS)) if p.se_ve(f / M.FPS)), key=lambda t: (p.p(t), t), default=None)
        q = [(c, caja(np.vstack(ps))) for c in cs if t is not None and p.p(t) < .12 and c.lee and c.tipo == "sue" and c.q.esp == f"fuera:{p.n}" and c.q.tramo(t)[1] > .5 and c.q.tramo(t)[0] < .5 and (ps := en_video(v, c, t))]
        if q:
            o.append((p, t, q))
    return o


def estrecha(v, antes):
    """Si un titular se ha movido hacia el recuadro que se cierra, el recuadro se cierra un poco más: su marco no lo cruza."""
    for p, t, q in antes:
        h, arriba, abajo = caja(M.aplica(v.pegado(p, t), v.hueco(p, t))), 0.0, 0.0
        for c, a in q:
            b = caja(np.vstack(en_video(v, c, t)))
            if a[3] <= h[1] + 8:
                arriba = max(arriba, b[3] + min(HUECO, max(8, h[1] - a[3])) - h[1])
            elif a[1] >= h[3] - 8:
                abajo = min(abajo, b[1] - min(HUECO, max(8, a[1] - h[3])) - h[3])
        if (arriba or abajo) and arriba - abajo < .3 * (h[3] - h[1]):
            def rec(k, antes=p.rec, arriba=arriba, abajo=abajo):
                r = np.array(antes(k), float)
                y = r[:, 1]
                u = (y - y.min()) / max(1, y.max() - y.min())
                r[:, 1] = y + (1 - k) * (arriba * (1 - u) + abajo * u)
                return r
            p.rec = rec


def coloca(v):
    """Mete en la zona lo que se sale. Deja en `v.encajado` lo que ha movido: [(empieza, acaba, qué, escala, dx, dy, lo que se aparta la persona, lo que se sigue saliendo, lo que pisa)]."""
    todo = [c for c in cosas(v) if not getattr(c.q, "quieto", False)]
    v.encajado = PA.encuadra(v, todo, quieta, limite, lambda c, f, q: fuera(c, f))  # sin la persona detrás se mueve la pantalla entera; con ella, cada cosa
    cs = [c for c in todo if c.suyo]
    asoman = [p for p in cs if p.tipo == "por" and (all(Z.asoma(*b) for b in p.ve0.values()) or Z.en_perspectiva(en_video(v, p, min(p.ve0) / M.FPS)[0])) or en_su_perfil(v, p)]
    cs = [c for c in cs if not any(c is p or c.tipo in ("sue", "fig") and not c.lee and any(np.abs(np.subtract(c.ve0[k], p.ve0[l])).max() < 40 for k, l in a_la_vez(c, p)) for p in asoman)]  # se quedan donde están, con su marco: van pegadas a algo del plano (la tapa del portátil, su perfil)
    repisas(cs)
    v.cosas_ = cs
    if not any(malas(c) for c in cs):
        siguen(v, cs, todo)
        v.lin.liga(v)
        return
    asienta(cs)
    G, E, puesto = enlaza(v, cs), Estado(v, cs), {}  # puesto: {lo primero del grupo: lo que se decidió}
    sangran(cs, G)
    E.viste = viste(E, G)
    E.libres = {i for idx in G.todos().values() if not any(cs[i].lee for i in idx) for i in idx}
    E.clavadas = {E.de[f] for p in asoman for f in p.ve0 if f in E.de}  # ahí la persona no se aparta: se despegaría de lo que va pegado a su plano
    cola = lambda: sorted((q for r, q in G.todos().items() if r not in puesto and any(malas(cs[i]) for i in q)), key=lambda q: min(min(cs[i].ve0) for i in q))
    while (faltan := cola()):
        idx = faltan[0]
        leve = not any(malas(cs[i]) for i in idx if cs[i].lee or cs[i].deco or perdido(cs[i]))  # solo asoma un dibujo: se arregla si sale barato
        if leve and (q := suelta(E, G, idx)):
            G.separa(idx, q[0])
            E.aplica(*q)
            puesto[G.r(q[0][0])] = q[1]
            continue
        antes, r = E.foto(), E.resuelve(idx)
        E.aplica(idx, r)
        solo, toca = E.foto(), {G.r(j) for j in E.pisadas(idx)}
        if leve and (toca or r[0] > 1.5 or r[4] > .5):
            E.vuelve(antes)
            puesto[G.r(idx[0])] = None
            continue
        caro = not toca and r[0] > .9
        if caro:  # cabe, pero encogiendo mucho o tapando algo: ¿y si se mueve también lo de al lado?
            E.vuelve(antes)
            E.aplica(idx, E.resuelve(idx, libre=True))
            toca = {G.r(j) for j in E.pisadas(idx)}
        if not toca:
            E.vuelve(solo)
            puesto[G.r(idx[0])] = r
            continue
        E.vuelve(antes)
        a, b = reparte(E, G, puesto, idx, toca), junta(E, G, puesto, idx, toca)
        if caro and (not a[1], a[0]) >= (r[4] > .5, r[0]):
            a = r[0], r[4] <= .5, {G.r(idx[0]): r}, solo
        if VER:
            print("choca", [cs[i] for i in idx], "con", [[cs[i] for i in G.todos()[h]] for h in toca], "\n   aparte", round(a[0], 2), a[1], [(x[2], x[3][0]) for x in a[2].values()], "\n   juntas", round(b[0], 2), b[1], b[3][2], b[3][3][0])
        if (not a[1], a[0]) <= (not b[1], b[0]):
            E.vuelve(a[3])
            puesto.update(a[2])
        else:
            for i in b[2]:
                puesto.pop(G.r(i), None)
            for i in b[2]:
                G.une(idx[0], i)
            E.vuelve(b[4])
            puesto[G.r(idx[0])] = b[3]
    luego, cierran = vecinas(v, cs, todo), cierres(v, cs)
    for c in cs:
        A = M.I3 if c.A is None else c.A
        if c.base or np.abs(A - M.I3).max() > 1e-6:
            pon(v, c, A, c.ref if c.A is not None else c.base[1])
    for c, d in luego:
        d.q.sitio_ = d.q.sitio_ or c.q.sitio_
    for k, d in sorted(E.corre.items()):
        desplaza(v.esc[k[0]], *k[1:], *d)
        pegadas(E, G, k, d)
    for j in E.viste:
        lleva(E, cs[j])
    for r, idx in sorted(G.todos().items(), key=lambda q: min(min(cs[i].ve0) for i in q[1])):
        if puesto.get(r) and puesto[r][2] != (1.0, 0, 0):
            _, _, (s, dx, dy), (per, _), sale, choca, _ = puesto[r]
            fs = [f for i in idx for f in cs[i].ve0]
            v.encajado.append((min(fs) / M.FPS, max(fs) / M.FPS, " ".join(map(str, (cs[i] for i in idx))), s, dx, dy, per, round(sale), round(choca, 2)))
    for c in cs:
        if c.base and c.deco:
            v.encajado.append((min(c.ve0) / M.FPS, max(c.ve0) / M.FPS, f"marco {c} y lo que lleva dentro", c.base[0][0, 0], 0, 0, QUIETO, 0, 0.0))
    v.encajado.sort(key=lambda q: q[0])
    estrecha(v, cierran)
    siguen(v, cs, todo)
    calca(v)
    v.lin.liga(v)


def siguen(v, cs, todo):
    """Lo escrito que sigue a la vista cuando la cámara ya está en otra pantalla, con todo ya colocado. Si se escribió encima de él y en la otra se sale, la otra se encuadra contando también con ello.
    Y si era de la otra y encima de él se sale o le tapa la cara, se va, con lo que va con ello, en cuanto la cámara llega a él."""
    donde = lambda c, q: {f: caja(np.vstack(en_video(v, c, f / M.FPS))) for f in q}
    rato = lambda L: len(L) * PASO / M.FPS
    letras = [c for c in todo if c.lee and c.tipo == "sue"]
    L = [(c, n) for c in letras if c.suyo for n in c.en if not isinstance(v.esc[n], M.Persona)]
    if any(rato([b for b in donde(c, c.en[n]).values() if b[3] - b[1] >= Z.LETRA and Z.falla(*b)]) >= .2 for c, n in L):
        v.enteras, o = {}, []
        for c, n in L:
            d = copy.copy(c)
            d.casa, d.suyo, d.ve = n, False, donde(c, c.en[n])
            d.ve0 = d.ve
            o.append(d)
        v.encajado = sorted(PA.encuadra(v, todo + o, quieta, limite, lambda c, f, q: fuera(c, f)) + [q for q in v.encajado if not q[2].startswith("pantalla ")], key=lambda q: q[0])
    for c in letras:
        if c.cola and rato([f for f, b in donde(c, c.cola[1]).items() if Z.falla(*b) or Z.tapa(v, c.cola[0], f / M.FPS, b, c.q.detras)]) >= .15:
            f = c.cola[1][0]
            while v.vista((f - 1) / M.FPS) == (c.cola[0], None):
                f -= 1
            for d in todo:
                if d.cola and d.tipo == "sue" and abs(d.cola[1][0] - c.cola[1][0]) <= 2 * PASO and (not d.q.quita or d.q.quita[0] > f / M.FPS):
                    d.q.quita = f / M.FPS - .004, .004


def vecinas(v, cs, todo):
    """Lo que se coloca aquí pero está dibujado en la pantalla de al lado (el tique que luego se cae a la negra) sigue movido cuando la cámara llega a ella: lo que allí tiene escrito dentro va con él."""
    o = []
    for c in cs:
        if c.A is None or c.tipo not in ("sue", "fig") or c.q.esp.partition(":")[2] in (c.casa, ""):
            continue
        for d in todo:
            if d.tipo != "sue" or d.q.esp != c.q.esp or d.casa == c.casa:
                continue
            f = sorted(d.ve0)[len(d.ve0) // 2]
            p = [v.lin.fig(c.k, f / M.FPS)] if c.tipo == "fig" else [M.aplica(v.tr(c.q.esp, f / M.FPS, c.q), q) for q in c.q.puntos(f / M.FPS) if len(q)]
            if p and pisa(np.array(d.ve0[f]), np.array(caja(np.vstack([M.espejo(q) for q in p])))) > .8:
                o.append((c, d))
    return o


def calca(v):
    """La línea dibuja el borde de un globo y el borde se queda pintado: son dos trazos iguales. Si a uno lo ha movido la zona y al otro no, se ve doble.
    El trozo de la línea que lo calca va con él; lo de antes y lo de después (de dónde viene la mano y a dónde se va) se le une poco a poco."""
    v.lin.v = v
    for F in v.lin.f:
        F.calco_ = None
        for s in v.sue:
            if s.esp != F.esp or not -.12 < s.a - F.b < .12 or s.sitio_ is None and F.sitio_ is None:
                continue
            t = max(F.b, s.a) + .01
            q = [x for x in s.puntos(t) if len(x)]
            p = np.asarray(F.p(t) if callable(F.p) else F.p, float)
            if not q or len(q := np.vstack(q)) < 8:
                continue
            d = np.hypot(*(q[:, None] - p[None]).transpose(2, 0, 1))
            if (d.min(1) < 4).mean() < .6:
                continue
            suyo = np.flatnonzero(d.min(0) < 4)
            i, j = suyo[0], suyo[-1]
            l = np.append(0, np.hypot(*np.diff(p, axis=0).T).cumsum())
            w = np.clip(1 - np.maximum(l[i] - l, l - l[j]) / 320, 0, 1)
            F.calco_ = s, w * w * (3 - 2 * w)
            break
    for F in v.lin.f:  # y la que sale de un globo pegada a su borde, o llega a él: el trozo que va pegado, con el globo
        for s in v.sue if F.calco_ is None else ():
            t = F.b + .01
            if s.sitio_ is None and F.sitio_ is None or s.letras() or s.a > F.a or s.quita and s.quita[0] < t or v.vista(t)[1]:
                continue
            A, B = (np.linalg.inv(v.tr(F.esp, t)) @ v.tr(x.esp, t) for x in (s, F))  # de su espacio al de la línea, como los puso el guion: uno puede ir pegado a su ventana y ella, al plano
            if np.abs(M.aplica(v.tr(s.esp, t, s) @ np.linalg.inv(A), ESQUINAS) - M.aplica(v.tr(F.esp, t, F) @ np.linalg.inv(B), ESQUINAS)).max() < 4:  # ya van juntos
                continue
            q = [M.aplica(A, x) for x in s.puntos(t) if len(x)]
            p = np.asarray(F.p(t) if callable(F.p) else F.p, float)
            if not q or len(q := np.vstack([T.remuestrea(x, 8) if len(x) > 1 else x for x in q])) < 8:
                continue
            l = np.append(0, np.hypot(*np.diff(p, axis=0).T).cumsum())
            cerca = np.flatnonzero(np.hypot(*(q[:, None] - p[None]).transpose(2, 0, 1)).min(0) < 26)
            rachas = [r for r in np.split(cerca, np.flatnonzero(np.diff(cerca) > 1) + 1) if len(r) and l[r[-1]] - l[r[0]] > 160]
            if not rachas:
                continue
            i, j = (r := max(rachas, key=lambda r: l[r[-1]] - l[r[0]]))[0], r[-1]
            w = np.clip(1 - np.maximum(l[i] - l, l - l[j]) / 320, 0, 1)
            F.calco_ = s, w * w * (3 - 2 * w)
            break


def lleva(E, c):
    """Lo que lleva puesto se va con su cabeza, en cada toma con lo que se mueva en ella: si en la siguiente él baja, allí baja; en esta, no."""
    v, o = E.v, {}
    for k, d in E.corre.items():
        fs = [f for f in E.tomas[k] if f in c.ve0]
        if fs and np.abs(np.subtract(caja(np.vstack(en_video(v, c, fs[len(fs) // 2] / M.FPS))), c.ve0[fs[len(fs) // 2]])).max() < 4:  # lo que pregunta en cada fotograma dónde está su cabeza ya se ha ido con ella
            o[k] = M.afin(*d), fs[len(fs) // 2]
    if not o:
        return
    antes = c.q.sitio_
    for k, (A, f) in o.items():
        pon(v, c, A, f)
        o[k] = c.q.sitio_
    rato = {}
    for f in c.ve0:
        rato[E.de.get(f)] = rato.get(E.de.get(f), 0) + PASO / M.FPS
    casi = max(rato, key=rato.get)  # la toma en la que más se ve: en el fotograma del corte sigue como estaba
    C, _, viaja = next(iter(o.values()))
    en = {k: C @ np.linalg.inv(D) @ A @ D @ np.linalg.inv(C) for k, (D, A, _) in o.items()}
    quieto = M.I3 if antes is None else C @ np.linalg.inv(antes[0]) @ antes[1] @ antes[0] @ np.linalg.inv(C)

    def cual(t):
        n = v.vista(t)[0]
        n = n if n in v.esc and isinstance(v.esc[n], M.Persona) else c.casa
        k = (n, *v.esc[n].tramo(int(t * M.FPS + 1e-6)))
        return en.get(k if rato.get(k, 0) >= .3 else casi, quieto)
    c.q.sitio_ = C, cual, viaja


def pegadas(E, G, k, d):
    """Lo dibujado sobre la cara (un aro, un birrete, la ventana que se abre en un ojo) va con la persona. El marco de una ventana hace lo que haga ella. Lo que va con algo escrito (el aro de un número, un subrayado) no: se queda con su palabra."""
    escrito = {G.r(j) for j, c in enumerate(E.cs) if c.lee and c.tipo == "sue"}
    en_cara = lambda c, f: tapan(np.array(c.ve0[f]), E.caras0[f][4:]) > .3
    ventanas = [(G.r(i), p) for i, p in enumerate(E.cs) if p.tipo == "por"]
    sigue = {G.r(j) for j, c in enumerate(E.cs) if sum(E.corre.get(E.de[f], QUIETO) != d for f in c.ve0 if f in E.de) * PASO / M.FPS >= .3}  # se ve un rato en otra toma, y ahí él no se ha movido igual: se quedan como estaban
    for j, c in enumerate(E.cs):
        fs = [f for f in E.tomas[k] if f in c.ve0]
        if j in E.viste or G.r(j) in escrito or G.r(j) in sigue or c.lee and c.tipo == "sue" or not fs or c.A is not None or c.base or c.deco:
            continue
        f = fs[len(fs) // 2]
        if en_cara(c, f) and all(en_cara(p, f) for r, p in ventanas if r == G.r(j) and f in p.ve0) and np.abs(np.subtract(caja(np.vstack(en_video(E.v, c, f / M.FPS))), c.ve0[f])).max() < 4:  # lo que pregunta en cada fotograma dónde está su cara ya se ha ido con ella
            pon(E.v, c, M.afin(*d), f)


if __name__ == "__main__":
    import sys
    import montar
    v = montar.carga(sys.argv[1])
    for a, b, q, s, dx, dy, per, sale, choca in v.encajado:
        print(f"  {a:5.1f} a {b:5.1f} s  ×{s:.2f} {dx:+5d} {dy:+5d}{f'  persona ×{per[0]:.2f} {per[1]:+.0f} {per[2]:+.0f}' if per != QUIETO else ''}{f'  SE SALE {sale}' if sale else ''}{f'  PISA {choca}' if choca else ''}  {q[:110]}")
    print(f"ENCAJADO: {len(v.encajado)} grupos")
