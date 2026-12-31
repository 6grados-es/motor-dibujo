"""Edición boli blanco: una sola línea blanca que dibuja, enmarca y lleva de una escena a otra, con la cámara metiéndose en lo que dibuja.

Todo sale de UNA línea de tiempo: la línea, la máscara de cada portal, la cámara y el sonido del rotulador.

Espacios (dónde viven los puntos de un trazo):
  «pantalla»       píxeles de la pantalla (1080x1920)
  «fuera:NOMBRE»   la escena de fuera de ese portal: el trazo crece o encoge con su cámara
  «dentro:NOMBRE»  la escena de dentro de ese portal
  «tira:NOMBRE»    lo mismo, pegado al contenido que se desplaza (una web que baja)
  «en:ESCENA»      pegado a esa escena cuando la cámara pasa de una a otra con un `Paso`
"""
from __future__ import annotations

import functools
import math
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy.interpolate import PchipInterpolator

import recetas as RE
import trazo as T
import pantalla as PA
import varia as VA

W, H, FPS = 1080, 1920, 30
SALTO = 6  # fotogramas: las entradas del encuadre de una toma que van más juntas son un travelling, no saltos de zoom
I3 = np.eye(3)


def suave(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def curva_zoom(x):
    """La de los zooms del reel, medida en el logaritmo de la escala: arranque suave y frenada larga."""
    x = min(1.0, max(0.0, x))
    return .45 * suave(x) + .55 * x**3 * (x * (6 * x - 15) + 10)


def tabla(ys, xs=None):
    """Una curva de 0 a 1 medida fotograma a fotograma en el reel, sin picos entre medida y medida."""
    f = PchipInterpolator(np.linspace(0, 1, len(ys)) if xs is None else xs, ys)
    return lambda x: float(f(min(1.0, max(0.0, x))))


# el recorte del arranque: casi quieto y de golpe hasta el borde. Y el paso de una escena a otra: sale rápido y frena largo.
curva_recorte = tabla([0, .02, .04, .055, .07, .12, .17, .26, .45, .83, .94, 1])
curva_paso = tabla([0, .014, .04, .08, .155, .275, .47, .65, .76, .835, .885, .92, .95, .97, .985, 1])


def al_reves(c):
    return lambda x: 1 - c(1 - x)


def entre(t):
    """El hueco entre el fotograma de `t` y el anterior: para cambiar algo de golpe sin que se vea a medias."""
    return round(t * FPS) / FPS - .6 / FPS


def mano(x):
    """El ritmo de la mano: casi constante, con arranque y frenada."""
    x = min(1.0, max(0.0, x))
    return .4 * x + .6 * suave(x)


def claves(*pares):
    """Una curva por fotogramas clave: claves((t, valor), …), suave entre uno y otro."""
    ts, vs = [p[0] for p in pares], [p[1] for p in pares]

    def f(t):
        if t <= ts[0]:
            return vs[0]
        for i in range(1, len(ts)):
            if t < ts[i]:
                return vs[i - 1] + (vs[i] - vs[i - 1]) * suave((t - ts[i - 1]) / (ts[i] - ts[i - 1]))
        return vs[-1]
    return f


def afin(s, tx=0.0, ty=0.0):
    return np.array([[s, 0, tx], [0, s, ty], [0, 0, 1.0]])


def eleva(A, k):
    """La parte `k` de un movimiento sin giro: con 0, nada; con 1, entero."""
    return A if k == 1 else afin(A[0, 0] ** k, A[0, 2] * k, A[1, 2] * k)


def movido(s, t):
    """Lo que `encaja.py` mueve una cosa en `t`. `s`: su `sitio_`: (dónde estaba su espacio, el movimiento, cuánto de él lleva en cada momento si viaja, o None)."""
    A = s[1](t) if callable(s[1]) else s[1]  # lo que lleva puesto va, en cada toma, con su cabeza
    return eleva(A, s[2](t)) if s[2] else A


def aplica(m, p):
    return p @ m[:2, :2].T + m[:2, 2]


DENSO = 1  # píxeles que guardan por dentro la persona y su silueta por cada píxel de 1080: `exporta.py` lo pone a 2, o el 4K saldría de una imagen de 1080 estirada
LIGERO = False  # las hojas leen los planos de `ligeros/` (la mitad de tamaño, cada fotograma entero): se abre por cualquier punto al momento
VACIO = None  # el color de lo que se queda sin pintar: `exporta.infiel` lo pone chillón, y así un hueco se caza siempre y no según lo que hubiera en la memoria


def lienzo(h, w):
    return np.zeros((h, w, 3), np.uint8) if VACIO is None else np.full((h, w, 3), VACIO, np.uint8)



class Mips:
    """Una imagen y sus mitades, para que al encogerla no parpadee. `d`: cuántos píxeles suyos hay en cada píxel de 1080 (se coloca igual con 1 que con 2)."""

    def __init__(self, img, d=1):
        self.n, self.d = [img], d

    def pinta(self, m, tam, interp=cv2.INTER_LINEAR, borde=cv2.BORDER_CONSTANT, fondo=0):
        if borde == cv2.BORDER_CONSTANT and self.n[0].ndim == 3 and self.n[0].shape[2] == 4 and self.n[0].shape[0] >= H * self.d and self.n[0].shape[1] >= W * self.d:
            borde = cv2.BORDER_REPLICATE  # lo de una app encima de un vídeo: si `pantalla.py` la baja o la encoge, su degradado sigue hasta el borde y no se le ve el corte
        m = m @ np.diag([1 / self.d, 1 / self.d, 1.0]) if self.d != 1 else m.copy()
        s, k = abs(m[0, 0]), 0
        while s < .6 and min(self.n[k].shape[:2]) > 60:
            if len(self.n) <= k + 1:
                a = self.n[k]
                self.n.append(cv2.resize(a, (a.shape[1] // 2, a.shape[0] // 2), interpolation=cv2.INTER_AREA))
            fx, fy = self.n[k].shape[1] / self.n[k + 1].shape[1], self.n[k].shape[0] / self.n[k + 1].shape[0]
            m = m @ np.diag([fx, fy, 1.0])
            s *= 2
            k += 1
        if DENSO > 1 and s > 1.05 and interp == cv2.INTER_LINEAR:  # al estirar una pantalla de 1080 para el 4K, que las letras no se ablanden
            interp = cv2.INTER_CUBIC
        return cv2.warpAffine(self.n[k], m[:2], tam, flags=interp, borderMode=borde, borderValue=fondo)


ORLA = 300  # píxeles de más que lleva por cada lado la pantalla suelta


def con_orla(im):
    """Una pantalla con lo que sigue por donde se queda corta, cada trozo de borde por su cuenta: donde es liso, su color; donde hay una foto, reflejada, que estirada hace rayas.
    No vale lo mismo para todo el borde: la cabecera de un perfil es lisa y sus miniaturas no, y reflejada entera salía el nombre boca abajo."""
    def foto(b):
        q = np.r_[0, np.abs(np.diff(b.astype(int), axis=0)).max(1) > 6].astype(np.float32)  # el grano de un degradado no es una foto
        q = np.uint8(cv2.blur(q[:, None], (1, 81), borderType=cv2.BORDER_REPLICATE) > .12)
        return cv2.morphologyEx(np.pad(q, ((400, 400), (0, 0))), cv2.MORPH_CLOSE, np.ones((361, 1), np.uint8))[400:-400, 0] > 0  # un claro en medio de una foto sigue siendo la foto
    e, r = (cv2.copyMakeBorder(im, ORLA, ORLA, ORLA, ORLA, k) for k in (cv2.BORDER_REPLICATE, cv2.BORDER_REFLECT_101))
    h, w = im.shape[:2]
    for x, b in ((slice(0, ORLA), im[:, 0]), (slice(ORLA + w, None), im[:, -1])):
        f = np.flatnonzero(foto(b)) + ORLA
        e[f, x] = r[f, x]
    for y, b in ((slice(0, ORLA), im[0]), (slice(ORLA + h, None), im[-1])):
        f = np.flatnonzero(foto(b)) + ORLA
        e[y, f] = r[y, f]
    return e


def satura(im):
    """La saturación de la receta, sobre la grabación."""
    if RE.SAT == 1:
        return im
    y, s = np.array([.0722, .7152, .2126]), RE.SAT
    return cv2.transform(im, np.eye(3) * s + np.tile(y * (1 - s), (3, 1)))


VUELTA = np.array([[-1, 0, W], [0, 1, 0], [0, 0, 1.0]])


def espejo(q):
    """Dónde acaba en el vídeo un punto de la composición: con espejo, en el otro lado."""
    return np.asarray(q, float) * [-1, 1] + [W, 0] if RE.ESPEJO else q


def mezcla(dst, src, mask):
    """dst ← src donde manda la máscara de 8 bits (en su sitio)."""
    a = mask.astype(np.float32) / 255
    cv2.blendLinear(src, dst, a, 1 - a, dst)


# ── escenas ─────────────────────────────────────────────────────────────────────────────────────────────────────────

class Lisa:
    """Un fondo de un color."""

    def __init__(self, bgr=(17, 13, 14)):
        self.bgr = bgr

    def prepara(self, t):
        pass

    def pinta(self, dst, m, t):
        dst[:] = self.bgr


class Lienzo(Lisa):
    """Un fondo liso muy grande con su propia cámara: se dibuja en él con el espacio `lienzo:nombre` y se entra y se sale con zooms.

    Una vista es (zoom, x, y, dónde): el punto (x, y) del lienzo cae en `dónde` de la pantalla (por defecto, el centro).
    `mueve`: [(inicio, dura, vista[, curva])]. Con zoom 1 y el centro en (540, 960) el lienzo coincide con la pantalla.
    """


    def __init__(self, vista, mueve=(), bgr=(17, 13, 14)):
        super().__init__(bgr)
        m = self.matriz(vista)
        self.v = [(-1e9, -1e9, m, m, curva_zoom)]
        for q in mueve:
            n = self.matriz(q[2])
            self.v.append((q[0], q[0] + q[1], m, n, q[3] if len(q) > 3 else curva_zoom))
            m = n

    @staticmethod
    def matriz(v):
        z, x, y, (px, py) = (*v, (W / 2, H / 2))[:4]
        return afin(z, px - z * x, py - z * y)

    def cam(self, t):
        a, b, m, n, c = next(q for q in reversed(self.v) if t >= q[0])
        e = c((t - a) / (b - a)) if b > a and t < b else 1.0
        k = n[0, 0] / m[0, 0]
        if e >= 1 or abs(k - 1) < 1e-4:
            return m + (n - m) * e
        f = (n[:2, 2] - k * m[:2, 2]) / (1 - k)  # el punto que no se mueve: el zoom va recto hacia él
        return afin(k**e, *(f * (1 - k**e))) @ m


class Tira:
    """Imágenes de pantalla completa puestas una debajo de otra; `baja(t)` dice por cuál va (0, 1, 2…).

    `aire`: alto de la franja entre una y otra (en pantallas), del color en que acaba la de arriba, para que la siguiente no asome.
    """

    hoja = None  # la que se está viendo, suelta
    hasta = 1e9  # lo pone el guion si de esa altura para abajo hay fotos de lado a lado (las miniaturas de un perfil): son decorado, lo escrito en ellas no cuenta, y para encuadrarla se baja en vez de encogerla, que dejaría los lados sin foto

    def __init__(self, rutas, baja, aire=0.0):
        im, self.paso = [], round(H * (1 + aire))
        for r in rutas:
            q = cv2.resize(cv2.imread(str(r)), (W, H), interpolation=cv2.INTER_AREA)
            im += [q, np.full((self.paso - H, W, 3), np.median(q[-6:], axis=(0, 1)), np.uint8)]
        self.img, self.baja, self.luz = Mips(np.vstack(im)), baja, .93

    def prepara(self, t):
        pass

    def mueve(self, t):
        return afin(1, 0, -self.baja(t) * self.paso)

    def pinta(self, dst, m, t):
        tam, i = (dst.shape[1], dst.shape[0]), self.baja(t)
        v, k = self.img.pinta(m @ self.mueve(t), tam, borde=cv2.BORDER_REPLICATE), int(min(max(round(i), 0), len(self.img.n[0]) // self.paso - 1))
        a = 1 - min(1, abs(i - k) / .12)
        if a > 0:  # si el encuadre (`pantalla.py`) la baja o la encoge, por los bordes sigue ella: que no asomen las de al lado
            q = aplica(np.linalg.inv(m), np.array([[0, 0], [tam[0], 0], [tam[0], tam[1]], [0, tam[1]]], float)) + [0, (i - k) * self.paso]
            if q.min() < -1 or q[:, 0].max() > W + 1 or q[:, 1].max() > H + 1:
                if self.hoja is None or self.hoja[0] is not self.img or self.hoja[1] != k:  # la imagen misma, no su `id`: al cambiar de estado, la nueva puede estrenar el `id` de la vieja y salía la página de antes
                    self.hoja = self.img, k, Mips(con_orla(self.img.n[0][k * self.paso:k * self.paso + H]))
                z = self.hoja[2].pinta(m @ afin(1, -ORLA, (k - i) * self.paso - ORLA), tam, borde=cv2.BORDER_REPLICATE)
                v = z if a >= 1 else cv2.addWeighted(z, a, v, 1 - a, 0)
        cv2.convertScaleAbs(v, dst, self.luz)


class Interfaz(Tira):
    """Una app que se usa sola: páginas una debajo de otra, y cada página cambia de estado mientras se mira (se abre un menú, llega una respuesta).

    `paginas`: por página, [(desde qué segundo, imagen), …]. Entre un estado y el siguiente, un fundido de `dura`. Como la `Tira`, su escena se llama «webs».
    """

    def __init__(self, paginas, baja, aire=0.0, dura=.12, luz=1.0):
        super().__init__([p[0][1] for p in paginas], baja, aire)
        self.pag = [[(t, cv2.resize(cv2.imread(str(r)), (W, H), interpolation=cv2.INTER_AREA)) for t, r in p] for p in paginas]
        self.dura, self.luz, self.est = dura, luz, None

    def prepara(self, t):
        e = []
        for p in self.pag:
            k = max(sum(t >= q[0] for q in p) - 1, 0)
            u = suave((t - p[k][0]) / self.dura) if k else 1.0
            e.append((k, round(u, 2)))
        if e != self.est:
            self.est, im = e, self.img.n[0].copy()
            for i, (p, (k, u)) in enumerate(zip(self.pag, e)):
                im[i * self.paso:i * self.paso + H] = p[k][1] if u >= 1 else cv2.addWeighted(p[k][1], u, p[k - 1][1], 1 - u, 0)
            self.img = Mips(im)


class Persona:
    """El plano de quien habla: cortes, encuadre, silueta y luz. El fondo se baja para que la línea blanca se lea."""

    ASA = 20

    def __init__(self, tramos, planos, mates, encuadres, luz=lambda t: 1.0, fondo=lambda t: .5, foco=None, solo=None, tinte=None, mancha=None, clara=None):
        """`clara`: (desde, hasta, aumento) entre los que un `Cristal` enseña a la persona con su luz. `solo`: las tomas que son de esta escena (fuera de ellas enseña las asas de la más cercana). `tinte`: (azul, verde, rojo).
        `mancha`: (x, y, ancho, alto, color) en el bruto, algo del decorado que estorba en una esquina (el borde de un foco) y se apaga ahí.

        `encuadres[i]` = (zoom, cara x, cara y, empuje) o una lista [(desde qué fotograma, zoom, x, y, empuje), …] para cambiar dentro de la toma.
        """
        self.tr, self.planos, self.mates, self.enc = tramos, Path(planos), Path(mates), encuadres
        self.luz, self.fondo, self.foco, self.tinte = luz, fondo, foco, tinte
        self.mancha, self.clara = mancha, clara
        self.solo = sorted(solo) if solo is not None else list(range(len(tramos)))
        self.cap = self.cap_i = self.cap_n = None
        self.mm, self.cc = {}, {}
        self.clavadas, self.escribiendo = set(), True
        self.f = None
        self.margen = 0  # imagen del plano que se guarda a cada lado de la pantalla, para un zoom que entra por una forma que no está centrada
        self.sitio = (.5, .405)  # dónde cae la cara cuando el zoom deja sitio para moverla
        self.aparte = {}  # {(toma, tramo de su encuadre): lo que la ha apartado `encaja.py`}, en la composición
        self.muro = {}  # {(toma, tramo de su encuadre): lo que baja más allá de lo que da su plano}: arriba, la pared en espejo. Lo pone `encaja.py`
        x = np.arange(256) / 255
        c = x**1.13
        c = c * .82 + .18 * (c * c * (3 - 2 * c))
        # curva algo más contrastada y un punto menos de magenta en la piel
        self.lut3 = np.dstack([np.clip(c * g, 0, 255).astype(np.uint8) for g in (246, 253, 248)])
        yy, xx = np.mgrid[0:H // 4, 0:W // 4].astype(np.float32)
        d = np.sqrt(((xx / (W // 4) - .5) / .74) ** 2 + ((yy / (H // 4) - .44) / .72) ** 2)
        self.vin = 1 - .5 * np.clip((d - .42) / .75, 0, 1) ** 1.4

    def donde(self, f):
        """(toma, fotograma dentro de ella). Negativo o pasado del final: está en las asas."""
        lejos = lambda i: max(self.tr[i]["t"] - f, f - self.tr[i]["t"] - self.tr[i]["n"] + 1, 0)
        i = min(self.solo, key=lejos)
        return i, min(max(f - self.tr[i]["t"], -self.ASA), self.tr[i]["n"] - 1 + self.ASA)

    def tramo(self, f):
        """(toma, cuál de sus tramos): de un salto de zoom a otro, el encuadre es suyo."""
        i, n = self.donde(f)
        return i, self.cual(self.enc[i], n) if isinstance(self.enc[i], list) else 0

    @staticmethod
    def cual(e, n):
        """Qué entrada de un encuadre por tramos abre el tramo del fotograma `n`. Un travelling escrito fotograma a fotograma es un solo tramo: si no, lo que aparta a la persona valdría para unos fotogramas y para otros no."""
        j = 0
        for k in range(1, len(e)):
            if e[k][0] > max(0, n):
                break
            if e[k][0] - e[k - 1][0] >= SALTO:
                j = k
        return j

    def ultimo(self, i, j):
        """El último fotograma del tramo `j` de la toma `i`."""
        e = self.enc[i]
        sig = [e[k][0] for k in range(j + 1, len(e)) if e[k][0] - e[k - 1][0] >= SALTO] if isinstance(e, list) else []
        return max(0, (sig[0] if sig else self.tr[i]["n"]) - 1)

    def origen(self, i, n):
        """El fotograma del plano que es el `n` de la toma: el mismo, salvo con las pausas de cada versión (`pausas.py`), que quitan o devuelven alguno en los silencios."""
        m = self.tr[i].get("mapa")
        return n if m is None else m[0] + n if n < 0 else m[-1] + 1 + n - len(m) if n >= len(m) else m[n]

    def ficha(self, i, n):
        """El fichero y el fotograma de verdad: la toma o su asa. Si no se sacaron las asas, el primero o el último de la toma."""
        N, n = self.tr[i].get("n0", self.tr[i]["n"]), self.origen(i, n)
        for lado, k in (("a", max(0, n + self.ASA)) if n < 0 else ("z", min(self.ASA - 1, n - N)),) if n < 0 or n >= N else ():
            for d in ("", "../pausas/"):  # las asas de la cámara y, si no, los fotogramas devueltos a una pausa
                if (self.planos / f"{d}{i:02d}{lado}.mp4").exists():
                    return f"{d}{i:02d}{lado}", k
        return f"{i:02d}", min(max(n, 0), N - 1)

    @staticmethod
    def lo_pide_el_guion():
        """¿Lo pregunta el guion mientras se escribe, para dejar algo en un sitio fijo (la pantalla del portátil, su contorno)? Eso no se entera si luego la versión cambia el zoom de la toma o
        el sitio de los dibujos, así que esas tomas se quedan como están (`varia.py`). Lo que se pregunta en cada fotograma lo llama el motor, y sí lo sigue."""
        f = sys._getframe(2)
        while f and f.f_globals.get("__name__") == __name__:  # `cara` y `cabeza` preguntan por aquí
            f = f.f_back
        if not f or f.f_globals.get("__name__") != "guion":
            return False
        while f and f.f_globals.get("__name__") == "guion":
            f = f.f_back
        return bool(f) and f.f_globals.get("__name__") == "montar"

    def lleva(self, i, n):
        """Del plano (1728x3072) al lienzo, con su encuadre y su empujón lento."""
        if self.escribiendo and i not in self.clavadas and self.lo_pide_el_guion():
            self.clavadas.add(i)
        e, j = self.enc[i], 0
        if isinstance(e, list):
            j = self.cual(e, n)
            n0, *e = [q for q in e if q[0] <= max(0, n)][-1]
            n -= n0
        z, cx, cy, emp = e
        z = z * (1 + emp * n / 60)
        s = z * W / 1728
        m = afin(s, min(0, max(W - 1728 * s, self.sitio[0] * W - cx * 1728 * s)), min(0, max(H - 3072 * s, self.sitio[1] * H - cy * 3072 * s)))
        m = self.receta() @ m if RE.ZOOM != 1 or RE.DX else m
        if (i, j) not in self.aparte:
            return m
        m = self.aparte[i, j] @ m  # lo que la ha apartado `encaja.py`, tal cual, hasta donde su imagen llena el vídeo
        return afin(m[0, 0], min(0, max(W - 1728 * m[0, 0], m[0, 2])), min(self.muro.get((i, j), 0), max(H - 3072 * m[0, 0], m[1, 2])))

    def receta(self):
        """El zoom y el descentrado de la versión, por fuera del encuadre."""
        return afin(RE.ZOOM, W / 2 * (1 - RE.ZOOM) + RE.DX * W, H / 2 * (1 - RE.ZOOM) + RE.DY * H)

    def mate(self, i, n):
        q, n = self.ficha(i, n)
        if q not in self.mm:
            a = np.memmap(self.mates / f"{q}.gray", np.uint8, "r").reshape(-1, 960, 540)
            self.mm[q] = a[1:] if a[0].max() < 128 else a
        return np.asarray(self.mm[q][min(n, len(self.mm[q]) - 1)])

    def cara(self, t):
        """La caja de la cara en el lienzo (x0, arriba, x1, barbilla), o None si no se ve."""
        i, n = self.donde(int(t * FPS + 1e-6))
        q, k = self.ficha(i, n)
        if q not in self.cc:
            self.cc[q] = [[float(x) for x in l.split()] for l in (self.mates / f"{q}.txt").read_text().split("\n")]
            if np.memmap(self.mates / f"{q}.gray", np.uint8, "r")[:960 * 540].max() < 128:  # el primer fotograma vacío, como en `mate`
                self.cc[q] = self.cc[q][1:]
        c = self.cc[q][min(k, len(self.cc[q]) - 1)]
        if len(c) < 4:
            return None
        return aplica(self.lleva(i, n), np.array(c).reshape(2, 2) * [1728, 3072]).ravel()

    def cabeza(self, t):
        """La caja de la cabeza entera, con el pelo y las orejas, sacada de la silueta. Sin silueta, a ojo desde la cara."""
        c = self.cara(t)
        if c is None:
            return None
        m, (i, n) = self.lleva(*self.donde(int(t * FPS + 1e-6))), self.donde(int(t * FPS + 1e-6))
        try:
            a = self.mate(i, n) > 100
        except OSError:
            return np.array([c[0] - .12 * (c[2] - c[0]), c[1] - .8 * (c[3] - c[1]), c[2] + .12 * (c[2] - c[0]), c[3]])
        x0, y0, x1, y1 = ((c.reshape(2, 2) - m[:2, 2]) / m[0, 0] / 3.2).ravel()
        cx, w, h = (x0 + x1) / 2, x1 - x0, y1 - y0
        lado = lambda x: int(min(max(x, 0), 539))
        fila = a[:, lado(cx - .2 * w):lado(cx + .2 * w) + 1].mean(1) > .5
        top = int(min(max(y0 + .3 * h, 0), 959))
        while top > max(0, y0 - 1.4 * h) and fila[top - 1]:
            top -= 1
        col = a[int(max(0, top + .3 * (y1 - top))):int(max(1, y1 - .25 * h))].mean(0) > .6 if y1 > 4 else a.any(0)
        izq = der = lado(cx)
        while izq > max(0, cx - 1.05 * w) and col[izq - 1]:
            izq -= 1
        while der < min(539, cx + 1.05 * w) and col[der + 1]:
            der += 1
        return aplica(m, np.array([[min(izq, x0), top], [max(der, x1), y1]]) * 3.2).ravel()

    def lee(self, i, n):
        i, n = self.ficha(i, n)
        lig = self.planos.parent / f"ligeros/{i}.mp4"
        lig = lig if LIGERO and lig.exists() else None
        if self.cap_i != i or n < self.cap_n or n > self.cap_n + 25:
            self.cap = cv2.VideoCapture(str(lig or self.planos / f"{i}.mp4"))
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, n)
            self.cap_i, self.cap_n = i, n
        while self.cap_n <= n:
            ok, im = self.cap.read()
            if not ok:
                break
            self.im = cv2.resize(im, (1728, 3072), interpolation=cv2.INTER_LINEAR) if lig else im
            self.cap_n += 1
        return self.im

    def prepara(self, t):
        f = int(t * FPS + 1e-6)
        if self.f == f:
            return
        self.f = f
        i, n = self.donde(f)
        m = self.lleva(i, n)
        im = self.lee(i, n)
        Q = DENSO
        como = cv2.INTER_CUBIC if Q > 1 else cv2.INTER_LINEAR
        if self.mancha:
            x, y, w, h, col = self.mancha
            im = im.copy()
            x0, y0, x1, y1 = max(0, x - w), max(0, y - h), x + w, y + h
            yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
            k = np.clip((1 - np.hypot((xx - x) / w, (yy - y) / h)) / .35, 0, 1)[..., None]
            im[y0:y1, x0:x1] = im[y0:y1, x0:x1] * (1 - k) + np.float32(col) * k
        if self.clara and self.clara[0] <= t < self.clara[1]:
            z = self.clara[2]
            self.cla = Mips(satura(cv2.LUT(cv2.warpAffine(im, (afin(z * Q) @ m)[:2], (int(W * z * Q), int(H * z * Q)), flags=como, borderMode=cv2.BORDER_REFLECT if m[1, 2] > 0 else cv2.BORDER_CONSTANT), self.lut3)), Q)
        g = self.margen
        im = satura(cv2.LUT(cv2.warpAffine(im, (afin(Q) @ afin(1, g) @ m)[:2], ((W + 2 * g) * Q, H * Q), flags=como, borderMode=cv2.BORDER_REFLECT if m[1, 2] > 0 else cv2.BORDER_REPLICATE if g else cv2.BORDER_CONSTANT), self.lut3))
        a = cv2.warpAffine(self.mate(i, n), (afin(Q) @ m @ np.diag([3.2, 3.2, 1.0]))[:2], (W * Q, H * Q), flags=cv2.INTER_LINEAR)
        k, l = self.fondo(t), self.luz(t)
        q = cv2.resize(a, (W // 4, H // 4), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
        lm = l * self.vin * (k + (1 - k) * q)
        fo, z = self.foco(t) if self.foco else None, 0
        if fo:
            z = np.zeros((H // 4, W // 4), np.uint8)
            cv2.circle(z, (int(fo[0] * 4), int(fo[1] * 4)), int(fo[2] * 4), 255, -1, cv2.LINE_AA, 4)
            z = z.astype(np.float32) / 255
            lm = lm * (1 - z) + z * fo[3]
        # el tinte no entra en el foco: dentro de la lupa se ve con su color
        b = np.dstack([lm * (k + (1 - k) * z) for k in self.tinte or (1, 1, 1)])
        b = cv2.resize(np.clip(b * 255, 0, 255).astype(np.uint8), (W * Q, H * Q), interpolation=cv2.INTER_LINEAR)
        im = cv2.multiply(im, cv2.copyMakeBorder(b, 0, 0, g * Q, g * Q, cv2.BORDER_REPLICATE) if g else b, scale=1 / 255)
        if l < 1:  # a oscuras, el negro es el mismo de los fondos lisos: al bajar a uno no se nota la junta
            im = cv2.add(im, np.full_like(im, [int(round(q * min(1, (1 - l) / .9))) for q in Lisa().bgr]))
        self.img = Mips(im, Q)
        self.sil = Mips(a, Q)

    def pinta(self, dst, m, t):
        dst[:] = self.img.pinta(m @ afin(1, -self.margen) if self.margen else m, (dst.shape[1], dst.shape[0]), borde=cv2.BORDER_REPLICATE)


class Cristal:
    """Lo que se ve por una lupa: la persona a oscuras y, dentro del cristal, con su luz y algo más grande.

    `borde(t)`: el polígono del cristal en la escena `de`; `centro(t)`: desde dónde aumenta. Tiembla con la raya que lo dibuja.
    Sigue ahí mientras la cámara pasa a otra escena: pasado el borde de la persona, el cristal deja ver lo que haya detrás.
    """

    sitio_ = None

    def __init__(self, de, borde, centro, a, b):
        self.de, self.borde, self.centro, self.a, self.b = de, borde, centro, a, b


class Rejilla:
    """Un muro de vídeos que se mueven, con un hueco en el centro para quien habla."""

    def __init__(self, rutas, huecos, t0, ancho=300, aire=18, luz=None, radio=26):
        self.rutas, self.huecos, self.t0, self.luz = rutas, huecos, t0, luz or (lambda h, t: 1.0)
        self.w, self.h, self.a = ancho, ancho * 16 / 9, aire
        self.cap, self.im, self.n = {}, {}, {}
        a = np.zeros((768, 432), np.uint8)
        T.cv2.rectangle(a, (0, 0), (431, 767), 255, -1)
        r = int(radio * 432 / ancho)
        e = Image.new("L", (432 * 2, 768 * 2), 0)
        ImageDraw.Draw(e).rounded_rectangle((0, 0, 863, 1535), r * 2, 255)
        self.alfa = Mips(np.asarray(e.resize((432, 768), Image.LANCZOS)))

    def caja(self, c, f):
        """La caja del hueco (columna, fila), con (0, 0) en el centro de la pantalla."""
        return W / 2 + c * (self.w + self.a) - self.w / 2, H / 2 + f * (self.h + self.a) - self.h / 2, self.w, self.h

    def prepara(self, t):
        n = max(0, int((t - self.t0) * FPS + 1e-6))
        for h, k in self.huecos.items():
            if h not in self.cap or n < self.n[h] - 3:  # hacia atrás, se vuelve a abrir; un par de fotogramas son las muestras del desenfoque
                self.cap[h] = cv2.VideoCapture(str(self.rutas[k]))
                self.cap[h].set(cv2.CAP_PROP_POS_FRAMES, n)
                self.n[h] = n
            while self.n[h] <= n:
                ok, im = self.cap[h].read()
                if ok:
                    self.im[h] = Mips(im)
                self.n[h] += 1

    def pinta(self, dst, m, t):
        dst[:] = (17, 13, 14)
        Hh, Ww = dst.shape[:2]
        for h in self.huecos:
            x, y, w, hh = self.caja(*h)
            q = aplica(m, np.array([[x, y], [x + w, y + hh]] if m[0, 0] > 0 and not m[0, 1] else [[x, y], [x + w, y], [x + w, y + hh], [x, y + hh]]))  # volteado o girado, las cuatro esquinas
            x0, y0 = np.floor(q.min(0)).astype(int)
            x1, y1 = np.ceil(q.max(0)).astype(int) + 1
            x0, y0, x1, y1 = max(0, x0), max(0, y0), min(Ww, x1), min(Hh, y1)
            if x1 <= x0 or y1 <= y0 or h not in self.im:
                continue
            g = afin(1, -x0, -y0) @ m @ np.array([[w / 432, 0, x], [0, hh / 768, y], [0, 0, 1]])
            v = self.im[h].pinta(g, (x1 - x0, y1 - y0), borde=cv2.BORDER_REPLICATE)
            l = self.luz(h, t)
            if l < .995:
                v = cv2.convertScaleAbs(v, alpha=l)
            z = dst[y0:y1, x0:x1].copy()
            mezcla(z, v, self.alfa.pinta(g, (x1 - x0, y1 - y0)))
            dst[y0:y1, x0:x1] = z


class Clips:
    """Un vídeo vertical a pantalla completa que cambia en cada `(segundo, ruta)` de `cambios`: la cara de quien opina, en una tarjeta."""

    def __init__(self, cambios):
        self.c, self.k, self.n, self.im = sorted(cambios, key=lambda q: q[0]), -1, -1, None

    def prepara(self, t):
        k = max(0, sum(t >= q[0] for q in self.c) - 1)
        n = max(0, int((t - self.c[k][0]) * FPS + 1e-6))
        if k != self.k or n < self.n:
            self.cap, self.k, self.n = cv2.VideoCapture(str(self.c[k][1])), k, -1
        while self.n < n:
            ok, im = self.cap.read()
            self.n += 1
            if ok:
                self.im = Mips(im)

    def pinta(self, dst, m, t):
        dst[:] = self.im.pinta(m @ np.diag([W / self.im.n[0].shape[1], H / self.im.n[0].shape[0], 1.0]), (dst.shape[1], dst.shape[0]), borde=cv2.BORDER_REFLECT_101)


class Diapos:
    """Tres diapositivas a todo el ancho, una encima de otra. La del medio va cambiando: `pasa` = segundos en los que salta a la siguiente."""

    AIRE = 24

    def __init__(self, arriba, medio, abajo, pasa=()):
        self.pasa, self.h = list(pasa), round(W * 9 / 16)
        lee = lambda f: cv2.resize(cv2.imread(str(f)), (W, self.h), interpolation=cv2.INTER_AREA)
        a, z, self.v = lee(arriba), lee(abajo), []
        self.y = (H - self.h) // 2
        for f in medio:
            q = np.full((H, W, 3), (17, 13, 14), np.uint8)
            q[self.y:self.y + self.h] = lee(f)
            q[self.y - self.AIRE - self.h:self.y - self.AIRE] = a
            q[self.y + self.h + self.AIRE:][:self.h] = z
            self.v.append(Mips(q))

    def prepara(self, t):
        pass

    def pinta(self, dst, m, t):
        k = min(sum(t >= x for x in self.pasa), len(self.v) - 1)
        dst[:] = self.v[k].pinta(m, (dst.shape[1], dst.shape[0]), fondo=(17, 13, 14))  # si el encuadre las encoge, alrededor sigue el color de entre una y otra


# ── portales: lo que se dibuja se abre y la cámara entra o sale por ahí ─────────────────────────────────────────────

class Portal:
    """`R` es la caja 9:16 de fuera donde cabe la pantalla de dentro. `recorte(p)` da el polígono visible (por defecto, R redondeada).

    `mueve`: [("entrar"|"salir", inicio, dura[, curva])]. Entrar dura 0,56 s y salir 0,7 s en el reel; ×12 de zoom pide algo más.
    `vivo`: el recorte es una forma dibujada (un cero, una cabeza) y tiembla a la vez que su raya (.5 si es una letra).
    Con R = la pantalla entera no hay zoom: solo se abre o se cierra el recorte (el arranque del reel, con `curva_recorte`).
    `pega`: la vista del `Lienzo` de fuera en la que está puesto (la matriz de `Lienzo.matriz` o de una escena de `Mundo`): si la cámara
    del lienzo sigue su viaje, la ventana se va con el dibujo (la persona dentro de un móvil dibujado que se aleja).
    `flota`: t → (dx, dy), lo que se ha movido la ventana de su sitio (un flotador que sube y baja, la cabina de un ascensor).
    `pose`: p → matriz que recoloca lo de dentro mientras la ventana es pequeña (0) y lo deja en su sitio al llenar la pantalla (1): la cabeza con su aire.
    `borroso`: el borde del recorte lleva desenfoque de movimiento al abrirse, como en el reel.
    `tarda`: 1.5 si con `R0` asoma el borde estirado de la imagen por la forma a mitad del zoom: lo de dentro se queda grande más tiempo.
    `viaja`: puesto sobre un plano de la persona: si un `Paso` se lleva ese plano, la ventana y lo dibujado en ella se van con él.
    """

    sitio_ = None  # lo que lo mueve `encaja.py`: (dónde estaba su espacio, el movimiento, cuánto lleva si viaja)

    def __init__(self, nombre, fuera, dentro, R, mueve, recorte=None, radio=26, R0=None, abre=None, cierra=None, detras=False, delante=(0, .5), vivo=0, pega=None, flota=None, viaja=False, pose=None, borroso=False, tarda=1.0):
        self.tarda, self.giro = tarda, {}
        self.viaja, self.pose, self.borroso = viaja, pose, borroso
        self.vivo, self.pega, self.flota = vivo, pega, flota or (lambda t: (0.0, 0.0))
        self.n, self.fuera, self.dentro, self.R, self.R0 = nombre, fuera, dentro, R, R0 or R
        self.mueve = sorted([(q[0], q[1], q[1] + q[2]) for q in mueve], key=lambda q: q[1])
        self.curvas = {q[1]: q[3] for q in mueve if len(q) > 3}
        self.radio, self.rec, self.detras, self.delante = radio, recorte, detras, delante
        self.abre, self.cierra = abre or (self.mueve[0][1] - 1e-6, self.mueve[0][1]), cierra or (1e9, 1e9)
        self.z1 = W / R[2]

    def p(self, t):
        v = 0.0 if self.mueve[0][0] == "entrar" else 1.0
        for k, a, b in self.mueve:
            if t >= a:
                e = self.curvas.get(a, curva_zoom)((t - a) / (b - a))
                v = e if k == "entrar" else 1 - e
        return v

    def medio(self, t):
        """La x del centro de la ventana: sobre ella se endereza lo que enseña cuando el vídeo va en espejo. Una que se abre por partes (varios círculos, uno detrás de otro) tiene que
        decir el suyo, el de todas abiertas: el de las que lleva se va corriendo, y lo de dentro cae fuera."""
        q = self.poligono(t)[:, 0]
        return (q.min() + q.max()) / 2

    def activo(self, t):
        return any(a <= t < b for _, a, b in self.mueve)

    def sitio(self, t):
        """`R` y `R0` en `t`: con `flota` (una función que da dx, dy) la ventana se mueve con su dibujo (un flotador, un ascensor)."""
        dx, dy = self.flota(t)
        return [(q[0] + dx, q[1] + dy, *q[2:]) for q in (self.R, self.R0)]

    def se_ve(self, t):
        return self.abre[0] <= t < self.cierra[1]

    def cam(self, t):
        if abs(self.z1 - 1) < 1e-6:
            return I3
        z = self.z1 ** self.p(t)
        k = (z - 1) / (self.z1 - 1)
        R = self.sitio(t)[0]
        return afin(z, -R[0] * self.z1 * k, -R[1] * self.z1 * k)

    def escala(self, t):
        if self.p(t) > .5:
            return 1.0
        e = suave((t - self.abre[0]) / max(1e-6, self.abre[1] - self.abre[0]))
        return max(1e-3, e * (1 - suave((t - self.cierra[0]) / max(1e-6, self.cierra[1] - self.cierra[0]))))

    def encoge(self, t):
        e = self.escala(t)
        R0 = self.sitio(t)[1]
        cx, cy = R0[0] + R0[2] / 2, R0[1] + R0[3] / 2
        return afin(e, cx * (1 - e), cy * (1 - e))

    def dentro_m(self, t):
        p = self.p(t)
        R, R0 = self.sitio(t)
        x, y, w = (R0[k] + (R[k] - R0[k]) * p ** self.tarda for k in (0, 1, 2))
        m = self.encoge(t) @ afin(w / W, x, y)
        return m @ self.pose(p) if self.pose else m

    def poligono(self, t):
        p = self.p(t)
        q = self.rec(p) if self.rec else redondeado(*self.R, self.radio * (1 - .55 * p))
        return aplica(self.encoge(t), np.asarray(q, float) + self.flota(t))


class Paso:
    """La cámara sigue a la línea y pasa de una escena a la de al lado: la de antes sale por un borde y la otra entra por el contrario.

    `de` y `a` son escenas con su sitio en `Video(sitios=…)`, en pantallas: {"prota": (0, 0), "hondo": (0, 1)} pone «hondo» justo debajo.
    En el reel dura 0,6 s, y la punta de la línea va siempre por delante de la cámara.
    """

    def __init__(self, nombre, de, a, t, dura=.6, curva=curva_paso, fino=1):
        """`fino`: cuántas veces más muestras de desenfoque (3 si algo va quieto en pantalla mientras la cámara baja)."""
        self.n, self.de, self.a, self.t0, self.t1, self.curva, self.fino = nombre, de, a, t, t + dura, curva, fino

    def e(self, t):
        return self.curva((t - self.t0) / (self.t1 - self.t0))


class Fogonazo:
    """La luz que se cuela y tapa un corte (0,2 s en el reel): barre de izquierda a derecha, quema y se va. El corte, en `t`."""

    def __init__(self, t, dura=.2):
        self.t, self.a, self.b = t, t - dura * .45, t + dura * .55

    def pinta(self, img, t):
        u = (t + .5 / FPS - self.a) / (self.b - self.a)
        if not 0 < u < 1:
            return img
        x = np.linspace(0, 1, 270, dtype=np.float32)
        # el frente entra por la izquierda hasta tapar todo y luego se retira hacia la izquierda, con el filo rojo
        f = min(1.35, 3.1 * u) if u < .5 else 1.45 - 2.6 * (u - .5)
        lleno = 1 / (1 + np.exp(-(f - x) / .028))
        filo = np.exp(-((x - f + .05) / .09) ** 2)
        k = min(1, 2.6 * math.sin(math.pi * u))
        c = lleno[:, None] * np.array([110, 196, 255], np.float32) * (.72 + .28 * x[::-1, None]) * k + filo[:, None] * np.array([6, 38, 150], np.float32) * k
        c = np.clip(np.repeat(c[None], 480, 0) * np.linspace(1.04, .88, 480, dtype=np.float32)[:, None, None], 0, 255).astype(np.uint8)
        c = cv2.resize(c, (img.shape[1], img.shape[0]), interpolation=cv2.INTER_LINEAR)
        return cv2.add(img, cv2.multiply(255 - img, c, scale=1 / 255))


class Velo:
    """Tiñe y oscurece lo que cae dentro de un polígono (el agua por debajo de una línea). `mult` = (azul, verde, rojo); `op(t)` de 0 a 1. El polígono puede moverse (una función del tiempo)."""

    sitio_ = None

    def __init__(self, poligono, mult, op, esp, suma=(0, 0, 0)):
        self.suma = suma  # color que añade: sobre algo negro, teñir no se ve
        self.q, self.mult, self.op, self.esp = poligono if callable(poligono) else np.asarray(poligono, float), mult, op, esp


MARCO = (68, 126, 944, 1736)  # el marco de la pantalla entera: por dentro de lo que enseña Reels, entre la hora y la cabecera y bajo la descripción


def enmarca(p, vueltas=2, semilla=1, amp=2.4, sep=11, fuera=4, dentro=15, radio=None, empieza="arriba-izq", zona=None):
    """El marco a mano de un portal, para cualquier momento del zoom: pegado por fuera a su caja cuando es pequeña y, cuando llena la pantalla,
    por dentro de lo que enseña Reels (`segura.MARCO`: corta 52 px por cada lado). `zona`: otra caja (x, y, ancho, alto) en la que quedarse, o False para ir por el borde.
    Si el portal se abre recortando (el arranque y el final), el marco va pegado al recuadro hasta que toca la zona y ahí se queda: mezclando las dos cajas asomaba una franja negra."""
    if zona is None:  # la pantalla llena, en las medidas del sitio donde está la ventana
        x, y, w, h = p.R
        zona = (x + MARCO[0] * w / W, y + MARCO[1] * h / H, MARCO[2] * w / W, MARCO[3] * h / H)

    def f(t):
        if zona and p.z1 < 1.01:
            k, q = p.p(t), p.poligono(t)
            (x0, y0), (x1, y1) = q.min(0) - fuera * (1 - k), q.max(0) + fuera * (1 - k)
            x0, y0, x1, y1 = max(x0, zona[0]), max(y0, zona[1]), min(x1, zona[0] + zona[2]), min(y1, zona[1] + zona[3])
            return T.marco(x0, y0, x1 - x0, y1 - y0, (radio or p.radio) * (1 - k) + 60 * k, vueltas, 0, empieza, semilla, amp, sep * (1 - 2 * k))
        k, z = p.p(t), p.z1 ** p.p(t)
        q = p.poligono(t)
        x, y = q.min(0)
        w, h = q.max(0) - [x, y]
        if zona:
            x, y, w, h = (a * (1 - k) + b * k for a, b in zip((x, y, w, h), zona))
            dentro_ = 0
        else:
            dentro_ = dentro
        d = fuera * (1 - k) - dentro_ * k / p.z1
        r = (radio or p.radio) * (1 - k) + 60 / p.z1 * k
        return T.marco(x, y, w, h, r, vueltas, d, empieza, semilla, amp, sep * (1 - k) - sep * k / p.z1)
    return f


def redondeado(x, y, w, h, r):
    arco = lambda cx, cy, a0: [(cx + r * math.cos(a), cy + r * math.sin(a)) for a in np.linspace(a0, a0 + math.pi / 2, 12)]
    return np.array(arco(x + r, y + r, math.pi) + arco(x + w - r, y + r, -math.pi / 2) + arco(x + w - r, y + h - r, 0) + arco(x + r, y + h - r, math.pi / 2))


# ── trazos ──────────────────────────────────────────────────────────────────────────────────────────────────────────

class Fig:
    """Una figura de la línea. `a`→`b`: cuándo la dibuja. `hasta`: hasta cuándo se queda entera antes de recogerse.

    Por defecto se recoge mientras se dibuja la siguiente. `borra=(t, dura)` la recoge antes, sin esperarla.
    `nuevo`: la línea entra de cero, sin enlace con la figura de antes (cuando el enlace cruzaría la cara).
    `ritmo`: otra forma de repartir el tiempo de la mano (por ejemplo `curva_paso`, para ir por delante de la cámara).
    """

    sitio_ = None  # lo que lo mueve `encaja.py`: (dónde estaba su espacio, el movimiento, cuánto lleva si viaja)
    calco_ = None  # (el `Suelto` que se queda pintado donde pasa la línea, cuánto va con él cada punto)

    def __init__(self, p, a, b, esp="pantalla", con=.2, hasta=None, recoge=None, detras=False, g=7.8, borra=None, nuevo=False, ritmo=None):
        self.ritmo = ritmo or mano
        self.p, self.a, self.b, self.esp, self.con, self.hasta, self.recoge = p, a, b, esp, con, hasta, recoge
        self.detras, self.g, self.borra, self.nuevo = detras, g, borra, nuevo


class Suelto:
    """Trazos aparte de la línea (cifras, iconos). Se dibujan en `dur` y se recogen por el mismo orden en `quita=(t, dura)`.

    `quita` con dura muy corta tiene que caer entre dos fotogramas (`M.entre(t)`), o uno sale a medio borrar.
    `recorte`: el nombre del portal que los tapa (un titular que aparece porque se abre el recorte, no porque se dibuje).
    `tapa`: un polígono (o varios, o una función del tiempo) que borra las rayas de lo dibujado antes: lo que está delante tapa lo de detrás.
    `masa`: muchos trazos de golpe (una multitud): salen uno detrás de otro, enteros, y se pintan en una sola pasada.
    """

    sitio_ = None  # lo que lo mueve `encaja.py`: (dónde estaba su espacio, el movimiento, cuánto lleva si viaja)

    def __init__(self, trazos, a, dur, esp="pantalla", quita=None, g=14, detras=False, mov=None, crece=.35, recorte=None, vivo=None, tapa=None, masa=False):
        self.recorte, self.tapa, self.masa = recorte, tapa, masa
        self.vivo = vivo if vivo is not None else .5 if isinstance(trazos, T.Letras) else 1.0  # en el reel las letras tiemblan la mitad
        self.tz = trazos if isinstance(trazos, list) else [trazos]
        self.a, self.dur, self.esp, self.quita, self.g, self.detras, self.mov, self.crece = a, dur, esp, quita, g, detras, mov, crece
        self.recta = False  # la pone `Video`

    @functools.cached_property
    def dice(self):
        """Lo que pone, aunque el guion lo anime letra a letra o haya juntado dos textos; None si es un dibujo."""
        return T.pone(self.tz, self.a + self.dur)

    def letras(self):
        """¿Hay que leerlo?"""
        return isinstance(self.tz, T.Letras) or any(isinstance(q, T.Letras) for q in self.tz) or self.dice is not None

    @functools.cached_property
    def lee(self):
        """Cuáles de sus trazos hay que leer: todos si es un texto; de un dibujo con una palabra dentro (un cartel: su caja y lo que pone), los de la palabra. Un signo suelto (el 1 de una tarjeta, un €) es parte del dibujo."""
        t = self.a + self.dur
        ts = [t, *np.linspace(t, max(t, self.quita[0] - .05 if self.quita else t + 3), 9)[1:]]  # la palabra puede salir un rato después que su caja
        pone = lambda q: next((getattr(p, "dice", None) for p in (map(q, ts) if callable(q) else [q]) if len(p)), None) or ""
        return [self.letras() or len(pone(q)) > 1 for q in self.tz]

    def puntos(self, t):
        o = [q(t) if callable(q) else q for q in self.tz]
        return o if self.recta else T.endereza(o, t)  # en una pantalla que el espejo ya endereza entera, no se voltea dos veces

    def tramo(self, t):
        u1 = mano((t - self.a) / self.dur)
        u0 = mano((t - self.quita[0]) / self.quita[1]) if self.quita else 0.0
        return u0, u1


class Panel:
    """Una caja oscura (una pantalla de proyector, una pizarra) entre el fondo y la persona."""

    sitio_ = None

    def __init__(self, caja, a, b, op=.6, esp="pantalla", radio=20):
        self.c, self.a, self.b, self.op, self.esp, self.r = caja, a, b, op, esp, radio


class Linea:
    def __init__(self, figs):
        self.f = figs

    def liga(self, v):
        """Reparte el tiempo entre el enlace y la figura según su largo, para que la mano lleve un ritmo seguido."""
        self.v = v
        self.s, self.rc, self.q, self.z, self.rq = [None], [0], [None], [None], [0]
        for k in range(1, len(self.f)):
            F, A = self.f[k], self.f[k - 1]
            s = max(A.b, F.a - F.con)
            self.s.append(s)
            lc, lf, la = (T.largos(self.parte(j, max(F.a, s)))[-1] for j in (2 * k - 1, 2 * k, 2 * k - 2))
            self.rc.append(min(.8, lc / max(1, lc + lf)))
            q = max(s + .07, A.hasta if A.hasta is not None else 0, self.z[-1] or 0)
            self.q.append(q)
            self.z.append(q + (A.recoge or max(.3, min(.8, F.b - q))))
            self.rq.append(la / max(1, la + lc))

    def fig(self, k, t):
        F = self.f[k]
        p = F.p(t) if callable(F.p) else F.p
        p = p if self.v.recta(F.esp) else T.endereza([p], t)[0]
        o = aplica(self.v.tr(F.esp, t, F), p)
        if F.calco_ and len(F.calco_[1]) == len(p):  # el trozo que dibuja algo que se queda (el borde de un globo) va a donde esté ese algo
            s, w = F.calco_
            m = self.v.tr(s.esp, t, s)
            if s.esp != F.esp:  # cada uno en su espacio: el globo, en su ventana, y ella, en el plano
                m = m @ np.linalg.inv(self.v.tr(s.esp, t)) @ self.v.tr(F.esp, t)
            o = o + (aplica(m @ s.mov(t) if s.mov else m, p) - o) * w[:, None]
        return o

    def parte(self, j, t):
        if j % 2 == 0:
            return self.fig(j // 2, t)
        a, b = self.fig((j - 1) // 2, t), self.fig((j + 1) // 2, t)
        if self.f[(j + 1) // 2].nuevo:
            return np.vstack([b[:1], b[:1]])
        lim = lambda q: np.clip(q, [-160, -160], [W + 160, H + 160])
        p0, p1 = lim(a[-1]), lim(b[0])
        d = np.hypot(*(p1 - p0))
        u = lambda q: q / max(1e-6, np.hypot(*q))
        k = min(300, d * .45)
        c0, c1 = p0 + u(a[-1] - a[-min(4, len(a))]) * k, p1 - u(b[min(3, len(b) - 1)] - b[0]) * k
        x = np.linspace(0, 1, max(8, int(d / 14)))[:, None]
        return (1 - x) ** 3 * p0 + 3 * (1 - x) ** 2 * x * c0 + 3 * (1 - x) * x**2 * c1 + x**3 * p1

    def cabeza(self, t):
        F = self.f[0]
        if t < F.a:
            return 0.0
        v = mano((t - F.a) / (F.b - F.a))
        for k in range(1, len(self.f)):
            if t < self.s[k]:
                break
            e, r = self.f[k].ritmo((t - self.s[k]) / (self.f[k].b - self.s[k])), self.rc[k]
            v = 2 * k - 1 + e / r if e < r else 2 * k + (e - r) / (1 - r)
            v = min(v, 2 * k + 1)
        return v

    def cola(self, t):
        v = 0.0
        for k in range(1, len(self.f)):
            if t < self.q[k]:
                break
            e, r = mano((t - self.q[k]) / (self.z[k] - self.q[k])), self.rq[k]
            v = 2 * k - 2 + (e / r if e < r else 1 + (e - r) / max(1e-6, 1 - r))
        for k, F in enumerate(self.f):
            if F.borra and t >= F.borra[0]:
                v = max(v, 2 * k + mano((t - F.borra[0]) / F.borra[1]))
        u = self.f[-1]
        if u.recoge and u.hasta is not None and t >= u.hasta:
            v = max(v, 2 * len(self.f) - 2 + mano((t - u.hasta) / u.recoge))
        return v

    def trozos(self, t):
        """[(puntos en pantalla, detrás, grosor, es la cola, es la cabeza)]."""
        if not self.f:  # un guion que aún no tiene línea
            return []
        a, b = self.cola(t), self.cabeza(t)
        out, suelta = [], False
        for j in range(int(a), min(int(math.ceil(b)), 2 * len(self.f) - 1)):
            F = self.f[(j + 1) // 2]
            if j % 2 and F.nuevo:
                suelta = True  # aquí la mano se levantó: lo de antes y lo de después no se pegan
                continue
            p = T.corta(self.parte(j, t), max(0, a - j), min(1, b - j))
            if len(p) > 1:
                out.append([p, F.detras, F.g(t) if callable(F.g) else F.g, j == int(a), j == int(math.ceil(b)) - 1, suelta])
                suelta = False
        # los trozos seguidos con el mismo trato se pintan de una vez, para que no se note la junta
        r = []
        for q in out:
            if r and r[-1][1] == q[1] and r[-1][2] == q[2] and not q[5]:
                r[-1][0], r[-1][4] = np.vstack([r[-1][0], q[0]]), q[4]
            else:
                r.append(q)
        return [q[:5] for q in r]


# ── el vídeo ────────────────────────────────────────────────────────────────────────────────────────────────────────

class Video:
    def __init__(self, dura, escenas, portales, linea, sueltos=(), paneles=(), palabras=(), empieza="prota", fuente="/System/Library/Fonts/SFNSMono.ttf", cuerpo=50, sub_y=.61, sombra=.42, muestras=12, pasos=(), sitios=None, velos=(), fogonazos=(), vivo=2.5, cada=4, cristales=(), corrido=0, coloca=True):
        """`coloca`: mete en la zona segura de Instagram lo que el guion haya dejado fuera (`encaja.py`). Lo que ya está dentro no se mueve."""
        self.cris = list(cristales)
        self.vivo, self.cada, self.corrido, self.encajado = vivo, cada, corrido, []
        self.sombra, self.muestras = sombra, muestras
        self.pasos, self.sitios, self.velos, self.fog = sorted(pasos, key=lambda q: q.t0), sitios or {}, list(velos), list(fogonazos)
        self.dura, self.esc, self.por, self.lin, self.sue, self.pan = dura, escenas, portales, Linea(linea), list(sueltos), list(paneles)
        self.pp = {p.n: p for p in portales}
        self.mov = sorted([(a, b, k, p) for p in portales for k, a, b in p.mueve] + [(p.t0, p.t1, "paso", p) for p in self.pasos], key=lambda q: q[0])
        self.empieza, self.sub_y, self.cuerpo, self.fuente = empieza, sub_y, cuerpo, fuente
        self.pal, self._sub = junta_cortas(palabras), {}
        self.leves, self.enteras = {}, {}  # enteras: {pantalla sin persona: sus encuadres}, los pone `pantalla.py`
        for q in self.sue:
            q.recta = self.recta(q.esp)
        self.lin.liga(self)
        if coloca:
            import encaja
            encaja.coloca(self)

    def vista(self, t):
        """(escena que se ve, portal en marcha o None). En un `Paso`, la escena de la que sale."""
        cur = self.empieza
        for a, b, k, p in self.mov:
            if t < a:
                break
            if k == "paso":
                if t < b:
                    return p.de, None
                cur = p.a
                continue
            if t < b:
                return p.fuera, p
            cur = p.dentro if k == "entrar" else p.fuera
        return cur, None

    def paso(self, t):
        return next((p for p in self.pasos if p.t0 <= t < p.t1), None)

    def camara(self, t):
        """Dónde está la cámara en el plano de las escenas (`sitios`), en píxeles."""
        p, s = self.paso(t), lambda n: np.array(self.sitios.get(n, (0, 0)), float) * [W, H]
        if p:
            return s(p.de) + (s(p.a) - s(p.de)) * p.e(t)
        return s(self.vista(t)[0])

    def tr(self, esp, t, q=None):
        """De un espacio a la pantalla. `q`: lo que se dibuja en él; si `encaja.py` lo ha movido, con su movimiento, que se deshace al meterse la cámara en una ventana."""
        s = q.sitio_ if q is not None else None
        if esp == "pantalla":
            return self.frente(t) @ movido(s, t) if s else self.frente(t)
        lado, n = esp.split(":")
        if (VA.N or s or self.enteras) and lado in ("en", "lienzo"):
            act, E = self.vista(t)[1], self.esc[n].cam(t) if lado == "lienzo" else I3
            m = self.cam(act, t) if act and act.fuera == n and (act.viaja or lado == "lienzo") else I3
            return self.rueda(t) @ self.lugar(n, t) @ self.entera(n, t) @ self.sitia(s, n, t, E) @ self.leve(n, t) @ m @ self.derecha(n, t) @ E
        if s and lado != "fuera":
            return self.tr(esp, t) @ np.linalg.inv(s[0]) @ movido(s, t) @ s[0]
        if lado == "en":  # lo dibujado sobre un plano se va con él, y crece con él si la cámara se mete en una de sus ventanas
            act = self.vista(t)[1]
            return (self.cam(act, t) if act and act.viaja and act.fuera == n else I3) @ self.lugar(n, t) @ self.derecha(n, t)
        if lado == "lienzo":
            act = self.vista(t)[1]
            return (self.cam(act, t) if act and act.fuera == n else I3) @ self.tr(f"en:{n}", t) @ self.esc[n].cam(t)
        p = self.pp[n]
        if lado == "fuera":
            return self.pegado(p, t, s) @ self.cam(p, t) @ self.derecha(p.fuera, t)
        m = self.pegado(p, t) @ self.cam(p, t) @ self.dentro_m(p, t) @ self.entera(p.dentro, t) @ self.derecha(p.dentro, t, p)
        return m @ self.esc[p.dentro].mueve(t) if lado == "tira" else m

    def derecha(self, n, t, p=None):
        """Con espejo, lo que hay que voltear una pantalla (una app, una foto, un logo) para que se lea del derecho: entera sobre su centro o, vista por la ventana `p`, sobre el de
        la ventana, y así enseña el mismo trozo. Lo dibujado en ella va con ella. La persona y los fondos lisos no se enderezan."""
        if not RE.ESPEJO or not isinstance(self.esc[n], (Tira, Rejilla, Clips, Diapos)):
            return I3
        x = W / 2
        if p:
            m = p.dentro_m(t)
            x = (p.medio(t) - m[0, 2]) / m[0, 0]
        return np.array([[-1, 0, 2 * x], [0, 1, 0], [0, 0, 1.0]])

    def recta(self, esp):
        """¿Lo dibujado en `esp` ya se lee del derecho con espejo, porque su pantalla se endereza entera (`derecha`)?"""
        if not RE.ESPEJO or esp == "pantalla":
            return False
        lado, n = esp.split(":")
        n = n if lado in ("en", "lienzo") else self.pp[n].fuera if lado == "fuera" else self.pp[n].dentro
        return isinstance(self.esc[n], (Tira, Rejilla, Clips, Diapos))

    def cam(self, p, t):
        """La cámara que se mete en la ventana `p`. Si está puesta sobre una pantalla que el espejo endereza, la ventana se queda en su sitio de esa pantalla: con su marco, que se
        dibuja en «fuera:», y con el hueco que la pantalla le deja."""
        m = p.cam(t)
        return VUELTA @ m @ VUELTA if self.recta(f"fuera:{p.n}") else m

    def hueco(self, p, t):
        """El polígono de la ventana `p`, donde se ve."""
        q = p.poligono(t)
        return aplica(VUELTA, q) if self.recta(f"fuera:{p.n}") else q

    def dentro_m(self, p, t):
        """Dónde cae lo de dentro de la ventana `p`: enseña el mismo trozo que sin espejo. Si es la persona y `encaja.py` la había apartado para hacer sitio, dentro de la ventana vuelve a su encuadre."""
        m, P = p.dentro_m(t), self.esc[p.dentro]
        if isinstance(P, Persona) and P.aparte and (d := P.aparte.get(P.tramo(int(t * FPS + 1e-6)))) is not None:
            m = m @ eleva(np.linalg.inv(d), 1 - p.p(t))
        return afin(1, W - 2 * p.medio(t), 0) @ m if self.recta(f"fuera:{p.n}") else m

    def lugar(self, n, t):
        """Lo que está desplazada la escena `n` respecto a la cámara, según su sitio."""
        return afin(1, *(np.array(self.sitios.get(n, (0, 0)), float) * [W, H] - self.camara(t)))

    def pegado(self, p, t, sitio="suyo"):
        """Lo que se ha movido el lienzo (o el plano que un `Paso` se lleva) desde la vista a la que está pegado un portal, y lo que `encaja.py` ha movido la ventana.
        `sitio`: el de algo dibujado sobre ella, que puede ser otro."""
        q = p.sitio_ if sitio == "suyo" else sitio
        if VA.N or q or self.enteras:
            E = self.esc[p.fuera].cam(t) @ np.linalg.inv(p.pega) if p.pega is not None and not p.viaja else I3
            toda = p.R[2] >= W and p.R[3] >= H  # una ola que tapa la pantalla: lo que trae no se encoge con lo que se va
            return self.rueda(t) @ (self.lugar(p.fuera, t) if p.viaja else I3) @ (I3 if toda else self.entera(p.fuera, t)) @ self.sitia(q, p.fuera, t, E, p, sitio != 'suyo' and np.abs(p.cam(t) - I3).max() < 1e-3) @ self.leve(p.fuera, t) @ E
        if p.viaja:
            return self.lugar(p.fuera, t)
        return I3 if p.pega is None else self.esc[p.fuera].cam(t) @ np.linalg.inv(p.pega)

    def entera(self, n, t):
        """El encuadre de la pantalla `n` (`pantalla.py`): entera cuando es la que se ve, y a medias mientras la cámara entra en ella o sale por una de sus ventanas."""
        q = self.enteras.get(n)
        if not q:
            return I3
        (cur, act), p = self.vista(t), self.paso(t)
        k = (1 - act.p(t) if act.fuera == n else act.p(t) if act.dentro == n else 0) if act else (p.e(t) if n == p.a else 1 - p.e(t) if n == p.de else 0) if p else cur == n
        return eleva(PA.encuadre(q, t), float(k)) if k > 0 else I3

    def frente(self, t):
        """El encuadre de lo dibujado en el espacio de la pantalla: el de la escena que se ve; mientras se pasa de una a otra, va del de una al de la otra."""
        if not self.enteras:
            return I3
        (cur, act), p = self.vista(t), self.paso(t)
        if p:
            a, b = (PA.encuadre(self.enteras[n], t) if self.enteras.get(n) else I3 for n in (p.de, p.a))
            return a + (b - a) * p.e(t)
        return self.entera(act.fuera, t) @ self.entera(act.dentro, t) if act else self.entera(cur, t)

    def sangra(self, m, p):
        """Un polígono puesto en pantalla: los puntos que estaban en el borde o más allá siguen fuera, para que al encuadrar no asome el corte."""
        p = np.asarray(p, float)
        q = aplica(m, p)
        if self.enteras:
            for k, lado in ((0, W), (1, H)):
                q[:, k] = np.where(p[:, k] <= 1, np.minimum(q[:, k], p[:, k]), np.where(p[:, k] >= lado - 1, np.maximum(q[:, k], p[:, k]), q[:, k]))
        return q

    def va_con(self, s, p):
        """¿El recorte `p` es un hueco hecho para lo escrito (el cristal de una lupa), que va con ello si se mueve? El que ocupa la pantalla (el arranque) o es una ventana de verdad se queda donde está."""
        if p.fuera != p.dentro or p.sitio_:
            return False
        q = p.poligono((s.a + s.dur + (s.quita[0] if s.quita else self.dura)) / 2)
        return bool(np.prod(np.ptp(q, 0)) < .45 * W * H)

    def sitia(self, q, n, t, E=I3, p=None, queda=False):
        """Lo que `encaja.py` ha movido algo dibujado sobre la escena `n`, medido en la pantalla. `E`: lo que lleva movido la cámara de su lienzo, si está en uno. Al meterse la cámara en una ventana se deshace."""
        if not q:
            return I3
        act, X = self.vista(t)[1], E @ np.linalg.inv(q[0])
        act = act if act and act.fuera == n else p
        return X @ eleva(movido(q, t), 1 - act.p(t) if act and not queda else 1) @ np.linalg.inv(X)

    def leve(self, n, t):
        """Lo que esta versión mueve, gira y cambia de tamaño lo dibujado sobre la escena `n` en la toma de `t`. Al meterse la cámara en una ventana se endereza."""
        q = [m for a, m in self.leves.get(n, ()) if a <= t + 1e-6][-1:]
        if not q or q[0] is None:
            return I3
        cur, act = self.vista(t)
        if not act and cur != n and not self.paso(t):  # ya se está dentro de una ventana suya
            return I3
        return VA.matriz(q[0], 1 - act.p(t) if act and act.fuera == n else 1.0)

    def rueda(self, t):
        """Lo que gira la cámara al meterse en una ventana o salir de ella, si esta versión entra girando."""
        act = self.vista(t)[1]
        gi = next((act.giro.get(a, 0) for _, a, b in act.mueve if a <= t < b), 0) if act else 0
        return VA.matriz(((W / 2, H / 2), gi * math.sin(math.pi * min(1, max(0, act.p(t)))) ** 1.6, 1.0, 0, 0)) if gi else I3

    def personas(self, t):
        """[(escena, su matriz en pantalla)] de quien se ve en este momento: dos a la vez mientras la cámara pasa de una toma a otra."""
        cur, act = self.vista(t)
        es = lambda n: isinstance(self.esc[n], Persona)
        q = self.paso(t)
        if q:
            return [(self.esc[n], self.lugar(n, t)) for n in (q.de, q.a) if es(n)]  # como se pinta: lo que esta versión mueve los dibujos no va con ella
        o = [(self.esc[cur], self.rueda(t) @ self.cam(act, t) if act else I3)] if es(cur) else []
        return o + [(self.esc[p.dentro], self.pegado(p, t) @ self.cam(p, t) @ self.dentro_m(p, t)) for p in self.por if es(p.dentro) and p.fuera == cur and p.se_ve(t)]

    def presencia(self, cada=.1):
        """(% del tiempo con la persona llenando la pantalla, % en una ventana, % sin ella). En el reel, 100 / 0 / 0; el editor quiere el negro como excepción."""
        o = [0, 0, 0]
        for t in np.arange(0, self.dura, cada):
            cur, act = self.vista(t)
            if isinstance(self.esc[cur], Persona) or self.paso(t):
                o[0] += 1
                continue
            z, C = np.zeros((192, 108), np.uint8), self.cam(act, t) if act else I3
            for p in self.por:
                if p.fuera == cur and p.se_ve(t) and isinstance(self.esc[p.dentro], Persona):
                    cv2.fillPoly(z, [np.round(aplica(afin(.1) @ self.pegado(p, t) @ C, self.hueco(p, t))).astype(np.int32)], 255)
            k = (z > 0).mean()
            o[0 if k > .45 else 1 if k > .03 else 2] += 1
        return tuple(100 * q / sum(o) for q in o)

    def persona_m(self, t):
        q = self.personas(t)
        return q[0][1] if q else None

    def compone(self, t, S, ctx_t):
        ww, hh = int(W * S), int(H * S)
        img = lienzo(hh, ww)
        G = afin(S)
        cur, act = self.vista(t)
        C = self.cam(act, t) if act else I3
        E = self.esc
        E[cur].pinta(img, G @ self.rueda(t) @ self.entera(cur, t) @ C @ self.derecha(cur, t), ctx_t if cur != "webs" else t)
        q = self.paso(t)
        if q:  # las dos escenas, una pegada a la otra por el borde
            a, b = (np.round(self.lugar(n, t)[:2, 2] * S).astype(int) for n in (q.de, q.a))
            img[:] = 0
            for n, (dx, dy) in ((q.de, a), (q.a, b)):
                x0, y0, x1, y1 = max(0, dx), max(0, dy), min(ww, ww + dx), min(hh, hh + dy)
                if x1 > x0 and y1 > y0:
                    v = lienzo(y1 - y0, x1 - x0)
                    E[n].pinta(v, afin(1, dx - x0, dy - y0) @ G @ self.entera(n, t) @ self.derecha(n, t), ctx_t)
                    img[y0:y1, x0:x1] = v
        for c in self.cris:
            if c.a <= t < c.b and cur == c.de:
                self.mira(img, c, t, G, ctx_t)
        for v in self.velos:
            o = v.op(t)
            if o > 0:
                z = np.zeros((hh, ww), np.uint8)
                cv2.fillPoly(z, [np.round(aplica(G, self.sangra(self.tr(v.esp, t, v), v.q(t) if callable(v.q) else v.q)) * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)
                img = cv2.multiply(img, cv2.merge([255 - cv2.convertScaleAbs(z, alpha=o * (1 - k)) for k in v.mult]), scale=1 / 255)
                if any(v.suma):
                    img = cv2.add(img, cv2.merge([cv2.convertScaleAbs(z, alpha=o * k / 255) for k in v.suma]))
        for pa in self.pan:
            if pa.a <= t < pa.b:
                o = pa.op * suave((t - pa.a) / .25) * (1 - suave((t - pa.b + .25) / .25))
                z = np.zeros((hh, ww), np.uint8)
                cv2.fillPoly(z, [np.round(aplica(G, self.sangra(self.tr(pa.esp, t, pa), redondeado(*pa.c, pa.r))) * 16).astype(np.int32)], int(255 * o), cv2.LINE_AA, 4)
                z = self.sin_persona(z, t, G)
                img = cv2.multiply(img, cv2.merge([255 - z] * 3), scale=1 / 255)
        for p in self.por:
            if not p.se_ve(t) or (p.fuera not in (q.de, q.a) or not p.viaja if q else p.fuera != cur):
                continue
            C1 = self.pegado(p, t) @ C
            o = aplica(C1, self.hueco(p, t))
            o = (self.hierve(o, ctx_t, p.vivo) if p.vivo else o) * S
            x0, y0 = np.maximum(0, np.floor(o.min(0)).astype(int) - 1)
            x1, y1 = np.minimum([ww, hh], np.ceil(o.max(0)).astype(int) + 2)
            if x1 - x0 < 3 or y1 - y0 < 3:
                continue
            z = np.zeros((y1 - y0, x1 - x0), np.uint8)
            cv2.fillPoly(z, [np.round((o - [x0, y0]) * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)
            v = lienzo(y1 - y0, x1 - x0)
            E[p.dentro].pinta(v, afin(1, -x0, -y0) @ G @ C1 @ self.dentro_m(p, t) @ self.entera(p.dentro, t) @ self.derecha(p.dentro, t, p), t if p.dentro == "webs" else ctx_t)
            a, b = p.delante
            if p.detras and p.p(t) < b:
                full = np.zeros((hh, ww), np.uint8)
                full[y0:y1, x0:x1] = z
                z = self.sin_persona(full, t, G, min(1, (b - p.p(t)) / (b - a)))[y0:y1, x0:x1]
            d = img[y0:y1, x0:x1].copy()
            mezcla(d, v, z)
            img[y0:y1, x0:x1] = d
        self.traza(img, t, S, G, ctx_t)
        return img

    def mira(self, img, c, t, G, ctx_t):
        """Pinta un `Cristal`."""
        E, m, b = self.esc[c.de], self.tr(f"en:{c.de}", t), self.tr(f"en:{c.de}", t, c)
        (cx, cy), = aplica(np.linalg.inv(m) @ b, np.array([c.centro(t)], float))
        hh, ww = img.shape[:2]
        q = aplica(G, self.hierve(aplica(b, c.borde(t)), ctx_t))
        x0, y0 = np.maximum(0, np.floor(q.min(0)).astype(int) - 1)
        x1, y1 = np.minimum([ww, hh], np.ceil(q.max(0)).astype(int) + 2)
        if x1 - x0 < 3 or y1 - y0 < 3:
            return
        k = E.clara[2]
        m = afin(1, -x0, -y0) @ G @ m @ afin(k, cx * (1 - k), cy * (1 - k))  # aumenta desde el centro del cristal
        z, dentro = np.zeros((2, y1 - y0, x1 - x0), np.uint8)
        cv2.fillPoly(z, [np.round((q - [x0, y0]) * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)
        cv2.fillPoly(dentro, [np.round(aplica(m, np.array([[0, 0], [W, 0], [W, H], [0, H]], float)) * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)
        v = E.cla.pinta(m @ afin(1 / k), (x1 - x0, y1 - y0), borde=cv2.BORDER_REPLICATE)
        d = img[y0:y1, x0:x1].copy()
        mezcla(d, v, cv2.min(z, dentro))
        img[y0:y1, x0:x1] = d

    def reloj(self, t):
        """El número de dibujo del temblor. En los hooks que no son el 1 va por el reloj del cuerpo (`corrido`), para que el cuerpo sea igual, fotograma a fotograma, que el del 1."""
        return (int(round(t * FPS)) - self.corrido) // self.cada % 4096

    def hierve(self, p, t, k=1.0):
        """La raya se vuelve a trazar cada `cada` fotogramas con otro temblor. `t` es el del fotograma, no el de cada muestra del desenfoque."""
        return T.hierve(p, self.reloj(t), self.vivo * k) if self.vivo else p

    def sin_persona(self, z, t, G, k=1.0):
        for e, m in self.personas(t):
            s = e.sil.pinta(G @ m, (z.shape[1], z.shape[0]))
            z = cv2.multiply(z, 255 - (s if k >= 1 else cv2.convertScaleAbs(s, alpha=k)), scale=1 / 255)
        return z

    def traza(self, img, t, S, G, ctx_t):
        capas = {False: None, "cabeza": None, True: None}

        def capa(d):
            if capas[d] is None:
                capas[d] = np.zeros(img.shape[:2], np.uint8)
            return capas[d]
        for p, d, g, ini, fin in self.lin.trozos(t):
            T.pinta(capa(d), self.hierve(p, ctx_t) * S, g * S, ini, fin)
        for s in self.sue:
            u0, u1 = s.tramo(t)
            if u1 <= 0 or u0 >= 1:
                continue
            m = self.tr(s.esp, t, s)
            if s.mov:
                m = m @ s.mov(t)
            if s.tapa is not None and u0 <= 0:
                q = s.tapa(t) if callable(s.tapa) else s.tapa
                for k in q if isinstance(q, list) else [q]:
                    cv2.fillPoly(capa(s.detras), [np.round(aplica(G @ m, k) * 16).astype(np.int32)], 0, cv2.LINE_AA, 4)
            if s.masa:
                q = s.puntos(t)
                q = q[int(len(q) * max(0, u0)):int(math.ceil(len(q) * min(1, u1)))]
                if q:
                    c, n = aplica(m, np.vstack(q)), np.cumsum([len(k) for k in q])[:-1]
                    c = T.hierve(c, self.reloj(ctx_t), self.vivo * s.vivo * min(1, abs(m[0, 0])), suelto=True) if self.vivo else c
                    cv2.polylines(capa(s.detras), [np.round(k * S * 16).astype(np.int32) for k in np.split(c, n)], False, 255, max(1, int(round(s.g * abs(m[0, 0]) ** s.crece * S))), cv2.LINE_AA, 4)
                continue
            tz = [aplica(m, q) for q in s.puntos(t) if len(q)]
            if not tz:  # aún no hay nada que pintar
                continue
            la = np.array([T.largos(q)[-1] for q in tz])
            ac = np.concatenate([[0], np.cumsum(la)]) / la.sum()
            g = s.g * abs(m[0, 0]) ** s.crece
            lado = max(np.ptp(np.vstack(tz), 0))
            z = capa(s.detras) if not s.recorte else np.zeros(img.shape[:2], np.uint8)
            for i, q in enumerate(tz):
                a, b = ((u - ac[i]) / max(1e-9, ac[i + 1] - ac[i]) for u in (u0, u1))
                c = T.corta(q, max(0, a), min(1, b))
                if len(c) > 1:
                    T.pinta(z, self.hierve(c, ctx_t, s.vivo * min(1, lado / 150)) * S, g * S)
            if s.recorte:
                p, k = self.pp[s.recorte], np.zeros(img.shape[:2], np.uint8)
                m = self.tr(s.esp, t, s) if self.va_con(s, p) else self.pegado(p, t) @ self.cam(p, t)
                cv2.fillPoly(k, [np.round(aplica(G @ m, self.hueco(p, t)) * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)
                cv2.max(capa(s.detras), cv2.min(z, k), capa(s.detras))
        if capas[True] is not None:
            capas[True] = self.sin_persona(capas[True], t, G)
        if capas["cabeza"] is not None:  # por detrás de la cabeza y por delante del cuerpo
            q, z = self.personas(t), capas["cabeza"]
            m, c = (q[0][1], q[0][0].cara(t)) if q else (None, None)
            if c is not None:
                y = int(aplica(m, c[2:][None])[0, 1] * S)
                capas["cabeza"] = np.vstack([self.sin_persona(z, t, G)[:max(0, y)], z[max(0, y):]])
        for z in capas.values():
            if z is not None:
                if self.sombra:  # una sombra corta y suave: sin ella la línea se pierde sobre lo claro
                    q = cv2.resize(z, None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA)
                    q = cv2.GaussianBlur(q, (0, 0), 2.6 * S)
                    q = cv2.resize(cv2.convertScaleAbs(q, alpha=self.sombra * 1.5), (img.shape[1], img.shape[0]), interpolation=cv2.INTER_LINEAR)
                    cv2.multiply(img, 255 - cv2.merge([q, q, q]), img, scale=1 / 255)
                cv2.add(img, cv2.multiply(255 - img, cv2.merge([z, z, z]), scale=1 / 255), img)

    def subtitulo(self, img, t, S):
        for w in self.pal:
            if w["t"] <= t + 1e-6 < w["f"]:
                break
        else:
            return
        k = w["p"]
        if k not in self._sub:
            f = ImageFont.truetype(self.fuente, int(self.cuerpo * S))
            f.set_variation_by_name("Bold")
            an, m = f.getlength(k), int(26 * S)
            tam = (int(an) + 2 * m, int(self.cuerpo * 1.5 * S) + 2 * m)
            l = Image.new("L", tam, 0)
            ImageDraw.Draw(l).text((m, m), k, 255, f)
            som = l.filter(ImageFilter.GaussianBlur(7 * S))
            self._sub[k] = np.asarray(l), np.clip(np.asarray(som, np.float32) * .95, 0, 255).astype(np.uint8)
        l, som = self._sub[k]
        h, a = l.shape
        x, y = (img.shape[1] - a) // 2, int((self.sub_y(t) if callable(self.sub_y) else self.sub_y) * img.shape[0]) - h // 2
        z = img[y:y + h, x:x + a]
        z = cv2.multiply(z, 255 - cv2.merge([som] * 3), scale=1 / 255)
        img[y:y + h, x:x + a] = cv2.add(z, cv2.multiply(255 - z, cv2.merge([l] * 3), scale=1 / 255))

    def corre(self, t):
        """Cuánto se mueve la cámara en un fotograma, en píxeles de 1080 (para el desenfoque)."""
        h = .5 / FPS
        q = np.array([[60., 60], [W - 60, H - 60], [60, H - 60], [W - 60, 60]])
        cur, act = self.vista(t)
        d = 0
        if self.paso(t):
            d = float(np.abs(self.camara(t + h) - self.camara(t - h)).max())
            for c in self.cris:  # una lupa que cae por delante de la cámara puede ir más deprisa que ella
                if c.a <= t < c.b:
                    u, v = (aplica(self.tr(f"en:{c.de}", t + k, c), np.array([c.centro(t + k)], float)) for k in (-h, h))
                    d = max(d, float(np.abs(v - u).max()))
            return d
        if act:
            a, b = np.linalg.inv(self.rueda(t - h) @ self.cam(act, t - h) @ self.dentro_m(act, t - h)), self.rueda(t + h) @ self.cam(act, t + h) @ self.dentro_m(act, t + h)
            d = np.abs(aplica(b @ a, q) - q).max()
            if act.borroso:
                d = max(d, np.abs(self.hueco(act, t + h) - self.hueco(act, t - h)).max())
        if isinstance(self.esc[cur], Lienzo):
            a, b = (self.tr(f"lienzo:{cur}", t + k) for k in (-h, h))
            d = max(d, np.abs(aplica(b @ np.linalg.inv(a), q) - q).max())
        if cur == "webs":
            d = max(d, abs(self.esc["webs"].baja(t + h) - self.esc["webs"].baja(t - h)) * H)
        return d

    def fotograma(self, f, S=1.0, obturador=.62):
        t = f / FPS
        cur, act = self.vista(t)
        q = self.paso(t)
        ven = set()
        for u in (t, t - .5 * obturador / FPS, t + .5 * obturador / FPS):  # también lo que se abre a mitad del fotograma
            c, k = self.vista(u)[0], self.paso(u)
            ven |= {c} | {p.dentro for p in self.por if (p.fuera == c or k and p.viaja and p.fuera == k.a) and p.se_ve(u)} | ({k.a} if k else set())
        for n in ven:
            self.esc[n].prepara(t)
        d = self.corre(t) * obturador
        n = min(self.muestras * ((2 if act else 3) if isinstance(self.esc[cur], Lienzo) else q.fino if q else 3 if act and act.viaja else 1), int(math.ceil(d / 6)))
        if n <= 1:
            img = self.compone(t, S, t)
        else:
            ac = None
            for i in range(n):
                x = self.compone(t + ((i + .5) / n - .5) * obturador / FPS, S, t)
                ac = np.zeros(x.shape, np.float32) if ac is None else ac
                cv2.accumulate(x, ac)
            img = cv2.convertScaleAbs(ac, alpha=1 / n)
            if q and d * S / n > 2:  # entre muestra y muestra queda un hueco: se rellena en la dirección del movimiento
                k = int(d * S / n) | 1
                k = (k, 1) if self.sitios[q.de][1] == self.sitios[q.a][1] else (1, k)
                img = cv2.blur(cv2.blur(img, k), k)
        for g in self.fog:
            img = g.pinta(img, t)
        if RE.ESPEJO:
            img = cv2.flip(img, 1)
        self.subtitulo(img, t, S)
        return img


def junta_cortas(ws):
    """Una palabra cada vez; las que duran menos de 0,13 s se leen con la siguiente."""
    ws = [dict(w) for w in ws]
    out, i = [], 0
    while i < len(ws):
        w = ws[i]
        while i + 1 < len(ws) and ws[i + 1]["t"] - w["t"] < .13 and len(w["p"]) + len(ws[i + 1]["p"]) < 14 and w["p"][-1] not in ".,":
            i += 1
            w = {"t": w["t"], "f": ws[i]["f"], "p": w["p"] + " " + ws[i]["p"]}
        out.append(w)
        i += 1
    for a, b in zip(out, out[1:]):
        a["f"] = b["t"] if b["t"] - a["f"] < .3 else a["f"] + .12
    for w in out:
        w["p"] = w["p"].strip(" .,")
    return out


# ── sacar el vídeo ──────────────────────────────────────────────────────────────────────────────────────────────────

A_ENTREGA = ("scale=1080:1920:flags=lanczos+accurate_rnd+full_chroma_int:out_color_matrix=bt709:out_range=tv,format=yuv444p,"
             "unsharp=5:5:0.25:5:5:0,format=yuv420p")  # la bajada de 4K a 1080


def escribe(video, f0, f1, S, salida, tasa="12M", entrega=False):
    """`entrega`: lo pintado en 4K baja aquí mismo a 1080 y se guarda sin pérdida; lo comprime una sola vez `exporta.py`, al juntar los trozos."""
    vf, cod = (A_ENTREGA, ["libx264", "-qp", "0", "-preset", "ultrafast"]) if entrega else ("scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", ["h264_videotoolbox", "-b:v", tasa])
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{int(W * S)}x{int(H * S)}", "-r", str(FPS), "-i", "-",
                          "-vf", vf, "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
                          "-c:v", *cod, "-g", "30", str(salida)], stdin=subprocess.PIPE)
    for f in range(f0, f1):
        p.stdin.write(video.fotograma(RE.fuente(f) if entrega else f, S).tobytes())
    p.stdin.close()
    if p.wait():
        raise SystemExit("ffmpeg falló")
