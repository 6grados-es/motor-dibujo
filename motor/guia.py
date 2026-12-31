"""Lo que comparten todos los guiones visuales de la edición boli blanco: la carpeta del vídeo, las palabras, los mundos de dibujos encadenados,
los monigotes que hablan, los titulares y los sonidos que se clavan solos al movimiento.

Un guion (`guiones/<persona>/<vídeo>.py`) crea una `Guia("carpeta")`, le va añadiendo cosas y devuelve `g.video(...)` en `monta()` y `g.suena(...)` en `sonido(v)`.
"""
from __future__ import annotations

import contextlib
import itertools
import json
import math
import re
from pathlib import Path

import numpy as np

import dibujos as D
import motor as M
import recetas as RE
import segura as Z
import sonido as X
import trazo as T
import pausas as PA
import varia as VA
from ajustes import VIDEOS, aspecto
from motor import W, H, Cristal, Fig, Fogonazo, Paso, Persona, Portal, Suelto, claves, curva_paso, curva_recorte, enmarca, suave  # noqa: F401
from sonido import S, Cambio, bib, golpe, loma, rafaga, soplo, tono  # noqa: F401

SIEMPRE = 9e9
HOOK = 1  # qué hook se monta; lo pone `montar.modulo` al pedir `VIDEO-h2.py`, `VIDEO-h3.py`…
MARCO_REEL = Z.MARCO  # dónde se queda un marco con la pantalla llena para que se vea dentro de Instagram


def parpadea(t):
    return 1 - .85 * max(0, 1 - abs(t % 1.9 - .95) / .07)


def cuadro_reel(y0=420, h0=1026, x0=80):
    """El recuadro del arranque y del final: cerrado (p = 0) mide `h0` y deja `x0` por cada lado, que es lo que hace falta para que Reels enseñe su marco; abierto (p = 1), la pantalla."""
    return lambda p: M.redondeado(x0 * (1 - p), y0 * (1 - p), W - 2 * x0 * (1 - p), h0 + (H - h0) * p, 44 * (1 - p ** 6) + 2)


def f_(q):
    """Un valor fijo o una función del tiempo, siempre como función."""
    return q if callable(q) else (lambda t: q)


def manos(*q):
    """Una mano por fotogramas clave: (t, x, y)…"""
    fx, fy = claves(*[(a, x) for a, x, _ in q]), claves(*[(a, y) for a, _, y in q])
    return lambda t: np.array([fx(t), fy(t)])


COLGADAS = set("A AL ANTES CON DE DEL EL EN ES LA LAS LE LO LOS ME MI MIS MÁS NO O POR PERO QUE SE SIN SU TE TU TUS UN UNA Y YA YO".split())  # con estas no acaba un renglón, si se puede evitar


def renglones(titulo, caja, ancho, alto=168):
    """Cómo partir un título para que su letra más pequeña salga lo más grande que se pueda en la `caja` (y de arriba, y de abajo). Una cifra no se separa de lo que cuenta, ni dos palabras unidas con `_`."""
    p, mide = [q.replace("_", " ") for q in re.sub(r"(\d) (?=\S)", r"\1_", titulo).split()], lambda s: sum(T._S[c][0] + .13 for c in s) - .13
    bajo = 2 * (Z.DER_B - W / 2)

    def nota(ls):
        hs = [min(alto, (ancho if not i and caja[0] + ancho / mide(l) < Z.BOTONES - 10 else bajo) / mide(l)) for i, l in enumerate(ls)]
        q = min(1.0, (caja[1] - caja[0]) / (sum(hs) + .27 * sum(hs[:-1])))
        return q * (min(hs) + .2 * sum(hs) / len(hs)) - 15 * sum(l.split()[-1] in COLGADAS for l in ls[:-1]) - 6 * sum(len(l) < 4 for l in ls)
    todas = [tuple(" ".join(p[i:j]) for i, j in zip((0, *q), (*q, len(p)))) for n in range(1, min(6, len(p))) for q in itertools.combinations(range(1, len(p)), n)]
    return max(todas, key=nota)


class Mundo(M.Lienzo):
    """Escenas dibujadas en un negro sin fin, cada una de una pantalla, colocadas unas dentro de otras o al lado.

    Se crean con `dentro`, `fuera` y `lado`; `va(t, escena)` lleva la cámara y `salta` la cambia de golpe (cuando el lienzo no se ve).
    Todo se escribe en píxeles de la pantalla de SU escena.
    """

    def __init__(self, primera):
        super().__init__((1, W / 2, H / 2))
        self.e = {primera: np.eye(3)}

    def dentro(self, n, de, x, y, w):
        """`n` cabe entera en la caja 9:16 (x, y, w) de la escena `de`: se llega metiéndose."""
        k = W / w
        self.e[n] = M.afin(k, -x * k, -y * k) @ self.e[de]

    def fuera(self, n, de, x, y, w):
        """`n` lleva a la escena `de` metida en su caja (x, y, w): se llega alejándose."""
        self.e[n] = M.afin(w / W, x, y) @ self.e[de]

    def lado(self, n, de, dx, dy):
        """`n` está a `dx` pantallas a la derecha y `dy` por debajo de `de`."""
        self.e[n] = M.afin(1, -dx * W, -dy * H) @ self.e[de]

    def vista(self, n, x=W / 2, y=H / 2, z=1.0, en=None):
        """La cámara más cerca (z > 1) o más lejos de la escena `n`, con su punto (x, y) en `en` (por defecto el centro)."""
        px, py = en or (W / 2, H / 2)
        return M.afin(z, px - z * x, py - z * y) @ self.e[n]

    def va(self, t, n, dura=.66, curva=M.curva_zoom):
        m = self.v[-1][3]
        assert t >= self.v[-1][1] - 1e-6, ("la cámara todavía viaja", t, self.v[-1][:2])
        self.v.append((t, t + dura, m, self.e[n] if isinstance(n, str) else n, curva))

    def salta(self, t, n):
        m = self.e[n] if isinstance(n, str) else n
        self.v.append((t, t, m, m, M.curva_zoom))


class Figura:
    """Un monigote en una escena: cuerpo, cara que habla con la voz y lo que lleve en la cabeza."""

    def __init__(self, g, n, x, y, h, mi, md, inclina=0.0, pies=.15, desde="pie", base=None):
        self.n, self.q = n, (f_(x), f_(y), f_(h), f_(mi), f_(md), f_(inclina), pies, desde)

    def __call__(self, t):
        x, y, h, mi, md, inc, pies, desde = self.q
        return T.muneco(x(t), y(t), h(t), mi(t), md(t), inc(t), pies, desde)

    trazo = lambda self, t: self(t).trazo


class Guia:
    def __init__(self, nombre, arregla=None, primera="0", dura=None):
        """Con `HOOK` de 2 en adelante, la carpeta es `nombre-h2` (la hace `boli corta`) y el guion solo manda hasta el empalme, un segundo dentro del cuerpo: las tomas del cuerpo conservan su número, su segundo se corre `dt` y
        `en` sigue contando las palabras como en el vídeo del hook 1. Las del hook se buscan con `hk`, y un segundo escrito a mano va dentro de `c(…)`.
        `aspecto` es a cuál de los tres arranques se parece: el 4, al del 1; el 5, al del 2."""
        self.aspecto = aspecto(HOOK)
        self.hook, self.dt, self.cuerpo, self.tomas_hook = HOOK, 0.0, 0.0, []
        A = Path(nombre) if "/" in str(nombre) else VIDEOS / nombre
        self.B = A.with_name(f"{A.name}-h{HOOK}") if HOOK > 1 else A
        self.tr = json.loads((self.B / "tramos.json").read_text())
        self.audio = self.B / "audio/corte.wav"
        self.reloj = PA.aplica(self, A) if PA.ACTIVA else lambda t: t  # con las pausas de cada versión, el segundo que era y el que es
        self.dura = dura or sum(q["n"] for q in self.tr) / M.FPS
        lee = lambda B: [dict(w) for w in json.loads((B / "palabras.json").read_text())]
        ws = arregla(lee(A)) if arregla else lee(A)
        ws = [self.reloj.palabra(w) for w in ws] if PA.ACTIVA else ws
        if HOOK > 1:
            h = json.loads((self.B / "hook.json").read_text())
            self.cuerpo, self.dt = h["cuerpo"] / M.FPS, (h["empieza"] - h["cuerpo"]) / M.FPS
            self.tomas_hook, self.empalme = h["tomas"], h.get("empalme", 40)  # del cuerpo, los fotogramas que aún pinta este guion; desde ahí, el vídeo del hook 1
            self.pal_a = ws
            self.pal_h = arregla(lee(self.B)) if arregla else lee(self.B)
            ws = self.pal_h + [dict(w, t=w["t"] + self.dt, f=w["f"] + self.dt) for w in ws if w["t"] >= self.cuerpo - .12]
        self.pal = [w for w in ws if w["t"] < self.dura - .05]
        self.L, self.S, self.por, self.pasos, self.fog, self.cris, self.son = [], [], [], [], [], [], []
        self.mundo = Mundo(primera)
        self._voz, self._dichas = None, {}
        self.sub_desde = None  # desde cuándo hay subtítulos si el arranque lleva `titular_junto`
        self.gancho, self.sin_sub, self.sitios_mas = None, None, {}  # lo que deja puesto un gancho dibujado (`gancho.py`): su opción y su título, desde cuándo hay subtítulos y dónde está su lámina
        self.alts, self.fijos, self.sueltas, self.encuadra, self.por_parejas = {}, [], 0, "ABCDE", True

    # ── tiempo ──
    def dichas(self, ws, p):
        """Las veces que se dice la palabra `p`. Se busca una vez: los guiones la piden en cada fotograma."""
        if (id(ws), len(ws)) not in self._dichas:
            q = self._dichas[id(ws), len(ws)] = {}
            for w in ws:
                q.setdefault(w["p"].strip(".,¿?¡!:"), []).append(w)
        return self._dichas[id(ws), len(ws)].get(p, [])

    def en(self, p, n=1, fin=False):
        """El segundo en que se dice la palabra `p` (la n-ésima vez)."""
        ws = self.pal_a if self.hook > 1 else self.pal
        k = self.dichas(ws, p)
        assert len(k) >= n, (p, n, " ".join(w["p"] for w in ws))
        assert self.hook == 1 or k[n - 1]["t"] >= self.cuerpo - .12, (p, n, "se dice en el hook 1: en los demás, `g.hk(…)`")
        return k[n - 1]["f" if fin else "t"] + self.dt

    def hk(self, p, n=1, fin=False):
        """El segundo en que se dice la palabra `p` (la n-ésima vez) dentro del hook que se monta. En el 1 es como `en`: así un `if g.aspecto == 1:` vale para el 1 y el 4."""
        ws = self.pal_h if self.hook > 1 else self.pal
        k = self.dichas(ws, p)
        assert len(k) >= n, (p, n, " ".join(w["p"] for w in ws))
        return k[n - 1]["f" if fin else "t"]

    def c(self, t):
        """Un segundo del cuerpo escrito a mano, contado en el vídeo del hook 1."""
        return self.reloj(t) + self.dt

    def tomas(self, q):
        """Una lista de tomas (`solo=`) con las del hook que se monta: en los que no son el 1 pueden ir al final de la lista."""
        return sorted({*q, *self.tomas_hook})

    def toma(self, i):
        """El segundo en que empieza la toma `i` (el corte)."""
        assert self.tr[i]["n"], (i, f"esta toma es del hook 1: el {self.hook} no la tiene")
        return self.tr[i]["t"] / M.FPS

    def voz(self, t):
        """Lo abierta que va la boca, de 0 a 1: el volumen de la voz, suavizado."""
        if self._voz is None:
            import scipy.io.wavfile as wav
            r, x = wav.read(self.audio)
            x = (x if x.ndim == 1 else x.mean(1)).astype(float)
            n = r // 60
            e = np.sqrt((x[:len(x) // n * n].reshape(-1, n) ** 2).mean(1))
            e = np.convolve(e, np.hanning(7) / np.hanning(7).sum(), "same")
            self._voz = np.clip(e / np.percentile(e, 92), 0, 1) ** .8
        return float(self._voz[min(len(self._voz) - 1, max(0, int(round(t * 60))))])

    # ── las versiones (`varia.py`) ──
    def alt(self, nombre, otras=1, solo=None):
        """Qué dibujo le toca a esta versión en un momento que tiene varios: 0, el aprobado; de 1 a `otras`, los que cuentan lo mismo con otra cosa."""
        return VA.alt(self, nombre, otras, solo)

    def fijo(self, *ts):
        """En la toma de cada uno de estos segundos los dibujos no se mueven de una versión a otra: van pegados a la persona."""
        self.fijos += ts

    # ── la persona ──
    def persona(self, zooms, empuje=.012, **k):
        """`zooms`: por toma, el zoom, o (zoom, empuje), o una lista con cambios dentro de la toma [(desde qué segundo del vídeo, zoom, empuje)…]."""
        enc = {}
        for i, q in enumerate(self.tr):
            if not q["n"]:  # el hook 1 tenía más tomas que este
                enc[i] = (1.0, .5, .5, 0)
                continue
            a = np.array([[float(x) for x in l.split()] for l in (self.B / f"mate/{i:02d}.txt").read_text().splitlines() if l.strip()], float).reshape(-1, 4)
            a = a[a.sum(1) > 0]
            c = np.median((a[:, :2] + a[:, 2:]) / 2, 0) if len(a) else np.array([.5, .4])
            if not len(a):
                print(f"OJO: en la toma {i} no se ve ninguna cara; va centrada")
            z = zooms[i % len(zooms)]
            if isinstance(z, list):
                enc[i] = [(max(0, round(t * M.FPS) - q["t"]), v, *c, e) for t, v, e in z]
            else:
                enc[i] = (z[0], *c, z[1]) if isinstance(z, tuple) else (z, *c, empuje)
        self.p = Persona(self.tr, self.B / "planos", self.B / "mate", enc, **k)
        self.p_k, self.esc = k, {"prota": self.p}
        self.caras = {i: e[0][2:4] if isinstance(e, list) else e[1:3] for i, e in enc.items()}
        return self.p

    def plano(self, nombre, z, empuje=.012, sitio=(.5, .405), solo=None):
        """Otro encuadre de la persona, como si fuera otra cámara. Las transiciones van de un plano a otro: él llena la pantalla antes y después.

        `z`: el zoom, o [(desde qué segundo, zoom, empuje)…] para cambiar de tamaño en los cortes. `sitio`: dónde cae la cara (de 0 a 1), si el zoom deja moverla.
        `solo`: las tomas que son suyas; en un `Paso`, fuera de ellas enseña las asas (`prepara.py --asas`) y no salta a la toma de al lado.
        """
        zs, enc = sorted(z) if isinstance(z, list) else [(-1, z, empuje)], {}
        for i, q in enumerate(self.tr):
            a, n = q["t"], q["n"]
            ks = [(round(t * M.FPS) - a, v, e) for t, v, e in zs]
            ini = [k for k in ks if k[0] <= 1] or ks[:1]
            enc[i] = [(0, ini[-1][1], *self.caras[i], ini[-1][2])] + [(k, v, *self.caras[i], e) for k, v, e in ks if 1 < k < n]
        self.esc[nombre] = Persona(self.tr, self.B / "planos", self.B / "mate", enc, solo=solo, **self.p_k)
        self.esc[nombre].sitio = sitio
        return self.esc[nombre]

    def arranque(self, abre, dentro="prota", quita=None, dura=.46, forma="recuadro"):
        """El primer segundo del reel: solo la persona, grande y a todo el ancho; la línea le dibuja el marco y en `abre` el recuadro crece hasta la pantalla.
        Lo que lleve `recorte="cuadro"` (el titular) lo descubre el recorte. Nada más en el primer fotograma."""
        corte = {
            "recuadro": lambda p: M.redondeado(22 * (1 - p), 452 * (1 - p), W - 44 * (1 - p), 1026 + 894 * p, 44 * (1 - p ** 6) + 2),
            "circulo": lambda p: D.arco(540, 850 + 110 * p, 512 + 700 * p),
            "stop": lambda p: T.remuestrea(D.L(*[(540 + (512 + 800 * p) * math.cos((k + .5) * math.pi / 4), 850 + 110 * p + (512 + 800 * p) * math.sin((k + .5) * math.pi / 4)) for k in range(9)]), 20),
            "portatil": lambda p: M.redondeado(80 * (1 - p), 300 * (1 - p), W - 160 * (1 - p), 780 + 1140 * p, 30 * (1 - p ** 6) + 2),
            "franja": lambda p: M.redondeado(-20, 560 * (1 - p), W + 40, 760 + 1160 * p, 3),
            "espejo": lambda p: M.redondeado(84 * (1 - p), 300 * (1 - p), W - 168 * (1 - p), 1160 + 760 * p, 96 * (1 - p ** 6) + 2),
            "globo": lambda p: np.array([540, 850]) + (T.remuestrea(D.globo(70, 300, 940, 1060, 90), 14) - [540, 850]) * (1 + 2.4 * p),
            "bombilla": lambda p: np.array([540, 850]) + (T.remuestrea(np.vstack([np.column_stack([540 + 512 * np.cos(q), 800 + 512 * np.sin(q)]) for q in [np.radians(np.linspace(125, 415, 90))]] + [D.C((834, 1220), (760, 1310), (740, 1430)), D.L((740, 1430), (340, 1430)), D.C((340, 1430), (320, 1310), (246, 1220))]), 14) - [540, 850]) * (1 + 2.4 * p),
            "taller": lambda p: T.remuestrea(D.L((70 - 700 * p, 1470 + 600 * p), (70 - 700 * p, 560 - 500 * p), (540, 250 - 1100 * p), (1010 + 700 * p, 560 - 500 * p), (1010 + 700 * p, 1470 + 600 * p), (70 - 700 * p, 1470 + 600 * p)), 12),
            "puerta": lambda p: M.redondeado(230 * (1 - p), 250 * (1 - p), 620 + 460 * p, 1420 + 500 * p, 44 * (1 - p ** 6) + 2),
        }[forma]
        c = self.portal("cuadro", "negro", dentro, (0, 0, W, H), [("entrar", abre, dura, curva_recorte)], corte, abre=(-2, -1.9), radio=44)
        marco = enmarca(c, 1, 1, 3.4, 17, 6, 15, 44, "abajo")
        if forma in ("circulo", "stop", "taller", "globo", "bombilla"):  # la moneda, la señal: el borde se va con el recorte y sale de la pantalla
            marco = lambda t: (lambda q: T.tiembla(np.vstack([q, q[:1]]), 3.4, 100, 1))(np.roll(corte(c.p(t))[:-1], 20, 0))
        self.raya(marco, .02, .5, "fuera:cuadro", con=.02, nuevo=True, borra=(quita, .3))
        if forma == "portatil":  # la pantalla es suya y debajo va el teclado, que se cae al abrirse
            base = [T.tiembla(D.L((78, 1104), (1002, 1104), (1062, 1286), (18, 1286), (78, 1104)), 2.4, 100, 3), D.L((400, 1262), (420, 1218), (660, 1218), (680, 1262))]
            teclas = [D.L((x, y), (x + 52, y)) for y, x0, n in ((1138, 128, 11), (1166, 116, 11), (1194, 104, 11)) for x in np.linspace(x0, W - x0 - 52, n)]
            cae = lambda t: M.afin(1, 0, 1000 * c.p(t))
            self.pinta(base, .16, .34, quita=(abre + dura, .01), g=9, mov=cae)
            self.pinta(teclas, .3, .24, quita=(abre + dura, .01), g=7, mov=cae)
        if forma == "bombilla":  # el casquillo, que se cae al abrirse
            rosca = [D.L((352, 1462), (728, 1448)), D.L((360, 1502), (720, 1488)), D.L((372, 1542), (708, 1528)), D.C((420, 1566), (460, 1604), (620, 1604), (660, 1562))]
            self.pinta(rosca, .16, .3, quita=(abre + dura, .01), g=13, mov=lambda t: M.afin(1, 0, 1000 * c.p(t)))
        return c

    def arranque_reel(self, abre, dentro="prota", caja=(390, 1026), aire=150, vuelta=.84, luego=None, fuera="negro", z=.965):
        """El arranque del reel, medido fotograma a fotograma: el recuadro sale limpio, con aire sobre la cabeza; la línea le da UNA vuelta en medio segundo y,
        al abrirse, se recoge por detrás mientras da otra por el borde de la pantalla, sin pararse nunca.

        `caja`: (y, alto) del recuadro; `aire`: cuánto baja la persona dentro de él; `vuelta`: lo que tarda la segunda vuelta; `luego`: hasta cuándo se queda el marco.
        """
        y0, h0 = caja
        corte = cuadro_reel(y0, h0)
        pose = lambda p: M.afin(z + (1 - z) * p, W / 2 * (1 - z) * (1 - p), aire * (1 - p))
        c = self.portal("cuadro", fuera, dentro, (0, 0, W, H), [("entrar", abre, .46, curva_recorte)], corte, abre=(-2, -1.9), radio=44, pose=pose, borroso=True)
        borde = lambda s: enmarca(c, 1, s, 3.4, 17, 6, 17, 44, "abajo-izq", Z.MARCO)
        self.raya(borde(1), .02, abre - .05, "fuera:cuadro", con=.02, nuevo=True, ritmo=lambda x: x)
        self.raya(borde(2), abre + .16, abre + .16 + vuelta, "fuera:cuadro", con=.02, recoge=.42, hasta=luego)
        self.L[-1].cola = .3
        return c

    # ── añadir ──
    def raya(self, p, a, b, esp="pantalla", queda=None, mov=None, **k):
        """Una figura de LA línea. `queda`: hasta cuándo se queda dibujada cuando la línea ya se ha ido (segundo, o (segundo, dura))."""
        n, p0, g0 = None, p, k.get("g", 7.8)
        if esp in self.mundo.e:
            n, esp = esp, "lienzo:hondo"
            q, inv = p, np.linalg.inv(self.mundo.e[n])
            p = (lambda t: M.aplica(inv, T.endereza([q(t)], t)[0])) if callable(q) else M.aplica(inv, T.endereza([q])[0])
            if abs(self.mundo.e[n][0, 0] - 1) > 1e-6 or "lejos" in k:
                e = self.mundo.e[n]
                k["g"] = lambda t: f_(g0)(t) * min(1.0, (self.mundo.cam(t) @ inv)[0, 0]) ** .4
            k.pop("lejos", None)
        self.L.append(Fig(p, a, b, esp, **k))
        if queda is not None:
            quita = queda if isinstance(queda, tuple) else (queda, .01)
            self.pinta([p0 if callable(p0) else (lambda t: p0)], b - .005, .004, n or esp, quita, g0, crece=.4, detras=k.get("detras", False))
            self.L[-1].grupo = self.S[-1].grupo = object()  # la figura y su copia, siempre a la vez
        return self.L[-1]

    def pinta(self, tz, a, dur=.3, esp="pantalla", quita=None, g=7.8, **k):
        """Trazos sueltos. En una escena del mundo, con su nombre. `quita`: segundo en que se recoge, o (segundo, dura)."""
        if not len(tz):
            return None
        if isinstance(quita, (int, float)):
            quita = (quita, .14)
        if esp in self.mundo.e:
            inv = np.linalg.inv(self.mundo.e[esp])
            m0 = k.pop("mov", None)
            k["mov"] = (lambda t: inv @ m0(t)) if m0 else (lambda t: inv)
            k.setdefault("crece", .4)
            esp = "lienzo:hondo"
        self.S.append(Suelto(tz, a, dur, esp, quita, g, **k))
        return self.S[-1]

    def dibujo(self, d, x, y, h, a, dur=.3, esp="pantalla", quita=None, tapa=True, gira=0.0, espejo=False, **k):
        """Un dibujo del banco. Tapa lo que tenga detrás si el banco sabe por dónde."""
        if tapa and d in D.TAPA:
            k["tapa"] = D.tapa(d, x, y, h, gira, espejo)
        return self.pinta(D.pon(d, x, y, h, gira, espejo), a, dur, esp, quita, **k)

    def monigote(self, n, x, y, h, mi, md, a, dur=.5, quita=None, mira=0.0, habla=True, lleva=None, linea=False, g=7.8, animo=1, cara=None, detras=False, **k):
        """Un monigote en la escena `n`. `linea`: lo dibuja LA línea. `detras`: pasa por detrás de la persona. `lleva`: algo del banco para la cabeza (gorra, birrete…). `cara`: hasta cuándo tiene cara, si luego se entra por ella."""
        f = Figura(self, n, x, y, h, mi, md, **k)
        if linea:
            self.raya(f.trazo, a, a + dur, n, queda=quita if quita is not None else SIEMPRE, con=.02, nuevo=True)
        else:
            self.pinta([f.trazo], a, dur, n, quita, g, detras=detras)
        mira, voz = f_(mira), (self.voz if habla is True else f_(habla or 0.0))
        for i in range(3):
            self.pinta([lambda t, i=i: self.gesto(f, t, voz(t), mira(t), animo)[i]], a + dur * .55, .1, n, cara or quita, g, vivo=.35, detras=detras)
        for d in [lleva] if isinstance(lleva, str) else lleva or ():
            m = lambda t: (lambda q: M.afin(1, *(q.cara - f(a).cara)))(f(t))
            c = f(a)
            self.pinta(D.pon(d, *c.cara, c.r, amp=1.2), a + dur * .7, .24, n, quita, g, mov=m, tapa=D.tapa(d, *c.cara, c.r) if d in D.TAPA else None)
        return f

    def gesto(self, f, t, boca, mira, animo=1):
        q = f(t)
        o = T.gestos(q.cara, q.r, boca, mira, parpadea(t + q.r))
        if f_(animo)(t) < 0:  # triste: la boca al revés
            x, y = q.cara
            o[2] = np.column_stack([o[2][:, 0], 2 * (y + .42 * q.r) - o[2][:, 1]])
        return o

    def titular(self, lineas, a, dur=.01, quita=None, esp="pantalla", detras=False, x=None, grupo=None, **k):
        """Un titular a mano: [(texto, y, alto[, segundo en que se escribe[, cuánto tarda]])]. El alto se ajusta para que quepa: en 870 de ancho
        arriba y en 770 abajo, corrido a la izquierda, porque ahí Instagram pone sus botones. Lo que se lee va entre y 250 y 1670 (`segura.py`)."""
        for i, q in enumerate(lineas):
            s, y, h, *r = q
            an = sum(T._S[c][0] + .13 for c in s) - .13
            cx, tope = (Z.ABAJO_X, Z.ABAJO_ANCHO) if y > Z.BOTONES else (W / 2, Z.ARRIBA_ANCHO)
            h, cx = min(h, tope / an), cx if x is None else x
            if grupo is None or i and not -h < y - abajo < h:  # las líneas seguidas son una sola cosa: si hay que moverlas, se mueven a la vez (`encaja.py`)
                grupo = object()
            abajo = y + h
            tz = T.escribe(s, cx, y, h, semilla=20 + 9 * i)[0]
            if x is None:  # con espejo se queda donde está: el de abajo, corrido a la izquierda por los botones
                tz = T.recto(tz, W / 2)
            self.pinta(tz, r[0] if r else a, r[1] if len(r) > 1 else dur, esp, quita, max(6.4, min(16, h * .108)), detras=detras, crece=.35, **k)
            self.S[-1].grupo = grupo

    def titular_centro(self, lineas, hasta, caja=(728, 1180), alto=168, ancho=930, esp="pantalla", quita=.1, a=-1, **k_):
        """El título de un gancho dibujado: un bloque centrado, puesto desde el fotograma 0 y hasta `hasta`. `lineas`: sus renglones, entre todos siete palabras como mucho.
        `caja` (y de arriba, y de abajo): el hueco que le deja el dibujo; cada renglón, lo más grande que quepa. Mientras está no hay subtítulos: el título ya dice de qué va. Devuelve dónde empieza y dónde acaba; `self.filas`, cada renglón con su y su alto, para tachar o rodear una palabra (`en_titulo`).
        `a`: desde cuándo está, si no es desde el principio (`titular_junto`)."""
        an, sep, tope = lambda s: sum(T._S[c][0] + .13 for c in s) - .13, .27, [ancho] * len(lineas)
        for _ in range(3):  # el renglón que cae a la altura de los botones de Reels, más estrecho, sin dejar de estar centrado
            hs = [min(alto, w / an(s)) for s, w in zip(lineas, tope)]
            k = min(1.0, (caja[1] - caja[0]) / (sum(hs) + sep * sum(hs[:-1])))
            hs = [h * k for h in hs]
            y = y0 = (caja[0] + caja[1] - sum(hs) - sep * sum(hs[:-1])) / 2
            for i, h in enumerate(hs):
                tope[i] = min(tope[i], ancho if y + h < Z.BOTONES - 10 else 2 * (Z.DER_B - W / 2))
                y += h * (1 + sep)
        y, grupo, self.filas = y0, object(), []
        for i, (s, h) in enumerate(zip(lineas, hs)):
            self.filas.append((s, y, h))
            self.pinta(T.recto(T.escribe(s, W / 2, y, h, semilla=20 + 9 * i)[0], W / 2), a, .001 if a < 0 else .01, esp, (hasta, quita), max(9, min(21, h * .125)), crece=.35, **k_)
            self.S[-1].grupo = grupo
            y += h * (1 + sep)
        self.sin_sub = hasta + max(.1, min(quita, .3))
        if self.gancho:
            self.gancho["titulo"] += lineas
        return y0, y

    # ── el arranque con el recuadro que se abre: él sube y el título va junto debajo ──
    def hace_sitio(self, abre, hasta, barbilla=676, z=None, x=None, vuelve=None, per=None):
        """Mientras se abre el recuadro del arranque, la cámara lo sube a él para que el título quepa junto debajo: la barbilla, en `barbilla`; el zoom, el justo para que el plano dé de sí (o `z`), y la cara,
        a la fracción `x` del ancho (sin decirla, donde estaba). El primer fotograma no cambia. Las demás tomas que empiezan antes de `hasta`, que es cuando se va el título, salen ya así, algo más cerca.
        `z`, `x`: uno para todas o uno por toma, en orden. `vuelve`: (desde, hasta) entre los que la última recupera el encuadre que tenía."""
        per, (sx, sy) = per or self.p, (per or self.p).sitio
        suya = lambda q, j: q[min(j, len(q) - 1)] if isinstance(q, (tuple, list)) else q
        tomas = sorted((i for i, q in enumerate(self.tr) if q["n"] and q["t"] / M.FPS < hasta - .05), key=lambda i: self.tr[i]["t"])
        for j, i in enumerate(tomas):
            a = np.array([[float(q) for q in l.split()] for l in (self.B / f"mate/{i:02d}.txt").read_text().splitlines() if l.strip()], float).reshape(-1, 4)
            a = a[a.sum(1) > 0]
            fx, fy = np.median(a[:, 0] + a[:, 2]) / 2, np.median(a[:, 3])
            e, n, t0, xs = per.enc[i], self.tr[i]["n"] + per.ASA + 4, self.tr[i]["t"] / M.FPS, suya(x, j)
            zs = suya(z, j) or max(1.12, (H - barbilla) / (H * (1 - fy))) * (1.07 if j % 2 else 1)

            def era(k):
                k0, z_, cx, cy, emp = [q for q in e if q[0] <= k][-1] if isinstance(e, list) else (0, *e)
                z_ *= 1 + emp * (k - k0) / 60
                return np.array([z_, min(0, max(W * (1 - z_), sx * W - cx * W * z_)), min(0, max(H * (1 - z_), sy * H - cy * H * z_))])

            def va(k):
                z_ = zs * (1 + .012 * k / 60)
                x_ = xs if xs is not None else (era(k)[1] + fx * W * era(k)[0]) / W
                return np.array([z_, min(0, max(W * (1 - z_), x_ * W - fx * W * z_)), min(0, max(H * (1 - z_), barbilla - fy * H * z_))])

            def cuanto(t):
                u = suave((t - abre + .02) / .5) if j == 0 else 1.0
                return u if vuelve is None or i != tomas[-1] else u * (1 - suave((t - vuelve[0]) / (vuelve[1] - vuelve[0])))

            def hay(t):
                k, u = max(0, (t - t0) * M.FPS), cuanto(t)
                return era(k) * (1 - u) + va(k) * u
            if vuelve is not None and i == tomas[-1]:
                per.vuelve = (i,)  # al que le ponga zoom (`varia.encuadra`): que lo siga al volver
            per.enc[i] = [(k, z_, (sx * W - x_) / (W * z_), (sy * H - y_) / (H * z_), 0) for k in range(n) for z_, x_, y_ in (hay(t0 + k / M.FPS),)]
            if j == 0:
                y = [q[2] + fy * H * q[0] for q in map(hay, np.arange(round((abre + .5) * M.FPS) + 1) / M.FPS)]
                self.sube_ = lambda t, y=y: max(0.0, y[max(0, min(len(y) - 1, round(t * M.FPS)))] - y[-1])  # lo que le falta por subir: el título va pegado a él

    def titular_junto(self, titulo, c, abre, quita, caja=(740, 1400), ancho=870, esp="en:prota", sub=None, **k):
        """El título del arranque del reel en un solo bloque, centrado y grande, debajo de su cara: lo descubre el recuadro `c` al abrirse y sube con él (`hace_sitio`). `titulo`: el texto, y se parte solo en los
        renglones que dejan la letra más grande, o ya partido, una tupla. `quita`: (segundo, dura). Devuelve dónde empieza y dónde acaba.
        Los subtítulos vuelven en cuanto deja de verse: en `quita` o, si se lo lleva la cámara, en `sub`, el segundo en que ya ha salido de su sitio. La palabra que se esté diciendo entonces sale también."""
        r = self.titular_centro(titulo if isinstance(titulo, tuple) else renglones(titulo, caja, ancho), quita[0], caja, ancho=ancho, esp=esp, quita=quita[1], a=abre - .1,
                                   recorte=c.n, mov=lambda t: M.afin(1, 0, self.sube_(t)), **k)
        self.sin_sub, self.sub_desde = None, sub or quita[0] + .6 * quita[1]
        return r

    def en_titulo(self, trozo):
        """La caja (x, y, ancho, alto) de un trozo del título puesto (`titular_centro`, `titular_junto`), para rodearlo o tacharlo: tiene que haber caído entero en un renglón."""
        s, y, h = next(q for q in self.filas if trozo in q[0])
        q, i = T.escribe(s, W / 2, y, h)[1], s.index(trozo)
        return q[i][0], y, q[i + len(trozo) - 1][0] + q[i + len(trozo) - 1][2] - q[i][0], h

    @staticmethod
    def cabe(de, a=(256, 690), eje=1006, k=None, dx=0):
        """La matriz con la que `al_lado` lleva lo escrito entre las alturas `de` a las de `a`."""
        k = k or min(1.0, (a[1] - a[0]) / (de[1] - de[0]))
        return M.afin(k, eje * (1 - k) + dx, (a[0] + a[1]) / 2 - k * (de[0] + de[1]) / 2)

    @contextlib.contextmanager
    def al_lado(self, de, a=(256, 690), eje=1006, k=None, dx=0, velos=(), techo=196):
        """Lo que se dibuja al lado de su cara dentro de este `with`, escrito entre las alturas `de` (y de arriba, y de abajo) —o con la matriz de `cabe`—, va entre las de `a`: por debajo de la cabecera de Instagram y por encima del título.
        Si no cabe, encoge (o al tamaño `k`) sin mover la x `eje`, la del marco del que sale la línea. La línea no pasa por encima de `techo`."""
        l, s, v, m = len(self.L), len(self.S), len(velos), de if isinstance(de, np.ndarray) else self.cabe(de, a, eje, k, dx)
        tope = lambda q: np.column_stack([q[:, 0], np.maximum(q[:, 1], techo)])
        yield m
        lleva = lambda q, f=lambda x: x: (lambda t: f(M.aplica(m, np.asarray(q(t), float)))) if callable(q) else f(M.aplica(m, np.asarray(q, float)))
        for f in self.L[l:]:
            f.p = lleva(f.p, tope)
        for f in self.S[s:]:
            f.mov = (lambda t, q=f.mov: m @ q(t)) if f.mov else (lambda t: m)
        for f in velos[v:]:
            f.q = lleva(f.q)

    def rotulo(self, s, caja, a, dur=.3, esp="pantalla", quita=None, g=None, **k):
        """Un texto a mano centrado en una caja (x, y, ancho, alto) y siempre dentro de ella."""
        x, y, w, h = caja
        an = sum(T._S[c][0] + .13 for c in s) - .13
        alto = min(h * .56, w * .86 / an)
        self.pinta(T.escribe(s, x + w / 2, y + (h - alto) / 2, alto, semilla=int(x + y))[0], a, dur, esp, quita, g or max(6, min(16, alto * .108)), crece=.35 if esp not in self.mundo.e else .4, **k)

    def sobre(self, ventana, tz):
        """Lo que se dibuja encima de una ventana para señalar algo de dentro (un aro en una captura): con espejo la captura se endereza, y él con ella."""
        return T.recto(tz, ventana.medio)

    @staticmethod
    def cruza(x):
        """La x por la que una raya que viene de la persona entra en una pantalla, que con espejo no se voltea."""
        return W - x if RE.ESPEJO else x

    def titular_viaja(self, lineas, a, sale, portal, dura=.5, detras=False, **k):
        """Un titular que se lee sobre la pantalla y, cuando en `sale` la persona se mete en la ventana `portal`, se va dentro con ella."""
        self.titular(lineas, a, quita=(sale, .004), detras=detras, **k)
        self.titular([q[:3] for q in lineas], sale - .004, .003, (sale + dura, .25), "dentro:" + portal, detras=detras, **k)

    @staticmethod
    def cajas(s, y, h, x=None):
        """Las cajas (x, y, ancho, alto) de cada signo de una línea de `titular`, para rodear una palabra."""
        cx, tope = (Z.ABAJO_X, Z.ABAJO_ANCHO) if y > Z.BOTONES else (W / 2, Z.ARRIBA_ANCHO)
        h = min(h, tope / (sum(T._S[c][0] + .13 for c in s) - .13))
        return T.escribe(s, cx if x is None else x, y, h)[1]

    # ── ventanas ──
    def portal(self, *a, **k):
        self.por.append(Portal(*a, **k))
        return self.por[-1]

    def en_dibujo(self, nombre, n, R, mueve, dentro="prota", **k):
        """La persona en una ventana de un dibujo de la escena `n` (la pantalla de un móvil): si la cámara se va, se va con él.
        `n` puede ser también un `plano`: el dibujo va encima de la persona y dentro está ella en otro encuadre. Sus trazos, en "fuera:nombre"."""
        if n in self.esc:
            return self.portal(nombre, n, dentro, R, mueve, viaja=True, **k)
        return self.portal(nombre, "hondo", dentro, R, mueve, pega=self.mundo.e[n], **k)

    def en_forma(self, nombre, forma, centro, r, ancho, mueve, t_cara, dy=0, fuera="hondo", dentro="prota", **k):
        """La persona por dentro de una forma dibujada (un círculo, una estrella…) que mide `r` del centro al borde más cercano.
        `ancho`: lo que mide la pantalla entera ahí dentro; `t_cara`: el momento en que la cara cae en el centro."""
        w, kk, q = r * W / 1101 * .92, ancho / W, self.esc[dentro].cara(t_cara)
        (cx, cy), forma = centro, np.asarray(forma, float)
        k.setdefault("vivo", 1)
        k.setdefault("viaja", fuera in self.esc)
        p = self.portal(nombre, fuera, dentro, (cx - w / 2, cy - w * 8 / 9, w, w * 16 / 9), mueve, lambda p: forma,
                        R0=(cx - q[::2].mean() * kk, cy + dy - q[1::2].mean() * kk, ancho, ancho * 16 / 9), **k)
        p.centra = dentro, t_cara, cx, cy + dy  # si la versión cambia el zoom de esa toma, la cara se vuelve a centrar (`varia.py`)
        return p

    def cabeza(self, n, x, y, r, a, dur=.16, quita=None, mira=0.0, habla=0.0, animo=1, g=7.8, tapa=True, **k):
        """Una cara en un círculo (un contacto, un nodo de una red). Habla si `habla` es True o una función."""
        q = T.tiembla(D.arco(x, y, r), 1.8, 80, int(x + y))
        self.pinta([q], a, dur, n, quita, g, tapa=q if tapa else None, **k)
        voz, mira = (self.voz if habla is True else f_(habla)), f_(mira)

        def cara(t, i):
            o = T.gestos(np.array([x, y]), r, voz(t), mira(t), parpadea(t + x / 97))
            if f_(animo)(t) < 0:
                o[2] = np.column_stack([o[2][:, 0], 2 * (y + .42 * r) - o[2][:, 1]])
            return o[i]
        for i in range(3):
            self.pinta([lambda t, i=i: cara(t, i)], a + dur * .6, .08, n, quita, g, vivo=.35, **k)

    def oficina(self, n, x, y, s, a, quita=None, mira=0.0, habla=0.0, animo=1, logo="claude", dura=.36, g=7.8, mesa=420, teclea=True):
        """Alguien detrás de su portátil, visto de frente: `y` es el tablero de la mesa y `s` el tamaño (1 = unos 430 px de alto)."""
        p = lambda *q: [(x + s * u, y + s * v) for u, v in q]
        bota = (lambda t, k: 7 * s * math.sin(23 * t + k) * (.5 + .5 * math.sin(3.1 * t + x))) if teclea else (lambda t, k: 0.0)
        for lado in (-1, 1):
            self.pinta([lambda t, d=lado: D.C(*p((0, -236), (d * 74, -222), (d * 150, -150)), (x + d * s * 176, y - s * 60 + bota(t, 2 * d)))], a, dura * .5, n, quita, g)
        self.cabeza(n, x, y - s * 326, 88 * s, a, dura * .5, quita, mira, habla, animo, g)
        lap = D.caja(x - 158 * s, y - 212 * s, 316 * s, 204 * s, 16 * s)
        self.pinta([lap, D.L(*p((-190, 0), (190, 0)))], a + dura * .4, dura * .4, n, quita, g, tapa=lap)
        if logo:
            self.dibujo(logo, x, y - 58 * s, 100 * s, a + dura * .7, dura * .3, n, quita, tapa=False, g=g * .7)
        self.pinta([D.L(*p((-mesa, 10), (mesa, 10))), D.L(*p((-mesa + 50, 10), (-mesa + 50, 210))), D.L(*p((mesa - 50, 10), (mesa - 50, 210)))], a + dura * .3, dura * .5, n, quita, g)

    def bicho(self, n, x, y, h, mi, md, a, dur=.4, quita=None, mira=0.0, habla=0.0, animo=1, g=7.8, cara=True):
        """Un móvil con cara, brazos y piernas: el bot. `y` son los pies y `h` el alto; `mi` y `md`, dónde tiene las manos (pueden moverse)."""
        w, top, bot = .42 * h, y - h, y - .24 * h
        cuerpo = T.tiembla(D.caja(x - w / 2, top, w, bot - top, .06 * h), 1.8, 90, int(x + y))
        brazo = lambda p, q, l: D.C(p, ((p[0] + q[0]) / 2 + l * .06 * h, (p[1] + q[1]) / 2 + .09 * h), tuple(q))
        mi, md = f_(mi), f_(md)
        self.pinta([lambda t: brazo((x - w / 2, top + .42 * h), mi(t), -1)], a + dur * .5, dur * .4, n, quita, g)
        self.pinta([lambda t: brazo((x + w / 2, top + .42 * h), md(t), 1)], a + dur * .5, dur * .4, n, quita, g)
        self.pinta([D.L((x + l * .11 * h, bot), (x + l * .12 * h, y), (x + l * .19 * h, y)) for l in (-1, 1)], a + dur * .5, dur * .4, n, quita, g)
        self.pinta([cuerpo, D.caja(x - w / 2 + .035 * h, top + .08 * h, w - .07 * h, bot - top - .16 * h, .03 * h), D.L((x - .05 * h, top + .04 * h), (x + .05 * h, top + .04 * h))], a, dur * .7, n, quita, g, tapa=cuerpo)
        if cara:
            voz, mira, c = (self.voz if habla is True else f_(habla)), f_(mira), np.array([x, top + .36 * h])

            def gesto(t, i):
                o = T.gestos(c, .2 * h, voz(t), mira(t), parpadea(t + x / 91))
                if f_(animo)(t) < 0:
                    o[2] = np.column_stack([o[2][:, 0], 2 * (c[1] + .42 * .2 * h) - o[2][:, 1]])
                return o[i]
            for i in range(3):
                self.pinta([lambda t, i=i: gesto(t, i)], a + dur * .7, .1, n, quita, g, vivo=.35)

    def cuenta(self, valores, y, h, esp="pantalla", quita=None, **k):
        """Un número que corre: [(texto, segundo)…]; el último se queda hasta `quita`."""
        uno = object()
        for i, (s, a) in enumerate(valores):
            self.titular([(s, y, h)], a, .004, (valores[i + 1][1], .004) if i + 1 < len(valores) else quita, esp, grupo=uno, **k)

    def video(self, empieza="hondo", **k):
        esc = {"negro": M.Lisa(), "hondo": self.mundo, **self.esc, **k.pop("escenas", {})}
        if VA.LETRA:
            VA.prepara(self, esc, M, T)
        for f in self.L:
            assert f.b > f.a, (f.a, f.b)
        coloca = k.pop("coloca", True)
        pal = self.pal if self.sin_sub is None else [w for w in self.pal if w["t"] >= self.sin_sub]
        if self.sub_desde is not None:
            pal = [{**w, "t": max(w["t"], self.sub_desde)} for w in pal if w["f"] > self.sub_desde + .02]
        v = M.Video(self.dura, esc, self.por, self.L, self.S, (), pal, empieza, pasos=self.pasos, sitios={**k.pop("sitios", {"prota": (0, 0), "hondo": (0, 1)}), **self.sitios_mas}, fogonazos=self.fog, cristales=self.cris, corrido=round(self.dt * M.FPS), coloca=coloca and not VA.LETRA, **k)
        v.g = self
        if VA.LETRA:
            VA.coloca(v, M)
            if coloca:  # la zona segura, lo último: con lo que esta versión ya ha movido, y con el espejo puesto
                import encaja
                encaja.coloca(v)
        return v


# ── sonido ──────────────────────────────────────────────────────────────────────────────────────────────────────────

raya = lambda t, k=5, d=.14, n=-20: S("rotulador", t, rafaga(d, k), n)
pop = lambda t, n=4, g=-21, velo=1.0: S("pop", t, bib(f"pop-pop-{n}", velo=velo), g, "cima")
clic = lambda t, g=-18, velo=1.0: S("clic", t, bib("foley-computer-phone-mouse-click", 2.12, .22, velo=velo), g, "cima")
tic = lambda t, g=-21, velo=1.0: S("tic", t, bib("click-tic-blogovs", .22, .12, velo=velo), g)
moneda = lambda t, g=-20, a=0.0, d=.5, velo=1.0: S("moneda", t, bib("dinero/caja-registradora", a, d, velo=velo, corte=(300, None)), g, "cima")


def suelto(nombre, t, g, a=0.0, d=None, velo=1.0, ancla="cima", tipo=None, **k):
    """Un sonido de la biblioteca en su sitio, sin los graves: su nivel se mide sin ellos, y una puerta pasaba por encima de la voz."""
    k.setdefault("corte", (120, None))
    return S(tipo or nombre, t, bib(nombre, a, d, velo, **k), g, ancla)


# cada receta: nivel y sucesos con el tiempo contado desde que arranca el movimiento (dura `d`)
PASOS = {
    "abre": lambda d: (-8.5, [S("", 0, soplo(.76, 480, 9800, loma((.22, .55, .1), (.68, 1, .13)), grave=.25), 0), S("", .18, golpe(.42, 150, 58, 0), 0, graves=True)]),
    "cierra": lambda d: (-11, [S("", 0, soplo(.7, 8800, 420, loma((.3, 1, .13), (.72, .45, .12)), grave=.2, semilla=66), 0), S("", .5, golpe(.26, 130, 60, .1), 1, graves=True)]),
    "dentro": lambda d: (-10, [S("", .5, bib("reverse-cinematic-reverse-6", 0, 1.2, baja=.1, corte=(110, None)), 0, "cima"), S("", .58, golpe(.36, 96, 44, .1), 2, graves=True)]),
    "fuera": lambda d: (-11, [S("", .33, bib("whoosh-swhooshes-swoosh-4", 0, 1.0, baja=.3, corte=(130, None)), 0, "cima")]),
    "remolino": lambda d: (-11, [S("", .34, bib("riser-riser-samp"), 0, "cima"), S("", .42, golpe(.34, 120, 50, .15), 2, graves=True)]),
    "lado": lambda d: (-9.5, [S("", .2, bib("whoosh-swoosh-3", 0, .8, baja=.3, corte=(110, None)), 0, "cima", (-.85, .85))]),
    "lado-izq": lambda d: (-9.5, [S("", .2, bib("whoosh-swoosh-3", 0, .8, baja=.3, corte=(110, None)), 0, "cima", (.85, -.85))]),
    "salto": lambda d: (-11, [S("", 0, tono(max(.3, d), 420, 900, lambda u: math.sin(math.pi * u), aire=.35, brillo=.12, fuerza=lambda u: np.sin(np.pi * np.clip(u, 0, 1)) ** 1.2), 0), S("", d * .8, bib("pop-pop-3", velo=.8), -4, "cima")]),
    "baja": lambda d: (-8.5, [S("", 0, tono(.64, 1050, 230, curva_paso, salto=16, aire=.3), 0), S("", 0, soplo(.7, 2600, 170, loma((.36, 1, .12), (.64, .8, .1)), curva_paso, ancho=1.0, grave=.35, semilla=44), 0)]),
    "sube": lambda d: (-9.5, [S("", 0, tono(.6, 240, 1180, curva_paso, aire=.3), 0), S("", 0, soplo(.78, 170, 6800, loma((.4, 1, .16), (.62, .45, .14)), curva_paso, ancho=.95, grave=.25, semilla=55), -1), S("", .55, golpe(.36, 118, 48, .15), 2, graves=True)]),
    "cristal": lambda d: (-11, [S("", 0, tono(.5, 700, 2300, brillo=.06, fuerza=lambda u: np.sin(np.pi * np.clip(u, 0, 1)) ** 1.5), -3), S("", 0, soplo(.6, 1500, 7600, loma((.52, 1, .17)), ancho=.4, semilla=71), 0), S("", .48, bib("pop-adrian-blips-blip-816hz-suave", velo=1.9), -7, "cima")]),
    "aleja": lambda d: (-9, [S("", .4, bib("whoosh-outs-whoosh-out-3", 0, 1.0, baja=.3, corte=(90, 5200)), 0, "cima"), S("", .44, golpe(.4, 88, 40, .1), 1, graves=True), S("", .58, bib("click-mechanical-click-6", 0, .3, velo=.7), -6)]),
    "recoge": lambda d: (-10, [S("", .3, bib("reverse-cinematic-reverse-10", .8, .8, baja=.05), 0, "cima"), S("", .33, golpe(.3, 160, 60, .4), 2, graves=True)]),
    "fino": lambda d: (-13, [S("", .35, soplo(.62, 5600, 2100, loma((.45, 1, .18)), ancho=.5, semilla=33), 0, "cima")]),
    "mecanismo": lambda d: (-12, [S("", 0, bib("click-mechanical-click-3", 0, .42, velo=.72), -3), S("", .16, bib("whoosh-outs-whoosh-out-2", 0, .4, corte=(120, None)), 0, "cima")]),
    "papel": lambda d: (-10.5, [S("", .2, bib("foley-paper-paper-2", 0, .8, baja=.2, corte=(180, None)), 0, "cima")]),
    "agua": lambda d: (-10, [S("", .25, bib("foley-water-under-water-splash-underwater-cutoff-1", 0, 1.1, baja=.4, corte=(120, None)), 0, "cima")]),
    "puerta": lambda d: (-11, [S("", .25, bib("foley-vehicle-door-closing-2", 0, .8, baja=.3, corte=(90, None)), 0, "cima")]),
    "camara": lambda d: (-11, [S("", .2, bib("foley-camera-flash-camera-shutter", 0, .6, baja=.2), 0, "cima")]),
    "hoja-metal": lambda d: (-12, [S("", .2, bib("foley-metalic-blade-metalic-blade-3", 0, .8, baja=.3), 0, "cima")]),
    "corto": lambda d: (-11.5, [S("", .15, bib("whoosh-outs-whoosh-out-4-rapido", 0, .5, baja=.15, corte=(140, None)), 0, "cima")]),
    "grave": lambda d: (-11, [S("", .2, bib("whoosh-whooshes-texture-whoosh", 0, .9, baja=.3, corte=(80, 2600)), 0, "cima"), S("", .35, golpe(.45, 80, 36, .05), 2, graves=True)]),
}


def centro(t, w):
    return float((t * w**2).sum() / max(1e-12, (w**2).sum()))


def centro_mov(v, a, b, S_=.125):
    """El segundo en que está el centro de un movimiento, mirando los fotogramas en pequeño (sin la línea de tiempo del sonido)."""
    import cv2
    g = getattr(v, "g", None)
    if getattr(g, "hook", 1) > 1 and a > g.cuerpo + g.dt + g.empalme / M.FPS + .1:
        return (a + b) / 2  # del empalme en adelante el sonido es el del hook 1 (`montar.con_sonido`): no hace falta medirlo
    M.LIGERO = True
    vivo, pal, mu, v.vivo, v.pal, v.muestras = v.vivo, v.pal, v.muestras, 0, [], 3  # sin el temblor ni las palabras, que también cambian la imagen; y el desenfoque, por encima
    F = [cv2.cvtColor(v.fotograma(f, S_), cv2.COLOR_BGR2GRAY).astype(int) for f in range(int(a * M.FPS) - 1, int(math.ceil(b * M.FPS)) + 2)]
    v.vivo, v.pal, v.muestras = vivo, pal, mu
    d = np.array([np.abs(q - p).mean() for p, q in zip(F, F[1:])])
    return centro((np.arange(len(d)) + int(a * M.FPS)) / M.FPS, d)


def centro_son(c):
    e = X.filtra(c.y.mean(1), 200, None, fase=True)
    e = np.sqrt(np.convolve(e**2, np.ones(1440) / 1440, "same"))
    return c.t + centro(np.arange(len(e)) / X.SR, e)


def paso(v, tipo, t0, t1, nivel=None, antes=.008, nombre=None):
    """El sonido de una transición de `t0` a `t1`, con su centro en el centro del movimiento (o un pelo antes, nunca tarde)."""
    n, ss = PASOS[tipo](t1 - t0)
    c = Cambio(nombre or tipo, n if nivel is None else nivel, *ss)
    k = centro_mov(v, t0, t1)
    c.t += k - antes - centro_son(c)
    c.mov = (t0, t1, k)
    return c


def suena(v, sucesos, entra, hondo=(), **k):
    """Lo que devuelve `sonido(v)`: los sucesos y el ritmo de fondo, que entra en `entra`."""
    return dict(sucesos=sucesos, base=dict(entra=entra, hondo=list(hondo), **k))


def parte(trazos, poligono):
    """Los trozos de unos trazos que caen dentro de un polígono (para romper un papel en dos)."""
    import cv2
    q, o, gr = np.asarray(poligono, np.float32), [], {}
    for p in trazos:
        if getattr(p, "grupo", None) is not None:
            gr.setdefault(p.grupo, []).append(p)
    eje = {a: T.Grupo(a.eje if a.eje is not None else (min(p[:, 0].min() for p in b) + max(p[:, 0].max() for p in b)) / 2) for a, b in gr.items()}  # los dos trozos giran sobre el mismo eje
    for p in trazos:
        a = getattr(p, "grupo", None)
        mete = lambda k: o.append(np.array(k) if a is None else T.marca(k, eje[a]))
        p, k = T.remuestrea(np.asarray(p, float).view(np.ndarray), 4), []
        for x in p:
            if cv2.pointPolygonTest(q, (float(x[0]), float(x[1])), False) >= 0:
                k.append(x)
            else:
                if len(k) > 1:
                    mete(k)
                k = []
        if len(k) > 1:
            mete(k)
    return o


def gira(x, y, grados, dx=0.0, dy=0.0, z=1.0):
    """Una matriz que gira y mueve alrededor del punto (x, y)."""
    a = math.radians(grados)
    m = np.array([[z * math.cos(a), -z * math.sin(a), 0], [z * math.sin(a), z * math.cos(a), 0], [0, 0, 1.0]])
    m[:2, 2] = np.array([x + dx, y + dy]) - m[:2, :2] @ [x, y]
    return m


def vuela(origen, destino, a, dura=.36, arco=0.0, z0=.12):
    """Sale de `origen` en pequeño y llega a su sitio (dibujado ya en `destino`), con una parábola de alto `arco`."""
    o, d = np.array(origen, float), np.array(destino, float)

    def m(t):
        u = 1 - (1 - min(1, max(0, (t - a) / dura))) ** 3
        z = z0 + (1 - z0) * u
        p = o + (d - o) * u - [0, arco * 4 * u * (1 - u)]
        return M.afin(z, *(p - d * z))
    return m
acelera, frena = (lambda x: min(1, max(0, x)) ** 2), (lambda x: 1 - (1 - min(1, max(0, x))) ** 2)  # medio viaje cada una: juntas no paran en medio
