"""Vertical, con la gramática de el editor (los cinco ganchos y el cuerpo)."""
import math

import cv2
import numpy as np

from guia import *  # noqa: F401,F403
from guia import Fogonazo, Guia, gira, parpadea, parte, vuela  # noqa: F401
import dibujos as D
import gancho as G
import motor as M
import trazo as T
import sonido as X

# ── LA DISCUSIÓN DE PAPEL: lo que comparten las cuatro verticales dibujadas ──
# Todo es cartulina recortada con el filo a boli blanco, y se mueve a saltos (diez posturas por segundo).
# Los colores van en (azul, verde, rojo).
KRAFT, CARNE, TINTA, ROJO, GRIS = (44, 68, 98), (92, 132, 180), (38, 30, 28), (40, 38, 178), (84, 72, 66)
SIEMPRE_ = 900.0
try:  # las recetas de multiplicar: con espejo se voltea el fotograma entero, y lo que se lee va aquí del revés para que acabe del derecho
    from recetas import ESPEJO, ZOOM
except ImportError:
    ESPEJO, ZOOM = False, 1.0
DT = [0.0]  # lo que se corre el cuerpo con este hook: los vaivenes se cuentan desde el cuerpo, para que en los cinco salga idéntico
I3 = np.eye(3)


def _pinta_forma(img, q, color, op=1.0, sombra=0.0, grano=None):
    """Rellena un polígono (en píxeles de `img`) de color de cartulina, con su sombra blanda."""
    hh, ww = img.shape[:2]
    S = max(.05, ww / W) if sombra else 1
    if sombra:
        d = np.array([10, 18]) * .55
        x0, y0 = np.maximum(0, np.floor(q.min(0) + d - 26)).astype(int)
        x1, y1 = np.minimum([ww, hh], np.ceil(q.max(0) + d + 26)).astype(int)
        if x1 - x0 > 8 and y1 - y0 > 8:
            z = np.zeros(((y1 - y0) // 4 + 1, (x1 - x0) // 4 + 1), np.uint8)
            cv2.fillPoly(z, [np.round((q + d - [x0, y0]) * 4).astype(np.int32)], int(255 * sombra), cv2.LINE_AA, 4)
            z = cv2.resize(cv2.GaussianBlur(z, (0, 0), 2.2), (x1 - x0, y1 - y0))
            c = img[y0:y1, x0:x1]
            img[y0:y1, x0:x1] = cv2.multiply(c, cv2.merge([255 - z] * 3), scale=1 / 255)
    x0, y0 = np.maximum(0, np.floor(q.min(0)) - 1).astype(int)
    x1, y1 = np.minimum([ww, hh], np.ceil(q.max(0)) + 2).astype(int)
    if x1 - x0 < 2 or y1 - y0 < 2:
        return
    z = np.zeros((y1 - y0, x1 - x0), np.uint8)
    cv2.fillPoly(z, [np.round((q - [x0, y0]) * 16).astype(np.int32)], int(255 * op), cv2.LINE_AA, 4)
    if callable(color):
        v = color(x0, y0, x1 - x0, y1 - y0)
    else:
        v = np.empty((y1 - y0, x1 - x0, 3), np.uint8)
        v[:] = color
        g = _GRANO[y0 % 512:, x0 % 512:]
        g = np.tile(_GRANO, ((y1 - y0) // 512 + 2, (x1 - x0) // 512 + 2))[y0 % 512:y0 % 512 + y1 - y0, x0 % 512:x0 % 512 + x1 - x0]
        v = cv2.add(v, cv2.merge([g] * 3))
    c = img[y0:y1, x0:x1].copy()
    M.mezcla(c, v, z)
    img[y0:y1, x0:x1] = c


_r = np.random.default_rng(5)
_GRANO = np.clip(9 + 5 * cv2.GaussianBlur(_r.normal(0, 1, (512, 512)).astype(np.float32), (0, 0), 1.1) * 2.2, 0, 40).astype(np.uint8)

# ── CON ESPEJO: el chat, las apps y lo dibujado en ellas se leen del derecho; la persona, volteada ──
ESPEJO = bool(getattr(M, "RE", None) and M.RE.ESPEJO)
_VUELTA = np.array([[-1, 0, W], [0, 1, 0], [0, 0, 1.0]])


def al_otro_lado(g):
    """Las ventanas en las que se le ve DENTRO de una pantalla: la pantalla se endereza, así que cambian de lado con ella, y él se queda centrado en la suya."""
    if not ESPEJO:
        return g
    antes = g.portal

    def portal(n, fuera, dentro, R, mueve, recorte=None, R0=None, flota=None, **k):
        if fuera != "hondo":
            return antes(n, fuera, dentro, R, mueve, recorte, R0=R0, flota=flota, **k)
        q = np.asarray(recorte(0.0) if recorte else M.redondeado(*R, 26), float)[:, 0]
        d = W - q.min() - q.max()
        cor = lambda r: (r[0] + d, *r[1:]) if r else r
        rec = (lambda p: np.asarray(recorte(p), float) * [-1, 1] + [W, 0]) if recorte else None
        fl = (lambda t: (-flota(t)[0], flota(t)[1])) if flota else None
        return antes(n, fuera, dentro, cor(R), mueve, rec, R0=cor(R0), flota=fl, **k)
    g.portal = portal
    return g


if ESPEJO:
    _pegado = M.Video.pegado

    def pegado_(self, p, t):
        m = _pegado(self, p, t)
        if p.fuera != "hondo" or p.viaja or p.pega is None:
            return m
        k = self.esc[p.fuera].cam(t) @ np.linalg.inv(p.pega)
        return m @ np.linalg.inv(k) @ _VUELTA @ k @ _VUELTA
    M.Video.pegado = pegado_


if hasattr(M.Video, "leve"):
    _leve = M.Video.leve
    # las versiones mueven un poco lo dibujado; en una pantalla de la app no puede ser: el marco se despega del texto que rodea
    M.Video.leve = lambda self, n, t: M.I3 if n == "hondo" else _leve(self, n, t)


def sobre(g, ventana, tz):
    """Lo que señala algo de DENTRO de una ventana (un aro sobre un precio): con espejo va con lo que señala."""
    return g.sobre(ventana, tz) if ESPEJO else tz


def derecho(tz):
    """Una marca de visto, un signo: con espejo no se voltea."""
    return T.recto(tz) if ESPEJO else tz

class Encima(M.Suelto):
    """LA línea, otra vez, por encima de los papeles: los recortes tapan las rayas que tienen detrás y ella no puede quedarse debajo."""

    def __init__(self, g, i):
        super().__init__([np.array([[0., 0.], [1., 1.]])], 0, .001)
        self.guia, self.i, self.cual = g, i, None

    def trozo(self, t):
        lin = getattr(self.guia, "linea", None)          # el motor de versiones mide los dibujos antes de que esté puesta
        z = lin.trozos(t) if lin else []
        z = [q for q in z if len(q[0]) > 1 and T.largos(q[0])[-1] > 2]
        self.cual = z[self.i] if len(z) > self.i else None
        return self.cual

    def tramo(self, t):
        q = self.trozo(t)
        self.g = q[2] if q else 1
        return (0.0, 1.0) if q else (0.0, 0.0)

    def puntos(self, t):
        return [self.cual[0]]


def dale_aire(g):
    """Deja aire entre su cara y los papeles: en los arranques B a E se le sube un poco (se echa hacia delante al hablar y el cartel le rozaba la barbilla) y, si la receta lo amplía, se le aparta lo que crece."""
    plano, z = g.plano, ZOOM - 1

    def otro(n, *a, sitio=(.5, .5), **k):
        x, y = sitio
        if n == "p0" and g.hook > 1:
            y -= .03
        return plano(n, *a, sitio=(x + (1 if x > .5 else -1) * .45 * z, y - .5 * z), **k)
    g.plano = otro
    return g


class Taller:
    """La mesa de recortar: guarda los papeles por orden, los pega al plano que se ve (y se van con su hoja) y lleva el reloj a saltos."""

    def __init__(self, g, primero):
        self.g, self.P, self.tr, self.primero = g, [], [], primero
        DT[0] = g.dt

    def q(self, t):
        """El reloj de la animación a mano: una postura cada tres fotogramas, contados en el cuerpo."""
        return math.floor((t - self.g.dt + .5 / M.FPS) * 10 + 1e-4) / 10 + self.g.dt

    def dueno(self, a):
        """(plano, cuándo empieza a verse libre, la transición que se lo lleva o None)."""
        n, lib = self.primero, -9.0
        for q in sorted(self.tr, key=lambda k: k["t"]):
            if a < q["t"] - 1e-6:
                return n, lib, q
            n, lib = q["a"], q["t"] + q["d"] * (.72 if q["tipo"] in ("arranca", "arruga") else 1.0)
        return n, lib, None

    def lleva(self, k):
        """La matriz de la hoja que se lleva lo que hay en ella."""
        if k is None or not k["por"]:
            return lambda t: I3
        p = k["por"]
        return lambda t: p.dentro_m(t) if k["t"] <= t < k["t"] + k["d"] else I3

    def viste(self):
        """Los planos pintan los papeles que llevan pegados, y LA línea va siempre por encima de ellos."""
        self.g.S += [Encima(self.g, i) for i in range(4)]
        for n in {q[0] for q in self.P}:
            per = self.g.esc[n]
            de_antes, suyos = per.pinta, [q for q in self.P if q[0] == n]

            def pinta(dst, m, t, de_antes=de_antes, suyos=suyos):
                de_antes(dst, m, t)
                for _, a, b, f in suyos:
                    if a <= t < b:
                        f(dst, m, t)
            per.pinta = pinta

    def _vida(self, a, b, medio=None):
        a = M.entre(a)
        n, lib, k = self.dueno(a + .7 / M.FPS)
        fin = SIEMPRE_ if k is None else k["t"] + k["d"]
        b = fin if b is None else min(M.entre(b), fin)
        bl = b  # hasta cuándo se ven sus rayas: si la tachan, hasta que el garabato pasa por ella
        if k and b > k["t"] and not k["por"]:
            bl = k["t"] + .02
            if k["tipo"] == "tacha":
                f = min(1, max(0, (medio(k["t"]) if medio else .5 * H) / H))
                f = 1 - f if k["sube"] else f
                bl = k["t"] + k["d"] * float(np.interp((f + .1) / 1.3, [.5 * u + .5 * suave(u) for u in np.linspace(0, 1, 40)], np.linspace(0, 1, 40)))
        rec = k["por"].n if k and k["por"] and b > k["t"] and k["tipo"] == "arruga" else None
        return n, a, b, max(a, lib), bl, self.lleva(k), rec

    def papel(self, poly, trazos=(), a=0.0, b=None, mov=None, color=KRAFT, linea=None, gr=8.5, sombra=True, filo=True, dibuja=.001, vivo=None, gd=None, tapa=True):
        """Un recorte: su cuerpo de color, su sombra y su filo. `linea`=(a, b, con[, nuevo]): el filo lo traza LA línea en ese tiempo. Sin `b`, dura lo que su hoja."""
        g = self.g
        alto = lambda t: float((M.aplica(mov(t), (poly(t) if callable(poly) else np.asarray(poly, float))) if mov else (poly(t) if callable(poly) else np.asarray(poly, float)))[:, 1].mean())
        n, a, b, al, bl, H_, rec = self._vida(a, b, alto)
        P = poly if callable(poly) else (lambda t, p=np.asarray(poly, float): p)
        m = (lambda t: H_(t) @ mov(self.q(t))) if mov else H_
        m0 = (lambda t: mov(self.q(t))) if mov else (lambda t: I3)
        Pq = lambda t: P(self.q(t))
        ta, tb = (M.entre(linea[0]), linea[1]) if linea else (a, a)
        op = lambda t: suave((t - ta - .25 * (tb - ta)) / max(.001, .5 * (tb - ta))) if linea else 1.0
        if color is not None:
            def cuerpo(dst, Mx, t):
                o = op(t)
                if o > .02:
                    _pinta_forma(dst, M.aplica(Mx @ m0(t), Pq(t)), color, o, .5 * o if sombra else 0)
            self.P.append((n, a, b, cuerpo))
        cierra = lambda q: np.vstack([q, q[:2]])
        k = dict(mov=m, vivo=vivo, recorte=rec)
        if linea:
            c = lambda t: M.aplica(m(t), cierra(infla(Pq(t), 3)))
            g.raya(c, linea[0], linea[1], con=linea[2], nuevo=len(linea) > 3 and linea[3], g=gr)
            g.pinta([lambda t: cierra(infla(Pq(t), 3))], tb - .005, .004, "pantalla", (bl, .001), gr, tapa=lambda t: Pq(t), **k)
            if trazos:
                g.pinta(self._cj(trazos), tb, dibuja, "pantalla", (bl, .001), gd or gr * .85, **k)
        elif bl > al:
            tp = (lambda t: Pq(t)) if tapa and color is not None else None
            tz = ([lambda t: cierra(Pq(t))] if filo else []) + (self._cj(trazos) if dibuja < .01 and not gd else [])
            if tz:
                g.pinta(tz, al, .001, "pantalla", (bl, .001), gr, tapa=tp, **k)
            if trazos and (gd or dibuja >= .01):
                g.pinta(self._cj(trazos), al, dibuja, "pantalla", (bl, .001), gd or gr, tapa=None if tz else tp, **k)
        return m

    def _cj(self, trazos):
        return [(lambda t, z=z: z(self.q(t))) if callable(z) else z for z in trazos]

    def pegatina(self, fichero, poly, caja, a, b=None, mov=None, sombra=False):
        """Una imagen (un logo) pegada a un papel: `caja` (x, y, lado) es donde cae su cuadrado de arriba."""
        n, a, b, *_ = self._vida(a, b)
        im = cv2.imread(str(fichero))
        im = cv2.resize(im[:im.shape[1]], (512, 512), interpolation=cv2.INTER_AREA)
        m0 = (lambda t: mov(self.q(t))) if mov else (lambda t: I3)
        x, y, w = caja
        R = M.afin(w / 512, x, y) @ (np.array([[-1, 0, 512], [0, 1, 0], [0, 0, 1.0]]) if ESPEJO else I3)

        def cuerpo(dst, Mx, t):
            A = Mx @ m0(t)
            v = lambda x0, y0, ww, hh: cv2.warpAffine(im, (M.afin(1, -x0, -y0) @ A @ R)[:2], (ww, hh), flags=cv2.INTER_AREA if A[0, 0] * w < 400 else cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
            _pinta_forma(dst, M.aplica(A, poly), v, 1.0, .5 if sombra else 0)
        self.P.append((n, a, b, cuerpo))

    def suelto(self, trazos, a, b=None, mov=None, gr=8, dibuja=.001, tapa=None, vivo=None):
        n, a, b, al, bl, H_, rec = self._vida(a, b)
        m = (lambda t: H_(t) @ mov(self.q(t))) if mov else H_
        if bl > al:
            return self.g.pinta(self._cj(trazos), al, dibuja, "pantalla", (bl, .001), gr, mov=m, tapa=tapa, vivo=vivo, recorte=rec)

    def letrero(self, lineas, a, b=None, mov=None, x=None):
        """El título, escrito en un papel: entero desde el primer fotograma."""
        n, a, b, al, bl, H_, rec = self._vida(a, b)
        m = (lambda t: H_(t) @ mov(self.q(t))) if mov else H_
        self.g.titular(lineas, al, dur=.001, quita=(bl, .001), x=x, mov=m)

    # ── las transiciones: la imagen es una hoja ──
    def _hoja(self, n, de, a, t, d, recorte, pose, curva, tipo):
        t0, d = M.entre(t), d
        p = self.g.portal(n, a, de, (0, 0, W, H), [("salir", t0, d, curva)], recorte, abre=(t0 - .01, t0 - .005), cierra=(t0 + d, t0 + d + .0005), pose=pose, borroso=True)
        filo = lambda s: np.vstack([p.poligono(s), p.poligono(s)[:2]])
        self.g.pinta([filo], t0, .001, "pantalla", (t0 + d, .001), 12)
        if not any(q["t"] == t0 for q in self.tr):
            self.tr.append(dict(t=t0, d=d, de=de, a=a, tipo=tipo, por=p if tipo != "rompe" else None))
        return p

    def arranca(self, de, a, t, d=.44, lado=1):
        """La hoja con él se arranca del taco y sale girando."""
        r = np.random.default_rng(int(abs(t - self.g.dt) * 100))
        xs = np.linspace(-30, W + 30, 46)
        hoja = np.vstack([np.column_stack([xs, -46 + r.uniform(-26, 26, 46)]), [(W + 40, H + 60), (-40, H + 60)]])

        def pose(p):
            u = 1 - p
            return gira(W / 2 - lado * 900, H + 300, lado * 46 * u, lado * 700 * u, 260 * u - 340 * u * (1 - u))
        return self._hoja(f"arr{t:.2f}", de, a, t, d, lambda p: M.aplica(pose(p), hoja), pose, lambda x: x ** 1.7, "arranca")

    def arruga(self, de, a, t, d=.62, lado=1, centro=(540, 980)):
        """La hoja con él se hace una bola y sale volando."""
        r = np.random.default_rng(int(abs(t - self.g.dt) * 100) + 7)
        n, C = 72, np.array(centro, float)
        A = np.linspace(0, 2 * math.pi, n, endpoint=False)
        dx = np.where(np.cos(A) > 0, W + 10 - C[0], C[0] + 10) / np.maximum(1e-6, abs(np.cos(A)))
        dy = np.where(np.sin(A) > 0, H + 10 - C[1], C[1] + 10) / np.maximum(1e-6, abs(np.sin(A)))
        lleno, bola, ruido = np.minimum(dx, dy), 190 * (1 + r.uniform(-.13, .1, n)), np.convolve(np.tile(r.uniform(-1, 1, n), 3), [.25, .5, .25], "same")[n:2 * n]
        U = np.column_stack([np.cos(A), np.sin(A)])
        sale = lambda u: (gira(0, 0, lado * 300 * u, lado * 900 * u, -760 * 4 * u * (1 - u) * .55 + 260 * u * u))
        fase = lambda p: (suave(min(1, (1 - p) / .56)), max(0, (1 - p - .56) / .44))

        def recorte(p):
            v, u = fase(p)
            q = U * (lleno * (1 - v) + bola * v + ruido * 120 * math.sin(math.pi * min(1, v)) ** .8)[:, None]
            return M.aplica(sale(u), q * (1 - .25 * u)) + C

        def pose(p):
            v, u = fase(p)
            z = (1 + (.44 - 1) * v) * (1 - .25 * u)
            return M.afin(1, *C) @ sale(u) @ gira(0, 0, lado * 16 * v, z=z) @ M.afin(1, *-C)
        p = self._hoja(f"arg{t:.2f}", de, a, t, d, recorte, pose, lambda x: x, "arruga")
        k = [(r.uniform(0, 6.28), r.uniform(.25, .95), r.uniform(-1.3, 1.3), r.uniform(.2, .8)) for _ in range(11)]
        t0 = M.entre(t)

        def pliegue(i):
            a0, r0, da, dr = k[i]

            def f(s):
                v, u = fase(p.p(s))
                R = 1000 * (1 - v) + 180 * v
                q = np.array([[R * (r0 + (dr - r0) * x) * math.cos(a0 + da * x), R * (r0 + (dr - r0) * x) * math.sin(a0 + da * x)] for x in (0, .3, .6, 1)]) + 14 * np.array([[0, 1], [1, -1], [-1, 1], [1, 0]])
                return M.aplica(sale(u), q * (1 - .25 * u)) + C
            return f
        self.g.pinta([pliegue(i) for i in range(11)], t0 + .08, .14, "pantalla", (t0 + d, .001), 8)
        return p

    def rompe(self, de, a, t, d=.5):
        """La hoja se rompe en dos por el medio."""
        r = np.random.default_rng(int(abs(t - self.g.dt) * 100) + 3)
        ys = np.linspace(-30, H + 30, 40)
        raja = np.column_stack([W / 2 + 60 * np.sin(ys / 260) + r.uniform(-26, 26, 40), ys])
        o = []
        for lado in (-1, 1):
            fuera = -60 if lado < 0 else W + 60
            hoja = np.vstack([raja, [(fuera, H + 40), (fuera, -40)]])
            pose = lambda p, l=lado: gira(W / 2 + l * 900, H + 500, l * 24 * (1 - p), l * 520 * (1 - p), 160 * (1 - p))
            o.append(self._hoja(f"rom{t:.2f}{lado}", de, a, t, d, lambda p, h=hoja, ps=pose: M.aplica(ps(p), h), pose, lambda x: x ** 1.6, "rompe"))
        return o

    def tacha(self, de, a, t, d=.5, sube=False):
        """Un garabato gordo barre la pantalla y detrás ya está lo siguiente."""
        g, t0 = self.g, M.entre(t)
        N = 9
        ys = np.linspace(-160, H + 160, N * 2)
        z = np.array([(-90 if i % 2 else W + 90, y + (130 if i % 2 else 0)) for i, y in enumerate(ys)])
        if sube:
            z = z * [1, -1] + [0, H]
        Z = T.tiembla(z, 9, 160, 5)
        cur = lambda x: .5 * x + .5 * suave(x)
        cab = lambda s: 1.3 * cur(min(1, max(0, (s - t0) / d)))

        def corte(p):
            e = 1.3 * p - .15
            y = (-160 + (H + 320) * e)
            q = np.array([(-20, y + 60), (270, y - 30), (540, y + 40), (800, y - 40), (W + 20, y + 30)])
            q = np.vstack([q, [(W + 20, -400), (-20, -400)]])
            return q * [1, -1] + [0, H] if sube else q
        g.portal(f"tac{t:.2f}", de, a, (0, 0, W, H), [("entrar", t0, d, cur)], corte, abre=(t0 - .01, t0 - .005))
        self.tr.append(dict(t=t0, d=d, de=de, a=a, tipo="tacha", por=None, sube=sube))
        g.pinta([lambda s: (lambda h: T.corta(Z, max(0, min(.985, h - .3)), max(.012, min(1, h))))(cab(s))], t0, .001, "pantalla", (t0 + d, .001), 150, vivo=.6)


def infla(p, d):
    """El polígono, `d` píxeles más grande (hacia fuera del centro)."""
    c = (p.min(0) + p.max(0)) / 2
    k = np.maximum(1, (p.max(0) - p.min(0)) / 2)
    return c + (p - c) * (1 + d / k)


def mueve(c, *ks):
    """Una postura por fotogramas clave alrededor del punto `c`: (t, dx, dy, grados, tamaño)."""
    f = [claves(*[(k[0], (*k, 0, 0, 0, 1)[i] if i < len(k) else (0, 0, 0, 0, 1)[i]) for k in ks]) for i in (1, 2, 3, 4)]
    return lambda t: gira(c[0], c[1], f[2](t), f[0](t), f[1](t), f[3](t))


def entra(c, a, desde, giro=0.0, d=.3, sale=None, z=1.0, meneo=1.2):
    """Entra en `a` desde (dx, dy), se pasa un poco y se asienta; `sale`=(t, (dx, dy), giro, dura). Quieto, se menea como un papel."""
    ks = [(a, *desde, giro, z), (a + d * .7, -desde[0] * .05, -desde[1] * .05, -giro * .18, 1.0), (a + d, 0, 0, 0, 1.0)]
    if sale:
        t, h, gi, du = sale
        ks += [(t, 0, 0, 0, 1.0), (t + du * .25, -h[0] * .04, -h[1] * .04, -gi * .1, 1.0), (t + du, *h, gi, 1.0)]
    m = mueve(c, *ks)
    return (lambda t: m(t) @ gira(c[0], c[1], meneo * math.sin((t - DT[0]) * 5.1 + c[0]))) if meneo else m


def tubo(p, w0, w1=None):
    """Una tira de cartulina que sigue una curva: un brazo."""
    p = np.asarray(p, float)
    w1 = w1 if w1 is not None else w0
    d = np.gradient(p, axis=0)
    n = np.column_stack([-d[:, 1], d[:, 0]]) / np.maximum(1e-6, np.hypot(d[:, 0], d[:, 1]))[:, None]
    w = np.linspace(w0, w1, len(p))[:, None] / 2
    return np.vstack([p + n * w, (p - n * w)[::-1]])


def blando(*p):
    """Un contorno cerrado y redondo por esos puntos."""
    p = [tuple(q) for q in p]
    c = T.curva([p[-1], *p, p[0], p[1]], 8)
    k = 8
    return c[k:-k]


# ── el cliente ──────────────────────────────────────────────────────────────────────────────────────────────────────
CUERPO = blando((0, 78), (-86, 96), (-152, 150), (-186, 270), (-214, 400), (-176, 520), (0, 556), (176, 520), (214, 400), (186, 270), (152, 150), (86, 96))
CABEZA = blando((0, -104), (-62, -90), (-92, -36), (-100, 30), (-88, 84), (0, 112), (88, 84), (100, 30), (92, -36), (62, -90))
#        ceja (inclinación, altura), boca (curva, abierta), párpado
GESTOS = {"enfado": (16, 2, -13, .5, .85), "grita": (18, 0, -8, 1.0, 1), "duda": (-12, -10, -4, .15, 1), "susto": (-14, -18, 0, .8, 1.25), "contento": (-6, -10, 16, .35, 1), "calla": (2, 0, 0, .0, .7), "harto": (3, 4, -9, .0, .4)}


def cliente(tl, a, b, mov, gesto="enfado", mi=(-190, 330), md=(190, 330), mira=-.6, habla=(), piernas=False, coge=None, corbata=0.0, delante=None, linea=None, codo=70):
    """El cliente recortado: (0, 0) es el centro de su cabeza, que mide unos 200 de alto; el cuerpo llega a 556 (con piernas, a 690).
    `gesto`: un nombre o [(desde, nombre)…]. `mi`, `md`: sus manos (fijas o en el tiempo). `habla`: [(desde, hasta)…]. `coge`: pinta algo entre el cuerpo y los brazos."""
    G = [(-1, gesto)] if isinstance(gesto, str) else sorted(gesto)
    ge = lambda t: GESTOS[next(n for s, n in reversed(G) if t >= s - 1e-6)] if t >= G[0][0] else GESTOS[G[0][1]]
    f = lambda q: q if callable(q) else (lambda t, q=np.array(q, float): q)
    mi, md, mira = f(mi), f(md), mira if callable(mira) else (lambda t, v=mira: v)
    boca = lambda t: ge(t)[3] * (.35 + .65 * abs(math.sin((t - DT[0]) * 19))) if any(x <= t < y for x, y in habla) else ge(t)[3] * .35
    if piernas:
        for k in (-1, 1):
            pi_ = np.array([(k * 40, 500), (k * 120, 500), (k * 112, 650), (k * 160, 664), (k * 164, 692), (k * 44, 692)], float)
            tl.papel(pi_, a=a, b=b, mov=mov, color=TINTA, sombra=False)
    tl.papel(CUERPO, [T.curva([(-86, 98), (-52, 210), (-6, 330), (-2, 548)]), T.curva([(86, 98), (56, 210), (-6, 330)]), D.arco(16, 400, 8), D.arco(18, 470, 8), T.curva([(100, 250), (128, 244), (160, 254)])], a, b, mov, KRAFT, linea=linea)
    co = np.array([(-16, 100), (18, 100), (12, 130), (44, 250), (10, 292), (-26, 246), (-10, 130)], float)
    cm = lambda t: M.aplica(gira(0, 104, 9 + corbata + 5 * math.sin((t - DT[0]) * 6)), co)
    tl.papel(cm, [lambda t: M.aplica(gira(0, 104, 9 + corbata + 5 * math.sin((t - DT[0]) * 6)), D.L((-10, 130), (12, 130)))], a, b, mov, ROJO, sombra=False, gr=7)
    # la cabeza
    pelos = [D.C((-20, -100), (-34, -128), (-26, -150)), D.C((4, -104), (2, -136), (18, -158)), D.C((28, -98), (40, -122), (60, -132))]
    for k in (-1, 1):
        tl.papel(D.arco(k * 100, 10, 20, 28), a=a, b=b, mov=mov, color=CARNE, sombra=False)
    dx = lambda t: 24 * mira(t)
    ceja = lambda k: (lambda t: D.L((dx(t) + k * 20, -36 + ge(t)[1] + .5 * ge(t)[0]), (dx(t) + k * 62, -40 + ge(t)[1] - .8 * ge(t)[0])))
    ojo = lambda k: (lambda t: D.arco(dx(t) + k * 38, -8, 9, max(1.5, 11 * ge(t)[4] * parpadea(t - DT[0] + .3)), n=12))
    nariz = lambda t: D.C((dx(t) * 1.3 - 14, 2), (dx(t) * 1.7 - 24, 30), (dx(t) * 1.7, 42), (dx(t) * 1.7 + 24, 30), (dx(t) * 1.3 + 14, 2))

    def bigote(t):
        x, s = dx(t) * 1.4, .6 * ge(t)[2]
        return np.array([(x + 72 * u, 58 + 12 * abs(u) - 8 * math.cos(u * 3.1) - s * abs(u) ** 2 * 1.2 + (9 if i % 2 else -9) * (1 - .75 * abs(u))) for i, u in enumerate(np.linspace(-1, 1, 26))])

    def labio(t):
        x, c, o = dx(t) * 1.3, ge(t)[2], boca(t)
        s = np.linspace(-1, 1, 9)
        arr = np.column_stack([x + 26 * s, 84 - .5 * c * s ** 2 + 2])
        return np.vstack([arr, np.column_stack([x + 26 * s[::-1], 86 - .5 * c * s ** 2 + 22 * o * (1 - s ** 2)])]) if o > .08 else arr
    tl.papel(CABEZA, [*pelos, ceja(-1), ceja(1), ojo(-1), ojo(1), nariz, bigote, labio], a, b, mov, CARNE, gd=8)
    if coge:
        coge(mov)
    for k, h in ((-1, mi), (1, md)):
        def brazo(t, k=k, h=h):
            p0, p1 = np.array([k * 140., 176.]), h(t)
            m = (p0 + p1) / 2 + [k * codo, 46]
            return T.curva([tuple(p0), tuple(m), tuple(p1)], 8)
        tl.papel(lambda t, br=brazo: tubo(br(t), 62, 46), a=a, b=b, mov=mov, color=KRAFT, sombra=False)

        def dedos(t, k=k, h=h):
            c = h(t)
            return blando(*[(c[0] + 34 * math.cos(q) * (1.12 if i % 2 else .92), c[1] + 34 * math.sin(q) * (1.12 if i % 2 else .92)) for i, q in enumerate(np.linspace(0, 2 * math.pi, 10, endpoint=False))])
        tl.papel(dedos, [lambda t, h=h: h(t) + D.C((-14, 4), (0, 12), (14, 2))], a, b, mov, CARNE, sombra=False)


def pone(x, y, s=1.0, giro=0.0, espejo=False):
    """Dónde y de qué tamaño va un recorte dibujado alrededor de (0, 0)."""
    m = M.afin(1, x, y) @ gira(0, 0, giro, z=s)
    return m @ np.diag([-1, 1, 1.0]) if espejo else m


def bocata(x, y, w, h, punta):
    """Un bocadillo de cartulina con la punta donde se le diga."""
    p = M.redondeado(x, y, w, h, 44)
    p = T.remuestrea(np.vstack([p, p[:1]]), 14)[:-1]
    q = np.array(punta, float)
    cerca = np.array([min(max(q[0], x + 90), x + w - 90), min(max(q[1], y + 70), y + h - 70)]) if not (y <= q[1] <= y + h) else np.array([x if q[0] < x else x + w, q[1]])
    if q[1] > y + h or q[1] < y:
        cerca[1] = y + h if q[1] > y + h else y
    i = int(np.argmin(np.hypot(*(p - cerca).T)))
    p = np.roll(p, len(p) // 2 - i, 0)
    i = len(p) // 2
    return np.vstack([p[:i - 2], [q], p[i + 3:]])


def aparta(per, q, tomas, sube=0.0):
    """La cara de esas tomas, a la fracción `q` del ancho (lo que deje el zoom)."""
    for i in tomas:
        e = per.enc[i]
        per.enc[i] = [(k, z, cx + (.5 - q) / z, cy - sube, p) for k, z, cx, cy, p in e] if isinstance(e, list) else (e[0], e[1] + (.5 - q) / e[0], e[2] - sube, *e[3:])


def camiseta(x, y, h, rayas=0, solapas=True):
    """Una camiseta de recortable, con sus solapas de papel: (contorno, trazos)."""
    c = np.vstack([D.C((-.17, -1), (0, -.9), (.17, -1)), [(.34, -.93), (.58, -.64), (.4, -.5), (.3, -.62), (.31, 0), (-.31, 0), (-.3, -.62), (-.4, -.5), (-.58, -.64), (-.34, -.93)]])
    tz = [D.L((-.3, -.52 + .13 * i), (.3, -.52 + .13 * i)) for i in range(rayas)]
    if solapas:
        c = np.vstack([c[:len(c) - 10], [(.26, -.965), (.26, -1.1), (.4, -1.06), (.4, -.86)], c[-9:-1], [(-.4, -.86), (-.4, -1.06), (-.26, -1.1), (-.26, -.965)]])
    return c * h + [x, y], [q * h + [x, y] for q in tz]


def movil(x, y, w, h):
    """El móvil recortado: (contorno, trazos, pantalla)."""
    return M.redondeado(x - w / 2, y - h / 2, w, h, w * .13), [M.redondeado(x - w / 2 + 14, y - h / 2 + 34, w - 28, h - 68, 12), D.L((x - 24, y - h / 2 + 18), (x + 24, y - h / 2 + 18)), D.arco(x, y + h / 2 - 17, 8)], (x - w / 2 + 14, y - h / 2 + 34, w - 28, h - 68)


def rect(w, h, x=0, y=0):
    return np.array([(x - w / 2, y - h / 2), (x + w / 2, y - h / 2), (x + w / 2, y + h / 2), (x - w / 2, y + h / 2)], float)


def tique(w, h, dientes=9):
    """Un tique con el borde de abajo a dientes, alrededor de (0, 0)."""
    xs = np.linspace(w / 2, -w / 2, dientes * 2 + 1)
    return np.vstack([[(-w / 2, -h / 2), (w / 2, -h / 2)], [(x, h / 2 + (0 if i % 2 else -13)) for i, x in enumerate(xs)]])


def rasgada(w, h, semilla=3, n=22):
    """Una hoja con el filo de abajo rasgado."""
    r = np.random.default_rng(semilla)
    return np.vstack([[(-w / 2, -h / 2), (w / 2, -h / 2)], [(x, h / 2 + r.uniform(-14, 10)) for x in np.linspace(w / 2, -w / 2, n)]])


mov_ = lambda q, x, y, s=1.0: [np.asarray(p) * s + [x, y] for p in q]


def hecho_bola(P, t0, d, centro=(0, 0), r=54, semilla=4):
    """Un papel que se arruga hasta una bola entre t0 y t0+d."""
    R = np.random.default_rng(semilla)
    q = T.remuestrea(np.vstack([P, P[:1]]), 26)[:-1]
    a = np.arctan2(q[:, 1] - centro[1], q[:, 0] - centro[0])
    b = np.column_stack([centro[0] + np.cos(a) * r, centro[1] + np.sin(a) * r]) * 1.0
    n = R.uniform(-1, 1, (len(q), 2))
    return lambda t: (lambda u: q * (1 - u) + (b + n * 9) * u + n * 34 * math.sin(math.pi * u))(suave((t - t0) / d))


def cartel(k, lineas, gi, cy=1250, semilla=4, color=TINTA):
    """El título en un cartel de cartulina pegado con dos cintas, a la altura del pecho. Devuelve cómo se mueve."""
    caja_ = lambda t: gira(487, cy, gi + .5 * math.sin((t - DT[0]) * 4.6))
    v = lambda q: np.asarray(q, float) * [-1, 1] + [W, 0] if ESPEJO else q  # el cartel se queda en su sitio, como los titulares
    k.papel(v(rasgada(870, 408, semilla) + [487, cy]), (), 0, None, caja_, color, gr=10)
    k.letrero([(lineas[0], cy - 168, 84), (lineas[1], cy - 57, 84), (lineas[2], cy + 54, 84)], 0, None, caja_)
    for x, a in ((88, -40), (888, 36)):
        k.papel(v(M.aplica(gira(x, cy - 216, a), rect(104, 36, x, cy - 216))), (), 0, None, caja_, (96, 150, 182), gr=5)
    return caja_


def orla(k, orden, caja_, sub, otro, T1):
    """LA línea en el arranque: rodea los logos y subraya el título; `orden` = [(trazo, desde, hasta)…]."""
    for i, (p, a, b) in enumerate(orden):
        mm = caja_ if p is sub else otro
        volt = ESPEJO and p is sub
        k.g.raya(lambda t, mm=mm, p=(p * [-1, 1] + [W, 0] if volt else p): M.aplica(mm(k.q(t)), p), a, b, con=.1, nuevo=i == 0 or p is sub or orden[i - 1][0] is sub, g=11)
    k.g.L[-1].borra = (T1, .02)


# ── el sonido del papel ─────────────────────────────────────────────────────────────────────────────────────────────

def cruje(dura, n=26, semilla=1, grave=1400, agudo=9000, loma_=lambda u: 1.0):
    """Papel que se arruga: chasquidos secos y desordenados."""
    r = np.random.default_rng(semilla)
    N = int(dura * X.SR)
    y = np.zeros(N)
    for _ in range(n):
        a, l = int(r.uniform(0, .92) * N), int(r.uniform(.004, .03) * X.SR)
        l = min(l, N - a)
        y[a:a + l] += r.normal(0, 1, l) * np.exp(-np.arange(l) / (l * .28)) * r.uniform(.25, 1) * loma_(a / N)
    y += r.normal(0, .05, N) * np.array([loma_(u) for u in np.linspace(0, 1, 64)]).repeat(N // 64 + 1)[:N]
    return X.filtra(y, grave, agudo)


def rasga(dura, desde=1200, hasta=5200, dientes=70, semilla=2):
    """Papel que se rasga: ruido a golpecitos muy seguidos, cada vez más agudo."""
    N = int(dura * X.SR)
    u = np.arange(N) / N
    r = np.random.default_rng(semilla)
    ruido = r.normal(0, 1, N)
    k = np.clip(u * 7.999, 0, 7).astype(int)
    y = np.zeros(N)
    for i in range(8):
        f = desde * (hasta / desde) ** (i / 7)
        y += X.filtra(ruido, f * .6, min(16000, f * 2.1)) * np.clip(1 - np.abs(u * 7 - i), 0, 1)
    am = .35 + .65 * np.abs(np.sin(np.pi * dientes * dura * u + 1.5 * np.sin(23 * u))) ** 2
    return y * am * np.clip(u / .06, 0, 1) * np.clip((1 - u) / .12, 0, 1)


def de_papel(v):
    """El sonido de cada transición, según cómo se va la hoja: rasgar, arrugar, romper o tachar. Ninguna suena igual que la de antes."""
    import guia
    o = []
    for i, q in enumerate(sorted(v.k.tr, key=lambda q: q["t"])):
        d, s = q["d"], 11 + 7 * i
        vel = .86 + .09 * (i % 4)
        ss = {
            "arranca": lambda: [S("", 0, rasga(d * .8, 900 * vel, 4600 * vel, 60 + 9 * (i % 3), s), 0), S("", d * .6, bib("foley-paper-paper-2", 0, .7, velo=vel, baja=.2, corte=(180, None)), -3, "cima")],
            "arruga": lambda: [S("", 0, cruje(d * .72, 34, s, 1100 * vel, 8000), 0), S("", d * .72, soplo(.3, 1800, 500, loma((.4, 1, .2)), semilla=s), -5), S("", d * .62, golpe(.2, 190, 90, .3), -6, graves=True)],
            "rompe": lambda: [S("", 0, rasga(d * .55, 2600 * vel, 900, 95, s), 0), S("", d * .5, bib("foley-paper-paper-3", 0, .5, velo=vel, baja=.15, corte=(160, None)), -2, "cima"), S("", d * .3, golpe(.24, 150, 70, .3), -3, graves=True)],
            "tacha": lambda: [S("", d * .19 * j, rafaga(.13, 5 + i + 3 * j, .8 + .12 * ((i + j) % 3)), 0) for j in range(4)] + [S("", d * .5, soplo(.4, 700, 2600 * vel, loma((.5, 1, .2)), semilla=s), -7)],
        }[q["tipo"]]()
        guia.PASOS[f"hoja-{i}"] = lambda dd, ss=ss, n={"arranca": -10.5, "arruga": -10, "rompe": -10, "tacha": -12}[q["tipo"]]: (n, ss)
        o.append(paso(v, f"hoja-{i}", q["t"], q["t"] + d))
    return o


grapa = lambda t, g=-17: suelto("click-mechanical-click-2", t, g, 0, .3, .8)
papelito = lambda t, i=0, g=-20: suelto("foley-paper-paper-3" if i % 2 else "foley-paper-paper-2", t, g, .02, .32, 1.15 + .12 * (i % 3), tipo=f"papelito-{i % 2}")
sello = lambda t, g=-17: S("sello", t, golpe(.22, 210, 85, .5), g, "cima")


def respira(L, menores=("rotulador", "pop", "tic", "papelito", "carta", "aleteo", "pasito", "catalejo", "pincha"), hueco=.4):
    """Un sonido pequeño solo suena si no pisa a otro que cuenta más."""
    menor = lambda x: x.tipo.startswith(menores)
    deja = [x for x in L if not menor(x)]
    for x in sorted((x for x in L if menor(x)), key=lambda x: (x.tipo == "rotulador", x.t)):
        if all(abs(x.t - y.t) >= hueco for y in deja):
            deja.append(x)
    return sorted(deja, key=lambda x: x.t)

VIDEO = "cliente-100-clientes"


def arregla(ws):
    for i, w in enumerate(ws):
        k = w["p"].strip()
        w["p"] = k
        if k.strip(",.") == "ella" and i + 1 < len(ws) and ws[i + 1]["p"].strip(" ,.") == "humana":
            w["p"] = "IA"
        if k == "una" and i + 1 < len(ws) and ws[i + 1]["p"].strip() == "skill":
            w["p"] = "una"
        if k == "o" and i and ws[i - 1]["p"].strip(" ,") == "trabajo":
            ws[i - 1]["p"] = "trabajo,"
    if ws and ws[0]["p"][:1].islower() and ws[0]["t"] < .1:
        ws[0]["p"] = ws[0]["p"][:1].upper() + ws[0]["p"][1:]
    return ws


def tela(r=150, u=1.0):
    """La tela del paraguas alrededor de (0, 0), que es donde nace el mango. `u`: 1 abierto, 0 cerrado."""
    w, h = r * (.2 + .8 * u), r * (1.5 - .55 * u)
    c = np.array([(w * math.cos(a), -h * math.sin(a) ** (.8 + .5 * (1 - u))) for a in np.linspace(math.pi, 0, 26)])
    pic = []
    for i in range(4):  # los picos de abajo
        x0 = w - i * w / 2
        pic += [(x0 - w / 2 * s, -math.sin(math.pi * s) * r * .13 * u) for s in np.linspace(0, 1, 7)[1:]]
    return np.vstack([c, pic[:-1]])


def varillas(r=150, u=1.0):
    w, h = r * (.2 + .8 * u), r * (1.5 - .55 * u)
    return [T.curva([(0, -h), (x * .72, -h * .62), (x, 0)]) for x in (-w / 2, 0.01, w / 2)] + [D.L((0, -h), (0, -h - r * .14))]


def mango(r=150):
    return np.vstack([D.L((0, 0), (0, r * .98)), D.arco(-r * .17, r * .98, r * .17, r * .2, 0, 170)])


def paraguas(k, a, b, mov, r=150, u=1.0, color=ROJO, gr=9, tope=None):
    """El producto: un paraguas de cartulina. `u` puede cambiar con el tiempo."""
    U = u if callable(u) else (lambda t: u)
    Y = tope or (lambda t: 9e3)
    f = lambda q: lambda t: np.minimum(q(t) if callable(q) else q, [9e3, Y(t)])  # lo que pasa de ahí ya se lo ha tragado
    k.papel(f(tubo(mango(r), r * .1)), (), a, b, mov, (96, 150, 182), gr=max(5, gr - 3))
    k.papel(f(lambda t: tela(r, U(t))), [f(lambda t, i=i: varillas(r, U(t))[i]) for i in range(4)], a, b, mov, color, gr=gr)


def recortable(x, y, s, base=True):
    """Un muñeco de los que se recortan en fila, con las manos hasta el borde: alrededor de los pies."""
    p = [(-.5, -.62), (-.17, -.66), (-.1, -.72), (-.17, -.84), (-.1, -.98), (0, -1.01), (.1, -.98), (.17, -.84), (.1, -.72), (.17, -.66), (.5, -.62), (.5, -.5), (.17, -.52), (.2, -.3), (.2, 0), (.04, 0), (0, -.26), (-.04, 0), (-.2, 0), (-.2, -.3), (-.17, -.52), (-.5, -.5)]
    return np.array(p, float) * s + [x, y]


def sol(x, y, r, n=11):
    return np.array([(x + r * (1.0 if i % 2 else .7) * math.cos(q), y + r * (1.0 if i % 2 else .7) * math.sin(q)) for i, q in enumerate(np.linspace(0, 2 * math.pi, 2 * n, endpoint=False))])


def gota(x, y, s):
    return np.array([(x, y - 1.5 * s), (x + .72 * s, y - .2 * s), *[(x + .8 * s * math.cos(q), y + .8 * s * math.sin(q)) for q in np.linspace(0, math.pi, 9)], (x - .72 * s, y - .2 * s)], float)





# ── EL MUNDO DEL CHAT: hojas de la app puestas en un lienzo sin fin, con la cámara que entra, sale y se va de lado ──
PAN = VIDEOS / "cliente-100-clientes/pantallas"
_H = {}


def hoja(n):
    if n not in _H:
        _H[n] = M.Mips(cv2.imread(str(PAN / f"{n}.png")), 2)
    return _H[n]


class Chat(Mundo, M.Clips):
    """Un `Mundo` cuyas escenas llevan debajo una pantalla de la app, que cambia de estado mientras se mira."""

    def __init__(self, primera):
        super().__init__(primera)
        self.bgr, self.h = (26, 20, 11), []

    def pon(self, esc, estados, desde=-9.0, hasta=9e9, funde=.1):
        self.h.append((esc, [(t, hoja(n)) for t, n in estados], desde, hasta, funde))

    def pinta(self, dst, m, t):
        dst[:] = self.bgr
        hh, ww = dst.shape[:2]
        C = m @ self.cam(t)
        for esc, es, a, b, fu in self.h:
            if not a <= t < b:
                continue
            A = C @ np.linalg.inv(self.e[esc])
            s = abs(A[0, 0]) * W / ww if ww else 0
            q = np.sort(M.aplica(A, np.array([[0, 0], [W, H]], float)), axis=0)     # con espejo llega volteada
            if q[1, 0] < 0 or q[1, 1] < 0 or q[0, 0] > ww or q[0, 1] > hh or q[1, 0] - q[0, 0] < 4:
                continue
            k = max(sum(t >= x[0] for x in es) - 1, 0)
            v = es[k][1].pinta(A, (ww, hh), borde=cv2.BORDER_REPLICATE)
            u = suave((t - es[k][0]) / .1) if k else 1.0
            if u < 1:
                v = cv2.addWeighted(v, u, es[k - 1][1].pinta(A, (ww, hh), borde=cv2.BORDER_REPLICATE), 1 - u, 0)
            op = min(1, (t - a) / fu, (b - t) / fu)
            z = np.zeros((hh, ww), np.uint8)
            p = M.redondeado(0, 0, W, H, max(1, min(539, 620 * (1 - s))))
            cv2.fillPoly(z, [np.round(np.clip(M.aplica(A, p), -9e3, 9e3) * 16).astype(np.int32)], int(255 * op), cv2.LINE_AA, 4)
            M.mezcla(dst, v, z)


def globo(x, y, w, h, r=60, pico=58, base=.2):
    p = M.redondeado(x, y, w, h, r)
    return T.remuestrea(np.vstack([p[:36], [(x + r + base * w, y + h), (x - .1 * pico, y + h + pico), (x, y + h - r - .3 * pico)], p[47:], p[:1]]), 14)


def quieto(por):
    por.mueve_, por.mueve, por.p = por.mueve, [], lambda t: 0.0
    return por


cierra_ = lambda q: np.vstack([q, q[:1]])


KRAFT = CARNE = TINTA = ROJO = (20, 16, 13)  # el del bigote, a línea blanca: por dentro, noche


def botella(x, y, k=1.0, s=5):
    """El producto, de un trazo: una botella de agua de pie, con su tapón. El centro, en (x, y)."""
    p = np.vstack([D.L((-34, -230), (34, -230), (34, -182), (27, -176), (28, -156)), D.C((28, -156), (34, -122), (78, -122), (78, -84)), D.L((78, -84), (78, 204)), D.C((78, 204), (78, 230), (66, 230), (52, 230)), D.L((52, 230), (-52, 230)), D.C((-52, 230), (-78, 230), (-78, 220), (-78, 204)), D.L((-78, 204), (-78, -84)), D.C((-78, -84), (-78, -122), (-34, -122), (-28, -156)), D.L((-28, -156), (-27, -176), (-34, -182), (-34, -230))])
    return T.tiembla(T.remuestrea(p * k + [x, y], 10), 1.5, 90, s)


def detalle(x, y, k=1.0):
    """Lo de dentro del trazo: la junta del tapón, el asa y un brillo."""
    return [np.array([(-34, -182), (34, -182)], float) * k + [x, y], D.C((-20, -230), (-20, -264), (20, -264), (20, -230)) * k + [x, y], np.array([(-52, -60), (-53, 96)], float) * k + [x, y]]


# ── los ganchos nuevos (27-12): cada uno en dos ediciones, la escena sola y su cara con la imagen ──
GT_ = dict(ov=blando((0, -100), (-64, -88), (-94, -34), (-96, 24), (-72, 80), (0, 106), (72, 80), (96, 24), (94, -34), (64, -88)),
           cu=blando((0, 92), (-60, 104), (-130, 140), (-158, 250), (-168, 420), (-160, 560), (0, 580), (160, 560), (168, 420), (158, 250), (130, 140), (60, 104)))


def cie_(q):
    q = np.asarray(q, float)
    return np.vstack([q, q[:2]])


def ve_(capas, k=1.0, x=0.0, y=0.0, hasta=None):
    """Solo los trozos de línea que se ven, colocados; `hasta`: por debajo de esa altura, nada."""
    o, q = [], [(np.asarray(p, float), r) for p, r in capas]
    for i, (p, r) in enumerate(q):
        p = np.vstack([p, p[:1]]) if r else p
        p = T.remuestrea(p, 5) if np.ptp(p, 0).max() > 30 else p
        ve = np.ones(len(p), bool)
        for z, rz in q[i + 1:]:
            if rz:
                c_ = z.astype(np.float32).reshape(-1, 1, 2)
                ve &= np.array([cv2.pointPolygonTest(c_, (float(a), float(b)), False) < 0 for a, b in p])
        s = p * k + [x, y]
        ve = ve if hasta is None else ve & (s[:, 1] < hasta)
        ini = None
        for j in range(len(p) + 1):
            si = j < len(p) and ve[j]
            ini = j if si and ini is None else ini
            if not si and ini is not None:
                if j - ini > 1 and (hasta is None or np.ptp(s[ini:j], 0).max() > 60 or s[ini:j, 1].max() < hasta - 14):
                    o.append(T.tiembla(s[ini:j], 1.1, 80, 3 + i))
                ini = None
    return o


def gente(quien, mi, md, gesto="bien", mira=0.0, codo=60):
    """De medio cuerpo: (0, 0), el centro de la cara, que mide 200 de alto. `gesto`: bien, rie, serio, harto, susto, nose."""
    dx, C = 18 * mira, []
    L, R = (lambda p: C.append((np.asarray(p, float), False))), (lambda p: C.append((np.asarray(p, float), True)))
    if quien == "mujer":
        R(blando((4, -148), (-70, -138), (-128, -76), (-134, 10), (-156, 90), (-138, 170), (-110, 240), (0, 230), (110, 240), (138, 170), (156, 90), (134, 10), (128, -76), (74, -138)))
    R(GT_["cu"])
    if quien == "sobrino":
        R(blando((0, 172), (-70, 150), (-112, 96), (-60, 84), (60, 84), (112, 96), (70, 150)))
        for s in (-1, 1): L(D.C((s * 22, 168), (s * 30, 198), (s * 22, 236)))
    else:
        R([(-34, 78), (34, 78), (50, 118), (0, 176), (-50, 118)])
    if quien != "mujer":
        for s in (-1, 1): R(D.arco(s * 98, 12, 22, 29))
    R(GT_["ov"])
    if quien == "sobrino":      # la gorra, del revés
        R(np.vstack([D.L((-100, -34), (100, -34)), D.C((100, -34), (92, -128), (-92, -128), (-100, -34))])); R(D.arco(0, -72, 34, 26, 180, 360)); L(D.L((-34, -56), (34, -56)))
        for x, y in ((-58, 28), (-46, 40), (58, 28), (46, 40)): L(D.arco(dx + x, y, 2, 2, n=6))
    elif quien == "primo":      # pelo de punta y bigotillo
        R(np.vstack([[(-96, -20), (-108, -70), (-80, -78), (-84, -124), (-46, -106), (-30, -146), (2, -112), (34, -146), (48, -106), (86, -122), (82, -78), (108, -68), (96, -20)], D.C((96, -20), (60, -62), (-60, -62), (-96, -20))]))
        R([(dx - 40, 58), (dx, 44), (dx + 40, 58), (dx, 60)])
    elif quien == "calvo":
        for s in (-1, 1): R(blando((s * 92, -44), (s * 112, -30), (s * 112, 10), (s * 94, 0)))
        L(D.C((-20, -84), (0, -92), (26, -84)))
    elif quien == "mujer":
        R(blando((-20, -140), (-84, -118), (-114, -40), (-112, 40), (-92, 30), (-84, -30), (-50, -66), (-20, -98))); R(blando((-20, -140), (60, -134), (112, -60), (114, 40), (94, 30), (88, -30), (50, -62), (0, -92)))
    elif quien == "socio":      # raya al lado, gafas y corbata
        R(np.vstack([D.C((-98, 0), (-112, -90), (-40, -132), (40, -126)), D.C((40, -126), (100, -112), (108, -50), (98, 0)), D.C((98, 0), (84, -56), (10, -50), (-40, -78)), D.C((-40, -78), (-66, -60), (-84, -30), (-98, 0))]))
        R([(-16, 150), (16, 150), (10, 176), (30, 300), (0, 336), (-30, 300), (-10, 176)])
    for k in (-1, 1):
        x = dx + k * 38
        if gesto == "susto": L(D.arco(x, 0, 21, 25)); L(D.arco(x + 4 * mira, 2, 6, 7, n=10))
        else: L(D.arco(x, 0, 6, 9, n=10))
        if quien == "socio": L(cie_(M.redondeado(x - 31, -24, 62, 48, 14)))
        if quien == "mujer": L(D.L((x + k * 14, -10), (x + k * 26, -20)))
        ce = {"harto": ((-24, -20), (24, -44)), "serio": ((-22, -30), (22, -34)), "nose": ((-24, -52), (20, -42)), "susto": ((-24, -44), (24, -50))}.get(gesto, ((-22, -34), (22, -38)))
        L(D.L(*[(x - k * a if False else dx + k * (38 + a), b) for a, b in ce]))
    L(D.C((dx * 1.4 - 4, 14), (dx * 1.6 - 14, 34), (dx * 1.5, 38), (dx * 1.4 + 8, 32)))
    X = dx * 1.3
    if gesto == "rie":
        R(np.vstack([D.C((X - 38, 58), (X - 14, 66), (X + 14, 66), (X + 38, 58)), D.C((X + 38, 58), (X + 26, 92), (X - 26, 92), (X - 38, 58))]))
        if quien == "sobrino": L(D.L((X - 30, 72), (X + 30, 72)))
    elif gesto == "susto": R(D.arco(X, 70, 19, 24))
    elif gesto == "harto": L(D.C((X - 28, 78), (X - 10, 62), (X + 10, 62), (X + 28, 78)))
    elif gesto == "serio": L(D.L((X - 26, 72), (X + 26, 72)))
    elif gesto == "nose": L(D.C((X - 28, 76), (X - 8, 62), (X + 10, 78), (X + 28, 64)))
    else: L(D.C((X - 28, 64), (X - 10, 78), (X + 10, 78), (X + 28, 64)))
    for k, h in ((-1, mi), (1, md)):
        if h is None: continue
        h = np.asarray(h, float); p0 = np.array([k * 126, 196.]); m = (p0 + h) / 2 + [k * codo, 46]
        R(tubo(T.curva([tuple(p0), tuple(m), tuple(h)], 8), 50, 38)); R(D.arco(*h, 31, 31, n=22))
        for j in (-1, 0, 1): L(D.L((h[0] + 11 * j, h[1] - 28), (h[0] + 12 * j, h[1] - 10)))
    return C


def a_(p, x, y, k):
    return ((p[0] - x) / k, (p[1] - y) / k)


def robot_(x, y, k, ojos="bien", mi=(-250, 330), md=(250, 330), hasta=None):
    """El bot: cabeza con antena, barriga con hueco para el logo (de 170, centrado en (0, 285)) y dos pinzas."""
    C = []
    L, R = (lambda p: C.append((np.asarray(p, float), False))), (lambda p: C.append((np.asarray(p, float), True)))
    L(D.L((0, -110), (0, -160))); R(D.arco(0, -176, 17))
    for s in (-1, 1): R(M.redondeado(s * 150 - 18, -34, 36, 74, 12))
    R(M.redondeado(-140, -110, 280, 220, 54)); R(M.redondeado(-36, 110, 72, 44, 8))
    R(M.redondeado(-150, 152, 300, 270, 46))
    for s in (-1, 1): R(M.redondeado(s * 74 - 34, 422, 68, 74, 14))
    for s in (-1, 1):
        if ojos == "x": L(D.L((s * 62 - 22, -40), (s * 62 + 22, 4))); L(D.L((s * 62 + 22, -40), (s * 62 - 22, 4)))
        else: R(D.arco(s * 62, -16, 30)); L(D.arco(s * 62, -14, 9))
        if ojos == "malo": L(D.L((s * 22, -44), (s * 98, -74)))
    L({"bien": D.C((-44, 48), (-16, 70), (16, 70), (44, 48)), "malo": D.C((-44, 70), (-16, 50), (16, 50), (44, 70))}.get(ojos, D.L((-44, 60), (44, 60))))
    for s, h in ((-1, mi), (1, md)):
        if h is None: continue
        h = np.asarray(h, float); p0 = np.array([s * 150, 200.]); m = (p0 + h) / 2 + [s * 44, 30]
        R(tubo(T.curva([tuple(p0), tuple(m), tuple(h)], 8), 40, 34))
        R(D.arco(*h, 36, 36, n=22)); L(D.arco(*h, 14, 14, n=14))
    return ve_(C, k, x, y, hasta)


def bil_(x, y, gi=0, k=1.0):
    """Un billete: (trazos, contorno)."""
    m, f = gira(0, 0, gi, x, y, k), M.redondeado(-116, -62, 232, 124, 14)
    return [T.tiembla(cie_(M.aplica(m, f)), 1.2, 80, int(abs(x))), M.aplica(m, D.arco(0, 0, 40)), *T.recto([M.aplica(m, q) for q in T.escribe("€", 0, -25, 50, semilla=5)[0]], x)], M.aplica(m, f)


def caj_(x, y, w, sem=4):
    """Una caja de cartón de frente, con su cinta: (trazos, contorno). (x, y), la esquina de arriba a la izquierda."""
    f = D.L((x, y), (x + w, y), (x + w, y + w * .8), (x, y + w * .8))
    return [T.tiembla(T.remuestrea(cie_(f), 14), 1.3, 80, sem), D.L((x + w * .38, y), (x + w * .38, y + w * .26), (x + w * .62, y + w * .26), (x + w * .62, y))], f


def eti_(x, y, w, h):
    """Una etiqueta de precio colgada: (trazos, contorno). Arriba, en punta, con su agujero y su cuerda."""
    f = D.L((x + w * .28, y), (x + w * .72, y), (x + w, y + h * .16), (x + w, y + h), (x, y + h), (x, y + h * .16))
    return [T.tiembla(T.remuestrea(cie_(f), 14), 1.3, 90, 4), D.arco(x + w / 2, y + h * .09, 15)], f


def rec_(x, y, w, h, r=24, sem=4):
    f = M.redondeado(x, y, w, h, r)
    return [T.tiembla(cie_(f), 1.2, 90, sem)], f


def equis_(x, y, r):
    return [T.tiembla(T.remuestrea(D.L((x - r, y - r), (x + r, y + r)), 14), 2, 90, 3), T.tiembla(T.remuestrea(D.L((x + r, y - r), (x - r, y + r)), 14), 2, 90, 5)]


class Gan:
    """Un gancho: `uno` monta la escena sola y `dos` su cara (el plano «pg») con la imagen; los dos acaban en «p0»."""

    def __init__(s, g, k0, T1):
        s.g, s.k0, s.T1, s.fin, s.kg, s.x = g, k0, T1, M.entre(T1) - .001, None, {}

    def uno(s, golpe, ab, *a, **k):
        g = s.g
        g.esc["negro"] = s.lam = G.Lamina()
        s.ab = ab
        if golpe == "cae":
            s.en, s.q = G.cae(g, ab, a="p0", dura=.5, hacia=a[0] if a else (0, 1))
            s.x = dict(empieza="negro", sitios={"negro": (-(a[0] if a else (0, 1))[0], -(a[0] if a else (0, 1))[1]), "p0": (0, 0)}, paso=({0: "lado"}.get((a[0] if a else (0, 1))[1], "sube"), .5))
        elif golpe == "asoma":
            s.en, s.q = G.asoma(g, ab, a[0], a[1], a="p0", dura=.54, **k)
            s.x = dict(paso=("dentro", .54))
        elif golpe == "encoge":
            s.en, s.q = G.encoge(g, ab, a[0], a[1], s.T1 - .02 if len(a) < 3 else a[2], a="p0", dura=.56)
            s.x = dict(paso=("fuera", .56))
        else:                     # un fogonazo y el corte
            s.en, s.q = "en:negro", (M.entre(ab) - .001, .001)
            g.fog.append(Fogonazo(ab, .3)); g.pasos.append(Paso("corte", "negro", "p0", M.entre(ab), 1e-5))
            s.x = dict(paso=("salto", .3))
        return s

    def dos(s, golpe, ab, z=1.36, sitio=(.76, .43), forma=None, R=None):
        g = s.g
        g.plano("pg", [(-1, z, .03)], .03, sitio=sitio, solo=g.tomas([0]))
        s.kg, s.en, s.ab, s.lam = Taller(g, "pg"), "en:pg", ab, None
        s.q, c = (M.entre(ab) - .001, .001), lambda t: g.pasos.append(Paso("corte", "pg", "p0", M.entre(t), 1e-5))
        s.x = dict(empieza="pg", sitios={"pg": (0, 0), "p0": (0, 0)})
        if golpe == "flash": g.fog.append(Fogonazo(ab, .3)); c(ab); s.x["paso"] = ("salto", .3)
        elif golpe == "corte": c(ab); s.x["paso"] = ("salto", .3)
        elif golpe == "entra":
            s.q = (ab + .52, .001)
            f0 = np.asarray(forma, float)
            c0, c1, (x, y, w) = f0.min(0), f0.max(0), R
            por = g.portal("gancho", "pg", "p0", (x, y, w, w * H / W), [("entrar", ab, .54)], lambda p: f0 * (1 - p) + (np.array([x, y]) + (f0 - c0) / (c1 - c0) * [w, w * H / W]) * p, abre=(ab - .001, ab), viaja=True)
            por.cierra = (ab + .64, ab + .65); s.x["paso"] = ("dentro", .54)
        else:                     # la cámara se va: abajo, arriba o de lado
            s.q = (ab + .6, .001)
            g.pasos.append(Paso("barre", "pg", "p0", ab, .5)); s.x["sitios"]["pg"] = (-golpe[0], -golpe[1]); s.x["paso"] = ("lado" if golpe[0] else "sube", .5)
        return s

    enc, giros = {}, {}

    def encoge(s, c, x0, y0):
        s.enc = {s.en: (c, x0, y0)}
        return s

    def chico(s, q):
        c, x0, y0 = s.enc[s.en]
        if callable(q): return lambda t: s.chico(q(t))
        if isinstance(q, (list, tuple)) and len(q) and (callable(q[0]) or np.ndim(q[0]) != 1): return [s.chico(j) for j in q]
        r, g = np.array([x0, y0]) + (np.asarray(q, float) - [x0, y0]) * c, getattr(q, "grupo", None)
        if g is None: return r
        if (g, s.en) not in s.giros:      # lo que se lee del derecho sigue marcado al encoger
            e = g.eje
            s.giros[g, s.en] = T.Grupo((lambda t: x0 + (e(t) - x0) * c) if callable(e) else None if e is None else x0 + (e - x0) * c)
        return T.marca(r, s.giros[g, s.en])

    def p(s, tz, a=-1, d=.001, b=None, gr=12, tapa=None, mov=None, detras=False, sale=.001):
        if s.en in s.enc:       # todo el dibujo más pequeño, arrimado a su lado
            tz, tapa, gr = s.chico(tz), None if tapa is None else s.chico(tapa), gr * s.enc[s.en][0] ** .4
        k = {} if tapa is None else dict(tapa=tapa)
        k.update({} if mov is None else dict(mov=mov)); k.update(dict(detras=True) if detras else {})
        s.g.pinta(tz, a, d, s.en, s.q if b is None else (M.entre(b) - .001, sale), gr, **k)
        return s

    def txt(s, t, x, y, h, gr=11, a=-1, d=.001, b=None, sem=12, **k):
        e, s.enc = s.enc, {}     # las letras se encogen antes de darles la vuelta, o saldrían del revés
        if s.en in e: c, x0, y0 = e[s.en]; x, y, h, gr = x0 + (x - x0) * c, y0 + (y - y0) * c, h * c, gr * c ** .4
        s.p(T.recto(T.escribe(t, x, y, h, semilla=sem)[0], x), a, d, b, gr, **k); s.enc = e
        return s

    def logo(s, f, x, y, w, a=-9.0, b=None):
        if s.en in s.enc: c, x0, y0 = s.enc[s.en]; x, y, w = x0 + (x - x0) * c, y0 + (y - y0) * c, w * c
        if s.lam: s.lam.logo(f, x, y, w, a=a, b=9e9 if b is None else b)
        else: s.kg.pegatina(f, M.redondeado(x, y, w, w, w * .22), (x, y, w), max(0, a), *([] if b is None else [b]))
        return s

    def tit(s, *l, caja=(790, 1230), ray=(.5, 1.05), w=600, alto=168, ancho=930):
        g = s.g
        corto = s.q[0] < s.ab
        y0, y1 = g.titular_centro(l, s.q[0] if corto else s.ab + .1, caja=caja, alto=alto, ancho=ancho, esp=s.en, quita=.001 if corto else .1)
        qu = s.q if corto else (s.ab + .06, .1)
        g.raya(T.subrayado(540 - w / 2, y1 + 4, w, True), *ray, s.en, con=.02, nuevo=True, g=15, queda=qu, borra=qu)
        s.x["orla"] = [ray[0]]; g.sin_sub = s.ab + .45
        return s

    def ya(s, *pops):
        if s.kg: s.kg.viste()
        return dict(golpe=s.ab, orla=s.x.pop("orla", []), pops=list(pops), **s.x)

    def f(s, dib, gr=12, a=-1, d=.001, b=None, **k):
        """Una figura con su contorno, que tapa lo de detrás."""
        return s.p(dib[0], a, d, b, gr, tapa=dib[1], **k)

    def pregunta(s, f, x, y, w):
        """La IA a la que no se le preguntó."""
        return s.logo(f, x, y, w).txt("?", x + w / 2, y - w * .78, w * .62, 14)


def bot_piezas(e, x, y, k, t0=.3, sep=70):
    """El bot, por piezas que encajan entre `t0` y `t0` + 0,45: patas, brazos, barriga y cabeza. (x, y), el centro de la cara."""
    def junta(t):
        u = max(0, min(1, (t - t0) / .45))
        return 1 - u * u * (3 - 2 * u)
    for i, (dx, dy, tz) in enumerate((
            (0, 26, [M.redondeado(-108, 430, 68, 70, 14), M.redondeado(40, 430, 68, 70, 14)]),
            (-sep, 24, [M.redondeado(-262, 176, 100, 200, 46), D.arco(-212, 408, 36), D.arco(-212, 408, 13)]),
            (sep, 24, [M.redondeado(162, 176, 100, 200, 46), D.arco(212, 408, 36), D.arco(212, 408, 13)]),
            (0, 0, [M.redondeado(-150, 152, 300, 270, 46)]),
            (0, -64, [D.L((0, -110), (0, -156)), D.arco(0, -174, 17), M.redondeado(-140, -110, 280, 220, 54), D.arco(-62, -16, 28), D.arco(62, -16, 28), D.arco(-62, -14, 8), D.arco(62, -14, 8), D.C((-50, 46), (-18, 74), (18, 74), (50, 46)), D.L((-34, 110), (-34, 148)), D.L((34, 110), (34, 148))]))):
        q = [T.tiembla(np.asarray(cie_(z) if len(z) > 9 else z, float) * k + [x, y], 1.0, 80, 5 + j) for j, z in enumerate(tz)]
        e.p(q, gr=13 if k > .7 else 11.5, mov=lambda t, dx=dx, dy=dy: M.afin(1, dx * k * junta(t), dy * k * junta(t)))


def hucha_(x, y, k=1.0):
    """Una hucha de cerdito mirando a la derecha: (patas, cuerpo, contorno, cara). La ranura queda en (x, y - 112k)."""
    m = lambda q: np.asarray(q, float) * k + [x, y]
    c = D.arco(0, 0, 160, 114)
    patas = [m(D.L((-96, 84), (-96, 140), (-52, 140), (-46, 108))), m(D.L((46, 108), (52, 140), (96, 140), (96, 84))), m(T.curva([(-156, -16), (-184, -34), (-178, -62), (-160, -48), (-176, -24)]))]
    cara = [m(cie_(D.arco(146, 6, 26, 36))), m(D.L((140, -6), (140, 12))), m(D.L((152, -6), (152, 12))), m(D.arco(92, -30, 7)), m(D.L((44, -104), (62, -150), (98, -86))), m(D.L((-40, -110), (40, -110)))]
    return patas, [T.tiembla(cie_(m(c)), 1.3, 90, 4)], m(c), cara


def tokens_(e, x, y0, y1, n=14, r=29, vel=1.0, ancho=112):
    """Tokens que no paran de caer de `y0` a la ranura (x, y1)."""
    for i in range(n):
        def sitio(t, i=i):
            u = ((t + 5) * vel + i / n) % 1
            return np.array([x + ancho * (-1, .1, 1, -.45, .6)[i % 5] * (1 - u ** 2.2) , y0 + (y1 + r + 8 - y0) * u ** 1.25])
        e.p([lambda t, s=sitio: D.arco(0, 0, r) + s(t), lambda t, s=sitio: D.L((-13, -12), (13, -12)) + s(t), lambda t, s=sitio: D.L((0, -12), (0, 15)) + s(t)], gr=7)


def stop_(x, y, r):
    """La señal de stop: (trazos, contorno)."""
    f = np.array([(x + r * math.cos(math.pi / 8 + math.pi / 4 * i), y + r * math.sin(math.pi / 8 + math.pi / 4 * i)) for i in range(8)])
    return [T.tiembla(T.remuestrea(cie_(f), 14), 1.2, 90, 4), T.tiembla(T.remuestrea(cie_((f - [x, y]) * .84 + [x, y]), 14), 1.0, 90, 6)], f


def bien_(x, y, w):
    """El visto bueno, con su punta siempre a la izquierda."""
    return T.recto([T.tiembla(D.L((x - w / 2, y), (x - w * .14, y + w * .36), (x + w / 2, y - w * .4)), 1, 60, 3)], x)


def espejo_():
    import recetas
    return recetas.ESPEJO


# ── ganchos vivos (27-12, 22:00): la lámina se dibuja entera en cada fotograma, a mano y sin parar de moverse ──
NEG_, BLA_ = (17, 13, 14), (255, 255, 255)
RO_, VE_, AM_, AZ_, NA_, RS_ = (70, 64, 240), (110, 205, 60), (60, 205, 255), (250, 165, 60), (87, 119, 217), (190, 110, 250)
gv_LG = {}


def cl01(x): return max(0.0, min(1.0, x))
def sale_(x): return 1 - (1 - cl01(x)) ** 3
def bota2_(x):      # llega, se pasa un poco y se asienta
    x = cl01(x); return 1 + 2.4 * (x - 1) ** 3 + 1.4 * (x - 1) ** 2


class Pincel:
    """El rotulador sobre la lámina. Las coordenadas son las del cuadro; `con` mueve, gira y achica lo que se dibuje dentro."""

    def __init__(s, dst, m, t):
        s.d, s.m, s.t, s.pila, s.tic = dst, m, t, [], int(t * 9)

    def con(s, x, y, k=1.0, g=0.0):
        s.pila.append(s.m); c, n = math.cos(g) * k, math.sin(g) * k
        s.m = s.m @ np.array([[c, -n, x], [n, c, y], [0, 0, 1.0]]); return s

    def __enter__(s): return s
    def __exit__(s, *a): s.m = s.pila.pop()

    @property
    def z(s): return float(np.hypot(s.m[0, 0], s.m[1, 0]))

    def _f(s, q):
        q = M.aplica(s.m, np.asarray(q, float))
        lo, hi = q.min(0), q.max(0)
        return None if hi[0] < -40 or hi[1] < -40 or lo[0] > s.d.shape[1] + 40 or lo[1] > s.d.shape[0] + 40 else q

    def l(s, q, c=BLA_, g=11, u=1.0, cie=False):
        """Un trazo; `u`: cuánto lleva dibujado. Tiembla solo, como hecho a mano."""
        q = np.asarray(q, float)
        if cie: q = np.vstack([q, q[:1]])
        if u <= 0 or len(q) < 2: return s
        q = T.remuestrea(q, 16) if np.ptp(q, 0).max() > 40 else q
        n = np.arange(len(q)); f = s.tic * 1.7 + len(q)
        q = q + 1.7 * np.stack([np.sin(n * .9 + f), np.cos(n * .73 + 2 * f)], 1)
        if u < 1: q = q[:max(2, int(len(q) * u) + 1)]
        q = s._f(q)
        if q is not None: cv2.polylines(s.d, [np.round(q * 16).astype(np.int32)], False, c, max(1, round(g * s.z)), cv2.LINE_AA, 4)
        return s

    def m_(s, q, c=NEG_):
        q = s._f(q)
        if q is not None: cv2.fillPoly(s.d, [np.round(q * 16).astype(np.int32)], c, cv2.LINE_AA, 4)
        return s

    def o(s, q, c=BLA_, g=11, f=NEG_, u=1.0):
        """Una forma cerrada: tapa lo de detrás (`f`) y se repasa."""
        if f is not None and u > .5: s.m_(q, f)
        return s.l(q, c, g, u, True)

    def raya(s, x0, y0, x1, y1, c, g=9, paso=24, u=1.0):
        """Relleno de color rayado a mano dentro de una caja."""
        n = int((x1 - x0 + y1 - y0) / paso); q = []
        for i in range(1, max(2, int(n * u))):
            d = i * paso; a, b = (x0 + min(d, x1 - x0), y0 + max(0, d - (x1 - x0))), (x0 + max(0, d - (y1 - y0)), y0 + min(d, y1 - y0))
            q += [a, b] if i % 2 else [b, a]
        return s.l(q, c, g) if len(q) > 1 else s

    def tx(s, t, x, y, h, c=BLA_, g=None):
        """Letras, siempre del derecho."""
        with s.con(x, 0) as _:
            if espejo_(): s.m = s.m @ np.diag([-1.0, 1, 1])
            for q in T.escribe(t, 0, y, h, semilla=12)[0]: s.l(q, c, g or max(6, h * .13))
        return s

    def logo(s, f, x, y, w, g=0.0):
        """Un logo, centrado en (x, y)."""
        k = str(f)
        if k not in gv_LG:
            im = cv2.imread(k); im = im[:im.shape[1]]
            gv_LG[k] = cv2.resize(im, (384, 384), interpolation=cv2.INTER_AREA)
        im = gv_LG[k][:, ::-1] if espejo_() else gv_LG[k]
        with s.con(x, y, w / 384, g):
            A = s.m @ M.afin(1, -192, -192)
            q = M.aplica(A, M.redondeado(0, 0, 384, 384, 84))
            x0, y0 = np.maximum(0, np.floor(q.min(0)).astype(int) - 1); x1, y1 = np.minimum(s.d.shape[1::-1], np.ceil(q.max(0)).astype(int) + 2)
            if x1 - x0 < 2 or y1 - y0 < 2: return s
            v = cv2.warpAffine(im, (M.afin(1, -x0, -y0) @ A)[:2], (int(x1 - x0), int(y1 - y0)), flags=cv2.INTER_AREA if s.z < .5 else cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
            z = np.zeros((y1 - y0, x1 - x0), np.uint8); cv2.fillPoly(z, [np.round((q - [x0, y0]) * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)
            d = s.d[y0:y1, x0:x1].copy(); M.mezcla(d, v, z); s.d[y0:y1, x0:x1] = d
        return s

    def quien(s, quien, gesto="rie", mira=0.0, mi=None, md=None, c=BLA_, g=9):
        """Alguien de medio cuerpo; (0, 0), el centro de la cara, que mide 200."""
        for q, r in gv_gente(quien, mi, md, gesto, mira): s.o(q, c, g) if r else s.l(q, c, g)
        return s

    def cara(s, sem, x, y, r, gesto=None, c=BLA_, busto=False, u=1.0, g=0.0, f=NEG_):
        """Una persona de caras.py: cada `sem`, una distinta."""
        q = gv_cara(sem, gesto, busto)
        with s.con(x, y, r / 100, g):
            for z in q.tapa if isinstance(q.tapa, (list, tuple)) else [q.tapa]: s.m_(np.asarray(z, float) * 100, f)
            n = len(q.trazos)
            for i, z in enumerate(q.trazos): s.l(np.asarray(z) * 100, c, 7.5, cl01(u * n - i))
        return s

    def corre(s, c, fase=0.0, lleva=None, llena=False):
        """Una persona corriendo, de 300 de alto; (0, 0), el suelo. Mira hacia la +x."""
        a = s.t * 15 + fase; y = -abs(math.sin(a)) * 16
        cad, ho = np.array([0, -128 + y]), np.array([26, -214 + y])
        for k in (0, math.pi):
            r = math.sin(a + k); s.l([cad, cad + [44 * r + 10, 58], cad + [70 * r - 26, 118 - 22 * max(0, -math.cos(a + k))]], c, 15)
            s.l([ho, ho + [-40 * r - 8, 40], ho + [-52 * r + 34, 62 - 16 * r]], c, 13)
        s.l([cad, ho], c, 17).cara(int(fase * 10) + 3, 38, -262 + y, 46, 'risa', BLA_ if llena else c, f=c if llena else NEG_)
        if lleva: lleva(ho + [40, 50])
        return s

    def billete(s, x, y, k=1.0, g=0.0, c=VE_, b=BLA_):
        with s.con(x, y, k, g):
            s.o(D.L((-124, -70), (124, -70), (124, 70), (-124, 70)), b, 11, c).l(D.arco(0, 0, 42), b, 9).tx("€", 0, -26, 52, b, 9)
            for a in (-1, 1): s.l(D.L((a * 94, -44), (a * 94, 44)), b, 7)
        return s


from functools import lru_cache


@lru_cache(512)
def gv_cara(sem, gesto, busto):
    import caras
    return caras.cara(sem, gesto, busto)


@lru_cache(256)
def gv_gente(q, mi, md, gesto, mira): return gente(q, mi, md, gesto, mira)


class LaminaViva(G.Lamina):
    def __init__(s, dib): G.Lamina.__init__(s); s.dib = dib

    def pinta(s, dst, m, t):
        dst[:] = s.bgr; hoja = np.ascontiguousarray(dst); p = Pincel(hoja, m, t); p.ab = s.ab; s.dib(p, t)
        if hoja is not dst: dst[:] = hoja


def viva_(e, dib, *golpe, **k):
    """La lámina viva y el golpe con que se pasa a él."""
    e.uno(*golpe, **k); e.g.esc["negro"] = e.lam = LaminaViva(dib); e.lam.ab = e.ab; return e


def dd_(x): return 1080 - x if espejo_() else x      # la x que se ve en `x`, con espejo o sin él
def sg_(): return -1 if espejo_() else 1


def bota_(t, a, dy=26, vel=7.0, fase=0.0): return -abs(math.sin(t * vel + fase)) * dy


def fuera_(y, h, y0=400, y1=850):
    """Fuera de la franja del título: arriba o abajo, lo que pille más cerca."""
    a, b = y0 - h, y1 + h
    return y if y <= a or y >= b else a - .25 * (y - a) if y - a < b - y else b + .25 * (b - y)


def billetes_(p, t, n=26, c=(50, 104, 30), sem=50):
    """El fondo que no para: billetes subiendo por toda la pantalla."""
    for v in range(n):
        r = _B_[(v + sem) % 400]; p.billete(40 + 1000 * r[0], (2100 * r[1] - t * (520 + 420 * r[2])) % 2150 - 110, .7 + .45 * r[3], .5 * math.sin(t * 4 + v), c, (112, 176, 84))


def brota_(p, t, b, X, Y, n, dib, fin=1.6, k0=.4, k1=1.7, sem=0):
    """Salen de un punto sin parar y crecen hasta tapar la pantalla; las primeras, delante y más grandes."""
    for i in reversed(range(n)):
        u = t - b - (fin - b) * (i / n) ** 1.15
        if u <= 0: continue
        r = _B_[(i + sem) % 400]; a = i * 2.39996 + sem; v = sale_(u / .55); d = (.42 + .58 * r[0]) * v
        dib(i, X + math.cos(a) * 640 * d + (540 - X) * .8 * v, Y + math.sin(a) * 1050 * d + (1000 - Y) * .8 * v, k0 + k1 * u, (r[1] - .5) * 1.1 + 2.2 * (r[2] - .5) * u)


_B_ = np.random.RandomState(11).rand(400, 6)


def cartel_(p, y0=392, y1=846, x0=74, x1=1006):
    """El título en su cartel, con el borde a mano, para que se lea encima de todo."""
    if p.t > p.ab + .08: return      # se va con las letras
    q = T.tiembla(T.remuestrea(M.redondeado(x0, y0, x1 - x0, y1 - y0, 56), 30), 5, 120, 5); p.o(q, BLA_, 13)


def hueco_(p, y0, y1, x0=50, x1=1030):
    """El sitio del título, despejado a mano."""
    p.m_(T.tiembla(T.remuestrea(M.redondeado(x0, y0, x1 - x0, y1 - y0, 60), 30), 7, 120, 5))
gv_AZ = np.random.RandomState(7).rand(400, 6)


def gv_caja(p, x, y, k=1.0, g=0.0, c=AM_):
    """El producto: una caja en tres caras, llena de color."""
    os_ = tuple(int(q * .72) for q in c)
    with p.con(x, y, k, g):
        p.o(D.L((-110, -60), (-60, -120), (150, -120), (110, -60)), BLA_, 12, c).o(D.L((110, -60), (150, -120), (150, 60), (110, 120)), BLA_, 12, os_).o(D.L((-110, -60), (110, -60), (110, 120), (-110, 120)), BLA_, 13, c)
        p.o(D.L((-22, -60), (-22, 6), (22, 6), (22, -60)), BLA_, 9, BLA_)


def gv_cosa(p, i, x, y, k=1.0, g=0.0):
    """Lo que hace la IA: vídeo, web, gráfica, foto, correo y música; la ficha llena de su color y el dibujo encima."""
    with p.con(x, y, k, g):
        j = i % 6; c = (RO_, AZ_, VE_, AM_, RS_, NA_)[j]; b = NEG_ if j == 3 else BLA_
        p.o(M.redondeado(-124, -88, 248, 176, 24), BLA_, 13, c)
        if j == 0:
            with p.con(0, 0, sg_()): p.o(D.L((-32, -50), (-32, 50), (54, 0)), b, 12, b)
        elif j == 1: p.l(D.L((-120, -44), (120, -44)), b, 10).l(D.L((-90, -10), (-10, -10)), b, 12).l(D.L((-90, 24), (-30, 24)), b, 12).o(D.L((20, -20), (92, -20), (92, 54), (20, 54)), b, 9, b)
        elif j == 2:
            for a, h in ((-72, 40), (-24, 74), (24, 58), (72, 112)): p.l(D.L((a * sg_(), 58), (a * sg_(), 58 - h)), b, 28)
        elif j == 3: p.m_(D.L((-112, 74), (-40, -20), (10, 34), (50, -4), (112, 60), (112, 74)), b).m_(D.arco(62, -42, 20), b)
        elif j == 4: p.l(D.L((-116, -76), (0, 22), (116, -76)), b, 14)
        else: p.l(D.L((-34, 44), (-34, -46), (44, -58), (44, 32)), b, 14).o(D.arco(-52, 44, 20, 15), b, 9, b).o(D.arco(26, 32, 20, 15), b, 9, b)


def gv_globo(p, x, y, w, h, t, al, c, lado):
    q = M.redondeado(x - w / 2, y - h / 2, w, h, 44); s = lado * sg_()
    p.l(D.L((x + s * (w / 2 - 70), y + h / 2 - 4), (x + s * (w / 2 - 6), y + h / 2 + 44), (x + s * (w / 2 - 22), y + h / 2 - 40)), c, 12).o(q, c, 13).tx(t, x, y - al / 2, al, c)


def gv_robot(p, x, y, k, logo, mi=(-250, 330), md=(250, 330), c=BLA_, patas=True, f=NEG_):
    with p.con(x, y, k):
        for z in (-1, 1):
            if patas: p.o(M.redondeado(z * 74 - 34, 416, 68, 80, 14), c, 12, f)
        p.l(D.L((0, -110), (0, -160)), c, 11).o(D.arco(0, -176, 20), c, 9, AM_)
        for z in (-1, 1): p.o(M.redondeado(z * 150 - 18, -34, 36, 74, 12), c, 11, f)
        p.o(M.redondeado(-36, 100, 72, 60, 8), c, 11)
        for z, h in ((-1, mi), (1, md)):
            if h is None: continue
            h = np.asarray(h, float); a = np.array([z * 150, 210.]); b = (a + h) / 2 + [z * 40, 34]
            q = T.curva([tuple(a), tuple(b), tuple(h)], 10); p.l(q, c, 44).l(q, f, 24).o(D.arco(*h, 38), c, 12, f)
        p.o(M.redondeado(-140, -110, 280, 220, 54), c, 13).o(M.redondeado(-150, 152, 300, 270, 46), c, 13, f)
        pa = 1 if int(p.t * 9) % 9 else .15
        for z in (-1, 1): p.o(D.arco(z * 62, -16, 30, 30 * pa), c, 11).l(D.arco(z * 62, -14, 8, 8 * pa, n=8), c, 13)
        p.l(D.C((-50, 46), (-18, 76), (18, 76), (50, 46)), c, 12).logo(logo, 0, 285, 170)


def gv_golpe(p, x, y, t, t0, c=BLA_, r=520, n=18):
    """Las rayas de un golpe: salen en `t0` y se van."""
    u = (t - t0) / .34
    if 0 < u < 1:
        for i in range(n):
            a = i * 2 * math.pi / n + .1; r0, r1 = r * (.35 + .65 * sale_(u * 1.2)) * .8, r * (.45 + .75 * sale_(u))
            p.l(D.L((x + math.cos(a) * r0, y + math.sin(a) * r0 * 1.3), (x + math.cos(a) * r1, y + math.sin(a) * r1 * 1.3)), c, 16 * (1 - u) + 3)




def viva_92d(e, op, CL, ab):
    GP_ = CL.with_name("logo-chatgpt.png"); T_ = ("DE CHATGPT", "A CLAUDE"); S = sg_()
    if op == 1:      # la riada: todo el mundo corre de ChatGPT a Claude
        def dib(p, t):
            g = sale_((t - .1) / 1.2)
            gv_golpe(p, dd_(700), 1095, t, 1.12, NA_, 480)
            for f, (y, k, n) in enumerate(((368, .95, 5), (1890, 1.45, 4))):
                for i in range(n):
                    u = (t * (.62 if f else -.0 + .55) + (i + .35) / n) % 1; x = -150 + 1380 * u; z = cl01(min(x, 1080 - x) / (110 * k))
                    if z <= .05: continue
                    with p.con(dd_(x), y, k * z):
                        p.m = p.m @ np.diag([S * 1.0, 1, 1]); p.corre(NA_ if x > 560 else BLA_, i * 1.3 + f)
            hueco_(p, 395, 850)
            p.logo(GP_, dd_(215), 1095, 300 * (1 - .5 * g), -.12 * math.sin(t * 16)).logo(CL, dd_(700), 1095, 220 + 170 * g + 12 * math.sin(t * 20))
        viva_(e, dib, "cae", ab, (S, 0)); return e.tit(*T_, caja=(425, 782), alto=190, ancho=850)
    if op == 2:      # el imán: Claude se lleva todo lo que había en ChatGPT
        def dib(p, t):
            u = sale_(t / 1.25); X, Y = 540, 1420
            for i in range(74):
                r = gv_AZ[i]; a = r[0] * 6.283; f = cl01((t * 1.05 - r[1] * 1.35) / .5); d = (1 - f ** 2.2)
                x0, y0 = 540 + math.cos(a) * (300 + 420 * r[2]), 330 + math.sin(a) * (120 + 330 * r[3])
                if f >= 1: w = math.pi * (.95 * i / 74 * 2 - .45); x0, y0 = X + math.cos(w) * (330 + 70 * r[2]), Y + 60 + math.sin(w) * (300 + 60 * r[3]); d = 1
                x, y = X + (x0 - X) * d, Y + (y0 - Y) * d + 14 * math.sin(t * 9 + i)
                with p.con(x, y, (.5 + .5 * r[4]) * (.45 + .55 * d), .5 * math.sin(i + t * 6)):
                    c = (BLA_, AZ_, VE_, AM_, RS_)[i % 5]
                    p.l(D.L((-60, 40), (-84, 84), (-24, 52)), c, 11).o(M.redondeado(-110, -58, 220, 112, 40), c, 12)
                    for j in range(2): p.l(D.L((-70, -20 + 34 * j), (70 - 50 * j, -20 + 34 * j)), c, 9)
            for i in range(3):      # las ondas del imán
                v = (t * 2.2 + i / 3) % 1; p.l(D.arco(X, Y - 60, 560 * (1 - v) + 170, 480 * (1 - v) + 150, 205, 335), NA_, 6 + 10 * v)
            hueco_(p, 640, 1100)
            p.logo(GP_, 540, 330, 330 * (1 - .5 * u), .16 * math.sin(t * 24))
            k = 1 + .1 * abs(math.sin(t * 14))
            with p.con(X, Y + 30, 1.0):      # la herradura
                q = np.vstack([D.L((-250, -190), (-250, 60)), D.arco(0, 60, 250, 250, 180, 0), D.L((250, 60), (250, -190))]); p.l(q, BLA_, 124).l(q, RO_, 100)
                for z in (-1, 1): p.l(D.L((z * 250, -190), (z * 250, -110)), BLA_, 124).l(D.L((z * 250, -186), (z * 250, -118)), NEG_, 98)
            p.logo(CL, X, Y - 10, 300 * k)
        viva_(e, dib, "cae", ab, (0, 1)); return e.tit(*T_, caja=(680, 1060), alto=190, ancho=850)
    # el interruptor: se le da al cambio y la pantalla entera pasa a Claude
    def dib(p, t):
        f = bota2_((t - .62) / .22); on = t > .72
        if on:
            r = 2400 * sale_((t - .72) / .5); p.m_(D.arco(dd_(790), 1300, r, n=120), NA_)
        else:
            for i in range(30):
                r = _B_[i]; k = .75 + .5 * r[2]
                with p.con(40 + 1000 * r[0], (2100 * r[1] - t * 620 * (.6 + r[3])) % 2150 - 100, k, .15 * math.sin(t * 8 + i)):
                    c = (AZ_, VE_, RS_, AM_)[i % 4]; w = NEG_ if i % 4 == 3 else BLA_; p.o(M.redondeado(-124, -68, 248, 132, 46), BLA_, 13, c).l(D.L((-74, -20), (74, -20)), w, 13).l(D.L((-74, 18), (20, 18)), w, 13)
        fo = VE_ if on else AZ_
        for i in range(26 if on else 0):      # sale de todo por el golpe
            a = i * .2417 * 6.283; r = 1300 * sale_((t - .72 - .012 * (i % 7)) / .8)
            if 330 < 1300 + math.sin(a) * r < 900 or 330 < 1300 + math.sin(a) * r * .8 < 900: continue
            p.l(D.L((dd_(790) + math.cos(a) * r * .8, 1300 + math.sin(a) * r * .8), (dd_(790) + math.cos(a) * r, 1300 + math.sin(a) * r)), BLA_, 14)
        for i in range(64 if on else 0):      # los mensajes, que se vienen con él
            r = _B_[i]; a = i * 2.4; w = sale_((t - .74) / .55); x_ = dd_(790) + (1080 * r[0] - dd_(790)) * w; y_ = 1300 + (1960 * r[1] - 20 - 1300) * w - 260 * (t - .74)
            with p.con(x_, y_, (.7 + .6 * r[2]) * (1 + .35 * cl01((t - 1.0) / .6)), 1.2 * (r[3] - .5) + 3 * (1 - w)): p.o(M.redondeado(-124, -68, 248, 132, 46), BLA_, 13, (AZ_, VE_, RS_, AM_)[i % 4]).l(D.L((-74, -20), (74, -20)), NEG_ if i % 4 == 3 else BLA_, 13).l(D.L((-74, 18), (20, 18)), NEG_ if i % 4 == 3 else BLA_, 13)
        y = 1300; p.o(M.redondeado(110, y - 190, 860, 380, 190), BLA_, 24, fo)
        p.logo(GP_, dd_(300), y, 220 if not on else 170).logo(CL, dd_(790), y, 220)
        x = 300 + 490 * f; tie = 10 * math.sin(t * 50) * (t < .62)
        p.logo(CL if on else GP_, dd_(x) + tie, y, 330 + 40 * on * math.sin(t * 14))
        p.l(M.redondeado(dd_(x) + tie - 180, y - 180, 360, 360, 90), BLA_, 20, cie=True)
        ma = (dd_(x - 30 + 260 * cl01((t - .9) / .3)), y + 215 + 330 * cl01((t - .9) / .3) + 40 * cl01(1 - t / .4))      # el dedo que lo empuja
        with p.con(*ma, 1.25): p.o(np.vstack([D.L((-30, 260), (-34, 10)), D.arco(0, 10, 34, 40, 180, 360), D.L((34, 10), (36, 110)), D.C((36, 110), (150, 110), (170, 190), (150, 420)), D.L((150, 420), (-60, 420)), D.C((-60, 420), (-130, 300), (-110, 210), (-30, 230))]), BLA_, 17, AM_)
        q = cl01((t - .72) / .22)      # arriba, el que manda
        if q < .5: p.logo(GP_, 540, 215, 330 * (1 - 2 * q) + .1, .08 * math.sin(t * 26))
        else: p.logo(CL, 540, 215, 330 * bota2_(q * 2 - 1) + .1 + 14 * math.sin(t * 14), .06 * math.sin(t * 12))
        cartel_(p)
    viva_(e, dib, "flash", ab); return e.tit(*T_, caja=(425, 782), alto=190, ancho=850)


def viva_93b(e, op, CL, ab):
    T_ = ("QUÉ TE DAN", "200 € EN IA"); S = sg_(); C_ = dict(caja=(425, 782), alto=190, ancho=850)
    if op == 1:      # entran los billetes, Claude se hincha y no para de soltar trabajos, cada vez más grandes, hasta taparlo todo
        def dib(p, t):
            b = .62; X, Y = 540, 1290; u = t - b
            if u < .06:
                for i in range(26):
                    f = cl01((t * 1.9 + .3 - i * .05) / .5); a = i * 2.4
                    if f < 1: p.billete(X + math.cos(a) * 900 * (1 - f), Y + math.sin(a) * 1250 * (1 - f), 1.7 * (1 - .6 * f), a + 3 * f)
            brota_(p, t, b, X, Y, 64, lambda i, x, y, k, g: gv_cosa(p, i, x, y, k, g), 1.7)
            gv_golpe(p, X, Y, t, b, BLA_, 760, 22)
            k = 300 + 190 * cl01(t / b) + 26 * math.sin(t * 40) * cl01(t / b) if u < 0 else 380 + 240 * math.exp(-u * 7) + 26 * math.sin(t * 22)
            p.logo(CL, X, Y, k); cartel_(p)
        viva_(e, dib, "cae", ab, (0, 1)); return e.tit(*T_, **C_)
    if op == 2:      # cae de todo, grande, y se amontona hasta llenar la pantalla
        def dib(p, t):
            n = 0; pin = []
            for f, y1 in enumerate((1790, 1540, 1290, 1040, 790, 330, 100)):
                for c in range(3):
                    x = 180 + 360 * c + (40 if f % 2 else -40); t0 = .06 + .073 * n + .03 * (c * 2 % 3); n += 1; u = (t - t0 + .5) / .5
                    if u <= 0: continue
                    y = -260 + (y1 + 260) * min(1, u ** 2); a = max(0, u - 1); y -= 60 * math.exp(-a * 4) * abs(math.sin(a * 8))
                    pin.append((c + 2 * f + f // 3, x, y, 1.42, .07 * math.sin(n * 2.1) + (1 - min(1, u)) * 1.5 * math.sin(n) + .025 * math.sin(t * 13 + n)))
            for q in pin: gv_cosa(p, *q)
            p.logo(CL, 540, 1290 + 34 * math.sin(t * 13), 380 + 90 * cl01(t / 1.6), .07 * math.sin(t * 17)); cartel_(p)
        viva_(e, dib, "cae", ab, (0, -1)); return e.tit(*T_, **C_)
    # ocho trabajos encajan en un billete, el billete crece hasta llenar la pantalla y él sale de dentro
    b = .72; Y = 1290; ro = 285; w = 690
    def dib(p, t):
        X = 540; v = cl01((t - b - .12) / (ab - b - .2)); s_ = .94 + .12 * math.exp(-max(0, t - b) * 9) * (t > b) + 1.75 * v ** 1.5
        billetes_(p, t, 30, VE_ if t > b else (50, 104, 30))
        gv_golpe(p, X, Y, t, b, BLA_, 760, 22)
        with p.con(X, Y, s_, .02 * math.sin(t * 9) * (t > b)):
            if t > b - .03: p.o(M.redondeado(-524, -262, 1048, 524, 34), BLA_, 18, VE_).l(M.redondeado(-500, -238, 1000, 476, 22), BLA_, 8, cie=True)
            for i in range(8):
                c, f = i % 4, i // 4; x1, y1 = (c - 1.5) * 246, (f - .5) * 216
                u = cl01((t + .22 - .03 * (i * 3 % 8)) / (b + .02)); q = 1 - (1 - u) ** 2.4; a = i * .785 + .4
                x0, y0 = math.cos(a) * 1050, math.sin(a) * 1250 - (500 if f == 0 else 0)
                gv_cosa(p, i, x0 + (x1 - x0) * q + 240 * math.sin(math.pi * q) * (1 if i % 2 else -1), y0 + (y1 - y0) * q, .92 + .8 * (1 - q), (1 - q) * 3 * (1 if i % 2 else -1))
        if t > b + .02: p.o(D.arco(X, Y, min(ro + 14, 170 * s_), n=60), BLA_, 20, VE_)
        p.logo(CL, X, Y, min(400, (190 + 60 * cl01(t / b)) * s_) + 10 * math.sin(t * 15)); cartel_(p)
    viva_(e, dib, "asoma", ab, D.arco(540, Y, ro, n=80), (540 - .45 * w, Y - .47 * w * H / W, w), desde=ab - .3); return e.tit(*T_, **C_)


def viva_91d(e, op, WA, ab):
    T_ = ("TU BOT PUEDE", "CERRAR VENTAS"); S = sg_(); C_ = dict(caja=(425, 782), alto=190, ancho=850)
    if op == 1:      # el cliente se larga, al bot se le estira el brazo, lo trae con la compra y de la bolsa salen billetes hasta taparlo todo
        def dib(p, t):
            f = cl01((t - .22) / .3); c0 = .58; v = cl01((t - c0) / .4); v = v * v * (3 - 2 * v)
            xc = min(930, 600 + 860 * min(t, .5)) if t < c0 else 930 - 210 * v
            for i in range(7):
                x = (i * 190 - t * 900 * (1 if t < c0 else -1)) % 1330 - 120; p.l(D.L((dd_(x), 1790), (dd_(x + 90), 1790)), (150, 140, 134), 14)
            billetes_(p, t, 18)
            xb = dd_(xc + 96); brota_(p, t, .8, xb, 1560, 46, lambda i, x, y, k, g: p.billete(x, y, k, g), 1.6, .45, 2.1)
            p.con(0, -120); gv_golpe(p, dd_(940), 1480, t, c0, AM_, 380, 16)
            xm = 420 + (xc - 490) * f if t < c0 else xc - 70
            m0 = (dd_(320), 1500); m1 = (dd_(xm), 1585 - 14 * math.sin(t * 9))
            with p.con(dd_(xc), 1870, 2.0):
                p.m = p.m @ np.diag([S * (1 if t < c0 else -1), 1, 1]); p.corre(RS_, .5, None, True)
            q = T.curva([m0, ((m0[0] + m1[0]) / 2, 1500 + 110 * math.sin(t * 14) * (1 - v)), m1], 14)
            gv_robot(p, dd_(250), 1330, .98, WA, (-215, 380) if S > 0 else None, None if S > 0 else (215, 380), f=VE_)
            p.l(q, BLA_, 62).l(q, VE_, 36)
            for z in (-1, 1): p.l(D.C((m1[0], m1[1]), (m1[0] + S * 30, m1[1] + z * 70), (m1[0] + S * 94, m1[1] + z * 66), (m1[0] + S * 104, m1[1] + z * 16)), BLA_, 26)
            p.o(D.arco(*m1, 40), BLA_, 13, VE_)
            if t > c0:
                k = bota2_((t - c0) / .2)
                with p.con(dd_(xc + 96), 1700, 1.25 * k, .06 * math.sin(t * 20)): p.l(D.C((-36, -60), (-34, -140), (34, -140), (36, -60)), BLA_, 15).o(D.L((-74, -70), (74, -70), (88, 90), (-88, 90)), BLA_, 14, AM_).tx("€", 0, -36, 90, NEG_, 13)
            p.con(0, 120); cartel_(p)
        viva_(e, dib, "cae", ab, (S, 0)); return e.tit(*T_, **C_)
    if op == 2:      # el dominó: un hola lo empieza todo y el último es la venta, que revienta en billetes
        def dib(p, t):
            b = .84; co = (BLA_, AZ_, AM_, VE_)
            for y0, h, n, al, z in ((352, 270, 13, 1, 1), (1916, 230, 15, -1, 1)):      # las filas de arriba y de abajo, cayendo
                for i in range(n):
                    u = cl01((t * 1.35 - i * 1.3 / n) / .2) ** 1.5; x = (30 + 84 * i) if al > 0 else 1050 - 76 * i
                    with p.con(dd_(x), y0, 1, al * S * 1.02 * u): p.o(M.redondeado(-24, -h, 48, h, 12), BLA_, 9, co[i % 4] if i % 4 else (200, 200, 205))
            brota_(p, t, b - .08, dd_(860), 1330, 60, lambda i, x, y, k, g: p.billete(x, y, k, g), 1.6, .5, 2.5)
            gv_golpe(p, dd_(860), 1280, t, b, BLA_, 620, 20)
            for i in (3, 2, 1, 0):
                u = cl01((t - .02 - .25 * i) / .28) ** 2; a = (1.18 if i < 3 else 0) * u; x = 90 + 255 * i; z = cl01((t - b) / .2) if i == 3 else 0; k = 1 + .3 * bota2_(z) * (z > 0) + .05 * math.sin(t * 24) * (z > 0)
                x += -80 * z
                with p.con(dd_(x + 105), 1640, k, S * a):
                    p.o(M.redondeado(-112, -580, 224, 580, 34), BLA_, 17, NEG_ if i == 0 else co[i])
                    if i in (0, 3): p.logo(WA, 0, -460, 150).tx("HOLA" if i == 0 else "VENTA", 0, -330, 50 if i == 0 else 42, BLA_)
                    elif i == 1: gv_carro(p, 0, -300, .5 + .02 * math.sin(t * 20), 0, 2)
                    else: gv_moneda(p, 0, -320, .9, .1 * math.sin(t * 18))
                    if i == 3: p.l(D.L((-50 * S, -150), (-12 * S, -104), (62 * S, -206)), BLA_, 28)
            cartel_(p)
        viva_(e, dib, "cae", ab, (0, 1)); return e.tit(*T_, **C_)
    # una venta, luego tres, luego la pantalla entera: todas salen del bot
    def dib(p, t):
        X, Y = 540, 1440
        def una(i, x, y, k, g):
            with p.con(x, y, k * .62, g * .35):
                p.o(M.redondeado(-300, -96, 600, 192, 66), BLA_, 17, VE_).tx("VENTA", -70 * S, -44, 92, BLA_).l(D.L((150 * S, 4), (186 * S, 48), (256 * S, -44)), BLA_, 28)
        for i in range(26):
            r = _B_[i + 200]; p.l(D.arco(40 + 1000 * r[0], (2000 * r[1] - t * 700) % 2000 - 40, 22 + 20 * r[2]), (60, 110, 40), 12, cie=True)
        brota_(p, t, -.1, X, 1230, 46, una, 1.62, .62, 1.0, 3)
        gv_robot(p, X, Y - 20 + 14 * math.sin(t * 16), 1.05, WA, (-230, 60 + 70 * math.sin(t * 22)), (230, 60 - 70 * math.sin(t * 22)), f=AZ_); cartel_(p)
    viva_(e, dib, "cae", ab, (0, -1)); return e.tit(*T_, **C_)


def viva_90d(e, op, CL, ab):
    T_ = ("LA IA PRUEBA", "TU PRODUCTO"); S = sg_(); C_ = dict(caja=(425, 782), alto=190, ancho=850)
    if op == 1:      # la máquina de pruebas: entran cajas, las sacude y las que valen salen hasta llenar la pantalla
        def dib(p, t):
            b = .74; tr = 16 * math.sin(t * 60) * (t < b) + 6 * math.sin(t * 40); k_ = 1 + .05 * math.sin(t * 34)
            for x, y, r, c, v in ((140, 190, 165, AZ_, 1), (395, 280, 115, AM_, -1.4), (930, 200, 180, RS_, -1), (665, 260, 125, NA_, 1.7), (525, 80, 80, VE_, -2.4), (60, 1010, 130, RS_, 1.5), (1010, 1030, 150, AZ_, -1.3), (150, 1840, 190, NA_, 1.1), (900, 1850, 210, AM_, -1.1), (520, 1890, 130, VE_, 1.6)):
                q = T.engranaje(0, 0, r, 9, 0); q = q if isinstance(q, (list, tuple)) else [q]
                with p.con(x, y, 1, t * 5 * v): p.o(np.asarray(q[0]), BLA_, 12, c).o(D.arco(0, 0, r * .3), BLA_, 11)
            p.o(D.L((-20, 1560), (1100, 1560), (1100, 1640), (-20, 1640)), BLA_, 14)
            for i in range(14):
                x = (i * 90 + t * 700) % 1260 - 90; p.l(D.L((dd_(x), 1566), (dd_(x - 40), 1634)), (190, 180, 172), 11)
            for j in range(5):
                xj = -330 * j + 260 + 1300 * t
                if -190 < xj < 470: gv_caja(p, dd_(xj), 1430 + bota_(t, 0, 24, 18, j), 1.15, .07 * math.sin(t * 26 + j))
            brota_(p, t, b, dd_(820), 1370, 40, lambda i, x, y, k, g: gv_caja(p, x, y, k, g, VE_), 1.62, .5, 1.9)
            gv_golpe(p, dd_(820), 1300, t, b, BLA_, 520, 18)
            with p.con(540 + tr, 1290, k_):
                p.o(M.redondeado(-260, -330, 520, 600, 44), BLA_, 19, AZ_).logo(CL, 0, -150, 270 + 16 * math.sin(t * 30))
                for z in (-1, 1): p.o(M.redondeado(z * 262 - 38, 20, 76, 250, 16), BLA_, 14)
                for i in range(3): p.o(D.arco(-105 + 105 * i, 62, 36), BLA_, 11, (RO_, AM_, VE_)[i] if int(t * 12) % 3 == i or (t > b and i == 2) else NEG_)
                p.o(M.redondeado(-150, 130, 300, 90, 22), BLA_, 12).l(D.L(*[(-134 + 26.8 * i, 175 + 28 * math.sin(i * 1.4 + t * 40)) for i in range(11)]), VE_, 11)
            if t > b + .06:
                with p.con(dd_(820), 1080, 1.25 * bota2_((t - b - .06) / .2) + .06 * math.sin(t * 22), -.06): p.o(D.arco(0, 0, 140, 124), BLA_, 17, VE_).tx("SÍ", 0, -56, 112, BLA_)
            cartel_(p)
        viva_(e, dib, "cae", ab, (S, 0)); return e.tit(*T_, **C_)
    if op == 2:      # la aguja salta del «no» al «sí» y el producto que se vende se multiplica hasta llenar la pantalla
        def dib(p, t):
            X, Y = 540, 1560; R = 560; b = .72; an = lambda f: math.pi * (1 - f)
            f = .08 + .06 * math.sin(t * 34) if t < .34 else .08 + .84 * bota2_((t - .34) / .42) + .022 * math.sin(t * 40) * (t > .74); f = min(f, .94)
            for i in range(24):
                r = gv_AZ[i + 120]; u = (t * 1.1 + r[0]) % 1; gv_caja(p, 60 + 960 * r[1], 2050 - 2250 * u, .6 + .35 * r[2], 2 * (r[3] - .5) + t * 3 * (r[4] - .5), VE_ if t > b else AM_)
            brota_(p, t, b, X, 1200, 40, lambda i, x, y, k, g: gv_caja(p, x, y, k, g, VE_), 1.62, .5, 1.7)
            gv_golpe(p, X, 1300, t, b, BLA_, 760, 22)
            p.o(np.vstack([D.arco(X, Y, R + 36, a0=180, a1=360, n=60) if 0 else np.array([(X + (R + 36) * math.cos(a), Y - (R + 36) * math.sin(a)) for a in np.linspace(math.pi, 0, 60)]), [(X + R + 36, Y + 190), (X - R - 36, Y + 190)]]), BLA_, 16)
            for i in range(18):
                g = (i + .5) / 18; c = RO_ if g < .36 else AM_ if g < .66 else VE_; a0, a1 = an(i / 18), an((i + .86) / 18); r0 = 370; pr = g <= f + .03
                q = np.array([(X + S * math.cos(a) * r, Y - math.sin(a) * r) for a, r in ((a0, r0), (a0, R), (a1, R), (a1, r0))]); p.o(q, BLA_ if pr else c, 9, c if pr else tuple(int(v * .3) for v in c))
            a = an(f); u_ = np.array([S * math.cos(a), -math.sin(a)]); n = np.array([-u_[1], u_[0]]); o = np.array([X, Y - 6.])
            gv_caja(p, X - 16, Y - 262, .95, .07 * math.sin(t * 26), VE_ if t > b else AM_)
            p.o(np.vstack([o + n * 50, o + u_ * 540, o - n * 50]), NEG_, 16, BLA_)
            p.o(D.arco(X, Y, 150), BLA_, 16).logo(CL, X, Y, 190 + 10 * math.sin(t * 18))
            z = 1 + .35 * (t > b) * abs(math.sin(t * 12)); p.tx("NO", dd_(190), Y + 60, 96, RO_, 17)
            with p.con(dd_(885), Y + 108, z): p.tx("SÍ", 0, -48, 96, VE_, 17)
            cartel_(p)
        viva_(e, dib, "cae", ab, (0, 1)); return e.tit(*T_, **C_)
    # de mano en mano: el producto pasa por clientes dibujados y cada uno pone una cara
    def dib(p, t):
        cam = 560 * (t * 1.35); paso = 560
        for f, (y0, r, v) in enumerate(((220, 128, -.6), (1340, 245, 1.0))):
            for i in range(-2, 8):
                x = 300 + i * (paso if f else 345) - cam * v; z = cl01((min(x, 1080 - x) - 12) / (1.32 * r))
                if z <= .05: continue
                lle = f and x < 580; si = (i * 3) % 4 != 1; ya = lle or not f
                c = (VE_ if si else RO_) if ya else (AZ_, RS_, NA_)[i % 3]
                p.cara(11 + i * 13 + f * 71, dd_(x), y0 + bota_(t, 0, 16, 11, i), r * z, ("risa" if si else "furioso") if ya else "dudando", BLA_, bool(f), f=c)
                if lle:
                    with p.con(dd_(x + 235 * z), y0 - 190 * z, bota2_(cl01((580 - x) / 90)) * z * 1.2, .12):
                        p.o(D.arco(0, 0, 74, 70), BLA_, 14, c)
                        p.l(D.L((-34 * S, 4), (-8 * S, 32), (38 * S, -30)), BLA_, 20) if si else p.l(D.L((-28, -28), (28, 28)), BLA_, 20).l(D.L((28, -28), (-28, 28)), BLA_, 20)
        h = (cam / paso) % 1; gv_caja(p, dd_(610 + 60 * math.sin(t * 9)), 1770 - 60 * abs(math.sin(math.pi * h)), 1.15, .2 * math.sin(math.pi * 2 * h))
        cartel_(p); p.logo(CL, 540, 930, 175 + 12 * math.sin(t * 16))
    viva_(e, dib, "flash", ab); return e.tit(*T_, **C_)
def gv_mano(p, x, y, k=1.0, g=0.0, c=RO_, manga=AZ_):
    """Una palma abierta que dice «para»; (0, 0), el centro de la palma."""
    de = [M.redondeado(-104 + 54 * i, -40 - h, 48, h + 60, 23) for i, h in enumerate((150, 196, 186, 136))]
    pu = M.aplica(M.afin(1, 104, 96) @ np.array([[math.cos(.72), -math.sin(.72), 0], [math.sin(.72), math.cos(.72), 0], [0, 0, 1.0]]), M.redondeado(-26, -176, 54, 190, 26))
    pa = M.redondeado(-108, -56, 216, 236, 60); br = D.L((-78, 150), (78, 150), (92, 900), (-92, 900))
    with p.con(x, y, k, g):
        for q in de + [pu, pa, br]: p.l(q, BLA_, 30, cie=True)
        p.m_(br, manga)
        for q in de + [pu, pa]: p.m_(q, c)
        for i in range(3): p.l(D.L((-53 + 54 * i, -60), (-53 + 54 * i, -14)), BLA_, 9)
        p.l(D.C((-70, 60), (-10, 30), (60, 50)), BLA_, 9).l(D.C((40, 150), (6, 110), (30, 40)), BLA_, 9).o(M.redondeado(-98, 172, 196, 56, 20), BLA_, 13, BLA_)


def gv_cohete(p, x, y, k, g, t, f=1.0, c=BLA_):
    """El cohete con el producto dentro; (0, 0), el centro."""
    with p.con(x, y, k, g):
        for a, b, w in ((330, RO_, 1.0), (240, AM_, .62)):
            h = a * f * (1 + .16 * math.sin(t * 50)); p.o(T.curva([(-74 * w, 226), (-96 * w, 226 + h * .45), (0, 226 + h), (96 * w, 226 + h * .45), (74 * w, 226)]), BLA_, 10, b)
        for z in (-1, 1): p.o(D.L((z * 116, 60), (z * 212, 210), (z * 196, 276), (z * 96, 216)), BLA_, 13, RO_)
        p.o(T.curva([(-92, 226), (-140, 40), (-104, -170), (0, -330), (104, -170), (140, 40), (92, 226)]), BLA_, 15, AZ_)
        p.o(D.L((-92, -196), (0, -334), (92, -196)), BLA_, 13, RO_).o(D.arco(0, -20, 104), BLA_, 14, NEG_); gv_caja(p, -8, -20, .56)


def gv_prohibido(p, x, y, k=1.0, g=0.0):
    with p.con(x, y, k, g): p.o(D.arco(0, 0, 200, n=40), BLA_, 20, RO_).o(M.redondeado(-130, -34, 260, 68, 16), BLA_, 8, BLA_)


def gv_patas(p, x, y, k, t, g=0.0, gesto="risa", S=1):
    """El producto, con patas, corriendo; (0, 0), el suelo."""
    a = t * 22
    with p.con(x, y - 14 * abs(math.sin(a)), k, g):
        for q in (0, math.pi): r = math.sin(a + q); p.l([(0, -130), (S * 54 * r, -66), (S * (84 * r - 14), -8 - 40 * max(0, -math.cos(a + q))), (S * (84 * r + 30), -8 - 40 * max(0, -math.cos(a + q)))], BLA_, 19)
        gv_caja(p, 0, -250, 1.15)
        for z in (-1, 1): p.o(D.arco(z * 44 + 14 * S, -216, 17, 24), NEG_, 5, NEG_)
        p.l(D.C((-34 + 14 * S, -166), (14 * S, -140), (34 + 14 * S, -166)) if gesto == "risa" else D.arco(14 * S, -154, 18, 22), NEG_, 11)


def gv_humo(p, t, X, Y, n=16, r=120, c=(200, 196, 192), sem=0):
    for i in range(n):
        q = _B_[i + 330 + sem]; u = (t * (1.1 + q[0]) + q[1]) % 1; p.o(D.arco(X + (q[2] - .5) * 1500 * u, Y + 160 * u * (q[3] - .3), r * (.4 + .9 * u)), BLA_, 10, c)


def viva_90a(e, op, CL, ab):
    T_ = ("NO LANCES", "TU PRODUCTO", "TODAVÍA"); S = sg_(); C_ = dict(caja=(415, 822), alto=170, ancho=850)
    if op == 1:      # «para, para, para»: tres manos, cada una más grande, y la última lo tapa todo
        def dib(p, t):
            for i in range(26):
                r = _B_[i + 60]; y = (2000 * r[1] + t * 1500) % 2100 - 90; p.l(D.L((1080 * r[0], y), (1080 * r[0], y + 90 + 90 * r[2])), (150, 140, 134), 11)
            gv_humo(p, t, 540, 1850, 18, 150); f = cl01(t / .4)
            gv_cohete(p, 540 + 12 * math.sin(t * 60), 1370 - 90 * f + 60 * cl01((t - .44) / .2), 1.45, .05 * math.sin(t * 34), t); p.logo(CL, 540 + 12 * math.sin(t * 60), 1310 - 90 * f + 60 * cl01((t - .44) / .2), 180)
            for i, (t0, x, y, k, g) in enumerate(((-.06, 190, 1560, 1.15, .3), (.28, 900, 1500, 1.5, -.28), (.62, 540, 1420, 2.0, .04))):
                u = bota2_((t - t0) / .2)
                if t <= t0: continue
                z = k * (1 + .06 * math.sin(t * 19 + i)); w = cl01((t - .86) / .66) if i == 2 else 0; z *= 1 + 2.6 * w ** 1.7
                gv_golpe(p, dd_(x), y - 100, t, t0 + .1, BLA_, 420 * k, 16)
                gv_mano(p, dd_(x), y + 900 * (1 - u) + 60 * w, z, S * g, (NA_, AM_, RO_)[i], (AZ_, VE_, AZ_)[i])
            cartel_(p, 385, 866)
        viva_(e, dib, "cae", ab, (0, 1)); return e.tit(*T_, **C_)
    if op == 2:      # el producto echa a correr, se estampa contra la señal y salen señales hasta taparlo todo
        def dib(p, t):
            b = .56; X = 690
            for i in range(9):
                x = (i * 170 - t * 1200 * (t < b)) % 1500 - 160; p.l(D.L((dd_(x), 1800), (dd_(x + 90), 1800)), (150, 140, 134), 15)
            for i in range(8):
                r = _B_[i + 20]; x = (1300 * r[0] - t * 2000) % 1500 - 200; p.l(D.L((dd_(x), 90 + 230 * r[1]), (dd_(x + 240), 90 + 230 * r[1])), (150, 140, 134), 11)
            for i in range(5): gv_prohibido(p, dd_(110 + 215 * i), 190 + 26 * math.sin(t * 12 + i), .52, .2 * math.sin(t * 9 + i))
            brota_(p, t, b, dd_(X + 60), 1330, 44, lambda i, x, y, k, g: gv_prohibido(p, x, y, k, g * .4), 1.6, .4, 1.9)
            u = cl01(t / b); a = max(0, t - b); z = bota2_((t - .12) / .3)
            gv_golpe(p, dd_(X - 130), 1400, t, b, AM_, 640, 22)
            gv_prohibido(p, dd_(X + 130 + 60 * math.sin(a * 40) * math.exp(-a * 7)), 1330 - 1500 * (1 - z) * (t < .5), 1.55 + .5 * cl01(a / .9), .12 * math.sin(a * 34) * math.exp(-a * 5))
            if t < b: gv_patas(p, dd_(235 + 145 * u ** 2), 1800, 1.45, t, .1 * S, S=S)
            else: gv_patas(p, dd_(380 - 40 * sale_(a / .5)), 1800 - 420 * math.sin(math.pi * cl01(a / .55)), 1.45 - .2 * cl01(a), t, -S * .34 * sale_(a / .25) + .1 * math.sin(t * 20), "o", S)
            p.logo(CL, 540, 215 + 10 * math.sin(t * 14), 210 + 10 * math.sin(t * 20)); cartel_(p, 385, 866)
        viva_(e, dib, "cae", ab, (S, 0)); return e.tit(*T_, **C_)
    # el botón de lanzar: el dedo va a pulsarlo, cae el candado y las cadenas cruzan la pantalla
    def dib(p, t):
        b = .6; a = max(0, t - b); tr = 9 * math.sin(t * 70) * (t < b)
        for i in range(30):
            an = i * math.pi / 15 + t * 1.2; p.o(D.L((540 + math.cos(an - .05) * 420, 1340 + math.sin(an - .05) * 420), (540 + math.cos(an) * 1500, 1340 + math.sin(an) * 1500), (540 + math.cos(an + .06) * 1500, 1340 + math.sin(an + .06) * 1500)), (46, 40, 120), 4, (46, 40, 120)) if i % 2 else None
        hu = 26 * math.sin(math.pi * cl01((t - .3) / .22)) if t < b else 0
        p.o(D.arco(540 + tr, 1400, 440, 400, n=60), BLA_, 20, (40, 34, 150)).o(D.arco(540 + tr, 1330 + hu, 410, 350, n=60), BLA_, 20, RO_).tx("LANZAR", 540 + tr, 1258 + hu, 142, BLA_, 23)
        for i in range(16):      # las cadenas, una detrás de otra, de lado a lado
            u = cl01((t - b - .03 - .052 * i) / .16)
            if u <= 0: continue
            r = _B_[i + 90]; y0, y1 = (1000, 1690, 1850, 1150, 180, 1560, 330, 1790, 60, 1330, 1900, 250, 900, 1480, 120, 1230)[i], (1700, 1010, 1180, 1880, 330, 1240, 90, 1530, 260, 1840, 1400, 40, 1100, 950, 360, 1040)[i]
            m = i % 2; A, B = np.array([-60., y0]), np.array([1140., y1]); A, B = (B, A) if m else (A, B); L_ = np.linalg.norm(B - A); g = math.atan2(*(B - A)[::-1]); n = int(L_ / 86)
            for j in range(int(n * u) + 1):
                q = A + (B - A) * j / n
                with p.con(q[0], q[1] + 7 * math.sin(t * 30 + j), 1.15, g): p.l(M.redondeado(-54, -27, 108, 54, 27), NEG_, 34, cie=True).l(M.redondeado(-54, -27, 108, 54, 27), (AM_, BLA_)[j % 2], 19, cie=True) if j % 2 else p.l(D.L((-48, 0), (48, 0)), NEG_, 40).l(D.L((-48, 0), (48, 0)), AM_, 24)
        gv_golpe(p, 540, 1380, t, b, BLA_, 800, 24)
        if t < b + .1:
            v = cl01(t / b); gv_dedo(p, dd_(1010 - 260 * math.sin(v * math.pi * .5)), 1700 - 250 * v + 300 * cl01((t - b) / .1), 1.7, -S * .5)
        y = -500 + 1840 * min(1, ((t - .3) / .3) ** 2) if t > .3 else -600
        with p.con(540, y, 1.5 * (1 + .9 * cl01(a / 1.0) + .16 * math.exp(-a * 8) * math.sin(a * 40)), .06 * math.sin(a * 30) * math.exp(-a * 4)):
            h = 60 * (1 - cl01((t - b) / .07)); p.l(np.vstack([[(-92, -40)], [(92 * math.cos(q), -140 - h - 104 * math.sin(q)) for q in np.linspace(math.pi, 0, 24)], [(92, -40 - h)]]), BLA_, 62).l(np.vstack([[(-92, -40)], [(92 * math.cos(q), -140 - h - 104 * math.sin(q)) for q in np.linspace(math.pi, 0, 24)], [(92, -40 - h)]]), (190, 180, 172), 36)
            p.o(M.redondeado(-160, -70, 320, 270, 44), BLA_, 17, AM_).o(D.arco(0, 44, 36), NEG_, 8, NEG_).o(D.L((-14, 60), (14, 60), (26, 136), (-26, 136)), NEG_, 8, NEG_)
        p.logo(CL, 540, 215 + 10 * math.sin(t * 14), 210 + 10 * math.sin(t * 20))
        cartel_(p, 385, 866)
    viva_(e, dib, "cae", ab, (0, -1)); return e.tit(*T_, **C_)


def gv_dedo(p, x, y, k, g, c=NA_):
    """Una mano que señala hacia arriba; (0, 0), la punta del dedo."""
    with p.con(x, y, k, g):
        fo = [M.redondeado(-32, 0, 64, 230, 32), M.redondeado(-40, 150, 190, 190, 56), D.L((-10, 300), (124, 300), (140, 900), (-20, 900))]
        for q in fo: p.l(q, BLA_, 26, cie=True)
        p.m_(fo[2], AZ_)
        for q in fo[:2]: p.m_(q, c)
        for i in range(3): p.l(D.L((36 + 38 * i, 176), (36 + 38 * i, 236)), BLA_, 9)


def gv_nota(p, i, x, y, k=1.0, g=0.0):
    """Una pega, escrita en su nota."""
    j = i % 3; t_, h = (("CARO", 68), ("FEO", 96), ("LENTO", 52))[j]; c = (RO_, AM_, RS_)[j]; b = NEG_ if j == 1 else BLA_
    with p.con(x, y, k, g): p.o(D.L((-130, -122), (130, -122), (130, 84), (92, 122), (-130, 122)), BLA_, 13, c).tx(t_, 0, -h / 2 - 4, h, b, h * .17)


def viva_90c(e, op, CL, ab):
    T_ = ("LAS PEGAS", "ANTES", "DE LANZAR"); S = sg_(); C_ = dict(caja=(415, 822), alto=170, ancho=850)
    if op == 1:      # la caja del producto se abre de golpe y saltan los clientes con muelle, cada uno con su pega
        def dib(p, t):
            b = .34; X, Y = 540, 1660; a = max(0, t - b); w = cl01((t - .9) / .7); tr = 16 * math.sin(t * 64) * (t < b)
            p.m_(D.L((-10, -10), (1090, -10), (1090, 1930), (-10, 1930)), (120, 62, 40))
            for j in range(24):
                an = j * math.pi / 12 + t * 1.4
                if j % 2: p.m_(D.L((X, 1500), (X + math.cos(an) * 1900, 1500 + math.sin(an) * 1900), (X + math.cos(an + .14) * 1900, 1500 + math.sin(an + .14) * 1900)), (156, 88, 58))
            gv_golpe(p, X, 1400, t, b, BLA_, 860, 24); ya_ = sale_(a / .22) if a > 0 else 0
            p.o(D.L((X - 400 + tr, 1420), (X + 400 + tr, 1420), (X + 400 + tr, 1520), (X - 400 + tr, 1520)), BLA_, 18, (30, 110, 150))
            H_ = [(150, 200, 104, .5), (930, 200, 104, .58), (540, 190, 112, .66), (185, 1085, 122, .34), (895, 1085, 122, .4), (540, 1140, 140, .36)]
            for i, (x, y, r, t0) in enumerate(H_):
                if t < t0: continue
                u = bota2_((t - t0) / .3); x = dd_(x); x1 = X + (x - X) * min(1, u); y1 = 1480 + (y - 1480) * u + bota_(t, 0, 22, 14, i)
                n = 15; q = [(X + (x1 - X) * m / n + (26 if m % 2 else -26), 1480 + (y1 + r - 1480) * m / n) for m in range(n + 1)]
                if i > 2: p.l(D.L(*q), BLA_, 30).l(D.L(*q), (190, 180, 172), 14)
                p.cara(31 + i * 17, x1, y1, r * (.5 + .5 * min(1, u)) * (1 + .1 * w), "furioso" if i % 2 else "dudando", BLA_, f=(NA_, AZ_, RS_, VE_, AM_, RO_)[i])
            with p.con(X + tr, 1700): p.o(D.L((-430, -200), (430, -200), (400, 260), (-400, 260)), BLA_, 22, AM_).logo(CL, 0, 0, 300 + 20 * math.sin(t * 20))
            for z in (-1, 1):      # las dos solapas
                with p.con(X + z * 430 + tr, 1500, 1, z * 2.3 * ya_ + (.05 * math.sin(t * 60) if t < b else 0)): p.o(D.L((0, 0), (-z * 425, -10), (-z * 425, -80), (0, -70)), BLA_, 18, (60, 190, 245))
            for i in range(5):      # las pegas, que salen volando entre ellos y crecen
                t0 = .7 + .13 * i; u = sale_((t - t0) / .4); x, y = ((190, 1450), (890, 1450), (540, 1490), (190, 1790), (890, 1790))[i]
                if t > t0: gv_nota(p, i, X + (dd_(x) - X) * u, 1500 + (y - 1500) * u, (.5 + .5 * u) * (1 + .3 * w), .2 * math.sin(i * 2.4) + .08 * math.sin(t * 19 + i))
            cartel_(p, 385, 866)
        viva_(e, dib, "cae", ab, (0, -1)); return e.tit(*T_, **C_)
    if op == 2:      # las pegas se clavan una detrás de otra en el producto hasta taparlo
        def dib(p, t):
            for i in range(40):
                an = i * 2.4; u = (t * 1.6 + i * .37) % 1; p.l(D.L((540 + math.cos(an) * 1300 * (1 - u * .4), 1300 + math.sin(an) * 1500 * (1 - u * .4)), (540 + math.cos(an) * 1300 * (1.1 - u * .4), 1300 + math.sin(an) * 1500 * (1.1 - u * .4))), (150, 140, 134), 11)
            go = sum(math.exp(-(t - t0) * 14) for t0 in (.12, .26, .4, .54, .68) if t > t0)
            gv_caja(p, 540 + 26 * math.sin(t * 60) * go, 1330, 2.75 - .12 * go, .05 * math.sin(t * 40) * go); p.logo(CL, 510, 1440, 250)
            Q = [(300, 1240, 1.25), (800, 1480, 1.3), (330, 1590, 1.3), (780, 1140, 1.3), (540, 1360, 1.4), (150, 190, 1.2), (900, 220, 1.25), (520, 170, 1.2), (130, 1420, 1.35), (960, 1300, 1.35), (560, 1740, 1.45), (180, 1790, 1.4), (910, 1760, 1.45), (180, 1040, 1.35), (530, 1050, 1.4), (900, 1000, 1.3), (330, 320, 1.2), (760, 330, 1.2), (540, 1530, 1.7), (250, 1380, 1.7), (850, 1300, 1.7), (420, 1200, 1.8), (700, 1700, 1.8), (300, 1720, 1.8)]
            for i, (x, y, k) in enumerate(Q):
                t0 = -.04 + .14 * i if i < 6 else .8 + .042 * (i - 6); u = cl01((t - t0) / .15)
                if u <= 0: continue
                an = i * 2.4; w = 1 - u ** 2; gv_nota(p, i + i // 3, x + math.cos(an) * 1100 * w, y + math.sin(an) * 1300 * w, k * (1 + 1.1 * w), .22 * math.sin(i * 2.7) + 2.5 * w * (1 if i % 2 else -1) + .05 * math.sin(t * 22 + i) * (u >= 1))
                gv_golpe(p, x, y, t, t0 + .13, BLA_, 330, 12)
            cartel_(p, 385, 866)
        viva_(e, dib, "cae", ab, (0, 1)); return e.tit(*T_, **C_)
    # el escáner baja por el producto, que llena la pantalla, y donde pasa salen los fallos
    def dib(p, t):
        y = -60 + 2060 * (cl01(t / 1.5) ** 1.1); X = 540
        def prod(c, os_):
            p.m_(D.L((-10, -10), (1090, -10), (1090, 1930), (-10, 1930)), (44, 36, 34)).o(D.L((60, 330), (220, 60), (1050, 60), (900, 330)), BLA_, 20, c).o(D.L((900, 330), (1050, 60), (1050, 1640), (900, 1870)), BLA_, 20, os_).o(D.L((60, 330), (900, 330), (900, 1870), (60, 1870)), BLA_, 22, c)
        prod(VE_, tuple(int(v * .72) for v in VE_)); p.logo(CL, 480, 1230, 330).l(D.C((330, 1520), (480, 1640), (630, 1520)), BLA_, 30)
        q = M.aplica(p.m, np.array([(0, y), (1080, y)])); yy = int(np.clip(round(q[:, 1].mean()), 0, p.d.shape[0])); lim = p.d[yy:].copy()
        prod(RO_, tuple(int(v * .6) for v in RO_)); p.logo(CL, 480, 1230, 330).l(D.C((330, 1600), (480, 1490), (630, 1600)), BLA_, 30)
        for i, (x, y0, k, g) in enumerate(((330, 190, 1.1, .1), (760, 220, 1.15, -.14), (230, 1010, 1.25, -.12), (760, 1040, 1.3, .12), (180, 1390, 1.25, .1), (800, 1420, 1.35, -.1), (260, 1740, 1.3, -.14), (740, 1760, 1.35, .12))):
            u = bota2_((y - y0 - 60) / 300)
            if y > y0 + 60: gv_nota(p, i + 1, x, y0, k * u * (1 + .07 * math.sin(t * 24 + i) + .3 * cl01((t - 1.2) / .4)), g + .06 * math.sin(t * 17 + i))
        p.d[yy:] = lim
        p.l(D.L((-20, y), (1100, y)), AZ_, 60 + 16 * math.sin(t * 40)).l(D.L((-20, y), (1100, y)), BLA_, 24)
        cartel_(p, 385, 866)
    viva_(e, dib, "cae", ab, (0, 1)); return e.tit(*T_, **C_)


def gv_carro(p, x, y, k, g=0.0, j=0):
    """Un carrito de la compra lleno; (0, 0), el centro."""
    S = sg_(); c = (AZ_, RS_, NA_, VE_)[j % 4]
    with p.con(x, y, k, g):
        p.m = p.m @ np.diag([S * 1.0, 1, 1])
        p.o(M.redondeado(-70, -190, 90, 130, 12), BLA_, 11, AM_).o(D.arco(66, -110, 52), BLA_, 11, RO_).o(M.redondeado(-10, -150, 60, 100, 10), BLA_, 11, VE_ if j % 4 != 3 else AZ_)
        p.o(D.L((-130, -84), (150, -84), (112, 62), (-92, 62)), BLA_, 15, c).l(D.L((-40, -80), (-30, 58)), BLA_, 8).l(D.L((50, -80), (40, 58)), BLA_, 8).l(D.L((-112, -12), (130, -12)), BLA_, 8)
        p.l(D.L((-196, -150), (-150, -150), (-88, 112), (110, 112)), BLA_, 17)
        for z in (-62, 88): p.o(D.arco(z, 146, 27), BLA_, 12, NEG_)


def viva_91c(e, op, WA, ab):
    T_ = ("POR QUÉ NO", "TE COMPRAN"); S = sg_(); C_ = dict(caja=(425, 782), alto=190, ancho=850)
    if op == 1:      # vienen con el dinero en la mano, la persiana les cae en las narices y se echan encima, enfadados
        def dib(p, t):
            b = .56; y = 330 + 1600 * cl01((t - .12) / (b - .12)) ** 2 if t < b else 1930; a = max(0, t - b); y -= 60 * abs(math.sin(a * 22)) * math.exp(-a * 7)
            p.m_(D.L((-10, 900), (1090, 900), (1090, 1930), (-10, 1930)), (120, 62, 40))
            p.o(D.L((-10, 1700), (1090, 1700), (1090, 1930), (-10, 1930)), BLA_, 12, NA_)
            for i in range(4): gv_cosa(p, i + 1, 150 + 260 * i, 1600, .9)
            p.o(D.L((-20, -20), (1100, -20), (1100, y), (-20, y)), BLA_, 20, VE_)
            for i in range(24):
                h = y - 84 * i
                if h > 0: p.l(D.L((-10, h), (1090, h)), (70, 150, 34), 13)
            p.o(M.redondeado(-10, y - 70, 1100, 66, 10), BLA_, 14, (190, 180, 172))
            gv_golpe(p, 540, 1500, t, b, BLA_, 800, 24)
            brota_(p, t, b, 540, 1500, 46, lambda i, x, y, k, g: gv_moneda(p, x, y, k, g), 1.6, .5, 1.7)
            p.logo(WA, 540, min(y - 330, 1000), 240) if y > 1100 else None
            for i, (x, r, f0) in enumerate(((184, 150, .2), (896, 150, .5), (540, 190, 0))):
                w = cl01((t - b) / (ab - b)); no = t > b; k = r * (1 + .3 * w); yy = (1500 if i < 2 else 1450) + bota_(t, 0, 40, 12 + 8 * no, i); z = -1 if x < 540 else 1
                if not no: p.billete(dd_(x + z * 40), yy - 1.75 * r, 1.0, .25 * math.sin(t * 16 + i))
                p.cara(23 + i * 29, dd_(x), yy, k, "furioso" if no else "risa", BLA_, not no, f=(AZ_, RS_, NA_)[i])
            cartel_(p)
        viva_(e, dib, "cae", ab, (0, -1)); return e.tit(*T_, **C_)
    if op == 2:      # preguntan por WhatsApp y nadie contesta: los mensajes se amontonan hasta reventar el móvil
        def dib(p, t):
            b = .62; tr = 14 * math.sin(t * 64) * cl01(t / b)
            brota_(p, t, b, 540, 1340, 50, glo, 1.6, .5, 1.25, 5)
            gv_golpe(p, 540, 1330, t, b, BLA_, 760, 22)
            k = 1 + .12 * cl01(t / b) + .1 * math.exp(-max(0, t - b) * 6) * (t > b)
            with p.con(540 + tr, 1400, k * .93, .03 * math.sin(t * 50) * cl01(t / b)):
                p.o(M.redondeado(-300, -470, 600, 940, 80), BLA_, 22, AZ_).o(M.redondeado(-262, -400, 524, 800, 36), BLA_, 12, (58, 48, 44)).logo(WA, 0, -290, 180)
                for i in range(9):
                    u = bota2_((t + .12 - i * .075) / .14)
                    if t + .12 > i * .075: glo(i, (-60 if i % 2 else 60), 340 - 105 * (min(8, int((t + .12) / .075)) - i), .82 * u, 0) if 340 - 105 * (min(8, int((t + .12) / .075)) - i) > -180 else None
            brota_(p, t, 1.0, 540, 1400, 16, glo, 1.6, .8, 1.6, 9)
            n = int(cl01((t + .1) / 1.1) * 98) + 1
            with p.con(dd_(840), 985, 1.0 + .15 * abs(math.sin(t * 20)) + .3 * cl01((t - b) / .8), .08): p.o(D.arco(0, 0, 112), BLA_, 16, RO_).tx(str(n), 0, -48, 96, BLA_, 17)
            cartel_(p)
        def glo(i, x, y, k, g):
            with p_[0].con(x, y, k, g * .3) as p:
                q = M.redondeado(-190, -62, 380, 124, 46); p.o(D.L((-S * 120, 40), (-S * 190, 104), (-S * 60, 58)), BLA_, 13, VE_).o(q, BLA_, 13, VE_).tx("¿PRECIO?" if i % 2 else "¿HOLA?", 0, -28, 56, BLA_, 11)
        p_ = [None]
        def dib_(p, t): p_[0] = p; dib(p, t)
        viva_(e, dib_, "cae", ab, (0, 1)); return e.tit(*T_, **C_)
    # los carritos, llenos y sin dueño: llegan rodando a WhatsApp, chocan y se amontonan hasta tapar la pantalla
    def dib(p, t):
        for i in range(8):
            x = (i * 190 - t * 1100) % 1500 - 160; p.l(D.L((dd_(x), 1850), (dd_(x + 100), 1850)), (150, 140, 134), 15)
        z = [(540, 1740, 1.55), (180, 1760, 1.5), (900, 1750, 1.5), (560, 290, 1.45), (360, 1480, 1.55), (740, 1470, 1.6), (180, 320, 1.4), (150, 1230, 1.5), (920, 330, 1.4), (560, 1190, 1.55), (940, 1210, 1.5), (360, 90, 1.4), (330, 980, 1.5), (780, 960, 1.55), (760, 80, 1.4)]
        for i, (x, y, k) in enumerate(z):
            t0 = -.34 + .115 * i; u = cl01((t - t0) / .42); a = max(0, t - t0 - .42)
            if u <= 0: continue
            la = 1 if i % 2 else -1; w = 1 - u; m = .06 * math.sin(t * 24 + i)
            gv_carro(p, dd_(x + la * 1000 * w), y - 520 * math.sin(math.pi * w * .5) * (i > 2) - 30 * math.exp(-a * 8) * abs(math.sin(a * 20)), k * (1 + .22 * cl01((t - 1.0) / .6)), la * 1.6 * w * (i > 2) + m, i)
        p.logo(WA, 540, 1330 + 22 * math.sin(t * 15), 300 + 60 * cl01(t / 1.5), .08 * math.sin(t * 19)); cartel_(p)
    viva_(e, dib, "cae", ab, (-S, 0)); return e.tit(*T_, **C_)


def gv_moneda(p, x, y, k=1.0, g=0.0):
    with p.con(x, y, k, g): p.o(D.arco(0, 0, 96), BLA_, 13, AM_).l(D.arco(0, 0, 70), NEG_, 7, cie=True).tx("€", 0, -40, 80, NEG_, 14)
gv_CL4 = (NA_, AZ_, VE_, RS_)
# el cuerpo oficial (caja_ref del design system, 24 x 21 celdas): el tronco y las cuatro patas
gv_CUE = np.array([(3, 0), (21, 0), (21, 1), (23, 1), (23, 2), (24, 2), (24, 15), (23, 15), (23, 16), (22, 16), (22, 21), (19, 21), (19, 16), (16, 16), (16, 21), (13, 21), (13, 16), (11, 16), (11, 21), (8, 21), (8, 16), (5, 16), (5, 21), (2, 21), (2, 16), (1, 16), (1, 15), (0, 15), (0, 2), (1, 2), (1, 1), (3, 1)], float)


def gv_clau(p, x, y, k=1.0, g=0.0, c=NA_, ojos="normal", traje=None, b=BLA_):
    """Un claudito con su silueta oficial, repasada a rotulador; (0, 0), el centro, y mide 240 de ancho."""
    with p.con(x, y, k, g):
        q = (gv_CUE - [12, 10.5]) * 10; p.l(q, b, 26, cie=True).m_(q, c)
        for ox in (6, 15):
            if ojos == "sorpresa": e_ = [(ox - .5, 4.5, 3, 4)]
            elif ojos == "feliz": e_ = [(ox, 5, 2, 1), (ox - 1, 6, 1, 1.4), (ox + 2, 6, 1, 1.4)]
            elif ojos == "plano": e_ = [(ox - .5, 6.4, 3, 1)]
            else: e_ = [(ox, 5, 2, 3 if int(p.t * 9 + x) % 11 else 1)]
            for a, d, w, h in e_: p.m_((np.array([(a, d), (a + w, d), (a + w, d + h), (a, d + h)]) - [12, 10.5]) * 10, NEG_)
        if traje == 0: p.o(D.L((-86, -100), (-86, -150), (-50, -182), (50, -182), (86, -150), (86, -100)), b, 11, RO_).o(D.L((40, -122), (166, -122), (166, -98), (40, -98)), b, 11, RO_)      # gorra
        elif traje == 1:      # gafas
            for z in (-50, 40): p.l(M.redondeado(z - 38, -78, 76, 74, 16), b, 13, cie=True)
            p.l(D.L((-12, -44), (2, -44)), b, 13)
        elif traje == 2: p.o(D.L((-90, -100), (-104, -196), (-46, -148), (0, -214), (46, -148), (104, -196), (90, -100)), b, 12, AM_)      # corona
        elif traje == 3: p.o(np.vstack([D.arco(0, -100, 96, 92, 180, 360), [(150, -100), (150, -78), (-122, -78), (-122, -100)]]), b, 12, AM_).l(D.L((0, -190), (0, -112)), b, 10)      # casco


def gv_cero(p, x, y, r, c=RO_, b=BLA_, g=0.0):
    """Un cero macizo, con su hueco."""
    with p.con(x, y, r / 100, g): p.l(D.arco(0, 0, 66, 88, n=50), b, 66, cie=True).l(D.arco(0, 0, 66, 88, n=50), c, 42, cie=True)


def viva_91e(e, op, WA, ab):
    T_ = ("TU BOT", "TIENE UN CERO"); S = sg_(); C_ = dict(caja=(425, 782), alto=190, ancho=850)
    if op == 1:      # la nota del bot gira a toda velocidad y se clava en un cero, que crece hasta que él sale por el hueco
        b = .8; Y = 1300; fo = D.arco(540, Y, 212, 300, n=60)
        def dib(p, t):
            for i in range(24):
                an = i * math.pi / 12 + t * .9
                if i % 2: p.m_(D.L((540, Y), (540 + math.cos(an) * 1900, Y + math.sin(an) * 1900), (540 + math.cos(an + .15) * 1900, Y + math.sin(an + .15) * 1900)), (120, 62, 40) if t < b else (46, 40, 130))
            p.o(M.redondeado(170, 880, 740, 860, 90), BLA_, 22, AZ_ if t < b else (54, 48, 190)).o(M.redondeado(230, 940, 620, 740, 50), BLA_, 14, NEG_)
            for z in (-1, 1): p.o(D.arco(540 + z * 300, 1800, 60, 40), BLA_, 14, AZ_)
            brota_(p, t, b, 540, Y, 40, lambda i, x, y, k, g: gv_cero(p, x, y, 125 * k, (AM_, AZ_, RS_)[i % 3], BLA_, g), 1.6, .5, 1.3) if t > b else None
            if t > b: p.o(M.redondeado(170, 880, 740, 860, 90), BLA_, 22, (54, 48, 190)).o(M.redondeado(230, 940, 620, 740, 50), BLA_, 14, NEG_)
            v = 30 * (1 - (1 - cl01(t / b)) ** 2.2)
            if t < b:
                yy = M.aplica(p.m, np.array([(0, 936.), (0, 1684.)]))[:, 1].round().astype(int); g0, g1 = p.d[:yy[0]].copy(), p.d[yy[1]:].copy()
                for j in range(int(v) - 1, int(v) + 2):
                    y = Y + (j - v) * 520
                    if 700 < y < 1900: p.tx(str((9 - j) % 10), 540, y - 170, 340, (BLA_, AM_, VE_, RS_)[j % 4], 58)
                p.d[:yy[0]] = g0; p.d[yy[1]:] = g1
            a = max(0, t - b); w = cl01((t - 1.0) / .56)
            gv_golpe(p, 540, Y, t, b, BLA_, 800, 24)
            if t > b: gv_cero(p, 540, Y, (300 + 90 * math.exp(-a * 9)) * (1 + .1 * math.sin(a * 24) * math.exp(-a * 3)) * (1 + .14 * w), RO_)
            for i in range(7):
                x = 100 + 147 * i; p.logo(WA, x, 190 + 30 * math.sin(t * 13 + i), 120, .2 * math.sin(t * 11 + i))
            p.logo(WA, 540, 900, 150); cartel_(p)
        viva_(e, dib, "asoma", ab, D.arco(540, Y, 150, 210, n=60), (330, 1090, 420), desde=ab - .24); return e.tit(*T_, **C_)
    if op == 2:      # el jurado: uno detrás de otro levanta la paleta con un cero, hasta que no cabe nadie más
        def dib(p, t):
            p.m_(D.L((-10, -10), (1090, -10), (1090, 1930), (-10, 1930)), (120, 62, 40))
            gv_robot(p, 540, 1240 + 14 * math.sin(t * 40) * (t > .4), 1.0 - .1 * cl01((t - .5) / .8), WA, (-230, 390), (230, 390), f=VE_)
            R_ = [(190, 1560, 1.35), (890, 1560, 1.35), (540, 1690, 1.45), (150, 190, 1.15), (540, 170, 1.15), (930, 200, 1.15), (130, 1010, 1.25), (950, 1010, 1.25), (330, 1800, 1.5), (760, 1800, 1.5), (90, 1290, 1.4), (990, 1290, 1.4), (330, 300, 1.2), (760, 310, 1.2), (110, 1780, 1.6), (980, 1780, 1.6), (540, 1700, 2.1)]
            for i, (x, y, k) in enumerate(R_):      # las paletas las levanta el público, que no se ve; al bot no le tapan la cara
                t0 = (-.3, .1, .3)[i] if i < 3 else .56 + .055 * (i - 3); u = bota2_((t - t0) / .2)
                if t <= t0: continue
                with p.con(dd_(x), y + 700 * (1 - u), k * (.6 + .4 * u) * (1 + .05 * math.sin(t * 22 + i)), .16 * math.sin(i * 2.4) + .07 * math.sin(t * 15 + i)):
                    p.o(M.redondeado(-20, 100, 40, 500, 12), BLA_, 11, NA_).o(D.arco(0, 0, 130, n=36), BLA_, 16, (RO_, AM_, RS_, RO_, AZ_)[i % 5]).l(D.arco(0, 0, 46, 66, n=26), NEG_ if i % 5 == 1 else BLA_, 27, cie=True)
                gv_golpe(p, dd_(x), y, t, t0 + .1, BLA_, 260 * k, 12) if i < 3 else None
            cartel_(p)
        viva_(e, dib, "cae", ab, (0, 1)); return e.tit(*T_, **C_)
    # al bot, tan sonriente, se le cae la careta: su cara es un cero, y crece
    def dib(p, t):
        b = .62; a = max(0, t - b); X, Y = 540, 1330; w = cl01((t - b) / (ab - b)); k = 1 + .9 * w ** 1.6 + .05 * math.sin(t * 30) * (t < b); co = VE_ if t < b else RO_
        for i in range(30):
            r = _B_[i + 140]; y = (2100 * r[1] + (900 if t > b else -500) * t) % 2100 - 90; gv_cero(p, 1080 * r[0], y, 34 + 30 * r[2], (60, 110, 40) if t < b else (54, 48, 170), (90, 140, 70) if t < b else (80, 74, 210), t * 2)
        with p.con(X + 14 * math.sin(t * 70) * cl01((t - .3) / .3) * (t < b), Y, k):
            for z in (-1, 1): p.o(M.redondeado(z * 430 - 50, -110, 100, 220, 34), BLA_, 18, co).l(D.L((z * 200, -340), (z * 270, -440)), BLA_, 20).o(D.arco(z * 276, -452, 32), BLA_, 14, AM_)
            p.o(M.redondeado(-400, -350, 800, 720, 150), BLA_, 24, co).o(M.redondeado(-330, -280, 660, 580, 100), BLA_, 16, NEG_).logo(WA, 0, 440, 130)
            if t > b: gv_cero(p, 0, 10, 250 * (1 + .25 * math.exp(-a * 9)), AM_)
        gv_golpe(p, X, Y, t, b, BLA_, 820, 24)
        c0 = b - .06; u = max(0, t - c0)      # la careta
        with p.con(X + S * 300 * u + 14 * math.sin(t * 70) * (t < b), Y + 10 - 300 * u + 3600 * u * u, 1, S * 2.6 * u):
            p.o(M.redondeado(-330, -280, 660, 580, 100), BLA_, 18, AZ_)
            for z in (-1, 1): p.l(D.C((z * 150 - 70, -60), (z * 150, -140), (z * 150 + 70, -60)), NEG_, 34).l(D.arco(z * 268, -218, 20), NEG_, 10, cie=True).l(D.arco(z * 268, 238, 20), NEG_, 10, cie=True)
            p.o(np.vstack([D.L((-150, 60), (150, 60)), D.arco(0, 60, 150, 130, 0, 180)]), NEG_, 20, RO_)
        cartel_(p)
    viva_(e, dib, "cae", ab, (0, 1)); return e.tit(*T_, **C_)


def viva_92a(e, op, CL, ab):
    T_ = ("HAY 4 CLAUDES", "DISTINTOS"); S = sg_(); C_ = dict(caja=(425, 782), alto=190, ancho=850); O_ = ("normal", "plano", "feliz", "sorpresa")
    if op == 1:      # uno se parte en dos y los dos en cuatro, cada uno con su color y lo suyo, y cada cual se queda con su trozo de pantalla
        def dib(p, t):
            b1, b2 = .36, .74; u1, u2 = bota2_((t - b1) / .24), bota2_((t - b2) / .24); X, Y = 540, 1330; f_ = [tuple(int(v * .62) for v in c) for c in gv_CL4]; k1 = cl01((t - .85) / .75)
            p.m_(D.L((-10, -10), (1090, -10), (1090, 1930), (-10, 1930)), (120, 62, 40))
            for j in range(24):
                an = j * math.pi / 12 + t * 1.6
                if j % 2 and t < b2 + .3: p.m_(D.L((X, Y), (X + math.cos(an) * 1900, Y + math.sin(an) * 1900), (X + math.cos(an + .14) * 1900, Y + math.sin(an + .14) * 1900)), (160, 92, 62))
            if t > b1:
                hx = 540 * u1
                for z in (0, 1): p.m_(D.L((X, -10), (X + (2 * z - 1) * hx, -10), (X + (2 * z - 1) * hx, 1930), (X, 1930)), f_[z])
            if t > b2:
                for z in (0, 1): p.m_(D.L((540 * z, Y), (540 * z + 540, Y), (540 * z + 540, Y + 620 * u2), (540 * z, Y + 620 * u2)), f_[2 + z])
                p.l(D.L((-10, Y), (1090, Y)), BLA_, 18)
            if t > b1: p.l(D.L((X, -10), (X, 1930)), BLA_, 18)
            brota_(p, t, b2, X, Y, 26, lambda i, x, y, k_, g: gv_cosa(p, i, x, y, k_, g), 1.6, .3, 1.0, sem=9) if t > b2 else None
            for i in range(4):
                if (i > 1 and t < b2) or (i and t < b1): continue
                x = X + (0 if t < b1 else (1 if i % 2 else -1) * 266 * u1); y = Y + 60 if t < b2 else Y + (70 + 0) + ((250 if i > 1 else -290) - 40) * u2 + (0)
                k = 2.6 if t < b1 else 2.6 - .75 * u1 if t < b2 else 1.85 - .15 * u2 + .62 * k1
                tr = .06 * math.sin(t * 60) * (t < b1 and t > .15); gv_clau(p, dd_(x), y + bota_(t, 0, 24, 13, i), k * (1 + .05 * math.sin(t * 40) * (t < b2)), tr + .07 * math.sin(t * 16 + i), gv_CL4[i], O_[i] if t > b1 else "sorpresa", i if t > b1 else None)
            for b in (b1, b2): gv_golpe(p, X, Y, t, b, BLA_, 760, 22)
            for i in range(4):
                if t > b2 and i < 0: pass
            p.logo(CL, X, (Y + 330 if t < b1 else Y + 30 - 30 * u2), 190 + 40 * (t > b2) * abs(math.sin(t * 9))); cartel_(p)
        viva_(e, dib, "cae", ab, (-1, 0)); return e.tit(*T_, **C_)
    if op == 2:      # cuatro calles: uno esprinta, otro va a zancadas, otro vuela y otro tira de una roca
        def dib(p, t):
            Y_ = (190, 1040, 1380, 1730); al = (370, 330, 340, 350)
            for i in range(4):
                c = gv_CL4[i]; y = Y_[i]; q = M.redondeado(-40, y - al[i] / 2, 1160, al[i], 10); p.o(q, BLA_, 14, tuple(int(v * .55) for v in c))
                v = (2600, 1500, 1900, 700)[i]
                for j in range(9): r = _B_[j + i * 9]; x = (1400 * r[0] - t * v) % 1500 - 200; p.l(D.L((dd_(x), y - 130 + 260 * r[1]), (dd_(x + 90 + v / 12), y - 130 + 260 * r[1])), tuple(int(v_ * .85) for v_ in c), 11)
            n = cl01(t / 1.5); X_ = (130 + 1100 * n ** 1.2, 420 + 300 * n, 250 + 560 * n + 40 * math.sin(t * 9), 330 + 180 * n)
            for i in range(4):
                x, y = X_[i], Y_[i] + 20; z = 1.02
                if i == 0: gv_clau(p, dd_(150 + 760 * abs(((t * 1.25 + .1) % 2) - 1) if 0 else x), y + bota_(t, 0, 16, 30), 1.05, S * .24, gv_CL4[0], "plano", 0)
                elif i == 1: gv_clau(p, dd_(x), y + 46 + 1.6 * bota_(t, 0, 90, 8), z, S * .1 * math.sin(t * 16), gv_CL4[1], "normal", 1)
                elif i == 2:
                    for j in range(3): p.l(D.L((dd_(x - 130), y - 40 + 50 * j), (dd_(x - 240 - 40 * math.sin(t * 60 + j)), y - 40 + 50 * j)), AM_, 22)
                    gv_clau(p, dd_(x), y + 26 * math.sin(t * 13), z, S * .34, gv_CL4[2], "feliz", 2)
                else:
                    p.l(D.L((dd_(x - 60), y + 10), (dd_(x - 240), y + 10)), BLA_, 13); q = T.curva([(-120, 90), (-150, 0), (-90, -100), (20, -130), (120, -80), (150, 20), (110, 90)])
                    with p.con(dd_(x - 300), y + 10, 1.15, .05 * math.sin(t * 24)): p.o(q, BLA_, 15, (150, 140, 134))
                    gv_clau(p, dd_(x + 40 + 12 * abs(math.sin(t * 12))), y, z, S * .2 + .05 * math.sin(t * 24), gv_CL4[3], "sorpresa", 3)
            p.logo(CL, dd_(960), Y_[0] + 420 if 0 else 1210, 170 + 14 * math.sin(t * 18)); cartel_(p)
        viva_(e, dib, "cae", ab, (S, 0)); return e.tit(*T_, **C_)
    # uno solo, enorme, que cambia de traje a toda velocidad y no para de crecer
    def dib(p, t):
        T0 = (0, .4, .76, 1.08); i = max(j for j in range(4) if t >= T0[j]); a = t - T0[i]; c = gv_CL4[i]; X, Y = 540, 1390
        p.m_(D.L((-10, -10), (1090, -10), (1090, 1930), (-10, 1930)), tuple(int(v * .5) for v in c))
        for j in range(24):
            an = j * math.pi / 12 + t * 1.6
            if j % 2: p.m_(D.L((X, Y), (X + math.cos(an) * 1900, Y + math.sin(an) * 1900), (X + math.cos(an + .14) * 1900, Y + math.sin(an + .14) * 1900)), tuple(int(v * .72) for v in c))
        k = (2.3 + .32 * i + .34 * t) * (1 + .22 * math.exp(-a * 9) * math.cos(a * 30))
        q = cl01(a / .12); gv_clau(p, X, Y + 40, k * .92, .07 * math.sin(t * 18) + (1 - q) * .5 * (1 if i % 2 else -1), c, O_[i], i); p.logo(CL, X, Y + 40 + 62 * k * .92, 150 * k / 2.3)
        gv_golpe(p, X, Y, t, T0[i], BLA_, 860, 24) if i else None
        for j in range(4):      # los que ya han salido, arriba
            u = bota2_((t - T0[j] - .04) / .2)
            if t > T0[j] + .04: gv_clau(p, dd_(150 + 260 * j), 250 + bota_(t, 0, 22, 12, j), .92 * u, .06 * math.sin(t * 14 + j), gv_CL4[j], O_[j], j)
        cartel_(p)
    viva_(e, dib, "flash", ab); return e.tit(*T_, **C_)


def viva_92c(e, op, CL, ab):
    T_ = ("4 CLAUDES", "DENTRO", "DE CLAUDE"); S = sg_(); C_ = dict(caja=(415, 822), alto=170, ancho=850); O_ = ("normal", "plano", "feliz", "sorpresa")
    if op == 1:      # se entra en Claude y dentro hay otro, y otro, y otro, y otro; al final, él
        X, Y = 540, 1340; ro = 230
        def dib(p, t):
            v = 5.2 * (cl01(t / (ab - .06)) ** 1.12); r = 2.7; w0 = 560
            for n in range(0, 6):
                k = r ** (v - n)
                if k * w0 < 30 or (r ** (v - n - 1)) * w0 > 4600: continue
                w = w0 * k; g = .1 * (n - v) * (1 if n % 2 else -1)
                if n == 0: p.logo(CL, X, Y, w * 1.18, g)
                if n < 5:
                    c = gv_CL4[n % 4] if n < 4 else BLA_; wi = w * (.52 if n == 0 else 1)
                    if n == 0 and k < 1.12: continue
                    with p.con(X, Y, 1, g): p.o(M.redondeado(-w / 2, -w / 2, w, w, w * .17), BLA_, min(60, max(8, w * .035)), tuple(int(q * .6) for q in c) if n < 4 else (150, 80, 46))
                    if n == 4:      # al fondo del todo, trabajos que vienen hacia fuera
                        for j in range(22):
                            an = j * 2.4; d = (.12 + .88 * ((t * 1.5 + _B_[j][1]) % 1)) * min(w * .44, 1250)
                            gv_cosa(p, j, X + math.cos(an) * d, Y + math.sin(an) * d, max(.04, min(1.7, d / 480)), an)
                    if n < 4:
                        z = w / w0; fu = cl01((k - 1.7) / 1.5)
                        for s_ in ((-1, 1) if fu > 0 else (0,)): pass
                        gv_clau(p, X, Y + 150 * z * 0 + 26 * z, 1.75 * z, g + .06 * math.sin(t * 20 + n), c, O_[n], n)
            cartel_(p, 385, 866)
        viva_(e, dib, "asoma", ab, M.redondeado(X - ro, Y - ro, 2 * ro, 2 * ro, 70), (X - ro, Y - 1.5 * ro, 2 * ro), desde=ab - .36); return e.tit(*T_, **C_)
    if op == 2:      # la matrioska: Claude se abre por la mitad y sale otro, que se abre y sale otro, hasta cuatro
        def dib(p, t):
            p.m_(D.L((-10, -10), (1090, -10), (1090, 1930), (-10, 1930)), (120, 62, 40))
            T0 = (.22, .5, .76, 1.0); w = cl01((t - 1.12) / .5)
            for j in range(26): r = _B_[j + 170]; an = r[0] * 6.28; d = (t * 900 + 1200 * r[1]) % 1300; p.l(D.L((540 + math.cos(an) * d, 1400 + math.sin(an) * d), (540 + math.cos(an) * (d + 70), 1400 + math.sin(an) * (d + 70))), (170, 100, 70), 13)
            H_ = [(540, 1390, 3.3, NA_, None)] + [(dd_(x), y, k, gv_CL4[i], i) for i, (x, y, k) in enumerate(((205, 1100, 1.5), (875, 1100, 1.5), (205, 1660, 1.5), (875, 1660, 1.5)))]
            a = t - T0[0]
            ab_ = sale_(a / .2) if a > 0 else 0      # el de fuera se abre en dos mitades
            tr = 12 * math.sin(t * 66) * (a < 0); d = 210 * ab_ + 40 * abs(math.sin(t * 16)) * (a > 0)
            q = (gv_CUE - [12, 10.5]) * 10 * 3.1; me = 8.5 - 10.5; co = me * 31
            X, Y = 540 + tr, 1400
            zz = [(np.clip(v[1], None, co + (14 if int(i) % 2 else -14)), v) for i, v in enumerate(q)]
            arr = np.vstack([[(-12 * 31, co)], [v for v in q if v[1] < co][::1] if 0 else np.array([(-12, -8.5), (-11, -8.5), (-11, -9.5), (-9, -9.5), (-9, -10.5), (9, -10.5), (9, -9.5), (11, -9.5), (11, -8.5), (12, -8.5)]) * 31, [(12 * 31, co)]])
            aba = np.vstack([[(-12 * 31, co), (12 * 31, co)], np.array([(12, 4.5), (11, 4.5), (11, 5.5), (10, 5.5), (10, 10.5), (7, 10.5), (7, 5.5), (4, 5.5), (4, 10.5), (1, 10.5), (1, 5.5), (-1, 5.5), (-1, 10.5), (-4, 10.5), (-4, 5.5), (-7, 5.5), (-7, 10.5), (-10, 10.5), (-10, 5.5), (-11, 5.5), (-11, 4.5), (-12, 4.5)]) * 31])
            with p.con(X, Y + d * .3): p.o(aba, BLA_, 22, NA_).o(D.arco(0, co, 12 * 31, 46, n=50), BLA_, 16, (40, 60, 120)); p.logo(CL, 0, 120, 230)
            for i in range(4):
                u = cl01((t - T0[i] - .02) / .26); 
                if t <= T0[i] + .02: continue
                x1, y1, k1 = H_[i + 1][:3]; v = sale_(u); x = 540 + (x1 - 540) * v; y = Y + co + (y1 - Y - co) * v - 420 * math.sin(math.pi * u) * (1 - .4 * u)
                gv_clau(p, x, y + bota_(t, 0, 26, 12, i) * (u >= 1), (.5 + (k1 - .5) * v) * (1 + .5 * w), (1 - u) * 3 * (1 if i % 2 else -1) + .06 * math.sin(t * 17 + i), gv_CL4[i], O_[i], i)
            tapa = 1.0 if a < 0 else 0
            with p.con(X + 60 * S * ab_, Y - 2.1 * d - 900 * max(0, a - .1) * (a > .1), 1, S * .5 * ab_ + 2 * max(0, a - .1)):
                p.o(arr, BLA_, 22, NA_)
                for ox in (6, 15): p.m_((np.array([(ox, 5), (ox + 2, 5), (ox + 2, 8), (ox, 8)]) - [12, 10.5]) * 31, NEG_)
            gv_golpe(p, 540, 1330, t, T0[0], BLA_, 760, 22); cartel_(p, 385, 866)
        viva_(e, dib, "cae", ab, (0, -1)); return e.tit(*T_, **C_)
    # la casa: la fachada es el logo, se abre como un armario y dentro hay cuatro cuartos con un Claude en cada uno
    def dib(p, t):
        b = .42; u = sale_((t - b) / .34); z = 1 + .5 * cl01((t - .75) / .9) ** 1.3; X, Y = 540, 1370
        p.m_(D.L((-10, -10), (1090, -10), (1090, 1930), (-10, 1930)), (120, 62, 40))
        for j in range(22): r = _B_[j + 210]; p.o(D.arco(1080 * r[0], (1950 * r[1] - t * 500) % 2050 - 60, 14 + 22 * r[2]), AM_, 6, AM_)
        with p.con(X, Y, z * (1 + .03 * math.sin(t * 50) * (t < b))):
            p.o(D.L((-500, -420), (0, -780), (500, -420)), BLA_, 22, RO_)
            for i in range(4):
                x0, y0 = (i % 2 - 1) * 470, (i // 2) * 440 - 420; c = gv_CL4[i]; p.o(D.L((x0, y0), (x0 + 470, y0), (x0 + 470, y0 + 440), (x0, y0 + 440)), BLA_, 18, tuple(int(v * .55) for v in c))
                xi = x0 + 235; h = bota2_((t - b - .1 - .07 * i) / .22); gv_cosa(p, (0, 1, 2, 4)[i], xi + 130 * (1 if i % 2 else -1), y0 + 110 + 14 * math.sin(t * 14 + i), .72, .1 * math.sin(t * 12 + i))
                if t > b: gv_clau(p, xi, y0 + 300 + bota_(t, 0, 34, 14, i), 1.1 * max(.05, h), .06 * math.sin(t * 19 + i), c, O_[i], i)
            for s_ in (-1, 1):      # las dos hojas de la puerta, que giran hacia fuera
                f = 1 - 1.55 * u
                if abs(f) < .03: continue
                x1 = s_ * 470; q = np.array([(x1, -420), (x1 - s_ * 470 * f, -420 - 90 * u * (1 - abs(f) * .3)), (x1 - s_ * 470 * f, 460 + 90 * u * (1 - abs(f) * .3)), (x1, 460)]); p.o(q, BLA_, 20, NA_)
        if u < .1: p.logo(CL, X, Y + 20, 470 + 18 * math.sin(t * 30))
        else: p.logo(CL, X, Y + 20, 170 * z + 12 * math.sin(t * 16))
        gv_golpe(p, X, Y, t, b, BLA_, 820, 24); cartel_(p, 385, 866)
    viva_(e, dib, "cae", ab, (0, 1)); return e.tit(*T_, **C_)


def viva_92b(e, op, CL, ab):
    T_ = ("TU IA NO", "TE DURA"); S = sg_(); C_ = dict(caja=(425, 782), alto=190, ancho=850)
    if op == 1:      # la pantalla entera es la pila de Claude y se vacía a chorro
        def dib(p, t):
            v = cl01(t / 1.45) ** .9; c = VE_ if v < .4 else AM_ if v < .7 else RO_
            p.o(M.redondeado(330, -60, 420, 140, 30), BLA_, 20, (150, 140, 134)).o(M.redondeado(34, 60, 1012, 1826, 110), BLA_, 30, (40, 34, 32))
            y = 110 + 1560 * v; n = np.linspace(66, 1014, 40); ol = [(x, y + 26 * math.sin(x * .012 + t * 17) + 15 * math.sin(x * .027 - t * 23)) for x in n]
            p.o(np.array(ol + [(1014, 1800), (960, 1852), (120, 1852), (66, 1800)]), BLA_, 15, c)
            for i in range(16): r = _B_[i + 250]; yy = 1800 - (t * 900 + 1500 * r[1]) % 1700; p.l(D.arco(120 + 840 * r[0], yy, 14 + 20 * r[2]), BLA_, 9, cie=True) if yy > y + 40 else None
            for j, x0 in enumerate((1046, 34)):      # los chorros
                z = 1 if j == 0 else -1; yj = 1560 if j == 0 else 1230
                if y < yj + 40:
                    for m in range(3): p.l(T.curva([(x0, yj - 24 + 24 * m), (x0 + z * 60, yj - 20 + 24 * m), (x0 + z * 130, yj + 90 + 30 * math.sin(t * 30 + m))]), c, 30)
            yl = min(1500, max(1085, y + 20)); p.logo(CL, 540, yl + 0, 380 - 60 * v, .16 * math.sin(t * 13) * (1 - .3 * v))
            if v > .7: p.l(D.arco(540, yl, 250 + 30 * math.sin(t * 30)), RO_, 22, cie=True)
            cartel_(p)
        viva_(e, dib, "cae", ab, (0, 1)); return e.tit(*T_, **C_)
    if op == 2:      # va a toda pastilla, se estampa contra el límite y el muro crece hasta tapar la pantalla
        def dib(p, t):
            b = .5; a = max(0, t - b); X = 610
            p.m_(D.L((-10, -10), (1090, -10), (1090, 1930), (-10, 1930)), (120, 62, 40))
            for i in range(20): r = _B_[i + 290]; x = (1500 * r[0] - t * 2600 * (t < b) - 1300 * (t >= b)) % 1500 - 200; p.l(D.L((dd_(x), 1900 * r[1]), (dd_(x + 230), 1900 * r[1])), (180, 110, 80), 14)
            h = 132; w = 252; n = 0
            for f in range(15):
                for c in range(-1, 5):
                    x = 1080 - w * (c + 1) + (w / 2 if f % 2 else 0) + w / 2 - 60; y = 1900 - h * f - h / 2; d = max(0, X + 90 - x) / 1080
                    t0 = -1 if x > X else b + .06 + .95 * d ** .8 + .05 * _B_[n % 400][3]; n += 1
                    if t < t0 or x < -140: continue
                    u = bota2_((t - t0) / .16) if t0 > 0 else 1; o = 14 * math.sin(a * 50 + f) * math.exp(-a * 8) * (t > b)
                    with p.con(dd_(x + o), y, u): p.o(M.redondeado(-w / 2 + 4, -h / 2 + 4, w - 8, h - 8, 14), BLA_, 10, (RO_, (50, 44, 200), (62, 80, 235))[(f * 2 + c) % 3])
            u = cl01(t / b); xx = 130 + 290 * u ** 1.6 if t < b else 420 - 150 * sale_(a / .3); sq = math.exp(-a * 9) * (t > b)
            gv_golpe(p, dd_(X - 40), 1420, t, b, AM_, 720, 24)
            for i in range(9):
                an = i * .7; d = 700 * sale_(a / .5)
                if t > b: gv_cosa(p, i, dd_(xx) + math.cos(an) * d * .7, 1380 + math.sin(an) * d * .8 + 900 * a * a, .62, an + a * 6)
            with p.con(dd_(xx), 1440 + bota_(t, 0, 40, 26) * (t < b) + 20 * sq):
                p.m = p.m @ np.diag([1 - .35 * sq, 1 + .2 * sq, 1]); gv_clau(p, 0, 0, 1.75, S * (.22 if t < b else -.14 + .06 * math.sin(t * 20)), NA_, "normal" if t < b else "sorpresa"); p.logo(CL, 0, 80, 130)
            cartel_(p)
        viva_(e, dib, "cae", ab, (S, 0)); return e.tit(*T_, **C_)
    # el globo: enorme, se le escapa el aire y sale disparado por toda la pantalla hasta quedarse en nada
    def dib(p, t):
        b = .3; a = max(0, t - b); p.m_(D.L((-10, -10), (1090, -10), (1090, 1930), (-10, 1930)), (120, 62, 40))
        R_ = T.curva([(540, 1340), (880, 1080), (820, 1640), (200, 1560), (230, 1080), (760, 1240), (640, 1600), (330, 1380), (540, 1400)], 16); u = cl01(a / 1.12); n = u * (len(R_) - 1); j = min(len(R_) - 2, int(n)); q = R_[j] + (R_[j + 1] - R_[j]) * (n - j); d = R_[min(len(R_) - 1, j + 2)] - R_[j]
        q = np.array([dd_(q[0]), q[1]]); g = 0 if t < b else math.atan2(d[1], d[0] * S) + math.pi / 2; k = (3.3 + .1 * math.sin(t * 40)) if t < b else 1.15 + 2.15 * (1 - u) ** 1.25
        for i in range(34):      # el aire que va soltando
            m = max(0, j - i * 2); z = i / 34
            pass
        for i in range(44):      # lo que suelta se queda y se infla hasta llenar la pantalla
            r = _B_[i + 40]; t0 = b + .02 + 1.1 * i / 44; h = cl01((t - t0) / .75); v = R_[int(i / 44 * (len(R_) - 1))]
            if t > t0: p.o(D.arco(dd_(v[0]) + (r[0] - .5) * (90 + 950 * h), v[1] + (r[1] - .5) * (90 + 1900 * h), 24 + 175 * h * (.5 + r[2])), BLA_, 13, (BLA_, AM_, AZ_, RS_)[i % 4])
        for i in range(16): r = _B_[i + 5]; an = r[0] * 6.28 + t * 2; p.l(D.L((540 + math.cos(an) * 900, 1000 + math.sin(an) * 1100), (540 + math.cos(an) * 1010, 1000 + math.sin(an) * 1240)), AM_, 15)
        with p.con(*q, k, g):
            p.o(D.L((-24, 150), (24, 150), (40 + 14 * math.sin(t * 60), 196), (-40 + 14 * math.sin(t * 60), 196)), BLA_, 9, RO_)
            q_ = T.curva([(0, 156), (-96, 90), (-128, -20), (-92, -120), (0, -150), (92, -120), (128, -20), (96, 90), (0, 156)]); p.o(q_, BLA_, 10, NA_)
            for ox in (-1, 1): p.m_(M.redondeado(ox * 48 - 13, -92 - 6 * (t > b), 26, 40 + 14 * (t > b), 4), NEG_)
            p.l(D.arco(-74, -70, 18, 34, 120, 240), BLA_, 9).logo(CL, 0, 40, 112)
        gv_golpe(p, 540, 1340, t, b, BLA_, 820, 24); cartel_(p)
    viva_(e, dib, "cae", ab, (0, 1)); return e.tit(*T_, **C_)


def gancho(g, k0, T1, CL):
    OP = G.opcion(g, 1, 2, 3, 4, 5)
    if not OP:
        return None
    e = Gan(g, k0, T1)
    if g.hook == 3:
        viva_90c(e, OP, CL, 1.62); return e.ya(*((.3, .92) if OP == 1 else (.12, .26, .4, .8) if OP == 2 else (.5, 1.0)))
    if g.hook == 1:
        viva_90a(e, OP, CL, 1.62); return e.ya(*((.04, .38, .72) if OP == 1 else (.56, .9) if OP == 2 else (.6, .8)))
    if g.hook == 1:              # el producto, con un stop delante
        T_ = ("NO LANCES", "TU PRODUCTO", "TODAVÍA")
        if OP == 1:
            se = stop_(735, 540, 210)
            e.uno("asoma", 1.66, se[1], (529, 98, 500), desde=1.48)
            e.f(caj_(110, 420, 400, 3), 14).logo(CL, 225, 545, 170)
            e.f(se, 15).txt("STOP", 735, 497, 86, 17, b=1.48)
            return e.tit(*T_, caja=(830, 1240)).ya(.35)
        e.dos((0, -1), 1.66, z=1.14, sitio=(.96, .44)).encoge(.74, 62, 380)
        e.f(caj_(100, 690, 216, 3), 12).logo(CL, 158, 755, 100)
        e.f(stop_(212, 510, 150), 13).txt("STOP", 212, 481, 58, 13)
        return e.tit(*T_, caja=(1160, 1560), ray=(.8, 1.25), w=560).ya(.35)
    if g.hook == 5:
        if OP == 1:  # el dinero, ardiendo; Claude lo apaga
            e.uno("cae", 1.7, (1, 0))
            e.logo(CL, 96, 400, 230)

            def fuego(t, c=1.0, y=590):   # la llama, viva, que se va apagando
                c *= 1 - .8 * max(0, min(1, (t - .55) / .75))
                q = [(-200, 0), (-214, -90), (-150, -190), (-120, -110), (-70, -230), (-10, -290), (6, -170), (70, -240), (110, -120), (160, -200), (212, -80), (196, 0)]
                return T.curva([(650 + c * a + (9 * math.sin(t * 13 + 2 * n) if b < -100 else 0), y + c * b + (12 * c * math.sin(t * 11 + 1.7 * n) if b < -100 else 0)) for n, (a, b) in enumerate(q)])
            e.p([lambda t: fuego(t)], gr=15).p([lambda t: fuego(t + .4, .5) if t < .3 else fuego(t, .5)], gr=11)
            for i in range(3):      # el chorro de agua
                e.p([T.tiembla(T.curva([(340, 500 + 18 * i), (420, 440 + 26 * i), (500, 440 + 34 * i), (560 + 16 * i, 500 + 26 * i)]), 1.4, 60, i)], .4 + .05 * i, .16, gr=13)
            e.f(rec_(400, 580, 500, 200, 18), 14).p([D.arco(650, 680, 66), D.L((436, 640), (436, 616), (470, 616)), D.L((830, 616), (864, 616), (864, 640)), D.L((436, 720), (436, 744), (470, 744)), D.L((830, 744), (864, 744), (864, 720))], gr=11).txt("€", 650, 642, 76, 13)
            return e.tit("LA IA EVITA", "QUE QUEMES", "DINERO", caja=(820, 1240)).ya(.42)
        e.dos((0, 1), 1.7, z=1.2, sitio=(.87, .43)).encoge(.78, 60, 800)       # la hucha, hecha añicos
        e.pregunta(CL, 160, 510, 170)
        cu = D.arco(246, 830, 148, 108)
        e.p([D.L((160, 910), (160, 966), (200, 966), (206, 930)), D.L((290, 930), (296, 966), (336, 966), (336, 906))], gr=11)
        e.f(([T.tiembla(cie_(cu), 1.4, 90, 4)], cu), 12)
        ho = D.arco(112, 846, 32, 42)
        e.f(([cie_(ho), D.L((104, 834), (104, 852)), D.L((120, 834), (120, 852))], ho), 11).p([D.arco(176, 800, 7), D.L((190, 742), (196, 696), (240, 728)), D.L((250, 736), (310, 742))], gr=12)
        e.p([T.tiembla(D.L((280, 726), (252, 780), (300, 826), (250, 874), (286, 934)), 1, 60, 4)], .3, .1, gr=14)
        return e.tit("GASTÉ 5.000 €", "SIN", "PREGUNTAR", caja=(1160, 1560), w=560).ya(.3)
    if g.hook == 2:             # la IA mira a los clientes y dice cuál compra
        T_ = ("SABER QUIÉN", "TE VA A", "COMPRAR")
        if OP == 1:
            e.uno("flash", 1.66)
            e.logo(CL, 455, 300, 170)
            for i, (x, q, m_, si, a) in enumerate(((228, "calvo", .7, 0, .3), (540, "mujer", 0, 1, .8), (852, "socio", -.7, 0, .55))):
                e.p(ve_(gente(q, None, None, "rie" if si else "serio", m_), .74, x, 618, 800), gr=11)
                w_ = 104 if si else 80; e.f(rec_(x - w_, 722 if si else 734, 2 * w_, 128 if si else 106, 22, i), 18 if si else 11, a, .05).txt("SÍ" if si else "NO", x, 750 if si else 760, 72 if si else 52, 17 if si else 11, a, .05)
            for x, y in ((290, 500), (790, 500)): e.p([D.L((540 + (x - 540) * u, 440 + (y - 440) * u), (540 + (x - 540) * (u + .12), 440 + (y - 440) * (u + .12))) for u in (.42, .66, .9)], gr=9)
            return e.tit(*T_, caja=(880, 1240)).ya(.3, .55, .8)
        lu = D.arco(222, 700, 130)
        e.dos((-1, 0), 1.66, sitio=(.84, .43)).encoge(.92, 62, 340)
        e.logo(CL, 142, 340, 160)
        e.p([T.tiembla(cie_(lu), 1.2, 90, 4)], gr=16).p([D.L((134, 798), (84, 868))], gr=26)
        e.p(ve_(gente("mujer", None, None, "rie"), .7, 222, 690, 794), gr=10)
        e.f(rec_(64, 930, 336, 120, 26), 12, .45, .06).txt("COMPRA", 194, 969, 41, 10, .45, .06).p([D.L((326, 994), (342, 1014), (370, 970))], .55, .1, gr=15)
        return e.tit(*T_, caja=(1170, 1560), ray=(.9, 1.35), w=560).ya(.45)
    if g.hook == 4:
        viva_90d(e, OP, CL, 1.62); return e.ya(.42, .9, 1.02)
    if g.hook == 4:              # la IA mira el producto con lupa y dice si se vende
        T_ = ("LA IA PRUEBA", "TU PRODUCTO")
        if OP == 1:
            e.uno("cae", 1.62, (0, -1))
            e.f(caj_(110, 400, 400, 3), 14)
            lu = D.arco(310, 570, 128)
            e.p([D.L((222, 662), (130, 760))], gr=28).f(([T.tiembla(cie_(lu), 1.2, 90, 4)], lu), 17).logo(CL, 232, 492, 156)
            e.f(rec_(560, 350, 410, 430, 34), 13).txt("¿SE VENDE?", 765, 398, 47, 11).p([D.L((600, 480), (930, 480))], gr=9)
            for y, s_ in ((520, "SÍ"), (650, "NO")): e.p(rec_(620, y, 84, 84, 14)[0], gr=11).txt(s_, 810, y + 4, 76, 14)
            e.p(bien_(666, 556, 96), .75, .12, gr=21)
            return e.tit(*T_, caja=(860, 1200)).ya(.75)
        e.dos("corte", 1.62, z=1.26, sitio=(1.04, .43)).encoge(.78, 62, 360)
        e.f(caj_(82, 360, 300, 3), 12)
        lu = D.arco(232, 496, 98)
        e.p([D.L((160, 566), (92, 640))], gr=22).f(([T.tiembla(cie_(lu), 1.2, 90, 4)], lu), 14).logo(CL, 172, 436, 120)
        e.f(rec_(66, 700, 336, 250, 28), 12).txt("¿SE VENDE?", 234, 738, 32, 8.5).p(rec_(110, 820, 84, 84, 14)[0], gr=11).txt("SÍ", 290, 824, 76, 14)
        e.p(bien_(156, 856, 92), .75, .12, gr=19)
        return e.tit(*T_, caja=(1170, 1540), ray=(.9, 1.3), w=560).ya(.75)
    T_ = ("LAS PEGAS", "ANTES DE", "LANZAR")      # lo que van a decir del producto, dicho ya
    if OP == 1:
        e.uno("cae", 1.66, (0, 1))
        e.f(caj_(400, 520, 290, 3), 13).logo(CL, 482, 606, 126)
        for i, (x, y, w, h, s_, al, p_, a) in enumerate(((90, 320, 390, 130, "ES CARO", 62, (420, 505), -1), (540, 330, 450, 116, "NO LO NECESITO", 36, (640, 500), .3), (740, 580, 250, 116, "AHORA NO", 31, (705, 660), .55))):
            e.f(rec_(x, y, w, h, 34, i), 12, a, .05).txt(s_, x + w / 2, y + (h - al) / 2, al, 11, a, .05)
            if i < 2: e.p([D.L((p_[0] - 40, y + h + 2), p_, (p_[0] + 10, y + h + 2))], a, .05, gr=11)
        return e.tit(*T_, caja=(820, 1240)).ya(.3, .55)
    e.dos((1, 0), 1.66, z=1.3, sitio=(1.06, .43)).encoge(.84, 62, 340)
    for i, (s_, al, a) in enumerate((("ES CARO", 50, -1), ("¿PARA QUÉ?", 40, .3), ("AHORA NO", 43, .55))):
        y = 340 + 130 * i
        e.f(rec_(64, y, 340, 106, 30, i), 11, a, .05).txt(s_, 234, y + 53 - al / 2, al, 11 if al > 40 else 8, a, .05)
    e.p([D.L((214, 734), (234, 764), (262, 734))], .55, .05, gr=11)
    e.f(caj_(150, 790, 228, 3), 12).logo(CL, 214, 856, 100)
    return e.tit(*T_, caja=(1160, 1560), ray=(.9, 1.35), w=560).ya(.3, .55)


def monta():
    g = Guia(VIDEO, arregla, "feed")
    al_otro_lado(g)
    mu = g.mundo = Chat("feed")
    CL = g.B / "pantallas/logo-claude.png"
    c, toma, en, hk = g.c, g.toma, g.en, g.hk
    u = lambda t, a, d: max(0.0, min(1.0, (t - a) / d))
    import os
    FZ = dict(x.split(":") for x in os.environ.get("BOLI_ALT", "").split(",") if x)
    alt = lambda n: g.alt(n, 1) if hasattr(g, "alt") else int(FZ.get(n, FZ.get("todo", 0)))     # 0, el dibujo aprobado; 1, otro que cuenta lo mismo

    # ── las escenas: la red falsa, el mar de clientes, el hilo, el informe y los dos chats ──
    mu.fuera("mar1", "feed", 432, 853.33, 216)
    mu.fuera("mar2", "mar1", 432, 782.22, 180)
    for n, x, y in (("h", 4, 0), ("n", 8, 0), ("inf", 12, 0), ("d", 0, 5), ("q", 1, 5), ("ci", 8, 5)):
        mu.lado(n, "feed", x, y)

    GA = ""
    t_abre = 1.7 if GA else .62
    t_sube, t_lejos, t_mas, t_cara = c(6.02), c(7.42), c(8.16), c(8.8)
    t_mon, t_acer, t_com, t_izq = c(11.3), c(12.34), c(13.16), c(15.9)
    t_inf, t_caro, t_punto = c(17.92), c(18.96), c(20.06)
    t_timbre, t_otro, t_hilo, t_lanza = c(23.92), c(25.72), c(26.98), c(30.76)

    # ── él ──
    g.persona([1.0], fondo=lambda t: .56)
    z_g = {1: lambda: [(-1, 1.5, .03), (hk("si") - .04, 1.32, .03), (hk("Primero") - .06, 1.6, .02)], 2: lambda: [(-1, 1.5, .03), (1.44, 1.3, .03)], 3: lambda: [(-1, 1.34, .03), (1.5, 1.56, .02)],
           4: lambda: [(-1, 1.5, .03), (1.98, 1.3, .03)], 5: lambda: [(-1, 1.36, .03), (1.74, 1.56, .02), (3.66, 1.3, .03)]}[g.hook]()
    g.plano("p0", z_g, .03, sitio=(.6 if g.hook == 1 else .68, .46 if GA else .52), solo=g.tomas([0]))
    g.plano("p1", [(-1, 1.32, .04)], sitio=(.64 if g.hook == 4 else .78, .42), solo=[1])
    g.plano("p3", [(-1, 1.56, .012), (en("trabajo") - .08, 1.3, .02), (en("gastar") - .5, 1.5, .02)], sitio=(.76, .41), solo=[3])
    g.plano("p5", 1.3, .03, sitio=(.8, .43), solo=[5])
    g.plano("p6", 1.54, .02, sitio=(.17, .42), solo=[6])
    g.plano("p7", [(-1, 1.36, .03)], sitio=(.78, .42), solo=[7])
    g.plano("p8", [(-1, 1.4, .02)], sitio=(.45, .42), solo=[8])
    g.plano("p8b", [(-1, 1.16, .02), (en("clientes", 3) - .1, 1.26, .02)], sitio=(.53, .42), solo=[8])
    g.plano("p9", [(-1, 1.52, .02), (en("salir") - .1, 1.24, .03)], sitio=(.87, .42), solo=[9])
    g.plano("p10", [(-1, 1.56, .02)], sitio=(.22, .42), solo=[10])
    g.plano("p11", [(-1, 1.34, .03), (en("humana") - .1, 1.2, .03)], sitio=(.5, .5), solo=[11])
    corte_ = lambda de, a, t: g.pasos.append(Paso("corte", de, a, M.entre(t), 1e-5))

    # ══ 1 · el recuadro se abre y destapa el título; la línea va y viene por el logo ══
    T1 = toma(1)
    GN = None if GA else gancho(g, None, T1, CL)
    t_abre = GN["golpe"] if GN else t_abre
    if GA:
        # la cartera boca abajo suelta los billetes, y a Claude nadie le ha preguntado. Leído el título, la cámara cae con los billetes hasta él
        g.esc["negro"] = G.Lamina()
        en_, qg = "en:negro", (t_abre + .6, .01)
        ce = lambda q: np.vstack([q, q[:2]])
        base = [ce(M.redondeado(-116, -62, 232, 124, 14)), D.arco(0, 0, 40)] + T.recto(T.escribe("€", 0, -26, 52, semilla=4)[0], 0)

        def billete(i, x, y, gi, s_, esp=en_, q=qg, cae=None):
            mv = lambda t: gira(0, 0, gi + 4 * math.sin(t * 5 + 2 * i), x + 8 * math.sin(t * 4 + i), y + 14 * min(t, t_abre) + (cae(t) if cae else 0), s_)
            g.pinta(base, -1, .001, esp, q, 11, mov=mv, tapa=M.redondeado(-116, -62, 232, 124, 14))
        billete(0, 196, 520, -74, 1.0)
        billete(1, 400, 560, 80, 1.0)
        billete(4, 580, 510, 66, 1.0)
        cart = T.remuestrea(np.array([(110, 256), (640, 256), (672, 452), (78, 452), (110, 256)], float), 14)
        g.pinta([T.tiembla(cart, 2.2, 90, 6), T.tiembla(ce(M.redondeado(304, 392, 142, 92, 30)), 1.4, 80, 3), D.arco(375, 444, 11), *[D.L((x, 284), (x + 30, 284)) for x in range(146, 600, 58)]], -1, .001, en_, qg, 14, tapa=cart)
        g.pinta([T.tiembla(ce(M.redondeado(752, 262, 220, 176, 50)), 2, 90, 9), D.L((836, 440), (862, 470), (888, 440))], -1, .001, en_, qg, 13)
        g.pinta(T.recto(T.escribe("?", 862, 292, 112, semilla=5)[0], 862), -1, .001, en_, qg, 15)
        for i, x, y, gi in ((2, 170, 1330, 14), (3, 905, 1360, -11)):  # estos dos caen con la cámara, por los lados, y siguen de largo
            billete(i, x, y, gi, 1.1, "pantalla", (t_abre + 1.1, .01), lambda t, i=i: 1500 * max(0, t - t_abre - .2 - .06 * i) ** 1.7)
        g.pasos.append(Paso("cae", "negro", "p0", t_abre, .52))
        y0_, y1_ = g.titular_centro(("PERDIÓ 5.000 €", "POR NO", "PREGUNTAR"), t_abre + .6, caja=(745, 1185), esp=en_, quita=.01)
        g.raya(T.subrayado(230, y1_ + 2, 620, True), .1, t_abre - .3, en_, con=.02, nuevo=True, g=15, queda=qg)
        g.sin_sub = t_abre + .4
    elif not GN:
        cuad = g.arranque_reel(t_abre, dentro="p0", caja=(258, 1376), aire=40, luego=min(T1 - .3, 2.4))
        cuad.cierra = (T1 + 2, T1 + 2.01)
    k0 = Taller(g, "p0")
    lx, ly, LW = 96, 590, 196
    k0.pegatina(CL, M.redondeado(lx, ly, LW, LW, 46), (lx, ly, LW), 0)
    TIT = {1: ("PERDIÓ 5.000 €", "POR NO", "PREGUNTARLE", "ANTES A ESTA IA"), 2: ("TENGO EL GARAJE", "LLENO DE UN", "PRODUCTO QUE", "NADIE QUIERE"), 3: ("MIS AMIGOS DIJERON", "QUE LO COMPRARÍAN.", "NO LO COMPRÓ", "NINGUNO"), 4: ("LANCÉ MI PRODUCTO", "Y SOLO", "ME COMPRÓ", "MI PRIMO"), 5: ("GASTÉ 5.000 €", "EN UN PRODUCTO", "SIN PREGUNTAR", "A NADIE")}[g.hook]
    q0 = (M.entre(T1), .001)
    if not (GA or GN):
        g.titular([(TIT[0], 282, 104), (TIT[1], 1262, 98), (TIT[2], 1378, 98)], -1, .001, q0, "en:p0", recorte="cuadro")
    # la última línea, corrida a la derecha: a su izquierda Instagram pone la foto de quien lo republica
    s_, y_, h_ = TIT[3], 1494, 98
    if not (GA or GN):
        g.pinta(T.recto(T.escribe(s_, 572, y_, min(h_, 680 / (sum(T._S[k_][0] + .13 for k_ in s_) - .13)), semilla=47)[0], W / 2), -1, .001, "en:p0", q0, 9.5, crece=.35, recorte="cuadro")
    AL = lambda s, r=22: T.tiembla(T.marco(lx - r, ly - r, LW + 2 * r, LW + 2 * r, 62, 1, 12, "abajo-izq", s, 2.4), 1.4, 90, 4)
    destello = [D.L((lx + LW / 2 + a * 158, ly + LW / 2 + b * 158), (lx + LW / 2 + a * 206, ly + LW / 2 + b * 206)) for a, b in ((0, -1), (.72, -.72), (1, 0), (.72, .72), (0, 1), (-.62, -.8), (-.62, .8))]
    SU = T.subrayado(188 if ESPEJO else 252, 1622, 640, True)
    orla = {1: lambda: [(AL(6), 1.62, 2.04), (SU, hk("sacarlo"), hk("todavía") + .2), (None, hk("prueba"), 0)],
            2: lambda: [(AL(6), hk("saber"), hk("quién") + .1), (None, hk("comprar"), 0), (SU, hk("lanzar"), hk("producto"))],
            3: lambda: [(AL(6), 1.62, 2.02), (SU, hk("pegas") - .02, hk("van"))],
            4: lambda: [(AL(6), hk("IA") + .3, hk("forma") + .2), (None, hk("saber"), 0), (SU, hk("producto"), hk("va"))],
            5: lambda: [(AL(6), 1.62, 2.04), (None, hk("gusta"), 0), (SU, hk("clientes", 2), hk("ficticios") + .3)]}[g.hook]()
    if GA or GN:  # sin título abajo, solo el aro del logo
        orla = [(AL(6), t_abre + 1.0, t_abre + 1.4)]
    for q, a, b in orla:
        if q is None:
            g.pinta(destello, a, .2, "en:p0", q0, 10)
        else:
            g.raya(q, a, b, "en:p0", con=.02, nuevo=True, g=8.5, queda=q0, borra=(M.entre(T1) - .001, .001))
    corte_("p0", "p1", T1)

    # ══ 2 · «coge tu producto»: el gancho de la máquina de premios se lleva la botella, y la cámara sube con ella a la red falsa ══
    GX, BC, ks_ = 250, 850, .86
    baja = lambda t: 330 * suave(u(t, c(4.62), .42)) if t < c(5.3) else 330 - 900 * suave(u(t, c(5.42), .6))
    gan = lambda t: T.une(D.L((GX, -300), (GX, 150 + baja(t))), T.anillo(GX, 186 + baja(t), 34, 34, 1.0, -1.57, 3, 1.4))
    ab = lambda t: 104 - 34 * suave(u(t, c(5.08), .16))
    ga = lambda sg: (lambda t: np.array([(GX + sg * 26, 206 + baja(t)), (GX + sg * ab(t), 250 + baja(t)), (GX + sg * (ab(t) + 8), 316 + baja(t)), (GX + sg * (ab(t) - 34), 360 + baja(t))]))
    sale = lambda t: M.afin(1, 0, min(0, -900 * suave(u(t, c(5.42), .6))))
    g.raya(lambda t: M.aplica(sale(t), botella(GX, BC, ks_)), c(4.5), c(5.0), "en:p1", con=.12, g=9.5, borra=(t_sube + .4, .02))
    g.pinta([(lambda t, q=q: M.aplica(sale(t), q)) for q in detalle(GX, BC, ks_)], c(4.86), .2, "en:p1", (t_sube + .5, .01), 8)
    if alt("gancho"):        # un imán de herradura, en vez de la pinza
        gan = lambda t: D.L((GX, -300), (GX, 196 + baja(t)))
        im = np.vstack([D.arco(0, 0, 96, 96, 180, 360), D.L((96, 0), (96, 92), (50, 92), (50, 0)), D.arco(0, 0, 50, 50, 360, 180), D.L((-50, 0), (-50, 92), (-96, 92), (-96, 0))])
        ga = lambda sg: (lambda t: (im if sg > 0 else D.L((-96, 60), (-50, 60))) + [GX, 292 + baja(t)])
    g.pinta([gan, ga(-1), ga(1)], c(4.6), .1, "en:p1", (t_sube + .5, .01), 11)
    mu.salta(t_sube - .02, "feed")
    g.pasos.append(Paso("sube", "p1", "hondo", t_sube, .52))
    mu.pon("feed", [(-9, "r0"), (t_sube + .6, "r1"), (t_sube + .8, "r2"), (t_sube + 1.0, "r3")], desde=t_sube - .1, hasta=t_mas + .02, funde=.004)
    g.raya(T.tiembla(T.marco(38, 392, 1000, 724, 50, 1, 8, "arriba-izq", 11, 2.6), 1.4, 90, 5), en("social") - .1, en("falsa") + .1, "feed", con=.16, g=9.5, borra=(t_lejos, .16))

    # ══ 3 · se aleja dos veces: aquella publicación era un punto entre miles. Uno de ellos es él, y por ahí se entra ══
    for n, q, a in (("mar1", "mar1", t_lejos - .02), ("mar2", "mar2", t_mas - .02)):
        mu.pon(n, [(-9, q)], desde=a, hasta=t_cara + .7, funde=.02)
        mu.h.insert(0, mu.h.pop())
    mu.va(t_lejos, "mar1", .56)
    mu.va(t_mas, "mar2", .54)
    UC, ur = (540, 860), 118
    g.raya(T.anillo(*UC, ur + 8, ur + 8, 1.12, -1.2, 12, 2.2), t_mas + .32, t_cara - .02, "fuera:uno", con=.02, nuevo=True, g=11, hasta=t_cara + .34, recoge=.12)
    g.en_forma("uno", D.arco(*UC, ur), UC, ur, 400, [("entrar", t_cara, .54)], c(9.2), dy=8, dentro="p3", pega=mu.e["mar2"], abre=(t_mas + .3, t_mas + .5), tarda=1.5, vivo=0)

    # ══ 4 · edad, trabajo y forma de gastar: una tarta, una llave inglesa y un monedero, y en cada cosa cambia el plano ══
    ex, ey = 214, 640
    e1, e2, e3 = en("edad") - .16, en("trabajo") - .1, en("gastar") - .52
    tar_ = D.L((ex - 130, ey + 140), (ex - 130, ey), (ex + 130, ey - 4), (ex + 130, ey + 140), (ex - 130, ey + 140))
    otra_edad = alt("edad")  # un globo de cumpleaños con su cuerda, en vez de la tarta
    if otra_edad: tar_ = np.vstack([D.arco(ex, ey - 60, 104, 128, 90, 450), D.L((ex, ey + 68), (ex - 22, ey + 98), (ex + 22, ey + 98), (ex, ey + 68))])
    g.raya(T.tiembla(T.remuestrea(tar_, 12), 1.8, 90, 13), e1 - .04, e1 + .26, "en:p3", con=.02, nuevo=True, g=9.5, borra=(e2 - .04, .06))
    vel = [D.L((ex + d, ey - 4), (ex + d, ey - 74)) for d in (-80, -28, 28, 80)]
    lla = [(lambda t, d=d: D.C((ex + d, ey - 86), (ex + d - 16, ey - 108), (ex + d + 5 * math.sin(t * 21 + d), ey - 140), (ex + d + 16, ey - 108), (ex + d, ey - 86))) for d in (-80, -28, 28, 80)]
    g.pinta([D.arco(ex, ey - 60, 72, 94, 200, 262), lambda t: D.C((ex, ey + 98), (ex + 30 * math.sin(t * 7), ey + 130), (ex - 30 * math.sin(t * 7), ey + 170), (ex + 8 * math.sin(t * 7), ey + 214))] if otra_edad else [*vel, *lla, D.C((ex - 130, ey + 52), (ex - 90, ey + 86), (ex - 44, ey + 50), (ex, ey + 84), (ex + 44, ey + 50), (ex + 90, ey + 84), (ex + 130, ey + 50))], e1 + .14, .24, "en:p3", (e2 - .04, .06), 8.5)
    mrt = np.array([(-22, 190), (-24, -30), (-86, -80), (-78, -180), (-40, -196), (-42, -124), (0, -100), (42, -124), (40, -196), (78, -180), (86, -80), (24, -30), (22, 190), (-22, 190)], float)
    if alt("trabajo"):       # un martillo, en vez de la llave
        mrt = np.array([(-20, 190), (-20, -76), (-104, -70), (-120, -104), (-104, -160), (-20, -152), (70, -160), (120, -110), (70, -84), (20, -76), (20, 190), (-20, 190)], float)
    g.raya(lambda t: M.aplica(gira(0, 0, 24 + 16 * math.sin((t - e2) * 9), ex, ey, 1.05), T.tiembla(T.remuestrea(mrt, 12), 1.6, 80, 14)), e2, e2 + .34, "en:p3", con=.1, g=9.5, borra=(e3 - .02, .06))
    MB = np.array([(-150, 10), (-118, -96), (118, -100), (150, 10), (132, 130), (-132, 132), (-150, 10)], float) + [ex + 16, ey + 40]
    g.raya(T.tiembla(np.vstack([T.remuestrea(MB, 12), T.remuestrea(np.array([(ex - 134, ey + 50), (ex + 166, ey + 48)], float), 12)]), 1.6, 80, 15), e3, e3 + .3, "fuera:mon", con=.1, g=9.5, queda=(t_mon + .34, .04), borra=(t_mon + .34, .04))
    billetes = alt("monedas")     # del monedero saltan billetes
    for i in range(3):
        t0 = e3 + .22 + .13 * i
        g.pinta([M.redondeado(-52, -29, 104, 58, 8), D.arco(0, 0, 15)] if billetes else [D.arco(0, 0, 34), D.arco(0, 0, 20, None, 60, 300)], t0, .02, "fuera:mon", (t_mon + .3, .05), 8, mov=lambda t, t0=t0, i=i: gira(0, 0, 60 * (t - t0), ex - 50 + 66 * i, ey - 74 - 170 * math.sin(math.pi * min(1, (t - t0) / .7)) + 10 * i))
    mu.salta(c(10.6), "h")
    g.portal("mon", "p3", "hondo", (ex - 44, ey - 72, 120, 213.33), [("entrar", t_mon, .58)], lambda p: T.remuestrea(MB, 12), R0=(ex - 140, ey - 70, 312, 554.7), abre=(t_mon - .14, t_mon + .02), tarda=1.5, viaja=True)

    # ══ 5 · todos opinan: el hilo se llena, y la cámara se acerca al producto ══
    th = [t_mon + .3, t_mon + .52, t_mon + .72, t_mon + .92]
    mu.pon("h", [(-9, "h0"), *[(t, f"h{i + 1}") for i, t in enumerate(th)], (t_com + .52, "k1")], desde=c(10.6), hasta=toma(6), funde=.004)
    mu.va(t_acer, mu.vista("h", 540, 1175, 1.1, en=(540, 1175)), .5)
    g.raya(T.anillo(540, 470, 330, 214, 1.1, -1.0, 16, 3), en("sobre") + .02, en("producto", 3) + .2, "h", con=.12, g=9.5, borra=(t_com, .1))

    # ══ 6 · unos la compran, otros la ven cara, otros no la necesitan ══
    SV = .47
    caja_ = lambda x0: (x0, 290, W * SV, H * SV)
    abre_ = lambda x0: (lambda p: M.redondeado(x0 + 14 * (1 - p), 290 + 110 * (1 - p), W * SV - 28 * (1 - p), H * SV - (H * SV - 330) * (1 - p), 34 * (1 - p) + 2))
    v5 = g.portal("v5", "p5", "hondo", caja_(40), [("salir", t_com, .54)], abre_(40), cierra=(toma(6) - .01, toma(6)), viaja=True)
    g.raya(enmarca(v5, 1, 5, 2.0, 0, 9, 9, 40, "arriba-izq"), t_com + .3, t_com + .7, "fuera:v5", con=.12, g=8.5, queda=(toma(6) - .02, .01), borra=(toma(6) - .02, .01))
    mu.salta(t_com + .54, "h")
    COR = np.array([(0, 78), (-92, -8), (-84, -74), (-40, -90), (0, -44), (40, -90), (84, -74), (92, -8), (0, 78)], float)
    COR_ = T.curva(COR)
    if alt("compra"):        # un carrito, en vez del corazón
        COR_ = np.vstack([D.L((-112, -78), (-76, -78), (-46, 34), (62, 34), (88, -48), (-66, -48)), D.L((-46, 34), (-34, 60)), D.arco(-34, 74, 14), D.L((48, 60), (48, 60)), D.arco(48, 74, 14)])
    late = lambda t: 1 + .1 * abs(math.sin((t - c(13.9)) * 9))
    g.raya(lambda t: M.aplica(gira(0, 0, -8, 262, 850, late(t)), COR_), en("comprarán") - .12, en("comprarán") + .22, "en:p5", con=.1, g=10.5, borra=(toma(6) - .02, .01))
    corte_("p5", "p6", toma(6))
    mu.salta(toma(6) + .01, "n")
    mu.pon("n", [(-9, "k2"), (t_izq + .02, "k3")], desde=toma(6), hasta=toma(7) + .05, funde=.004)
    tv = en("caro") - .5
    v6 = quieto(g.portal("v6", "p6", "hondo", (582, 290, W * .4, H * .4), [("entrar", 900, .5)], (lambda p: M.redondeado(594 - 12 * p, 384 - 94 * p, W * .4 - 24 * (1 - p), H * .4 - (H * .4 - 282) * (1 - p), 34 * (1 - p) + 2)), abre=(tv, tv + .18), cierra=(t_izq + .6, t_izq + .61), viaja=True))
    g.raya(enmarca(v6, 1, 6, 2.0, 0, 9, 9, 40, "derecha"), tv - .04, tv + .36, "fuera:v6", con=.02, nuevo=True, g=8.5, queda=(t_izq + .02, .1), borra=(t_izq + .02, .1))
    g.raya(sobre(g, v6, T.subrayado(606, 618, 190, True) if alt("caro") else T.anillo(582 + .4 * 228 + (12 if ESPEJO else 0), 290 + .4 * 566, 88 if ESPEJO else 80, 32 if ESPEJO else 30, 1.2, -.6, 17, 2.0)), en("caro") - .04, en("caro") + .26, "en:p6", con=.1, g=8.5, borra=(t_izq + .02, .1))
    g.pasos.append(Paso("izq", "p6", "hondo", t_izq, .5))
    tb = t_izq + .24
    g.raya(T.tiembla(D.L((110, 1064), (970, 1058)), 1.6, 90, 18), tb - .1, tb + .1, "n", con=.12, g=11, queda=(toma(7) - .01, .01), borra=(toma(7) - .02, .01))
    for i in range(3):
        x = 240 + 300 * i
        cae = lambda t, i=i: M.afin(1, 0, -36 * max(0, 1 - (t - tb - .1 * i) / .16) ** 2)
        g.pinta([botella(x, 862, .84, 20 + i), *detalle(x, 862, .84)], tb + .02 + .1 * i, .16, "n", (toma(7) - .01, .01), 9.5, mov=cae)

    # ══ 7 · el informe: lo escupe una impresora, la cámara entra, y cada punto es un cliente ══
    corte_("hondo", "p7", toma(7))
    PX, PY = 60, 360
    imp = T.une(T.marco(PX, PY, 380, 190, 34, 1, 4, "abajo-izq", 21, 2.2), D.L((PX + 40, PY + 150), (PX + 340, PY + 146)))
    otra_imp = alt("impresora")   # sale de un sobre, en vez de la impresora
    if otra_imp: imp = T.une(T.marco(PX, PY, 380, 200, 12, 1, 4, "abajo-izq", 21, 2.2), D.L((PX + 6, PY + 196), (PX + 190, PY + 92), (PX + 374, PY + 196)))
    ti = lambda t: M.afin(1, 3 * math.sin(t * 47) * (c(17.2) < t < c(17.8)), 2 * math.sin(t * 61) * (c(17.2) < t < c(17.8)))
    g.raya(lambda t: M.aplica(ti(t), imp), c(16.74), c(17.16), "fuera:hoja", con=.02, nuevo=True, g=9.5, queda=(t_inf + .4, .02), borra=(t_inf + .4, .02))
    g.pinta([D.L((PX + 2, PY), (PX + 190, PY - 110), (PX + 378, PY)), D.arco(PX + 190, PY + 44, 24)] if otra_imp else [D.arco(PX + 60, PY + 60, 14), D.L((PX + 110, PY + 60), (PX + 220, PY + 58)), D.L((PX + 60, PY - 4), (PX + 84, PY - 70), (PX + 300, PY - 72), (PX + 322, PY - 4))], c(17.0), .16, "fuera:hoja", (t_inf + .4, .02), 8.5)
    mu.salta(toma(7) + .02, "inf")
    mu.pon("inf", [(-9, "inf")], desde=toma(7), hasta=t_punto + .7, funde=.004)
    hj = (PX + 56, PY + 150, 268, 268 * 16 / 9)
    g.portal("hoja", "p7", "hondo", hj, [("entrar", t_inf, .58)], lambda p: M.redondeado(hj[0], hj[1], hj[2], hj[3], 10), abre=(c(17.24), c(17.24) + .34), tarda=1.0, viaja=True)
    mu.va(t_caro, mu.vista("inf", 490, 790, 1.2, en=(540, 780)), .54)
    g.raya(T.tiembla(T.marco(60, 632, 920, 336, 40, 1, 8, "arriba-izq", 24, 3), 1.6, 90, 6), t_caro + .1, t_caro + .74, "inf", con=.12, g=10, borra=(t_punto, .1))

    # ══ 8 · sale por uno de los puntos: él, muy cerca; y el telefonillo, con un botón por cliente ══
    V7 = mu.vista("inf", 490, 790, 1.2, en=(540, 780))
    pt_ = M.aplica(V7 @ np.linalg.inv(mu.e["inf"]), np.array([[84 + 76 * 6 + 22., 430 + 54 * 6 + 22.]]))[0]
    g.en_forma("punto", D.arco(*pt_, 30), tuple(pt_), 30, 120, [("entrar", t_punto, .52)], c(20.6), dy=4, dentro="p8", pega=V7, abre=(t_punto - .12, t_punto), tarda=1.6, vivo=0)
    bu = en("bueno") - .08
    chispas = alt("bueno")   # estrellas a los lados, en vez de rayas
    est_ = lambda x, y, q: np.array([(x + q * (1 if k % 2 == 0 else .42) * math.sin(math.pi * k / 5), y - q * (1 if k % 2 == 0 else .42) * math.cos(math.pi * k / 5)) for k in range(11)])
    for sg in (-1, 1):
        g.pinta([est_(540 + sg * 420, 560, 52), est_(540 + sg * 436, 760, 34)] if chispas else [D.L((540 + sg * 400, 700 + d), (540 + sg * (470 + 10 * (d == 0)), 700 + d * 1.5)) for d in (-130, 0, 130)], bu + (sg > 0) * .06, .12, "en:p8", (en("puedes") - .02, .06), 13)
    g.raya(T.subrayado(270, 1290, 540, True), c(20.62), en("bueno") + .1, "en:p8", con=.02, nuevo=True, g=11, borra=(en("puedes") - .04, .08))
    t_tel = en("puedes") - .02
    corte_("p8", "p8b", t_tel)
    # el dispensador de turnos: «uno por uno», un número cada vez; y por el cuarto se entra
    BX, BY = 800, 470
    q8 = (t_timbre + .4, .03)
    otro_tur = alt("turnos")      # un taco de pared, cuadrado y colgado de su clavo, en vez del dispensador redondo
    if otro_tur:
        g.raya(T.tiembla(T.marco(BX - 130, BY - 70, 292, 240, 26, 1, 6, "abajo-izq", 25, 2.4), 1.5, 90, 25), t_tel + .02, t_tel + .4, "fuera:bot", con=.12, g=9.5, queda=q8, borra=q8)
        g.pinta([D.L((BX - 60, BY - 70), (BX + 16, BY - 150), (BX + 92, BY - 70)), D.arco(BX + 16, BY - 152, 12), D.L((BX - 80, BY + 10), (BX + 112, BY + 8)), D.L((BX - 80, BY + 56), (BX + 60, BY + 54))], t_tel + .3, .18, "fuera:bot", q8, 8.5)
    else:
        g.raya(T.tiembla(np.vstack([D.arco(BX, BY, 150, 150, 65, 385), D.L((BX + 136, BY + 63), (BX + 128, BY + 170)), D.L((BX + 128, BY + 170), (BX - 96, BY + 170)), D.L((BX - 96, BY + 170), (BX - 92, BY + 110))]), 1.5, 90, 25), t_tel + .02, t_tel + .4, "fuera:bot", con=.12, g=9.5, queda=q8, borra=q8)
        g.pinta([D.arco(BX, BY, 46), D.arco(BX, BY, 100, None, 200, 330), D.L((BX - 74, BY + 142), (BX + 106, BY + 142))], t_tel + .3, .18, "fuera:bot", q8, 8.5)
    TK = np.array([(-78, 0), (78, 0), (78, 176), (52, 164), (26, 178), (0, 164), (-26, 178), (-52, 164), (-78, 176), (-78, 0)], float)
    ts = [en("uno", 2) - .06, en("uno", 3) - .06, en("clientes", 3) - .3, c(23.5)]
    for i, t0 in enumerate(ts):
        ult = i == 3
        t1 = ts[i + 1] if not ult else 1e9
        mv = lambda t, t0=t0, t1=t1: M.afin(1, BX + 16 + 60 * suave(max(0, min(1, (t - t1 + .02) / .22))), BY + 146 + 30 * suave(max(0, min(1, (t - t0) / .2))) + 170 * max(0, min(1, (t - t1 + .02) / .22)) ** 2) @ gira(0, 0, 26 * max(0, min(1, (t - t1 + .02) / .22)))
        g.pinta([TK, *T.escribe(str(i + 1), 0, 34, 96)[0]], t0 + .1 * (i > 0), .1, "fuera:bot", q8 if ult else (t1 + .02, .06), 9.5, mov=mv)
    bx, by = BX + 16, BY + 146 + 118
    mu.salta(c(23), "d")
    g.portal("bot", "p8b", "hondo", (bx - 38, by - 68, 76, 135), [("entrar", t_timbre, .6)], lambda p: TK + [BX + 16, BY + 176], R0=(bx - 90, by - 160, 180, 320), abre=(t_timbre - .04, t_timbre + .12), tarda=1.5, viaja=True)

    # ══ 9 · por qué la compraste; y de lado, por qué no ══
    mu.pon("d", [(-9, "d0"), (t_timbre + .44, "d1"), (en("compraron") - .1, "d2")], desde=c(23), hasta=t_otro + .6, funde=.004)
    mu.pon("q", [(-9, "q0"), (t_otro + .3, "q1"), (en("compraron", 2) - .2, "q2"), (en("compraron", 2) + .1, "q3")], desde=t_otro - .1, hasta=t_hilo + 1.0, funde=.004)
    g.raya(T.tiembla(T.marco(42, 664, 676, 188, 50, 1, 7, "abajo-izq", 26, 2.2), 1.4, 90, 6), en("compraron") + .02, en("compraron") + .42, "d", con=.12, g=9, borra=(t_otro, .1))
    mu.va(t_otro, "q", .5, M.curva_paso)
    g.raya(T.tiembla(T.marco(42, 664, 676, 188, 50, 1, 7, "abajo-izq", 27, 2.2), 1.4, 90, 6), en("compraron", 2) + .14, en("compraron", 2) + .5, "q", con=.14, g=9, borra=(t_hilo, .1))

    # ══ 10 · el chat se encoge a la botella; cada objeción es un agujero por el que se le va el agua ══
    CX, CY, ck = 226, 660, 1.1
    BOT = botella(CX, CY, ck, 28)
    g.portal("bol", "p9", "hondo", (CX - 144, CY - 256, 288, 512), [("salir", t_hilo, .56)], lambda p: BOT, cierra=(en("objeciones") - .1, en("objeciones") + .08), viaja=True)
    vuela_ = lambda t: M.afin(1, 5 * math.sin(t * 50) * u(t, c(30.2), .2), -1900 * u(t, t_lanza - .02, .5) ** 2)
    g.raya(lambda t: M.aplica(vuela_(t), BOT), t_hilo + .26, t_hilo + .74, "en:p9", con=.12, g=9.5, queda=(t_lanza + .26, .02), borra=(t_hilo + .75, .001))
    ho = en("objeciones")
    g.pinta(detalle(CX, CY, ck), ho + .02, .2, "en:p9", (t_lanza + .26, .02), 8, mov=vuela_)
    PA = []
    tapa_t = en("antes") - .06
    for i, (x, y, r, sg, a) in enumerate(((CX + 34, CY - 40, 22, 1, ho + .06), (CX - 26, CY + 62, 24, -1, ho + .34), (CX + 30, CY + 152, 20, 1, en("salir") - .04))):
        # el chorro: sale por el agujero y cae
        cho = lambda t, x=x, y=y, sg=sg, a=a, i=i: D.C((x, y), (x + sg * (44 + 6 * math.sin(t * 17 + i)), y - 26), (x + sg * (70 + 5 * math.sin(t * 23)), y + 60), (x + sg * (76 + 8 * math.sin(t * 19 + i)), y + 60 + (1040 - y - 60) * suave(u(t, a, .3))))
        fin_ = tapa_t + .1 * i + .12
        g.raya(lambda t, cho=cho, x=x, y=y, r=r: np.vstack([D.arco(x, y, r, r * .9), T.remuestrea(cho(t), 14)]), a, a + .3, "en:p9", con=.02 if i == 0 else .1, nuevo=i == 0, g=8.5, queda=(fin_, .08), borra=(fin_, .08))
        g.pinta([lambda t, cho=cho: cho(t) + [0, 26]], a + .2, .14, "en:p9", (fin_, .08), 7)
        # y el parche que lo tapa
        TI = M.aplica(gira(0, 0, 40 - 80 * (i % 2), x, y), T.marco(-58, -21, 116, 42, 20, 1, 2, "arriba-izq", 50 + i, 1.2))
        PA.append((TI, [M.aplica(gira(0, 0, 40 - 80 * (i % 2), x, y), np.array([(d, -20), (d, 20)], float)) for d in (-20, 20)]))
    if alt("parches"):       # un corcho en cada agujero, en vez de tiritas
        PA = [(D.arco(x, y, r, r), [D.L((x - r * .6, y - r * .5), (x + r * .6, y + r * .5)), D.L((x - r * .6, y + r * .5), (x + r * .6, y - r * .5))]) for x, y, r in ((CX + 34, CY - 40, 34), (CX - 26, CY + 62, 36), (CX + 30, CY + 152, 32))]
    for i, (TI, li) in enumerate(PA):
        a = tapa_t + .13 * i
        g.pinta([TI], a, .02, "en:p9", (t_lanza + .26, .02), 8, mov=vuela_, tapa=TI)
        g.raya(lambda t, TI=TI: M.aplica(vuela_(t), TI), a, a + .12, "en:p9", con=.06, g=8.5, borra=(t_lanza + .1, .02))
        g.pinta(li, a + .1, .06, "en:p9", (t_lanza + .26, .02), 8, mov=vuela_)
    g.pinta([lambda t: D.arco(CX, 1052, 40 + 130 * suave(u(t, ho + .4, 1.4)), 10 + 14 * suave(u(t, ho + .4, 1.4)))], ho + .4, .1, "en:p9", (tapa_t + .3, .2), 8)
    # el despegue: dos llamas por debajo, y la cámara sube con ella hasta la balda de la tienda
    by_ = CY + 230 * ck
    fu = lambda x, i: (lambda t: M.aplica(vuela_(t), np.array([(x - 30, by_ + 8), (x - 22 + 6 * math.sin(t * 40 + i), by_ + 70), (x + 5 * math.sin(t * 52 + i), by_ + 130 + 40 * abs(math.sin(t * 31 + i))), (x + 22, by_ + 70), (x + 30, by_ + 8)])))
    if alt("despegue"):      # un muelle que la lanza, en vez de llamas
        fu = lambda x, i: (lambda t: np.array([(x + (30 if k % 2 else -30) * (1 if 0 < k < 6 else 0), by_ + 8 + k * (26 + 10 * suave(u(t, t_lanza - .02, .2)) - 6 * u(t, c(30.3), .2) * (t < t_lanza - .02))) for k in range(7)], float))
    for i, x in enumerate((CX - 42, CX + 42)):
        g.raya(fu(x, i), c(30.22) + .14 * i, c(30.42) + .14 * i, "en:p9", con=.1, g=10, queda=(t_lanza + .26, .02), borra=(t_lanza + .1, .1))
    mu.salta(t_lanza - .02, "ci")
    g.pasos.append(Paso("sube", "p9", "hondo", t_lanza, .5))
    mu.pon("ci", [(-9, "cielo")], desde=t_lanza - .1, hasta=toma(10) + .02, funde=.004)
    lle = lambda t: M.afin(1, 0, 1000 * (1 - u(t, t_lanza + .1, .42)) ** 2)
    g.raya(T.tiembla(D.L((60, 1080), (1020, 1072)), 1.6, 90, 29), t_lanza + .1, t_lanza + .36, "ci", con=.12, g=11, queda=(toma(10), .01), borra=(toma(10) - .02, .01))
    g.pinta([botella(540, 766, 1.34, 51), *detalle(540, 766, 1.34)], t_lanza + .08, .01, "ci", (toma(10), .01), 12, mov=lle)
    taza = [T.marco(110, 890, 180, 184, 30, 1, 3, "arriba-izq", 53, 1.6), D.C((290, 930), (356, 930), (356, 1030), (290, 1030))]
    vaso = [D.L((800, 860), (826, 1074), (954, 1074), (980, 860), (800, 860)), D.L((880, 860), (920, 760), (970, 748))]
    if alt("balda"):         # una maceta y un reloj de mesa, en vez de la taza y el vaso
        taza = [D.L((130, 960), (152, 1074), (270, 1074), (292, 960), (130, 960)), D.C((211, 960), (206, 900), (170, 870), (130, 872)), D.C((211, 930), (220, 870), (262, 846), (300, 850)), D.C((130, 872), (150, 912), (180, 920), (208, 920))]
        vaso = [D.arco(880, 970, 96), D.L((880, 970), (880, 912)), D.L((880, 970), (924, 990)), D.L((820, 1046), (800, 1074)), D.L((940, 1046), (960, 1074))]
    g.pinta(taza, t_lanza + .16, .2, "ci", (toma(10), .01), 9)
    g.pinta(vaso, t_lanza + .24, .2, "ci", (toma(10), .01), 9)

    # ══ 11 · sí o no: un poste con dos flechas que no se decide ══
    corte_("hondo", "p10", toma(10))
    QX = 790
    g.raya(T.tiembla(D.L((QX + 4, 1090), (QX, 340)), 1.4, 90, 31), toma(10) + .04, toma(10) + .26, "en:p10", con=.1, g=12, queda=(toma(11) - .01, .01), borra=(toma(11) - .02, .01))
    fle = lambda sg: np.array([(-150, -62), (110, -62), (176, 0), (110, 62), (-150, 62), (-150, -62)], float) * [sg, 1]
    if alt("poste"):         # dos carteles colgados, en vez de flechas
        fle = lambda sg: M.redondeado(-140, -76, 280, 152, 40)
    for sg, y, a, w in ((1, 470, en("sentido") - .16, 1.0), (-1, 690, en("sentido") + .1, -1.0)):
        ro = lambda t, y=y, a=a, w=w: gira(0, 0, w * (4 + 10 * math.exp(-2.4 * max(0, t - a)) * math.cos((t - a) * 11)), QX, y)
        g.pinta([T.tiembla(T.remuestrea(fle(sg), 12), 1.6, 80, 32)], a, .24, "en:p10", (toma(11) - .01, .01), 9.5, mov=ro, tapa=fle(sg))
    t_no = c(32.94)
    g.raya(D.L((QX - 60, 474), (QX - 20, 506), (QX + 50, 430)), c(32.2), c(32.46), "en:p10", con=.1, g=13, borra=(toma(11) - .02, .01), queda=(toma(11) - .01, .01))
    g.raya(T.une(D.L((QX - 40, 648), (QX + 40, 730)), D.L((QX + 40, 650), (QX - 40, 732))), t_no - .06, t_no + .14, "en:p10", con=.1, g=13, borra=(toma(11) - .02, .01), queda=(toma(11) - .01, .01))

    # ══ 12 · aprender más: un libro del que sale la chispa; humana, sencilla y segura; y se cierra el recuadro ══
    corte_("p10", "p11", toma(11))
    cierra = g.dura - .52
    y0c, h0c = 420, 1026
    if (GA or GN): g.esc["cierre"] = M.Lisa()
    fin = g.portal("final", "cierre" if (GA or GN) else "negro", "p11", (0, 0, W, H), [("salir", cierra, .52, M.al_reves(curva_recorte))], cuadro_reel(y0c, h0c), radio=44, pose=lambda p: M.afin(.965 + .035 * p, W / 2 * .035 * (1 - p), 100 * (1 - p)), borroso=True)
    ta, tq = en("aprender") - .14, en("humana") - .16
    LX, LY = 210, 470
    lib = np.vstack([D.C((LX, LY - 60), (LX - 60, LY - 92), (LX - 134, LY - 74)), D.L((LX - 134, LY - 74), (LX - 134, LY + 72)), D.C((LX - 134, LY + 72), (LX - 60, LY + 54), (LX, LY + 86)), D.C((LX, LY + 86), (LX + 60, LY + 54), (LX + 134, LY + 72)), D.L((LX + 134, LY + 72), (LX + 134, LY - 74)), D.C((LX + 134, LY - 74), (LX + 60, LY - 92), (LX, LY - 60)), D.L((LX, LY - 60), (LX, LY + 86))])
    if alt("aprender"):      # una pizarra con su caballete, en vez del libro
        lib = np.vstack([D.L((LX - 134, LY - 84), (LX + 134, LY - 88), (LX + 132, LY + 60), (LX - 132, LY + 62), (LX - 134, LY - 84)), D.L((LX - 134, LY - 84), (LX - 132, LY + 62), (LX - 60, LY + 62), (LX - 96, LY + 130), (LX - 60, LY + 62), (LX + 60, LY + 61), (LX + 96, LY + 130))])
    g.raya(T.tiembla(T.remuestrea(lib, 10), 1.6, 80, 33), ta, ta + .42, "fuera:final", con=.12, g=9.5, queda=(tq, .1), borra=(tq, .1))
    g.pinta(D.pon("claude", 0, 0, 110), ta + .4, .16, "fuera:final", (tq, .1), 8, mov=lambda t: gira(0, 0, 40 * (t - ta), LX, LY - 170 + 14 * math.sin(t * 5)))
    q_ = (cierra - .02, .14)
    mano = np.array([(-46, 96), (-60, 20), (-96, -16), (-84, -36), (-50, -12), (-52, -84), (-32, -88), (-22, -24), (-16, -104), (6, -106), (10, -26), (26, -94), (46, -88), (38, -14), (60, -54), (76, -44), (56, 30), (42, 96), (-46, 96)], float)
    g.raya(lambda t: M.aplica(gira(0, 90, 13 * math.sin((t - tq) * 11)), T.tiembla(T.remuestrea(mano, 9), 1.2, 60, 34)) + [200, 330], tq + .04, tq + .4, "fuera:final", con=.1, g=9.5, queda=q_)
    pu = lambda t: 22 * (en("sencilla") + .22 < t < en("sencilla") + .38)
    g.raya(T.anillo(540, 350, 74, 74, 1.06, -1.2, 36, 1.8), en("sencilla") - .1, en("sencilla") + .16, "fuera:final", con=.1, g=9.5, queda=q_)
    g.pinta([lambda t: D.arco(540, 350, 48 - .7 * pu(t))], en("sencilla") + .1, .1, "fuera:final", q_, 9.5)
    arcc = lambda t: D.arco(880, 306 - 24 * (1 - suave(u(t, en("segura") + .16, .12))), 48, 66, 180, 360)
    g.raya(T.tiembla(T.remuestrea(np.array([(806, 306), (954, 304), (956, 420), (806, 422), (806, 306)], float), 10), 1.4, 70, 35), en("segura") - .08, en("segura") + .16, "fuera:final", con=.1, g=9.5, queda=q_)
    g.pinta([arcc, D.arco(880, 352, 12), D.L((880, 364), (880, 388))], en("segura") + .02, .1, "fuera:final", q_, 9.5)
    g.raya(enmarca(fin, 2, 1, 3.4, 17, 6, 17, 44, "derecha", Z.MARCO), en("sígueme") - .2, cierra + .04, "fuera:final", con=.1, hasta=g.dura - .3, recoge=.26)

    s0 = list(g.S)
    k0.viste()
    g.S = s0
    v = g.video(GN.get("empieza", "negro") if GN else "negro", sitios={**({"negro": (0, -1), "p0": (0, 0)} if GA else {}), "hondo": (1, 0), "p1": (1, 1), "p6": (2, 0), "p9": (1, 1), **(GN.get("sitios", {}) if GN else {})})
    v.ga = GN
    g.linea = v.lin
    v.orla = [a for _, a, _ in orla]
    v.tiempos = dict(abre=t_abre, t1=T1, sube=t_sube, lejos=t_lejos, mas=t_mas, cara=t_cara, mon=t_mon, acer=t_acer, com=t_com, izq=t_izq, inf=t_inf, caro=t_caro, punto=t_punto, tel=t_tel, timbre=t_timbre, otro=t_otro, hilo=t_hilo, lanza=t_lanza, cierra=cierra)
    return v


def sonido(v):
    g, T_ = v.g, v.tiempos
    c, en, toma = g.c, g.en, g.toma
    corte = lambda t: S("corte", t, golpe(.2, 170, 70, .35), -18, "cima")
    llega = lambda t: [pop(t, 4, -18, 1.0), pop(t + .09, 4, -20, 1.32)]
    motor_ = lambda t, d, a, b: S("motor", t, soplo(d, a, b, loma((.3, 1, .4)), ancho=.35, semilla=61), -23)
    L = [paso(v, tipo, T_[n], T_[n] + d) for n, tipo, d in (
        ("abre", *(v.ga["paso"] if v.ga else ("abre", .46))), ("sube", "sube", .52), ("lejos", "fuera", .56), ("mas", "remolino", .54), ("cara", "salto", .54), ("mon", "dentro", .58), ("acer", "fino", .5),
        ("com", "recoge", .54), ("izq", "lado-izq", .5), ("inf", "hoja-metal", .58), ("caro", "grave", .54), ("punto", "camara", .52), ("timbre", "puerta", .6), ("otro", "lado", .5), ("hilo", "agua", .56), ("cierra", "cierra", .52))]
    if v.ga: L += [pop(t, 5 + i, -17, 1) for i, t in enumerate(v.ga.get("pops", ()))] + [raya(t, 9, .4) for t in v.ga["orla"]]
    L += [raya(.04, 9, .5), *[raya(a, 7 + i, .4) for i, a in enumerate(v.orla)], corte(toma(1)),
          # la máquina de premios: baja, coge y se la lleva
          raya(c(4.5), 9, .48), motor_(c(4.62), .42, 500, 900), S("pinza", c(5.1), golpe(.1, 900, 380, .5), -18), motor_(c(5.42), .6, 700, 1700),
          raya(en("social") - .1, 9, .5), *[pop(T_["sube"] + t, 3 + i, -20, 1 + .1 * i) for i, t in enumerate((.6, .8, 1.0))], *[tic(T_["mas"] + .1 + .06 * i, -23, .9 + .05 * i) for i in range(6)], raya(T_["mas"] + .32, 6, .3),
          # tarta, llave y monedero
          raya(en("edad") - .2, 7, .3), *[S("mecha", en("edad") + .04 + .06 * i, soplo(.09, 3200, 5200, loma((.2, 1, .2)), ancho=.7, semilla=70 + i), -24) for i in range(4)],
          raya(en("trabajo") - .1, 9, .34), *[S("carraca", en("trabajo") + .26 + .05 * i, golpe(.04, 1400, 900, .6), -23) for i in range(5)],
          raya(en("gastar") - .52, 8, .3), *[S("calderilla", en("gastar") - .3 + .13 * i, tono(.09, 1900 + 230 * i, 2300 + 230 * i, brillo=.4), -24) for i in range(3)],
          *[pop(T_["mon"] + t, 4 + i % 3, -20, 1 + .08 * i) for i, t in enumerate((.3, .52, .72, .92))], raya(en("sobre"), 9, .5),
          raya(T_["com"] + .3, 7, .4), raya(en("comprarán") - .12, 6, .34), *[S("late", en("comprarán") + .26 + d, golpe(.12, 90, 55, .4), -17) for d in (0, .16)], corte(toma(6)),
          *llega(en("caro") - .5), raya(en("caro") - .04, 7, .3), *[S("balda", T_["izq"] + .28 + .1 * i, golpe(.09, 520 - 50 * i, 210, .6), -20) for i in range(3)], corte(toma(7)),
          # la impresora
          raya(c(16.74), 9, .42), *[S("cabezal", c(17.24) + .085 * i, soplo(.07, 1500 + 500 * (i % 2), 2300 - 500 * (i % 2), loma((.3, 1, .3)), ancho=.5, semilla=80 + i), -21) for i in range(5)],
          raya(T_["caro"] + .1, 9, .6), tic(T_["caro"] + .76, -21, 1.2), sello(en("bueno"), -19), raya(c(20.62), 8, .3), corte(T_["tel"]),
          # los turnos: cada número, su nota
          raya(T_["tel"] + .02, 9, .4), *[S("tique", t, rasga(.13, f * 3, f * 5, 70, int(f)), -19) for t, f in ((en("uno", 2), 620), (en("uno", 3), 740), (en("clientes", 3) - .2, 830), (c(23.66), 990))],
          pop(T_["timbre"] + .44, 7, -19, 1.25), *llega(en("compraron") - .1), raya(en("compraron") + .04, 6, .4), pop(T_["otro"] + .3, 7, -20, 1.25), *llega(en("compraron", 2) + .1), raya(en("compraron", 2) + .18, 6, .34),
          # la botella: se pincha, gotea, se le ponen tiritas y despega
          raya(T_["hilo"] + .28, 8, .46), *[S("pincha", t, golpe(.06, 1500, 500, .7), -18) for t in (en("objeciones") + .06, en("objeciones") + .34, en("salir") - .04)],
          *[S("gota", en("objeciones") + .5 + .23 * i, tono(.07, 900 + 140 * (i % 3), 1500 + 140 * (i % 3), brillo=.05), -24) for i in range(6)],
          *[S("tirita", en("antes") - .06 + .1 * i, rasga(.12, 1800, 3600, 60, 90 + i), -19) for i in range(3)],
          S("mecha", c(30.22), soplo(.55, 300, 1100, loma((.6, 1, .3)), ancho=.9, semilla=95), -19), S("despega", T_["lanza"] - .02, soplo(.62, 500, 2600, loma((.15, 1, .8)), ancho=1.0, semilla=96), -15, "inicio"),
          S("posa", T_["lanza"] + .5, golpe(.14, 300, 120, .5), -18), corte(toma(10)),
          raya(toma(10) + .04, 11, .26), *[S("gira", t, golpe(.09, 480, 260, .6), -20) for t in (en("sentido") - .1, en("sentido") + .16)], raya(c(32.2), 6, .26), raya(c(32.88), 6, .2), corte(toma(11)),
          raya(en("aprender") - .14, 9, .42), suelto("foley-paper-paper-3", en("aprender") + .1, -20, .05, .4), pop(en("aprender") + .3, 8, -20),
          raya(en("humana") - .1, 7, .34), raya(en("sencilla") - .1, 5, .24), clic(en("sencilla") + .24, -18, 1.0), raya(en("segura") - .08, 7, .24), tic(en("segura") + .2, -19, 1.2), raya(en("sígueme") - .2, 9, .4)]
    L = [x for x in L if x.t < g.dura - .05]
    return suena(v, respira(L, hueco=.3), T_["mas"] + .3)
