"""El gancho dibujado (`docs/GANCHOS.md`): una lámina a pantalla llena desde el fotograma 0, el título en un bloque y la persona, que entra por el dibujo. La gente y los objetos, en `caras.py`. Modelo: `ejemplos/gancho-dibujado.py`.

  OPCION = {1: 2, 2: 1}                   en el guion: qué edición lleva cada hook (1, 2 o 3). El hook que no esté va con el arranque de siempre
  op = G.opcion(g, OPCION)                0 si este hook no lleva gancho dibujado
  if op:
      (una, dos, tres)[op - 1](g, abre)   cada edición es una función del guion: pone su lámina en g.esc["negro"], su golpe de cámara y su título
      g.esc["cierre"] = M.Lisa()          «negro» es ahora la lámina: el recuadro del final sale de aquí, de un negro limpio

  Los golpes, por donde entra la persona: `pum` (un círculo que crece), `asoma` (una forma del dibujo: una puerta, un móvil) y `cae` (la cámara se va de la lámina a su plano).
  Cada uno devuelve el espacio de lo que va pegado a la lámina y su `quita`.
"""
import math
import os
from pathlib import Path

import cv2
import numpy as np

import ajustes
import motor as M
import recetas as RE
import trazo as T
from guia import MARCO_REEL
from motor import enmarca
from motor import H, W, Paso

CLAUDE = Path(__file__).parent / "recursos/claude.png"


def opcion(g, *que):
    """La edición que toca en este hook: {hook: 1, 2 o 3}. Para mirar otra sin tocar el guion, `./boli hoja VIDEO "0 3" --opcion 3`; lo que se saca y se exporta es siempre lo que dice el guion."""
    elegidas = que[0] if que and isinstance(que[0], dict) else {h: 1 for h in que}  # `opcion(g, 1, 2, 3)`: esos hooks, con su edición 1
    op = elegidas.get(g.hook, 0)
    if op:
        op = int(os.environ.get("BOLI_OPCION") or op)
        assert op in (1, 2, 3), ("la opción del gancho es 1, 2 o 3", op)
        g.gancho = dict(opcion=op, titulo=[])
    return op


class Lamina(M.Lisa):
    """La primera pantalla: un fondo con fotos y logos que se mueven con la cámara. Se pone con `g.esc["negro"] = Lamina()`; con gente y dibujos, `caras.Gente`."""

    def __init__(self, bgr=(17, 13, 14)):
        super().__init__(bgr)
        self.it = []

    def foto(self, im, x, y, w, reg=None, r=None, a=-9.0, b=9e9, mov=None):
        """Una imagen (su ruta o sus píxeles) con su esquina en (x, y) y `w` de ancho; el alto sale de `reg` (x, y, ancho, alto en píxeles de la imagen; por defecto, entera). Devuelve su caja.
        `mov`: t → matriz (en la lámina), para que caiga, crezca o gire. `a`, `b`: desde cuándo y hasta cuándo se ve."""
        ruta, im = im, im if isinstance(im, np.ndarray) else cv2.imread(str(im))
        assert im is not None, ("no está la imagen", str(ruta))
        X0, Y0, w0, h0 = map(int, reg or (0, 0, im.shape[1], im.shape[0]))
        im = im[Y0:Y0 + h0, X0:X0 + w0]
        im = im[:, ::-1].copy() if RE.ESPEJO else im.copy()
        niv = [im]
        while niv[-1].shape[1] > 64 and niv[-1].shape[0] > 64:
            niv.append(cv2.resize(niv[-1], (niv[-1].shape[1] // 2, niv[-1].shape[0] // 2), interpolation=cv2.INTER_AREA))
        h = w * h0 / w0
        self.it.append((niv, (x, y, w, h), .07 * min(w, h) if r is None else r, a, b, mov))
        return x, y, w, h

    def logo(self, x, y, w, ruta=CLAUDE, fondo=(245, 249, 250), **k):
        """Un logo en su cuadrado de esquinas redondas, con su esquina en (x, y). Si la imagen es transparente (la de Claude lo es), sobre `fondo` y con aire."""
        im = cv2.imread(str(ruta), cv2.IMREAD_UNCHANGED)
        assert im is not None, ("no está el logo", str(ruta))
        if im.ndim == 3 and im.shape[2] == 4:
            n = int(max(im.shape[:2]) * 1.5)
            q, y0, x0 = np.full((n, n, 3), fondo, np.uint8), (n - im.shape[0]) // 2, (n - im.shape[1]) // 2
            d, al = q[y0:y0 + im.shape[0], x0:x0 + im.shape[1]], im[..., 3:] / 255
            d[:] = np.round(d * (1 - al) + im[..., :3] * al)
            im = q
        n = min(im.shape[:2])
        return self.foto(im, x, y, w, reg=(0, 0, n, n), r=w * .22, **k)

    def pinta(self, dst, m, t):
        dst[:] = self.bgr
        hh, ww = dst.shape[:2]
        for niv, (x, y, w, h), r, a, b, mov in self.it:
            if not a <= t < b:
                continue
            A = m @ mov(t) if mov else m
            q = M.aplica(A, M.redondeado(x, y, w, h, r))
            x0, y0 = np.maximum(0, np.floor(q.min(0)).astype(int) - 1)
            x1, y1 = np.minimum([ww, hh], np.ceil(q.max(0)).astype(int) + 2)
            if x1 - x0 < 2 or y1 - y0 < 2:
                continue
            e = float(np.hypot(A[0, 0], A[1, 0])) * w / niv[0].shape[1]
            k = int(np.clip(np.floor(np.log2(max(1.0, 1 / max(e, 1e-6))) + .3), 0, len(niv) - 1))
            im = niv[k]
            B = M.afin(1, -x0, -y0) @ A @ M.afin(1, x, y) @ np.diag([w / im.shape[1], h / im.shape[0], 1.0])
            v = cv2.warpAffine(im, B[:2], (int(x1 - x0), int(y1 - y0)), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
            z = np.zeros((y1 - y0, x1 - x0), np.uint8)
            cv2.fillPoly(z, [np.round((q - [x0, y0]) * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)
            d = dst[y0:y1, x0:x1].copy()
            M.mezcla(d, v, z)
            dst[y0:y1, x0:x1] = d


def cierra(q):
    """Un contorno que acaba donde empezó (los de `M.redondeado` vienen abiertos)."""
    q = np.asarray(q, float)
    return np.vstack([q, q[:2]])


def marco(caja, d=5, r=None, sem=5):
    """El borde a mano de una foto de la lámina."""
    x, y, w, h = caja
    return T.tiembla(T.remuestrea(cierra(M.redondeado(x - d, y - d, w + 2 * d, h + 2 * d, (.07 * min(w, h) if r is None else r) + d)), 14), 2.2, 90, sem)


# ── los golpes de cámara: por dónde entra la persona. Cada uno devuelve el espacio de lo que va pegado a la lámina, y cuándo se quita ──

def cae(g, abre, a="prota", dura=.52, hacia=(0, 1)):
    """La cámara se va de la lámina al plano `a`: hacia abajo (0, 1), hacia arriba (0, -1) o a un lado (1, 0), (-1, 0)."""
    g.sitios_mas = {"negro": (-hacia[0], -hacia[1])}
    g.pasos.append(Paso("gancho", "negro", a, abre, dura))
    return "en:negro", (abre + dura + .08, .01)


def asoma(g, abre, forma, R, a="prota", desde=-2.0, dura=.52):
    """La cámara se mete por una forma de la lámina (una puerta, un móvil, un escaparate) y detrás está él. `forma`: polígono; `R` (x, y, ancho): dónde cae su pantalla entera ahí dentro;
    `desde`: desde cuándo se le ve por ella (-2, desde el principio; con una puerta que se abre, un poco antes de `abre`)."""
    x, y, w = R
    f = np.asarray(forma, float)
    c0, c1 = f.min(0), f.max(0)

    def corte(p):
        q = f * (1 - p) + (np.array([x, y]) + (f - c0) / (c1 - c0) * [w, w * H / W]) * p
        return q
    por = g.portal("gancho", "negro", a, (x, y, w, w * H / W), [("entrar", abre, dura)], corte, abre=(desde, desde + .12))
    por.cierra = (abre + dura + .1, abre + dura + .11)
    return "fuera:gancho", (abre + dura, .01)


def pum(g, abre, cx=540, cy=900, dura=.42, a="prota"):
    """Se abre un círculo desde (cx, cy) y detrás está él, sin que se mueva la cámara. Con `explota`, el dibujo sale despedido desde ahí."""
    w = np.linspace(0, 2 * math.pi, 60, endpoint=False)
    f = lambda p: np.column_stack([cx + (6 + 1500 * p) * np.cos(w), cy + (6 + 1500 * p) * np.sin(w)])
    por = g.portal("gancho", "negro", a, (0, 0, W, H), [("entrar", abre, dura)], f, abre=(abre - .01, abre))
    por.cierra = (abre + dura + .1, abre + dura + .11)
    return "fuera:gancho", (abre + dura, .01)


# ── cuentas para mover lo de la lámina ──

def rota(p, w, z=1.0, x=0.0, y=0.0):
    """Los puntos `p` girados `w` radianes, a escala `z` y llevados a (x, y)."""
    c, s = math.cos(w) * z, math.sin(w) * z
    return np.asarray(p, float) @ np.array([[c, s], [-s, c]]) + [x, y]


def ruta(x, y, r, f):
    """Para el `mov` de una cara puesta en (x, y) con radio `r`: `f(t)` da dónde está y cuánto mide (x, y, radio), en la lámina."""
    def m(t):
        a, b, c = f(t)
        return M.afin(max(1e-3, c / r), a - x, b - y)
    return m


def despedida(t, abre):
    """Cuánto se ha ido hacia fuera lo que sale despedido en `abre`: 0 antes; 1, el doble de lejos."""
    u = max(0, t - abre)
    return 9 * u ** 1.5 + .5 * u


def explota(x, y, abre, cx=540, cy=900):
    """t → dónde está lo que estaba en (x, y) cuando todo sale despedido desde (cx, cy)."""
    return lambda t: (lambda k: (x + (x - cx) * k, y + (y - cy) * k))(despedida(t, abre))


def rejilla(x0, y0, x1, y1, n):
    """`n` sitios que llenan un rectángulo con celdas lo más cuadradas posible, y el radio de la cara de cada uno."""
    w, h = x1 - x0, y1 - y0
    c = min(range(1, n + 1), key=lambda c: -min(w / c, h / math.ceil(n / c)))
    f = math.ceil(n / c)
    o = []
    for i in range(n):
        a, b = i % c, i // c
        en = c if b < f - 1 or n % c == 0 else n % c
        o.append((x0 + w * (a + .5) / en, y0 + h * (b + .5) / f))
    return o, min(w / c, h / f) * (.33 if n > 1 else .285)


# ── más maneras de entrar, y un gancho entero de lámina con una imagen ──
PANT = ajustes.VIDEOS / "imagenes-ganchos"  # donde se dejan las imágenes de `escena`


def sello(x, y, r):
    """Una X grande a mano, en dos trazos. Nunca sobre unos ojos, un hocico o una boca."""
    return [T.tiembla(T.curva([(x - r, y - .94 * r), (x + .06 * r, y + .04 * r), (x + .96 * r, y + r)]), 3, 120, 8),
            T.tiembla(T.curva([(x + .94 * r, y - r), (x, y + .02 * r), (x - r, y + .95 * r)]), 3, 120, 9)]


def pulgar(x, y, k, abajo=True):
    """Una mano con el pulgar hacia abajo (o hacia arriba): el «no» que se entiende sin leer. (x, y): donde nace la muñeca, a la izquierda; `k`: lo que mide el puño de ancho.
    Devuelve los trazos y su contorno, para `tapa`."""
    con = np.vstack([T.curva([(0, .10), (.16, .06), (.34, -.02), (.62, -.06), (.88, -.02)]), T.curva([(.88, -.02), (1.0, .05), (.99, .13), (.93, .17)]), T.curva([(.93, .17), (1.06, .23), (1.05, .33), (.97, .36)]),
                     T.curva([(.97, .36), (1.05, .43), (1.02, .53), (.92, .55)]), T.curva([(.92, .55), (.95, .63), (.89, .71), (.76, .71), (.60, .71)]), T.curva([(.60, .71), (.61, .86), (.60, 1.02), (.52, 1.14), (.42, 1.13), (.37, 1.02), (.36, .88), (.28, .74), (.14, .62), (0, .58)]), [(0, .10)]])
    ded = [T.curva([(.93, .17), (.82, .18), (.70, .17)]), T.curva([(.97, .36), (.84, .37), (.70, .36)]), T.curva([(.92, .55), (.82, .55), (.70, .54)])]
    f = lambda q: (np.asarray(q, float) * [1, 1 if abajo else -1] + [0, 0 if abajo else .68]) * k + [x, y]
    return [T.tiembla(T.remuestrea(f(q), 14), 2.2, 90, 3 + i) for i, q in enumerate([con, *ded])], f(con)


def encoge(g, abre, caja, reg, hasta, a="prota", dura=.56, sigue=2.2):
    """La cámara se aleja: la lámina era un dibujo que está a su lado. `reg` (x, y, ancho): el trozo de lámina que se queda; `caja` (x, y, ancho, alto): dónde, hasta `hasta`."""
    cx, cy, cw, ch = caja
    k = cw / reg[2]

    def corte(p, cx=cx, cy=cy, cw=cw, ch=ch):
        e = p ** sigue
        return M.redondeado(cx * (1 - e), cy * (1 - e), cw + (W - cw) * e, ch + (H - ch) * e, 26 * (1 - e) + 1)
    por = g.portal("gancho", a, "negro", (cx - k * reg[0], cy - k * reg[1], k * W, k * H), [("salir", abre, dura)], corte, abre=(-2, -1.9), viaja=True)
    por.cierra = (hasta, hasta + .002)
    return "dentro:gancho", (hasta, .001)


def recuadro(g, abre, luego, caja=(1218, 572), aire=900, z=.82, vuelta=.62, cierra=None):
    """Él abajo, en su recuadro, desde el fotograma 0 (opción 2). En `abre` el recuadro se abre a pantalla completa sin que se mueva la cámara.
    `aire` baja su cara y `z` la achica: el pelo y la barbilla, dentro. `luego`: hasta cuándo se queda el marco."""
    c = g.arranque_reel(abre, caja=caja, aire=aire, vuelta=vuelta, luego=luego, z=z)
    c.cierra = (cierra or luego, (cierra or luego) + .01)
    n = len(g.L)
    g.L[n - 2].p, g.L[n - 1].p = (enmarca(c, 1, i, 3.4, 17, 6, 17, 44, "derecha", MARCO_REEL) for i in (1, 2))
    return "fuera:cuadro", (abre + .5, .01)


def zambulle(g, abre, hasta, caja=(1218, 572), arriba=340, x0=80, dura=.5):
    """Él abajo, en su recuadro, desde el fotograma 0 (opción 2). En `abre` la cámara cae en el recuadro y él llena la pantalla; la lámina se queda atrás.
    `caja`: (y, alto). `arriba`: la altura de su plano que queda en el borde de arriba del recuadro (el pelo, dentro y con aire). `hasta`: hasta cuándo dura la ventana, el final del gancho."""
    y0, h0 = caja
    w = W - 2 * x0
    R = (x0, y0 - arriba * w / W, w, H * w / W)

    def corte(p):
        return M.redondeado(x0, y0 + (R[1] - y0) * p, w, h0 + (R[3] - h0) * p, 44 * (1 - p ** 6) + 2)
    c = g.portal("cuadro", "negro", "prota", R, [("entrar", abre, dura)], corte, abre=(-2, -1.9), radio=44)
    c.cierra = (hasta, hasta + .01)
    g.raya(enmarca(c, 1, 1, 3.4, 17, 6, 17, 44, "derecha", MARCO_REEL), .02, .5, "fuera:cuadro", con=.02, nuevo=True, ritmo=lambda x: x, borra=(abre, .1))
    return "fuera:cuadro", (abre + dura, .01)


def escena(g, op, abre, fin, tit, una, dos):
    """Un gancho entero de lámina, en sus dos ediciones. `una` y `dos`: dict con `img` (de PANT), `alto` (lo que se usa de la imagen, de 1080 de ancho), `x`, `w`, `golpe`, `marco` (False, sin borde) y `r`.
    Golpes de `una`: "baja", "sube", "izq", "der", o ("encoge", caja del trozo que se queda a su lado). De `dos`: "zambulle" (la cámara cae en su recuadro) o "recuadro" (se abre sin moverla)."""
    g.esc["negro"] = lam = Lamina()
    e = una if op == 1 else dos
    x, w, alto = e.get("x", 90), e.get("w", 900), e["alto"]
    y, h = e.get("y", 262), w * alto / 1080
    caja, borde, golpe = (x, y, w, h), e.get("marco", True), e["golpe"]
    r = e.get("r", 40 if borde else 2)
    if op == 1 and golpe[0] == "encoge":
        en, q = encoge(g, abre, golpe[1], (x, y, w), fin)
        lam.foto(PANT / e["img"], *caja[:3], reg=(0, 0, 1080, alto), r=r)
        if borde:
            g.pinta([marco(caja)], -1, .001, en, (abre - .02, .1), 13)
        g.titular_centro(tit, abre, caja=(y + h + 60, 1420), quita=.12)
        return
    if op == 1:
        en, q = cae(g, abre, hacia={"baja": (0, 1), "sube": (0, -1), "izq": (-1, 0), "der": (1, 0)}[golpe])
        zona, sale = (y + h + 60, 1420), dict(esp=en, quita=.01)
    elif golpe == "zambulle":
        en, q = zambulle(g, abre, fin)
        zona, sale = (max(y + h + 24, 740), 1184), dict(esp=en, quita=.01)
    else:
        recuadro(g, abre, min(abre + 1.2, fin - .05), cierra=fin)
        en, q, zona, sale = "pantalla", (abre - .06, .08), (max(y + h + 24, 740), 1184), dict(quita=.08)
    lam.foto(PANT / e["img"], *caja[:3], reg=(0, 0, 1080, alto), r=r)
    if borde:
        g.pinta([marco(caja)], -1, .001, en, q, 13)
    g.titular_centro(tit, abre + .5 if "esp" in sale else abre - .06, caja=zona, **sale)
    g.sin_sub = abre + .4
