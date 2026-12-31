"""«Le enseñé mi idea a 1.000 clientes que no existen», el autor sentado en el podcast. Cámara y ventanas de podcast, con otras imágenes y otro orden.

EL RECORRIDO. Una tienda de disfraces para perros, probada antes de abrirla. La línea es la cuerda de la que cuelga.

  Black Mirror lo predijo en 2017   un televisor que se agrieta
  80.000 estrellas en GitHub        el contador, y se entra en él
  una red social falsa              se baja a los perfiles: nombre, edad y ciudad
  todos comentan                    globos en la pared
  una tienda de disfraces           tres fotos colgadas de la cuerda con pinzas
  miles de posibles clientes        él es la película, y se llena el cine
  me gusta, caro, mi favorito       el dinosaurio dibujado sobre la foto, el precio tachado, y se entra en el favorito
  miles de comentarios              la pared se llena
  tú analizas                       el podio de votos, y se entra
  un comprador ficticio             el pedido de Marta
  le entrevistas                    pregunta y respuesta
  el cliente ideal                  su ficha, y se entra
  lo hizo un estudiante chino       su portátil con Claude
  sígueme                           a él también le sale un cuerno
"""
from guia import *  # noqa: F403
import caras as CA
import gancho as G
import dibujos as D
import motor as M
import trazo as T

# >>> común a los podcast de el autor (cada guion lleva su copia)
import cv2


def ritmo_y(p):
    """Para una raya que cae con la cámara: su altura sigue la curva del `Paso`, siempre por delante."""
    l, y = T.largos(p), np.maximum.accumulate(p[:, 1])
    return lambda x: float(np.interp(y[0] + (y[-1] - y[0]) * curva_paso(x), y + np.arange(len(y)) * 1e-6, l) / l[-1])


def globo(x, y, w, h, r=34, pico=58, base=.2):
    """Un globo de chat con la punta abajo a la izquierda. Con `pico` 0 es un rectángulo."""
    p = M.redondeado(x, y, w, h, r)
    return np.vstack([p[:36], [(x + r + base * w * min(1, pico / 58), y + h), (x - .1 * pico, y + h + pico), (x, y + h - r - .3 * pico)], p[47:]])


def pasa(t, k):
    """Donde `k(t)` va de 0 a 1."""
    return float(k(t))


class Mil:
    """Una foto que se aleja hasta que son mil. `s(t)`: lo que mide cada una."""

    def __init__(self, ruta, s, aire=36):
        im = cv2.imread(str(ruta))
        im = cv2.copyMakeBorder(cv2.resize(im, (W - 2 * aire, H - 2 * aire), interpolation=cv2.INTER_AREA), aire, aire, aire, aire, cv2.BORDER_CONSTANT, value=(17, 13, 14))
        self.n, self.s = [im], s
        while self.n[-1].shape[1] > 24:
            self.n.append(cv2.resize(self.n[-1], (self.n[-1].shape[1] // 2, self.n[-1].shape[0] // 2), interpolation=cv2.INTER_AREA))

    def prepara(self, t):
        pass

    def pinta(self, dst, m, t):
        s = self.s(t)
        A = m @ M.afin(s, W / 2 * (1 - s), H / 2 * (1 - s))
        k = int(np.clip(math.floor(math.log2(max(1.0, 1 / A[0, 0])) + .3), 0, len(self.n) - 1))
        q = self.n[k]
        B = A @ np.diag([W / q.shape[1], H / q.shape[0], 1])
        dst[:] = cv2.warpAffine(q, B[:2], (dst.shape[1], dst.shape[0]), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)


class Muro(M.Rejilla):
    """Un muro de pantallas quietas que cambian de estado: {hueco: [(segundo, imagen), …]}."""

    def __init__(self, est, ancho=320, luz=None, radio=26, sube=0):
        super().__init__([], {}, 0, ancho=ancho, luz=luz, radio=radio)
        lee = lambda r: M.Mips(cv2.resize(cv2.imread(str(r)), (432, 768), interpolation=cv2.INTER_AREA))
        c = {}
        self.est = {h: [(t, c.setdefault(str(r), None) or c.__setitem__(str(r), lee(r)) or c[str(r)]) for t, r in q] for h, q in est.items()}
        self.huecos, self.sube = {h: 0 for h in est}, sube

    def caja(self, c, f):
        x, y, w, h = super().caja(c, f)
        return x, y - self.sube, w, h

    def prepara(self, t):
        for h, q in self.est.items():
            self.im[h] = q[max(0, sum(t >= a for a, _ in q) - 1)][1]


class Taller:
    """Las ventanas, los rótulos y los encuadres de los podcast."""

    def __init__(self, g):
        self.g = g

    def quieto(self, por):
        por.mueve, por.p = [], lambda t: 0.0
        return por

    def aparta(self, per, i, q=.3, baja=0.0):
        e = per.enc[i]
        per.enc[i] = [(k, z, cx + (.5 - q) / z, cy - baja, p) for k, z, cx, cy, p in e] if isinstance(e, list) else (e[0], e[1] + (.5 - q) / e[0], e[2] - baja, e[3])

    def marco(self, reg, x, y, w, forma="globo", izq=False, base=.2, pico=58, r=34):
        """Un trozo de una pantalla en una ventana: la caja de la pantalla entera, el recorte, el trazo de su borde y dónde cae un punto."""
        k = w / reg[2]
        h, R = reg[3] * k, (x - reg[0] * k, y - reg[1] * k, W * k, H * k)
        if forma == "caja":
            q = lambda p: M.redondeado(x + (R[0] - x) * p, y + (R[1] - y) * p, w + (R[2] - w) * p, h + (R[3] - h) * p, r * (1 - p) + 1)
            b = M.redondeado(x - 5, y - 5, w + 10, h + 10, r + 4)
        else:
            vira = lambda p: p * [-1, 1] + [2 * x + w, 0] if izq else p
            q = lambda p: vira(globo(x + (R[0] - x) * p, y + (R[1] - y) * p, w + (R[2] - w) * p, h + (R[3] - h) * p, r * (1 - p) + 1, pico * (1 - p), base))
            b = vira(globo(x - 5, y - 5, w + 10, h + 10, r + 4, pico + 4, base))
        b = np.roll(b, -int(np.argmax(b[:, 0] - b[:, 1])), 0)
        return R, q, T.tiembla(np.vstack([b, b[:1]]), 2.0, 80, 5), lambda px, py: (R[0] + px * k, R[1] + py * k)

    def abre(self, n, dentro, reg, x, y, w, a, b, hasta=None, dura=.34, borde=True, fuera="prota", esp="en:prota", antes=None, con=.1, flota=None, g=9, mueve=None, **k):
        """Una ventana a su lado: se abre en `a`, la línea la bordea y se va en `b`. `hasta`: su borde se queda hasta ahí."""
        G = self.g
        R, q, bo, pt = self.marco(reg, x, y, w, **k)
        extra = {"flota": flota} if flota else {}
        p = G.portal(n, fuera, dentro, R, mueve or [("entrar", 900, .5)], q, abre=(a, a + .18), cierra=(b, b + .01), **extra)
        if not mueve:
            self.quieto(p)
        if borde:
            f = (lambda t: bo + np.array(flota(t))) if flota else bo
            tr = bo if antes is None else T.une(antes, bo)
            G.raya((lambda t: tr + np.array(flota(t))) if flota else tr, a - .02, a + dura, esp, con=con, g=g)
            G.pinta([f if callable(f) else (lambda t: bo)], a + dura - .005, .004, esp, (hasta or b, .004), g, crece=.4)
        return p, bo, pt

    def orla(self, por, amp=2.4, sem=9):
        """El borde de una ventana mientras la pantalla se encoge o crece."""
        def f(t):
            p, q = por.p(t), por.poligono(t)
            a, b = q.min(0), q.max(0)
            d = 5 * (1 - p) - 15 * p / por.z1
            q = np.roll((a + b) / 2 + (q - (a + b) / 2) * (1 + 2 * d / (b - a)), -14, 0)
            return T.tiembla(np.vstack([q, q[:1]]), amp, 80, sem)
        return f

    def crece(self, n, dentro, reg, x, y, w, t, dura=.62, sale=True, fuera="prota", abre=None, cierra=None, a=.06, b=.56, queda=None, **k):
        """La cámara sale de una pantalla entera, que se encoge hasta su ventana (`sale`), o entra por ella."""
        G = self.g
        R, q, bo, pt = self.marco(reg, x, y, w, **k)
        p = G.portal(n, fuera, dentro, R, [("salir" if sale else "entrar", t, dura)], q, **({"abre": abre} if abre else {}), **({"cierra": cierra} if cierra else {}))
        if sale:
            G.raya(self.orla(p), t + a, t + b, "fuera:" + n, con=.1, queda=queda, g=9)
        return p, bo, pt

    def etiqueta(self, n, txt, a, t, hasta, esp="en:prota", x=76, yc=318, h=84, detras=True, mov=None, con=.1, lado="izq"):
        """El rótulo de cada pieza: una etiqueta de ropa con su número, y el nombre subrayado."""
        G = self.g
        an = sum(T._S[c][0] + .13 for c in txt) - .13
        h = min(h, 600 / an)
        w, r = 176, 62
        E = [(x, yc), (x + 46, yc - r), (x + w, yc - r), (x + w, yc + r), (x + 46, yc + r), (x, yc)]
        xn = x + w + 34
        ini = T.curva([(70, yc + 330), (62, yc + 200), (96, yc + 96), (x, yc)]) if lado == "izq" else T.curva([(1006, yc + 330), (1010, yc - 60), (820, yc - 104), (300, yc - 96), (90, yc - 60), (x, yc)])
        tr = T.une(T.tiembla(ini, 1.6, 90, 40 + n), T.tiembla(np.array(E, float), 1.4, 90, 50 + n), T.tiembla(T.curva([(x + 46, yc + r), (xn - 10, yc + r + 8), (xn + h * an * .5, yc + r + 12), (xn + h * an, yc + r + 7)]), 1.6, 90, 60 + n))
        G.raya(tr, a, a + .46, esp, detras=detras, g=10, con=con, nuevo=con < .05, queda=(hasta, .004), **({"mov": mov} if mov else {}))
        G.pinta([D.arco(x + 36, yc, 9)] + T.escribe(str(n), x + 112, yc - 38, 76, semilla=n)[0], a + .3, .14, esp, (hasta, .004), 10, detras=detras, **({"mov": mov} if mov else {}))
        G.pinta(T.escribe(txt, xn + h * an / 2, yc - h / 2, h, semilla=40 + n)[0], t, .28, esp, (hasta, .004), max(8, h * .11), detras=detras, **({"mov": mov} if mov else {}))


def subraya(x, y, w, semilla=1):
    """Un subrayado de ida y vuelta que entra y sale por la derecha."""
    return T.tiembla(T.curva([(x + w, y), (x + w * .5, y - 5), (x + 8, y + 2), (x, y + 9), (x + w * .45, y + 13), (x + w * .9, y + 12)]), 1.6, 80, semilla)


def aro(x, y, rx, ry, semilla=14, vueltas=1.25):
    return T.anillo(x, y, rx, ry, vueltas, -.7, semilla, 1.6)

def senala(k, x, y, rx, ry, sem, vueltas=1.2):
    """Tres maneras de señalar lo mismo: un aro, un subrayado o un recuadro."""
    if k == 1:
        return subraya(x - rx, y + ry * .86, 2 * rx, sem)
    if k == 2:
        return T.marco(x - rx, y - ry, 2 * rx, 2 * ry, min(26, ry * .5), 1, 4, "derecha", sem, 2.0)
    return aro(x, y, rx, ry, sem, vueltas)


def recuadra(k, x, y, w, h, r, sem, amp=2.2, cm=6):
    """Un trozo de pantalla señalado: el recuadro aprobado, un corchete por la izquierda o un subrayado."""
    if k == 1:
        q = min(w, h) * .34
        return T.tiembla(D.L((x + q, y), (x, y), (x, y + h), (x + q, y + h)), amp, 80, sem)
    if k == 2:
        return subraya(x + w * .04, y + h - 4, w * .92, sem)
    return T.marco(x, y, w, h, r, 1, cm, "derecha", sem, amp)
# <<< común

MAL = {"IAC.": "IA.", ".000": ".000"}


def arregla(ws):
    for w in ws:
        p = w["p"].strip()
        w["p"] = MAL.get(p, p)
    for i in range(len(ws) - 1, 0, -1):  # «80» y «.000», en una
        if ws[i]["p"].startswith(".000"):
            ws[i - 1]["p"] += ".000"
            ws[i - 1]["f"] = ws[i]["f"]
            del ws[i]
    for i, w in enumerate(ws):
        if w["p"] == "Esto" and w["t"] > 30:
            break
    if ws and ws[0]["p"][:1].islower() and ws[0]["t"] < .1:
        ws[0]["p"] = ws[0]["p"][:1].upper() + ws[0]["p"][1:]
    return ws


tecla = lambda t, g=-17, velo=.8: suelto("click-mechanical-click-3", t, g, 0, .3, velo, tipo="tecla")


CLAUDE = VIDEOS / "imagenes-ganchos/logo-claude.png"


def ruta(x, y, r, f):
    """Para `mov` de una cara: `f(t)` da dónde está y cuánto mide (x, y, radio), en la lámina."""
    def m(t):
        a, b, c = f(t)
        return M.afin(max(1e-3, c / r), a - x, b - y)
    return m


def pum(g, abre, cx=540, cy=900, dura=.42, cara=None):
    """Se abre un círculo desde (cx, cy) y detrás está él, sin que se mueva la cámara."""
    a = np.linspace(0, 2 * math.pi, 60, endpoint=False)
    def f(p):  # `cara`: dónde tiene él la cara; el círculo se va hacia ella y crece deprisa, para que nunca se vea cortada
        if not cara:
            return np.column_stack([cx + (6 + 1500 * p) * np.cos(a), cy + (6 + 1500 * p) * np.sin(a)])
        k, r = min(1, p / .012), 6 + (430 * min(1, p / .03) ** .5 + 1500 * p)
        fx = cara[0] if getattr(g, "cruza", lambda x: x)(0) == 0 else W - cara[0]
        return np.column_stack([cx + (fx - cx) * k + r * np.cos(a), cy + (cara[1] - cy) * k + r * np.sin(a)])
    por = g.portal("gancho", "negro", "prota", (0, 0, W, H), [("entrar", abre, dura)], f, abre=(abre - .01, abre))
    por.cierra = (abre + dura + .1, abre + dura + .11)


def cabe(x, y, k, huecos=()):
    """Cuánto puede medir una cara en (x, y) para que salga siempre entera: se encoge al llegar al borde de la pantalla o a un hueco (una función que da la distancia)."""
    k = min([k] + [d / 1.5 for d in (x - 4, W - 4 - x, y - 4, H - 4 - y)] + [h(x, y) / 1.35 for h in huecos])
    return k if k > 13 else 0.0


def explota(x, y, abre, cx=540, cy=900):
    """Cuánto se ha ido hacia fuera lo que estaba en (x, y)."""
    return lambda t: (lambda k: (x + (x - cx) * k, y + (y - cy) * k))(9 * max(0, t - abre) ** 1.5 + .5 * max(0, t - abre))


def rejilla(x0, y0, x1, y1, n):
    """`n` sitios que llenan un rectángulo con celdas lo más cuadradas posible, y lo que mide la cara de cada uno."""
    w, h = x1 - x0, y1 - y0
    c = min(range(1, n + 1), key=lambda c: -min(w / c, h / math.ceil(n / c)))
    f = math.ceil(n / c)
    o = []
    for i in range(n):
        a, b = i % c, i // c
        en = c if b < f - 1 or n % c == 0 else n % c
        o.append((x0 + w * (a + .5) / en, y0 + h * (b + .5) / f))
    return o, min(w / c, h / f) * (.33 if n > 1 else .285)


def a86_1(g, abre):
    """La IA en el centro y, a hipervelocidad, gente distinta hasta llenar la pantalla. ¡Pum!, y él."""
    esc = g.esc["negro"] = CA.Gente()
    r, q = np.random.default_rng(12), []
    f = 0
    y = 92
    while y < 1870:
        n = 8 if f % 2 else 7
        for i in range(n):
            x = 540 + (i - (n - 1) / 2) * 133 + r.uniform(-9, 9)
            if not (262 < x < 818 and 540 < y < 1310):
                q.append((x, y + r.uniform(-9, 9), r.uniform(43, 50)))
        y, f = y + 122, f + 1
    q.sort(key=lambda p: math.hypot((p[0] - 540) * 1.25, p[1] - 925) + r.uniform(-130, 130))
    for i, (x, y, k) in enumerate(q):
        u = i / len(q)
        a = -.2 + (abre - .3) * max(0, u - .3) ** .85 * 1.6
        sale = explota(x, y, abre, 540, 925)
        # nace grande y se asienta: cada una se nota al llegar
        esc.cara(300 + i, x, y, k, a=a, g=3.8, dura=.13, mov=ruta(x, y, k, lambda t, k=k, a=a, sale=sale, d=math.hypot(x - 540, y - 925): (*sale(t), k * (1 + .09 * math.sin(11 * t - d / 110) + .55 * max(0, 1 - (t - a) / .16) ** 2 + 3 * max(0, t - abre))))).crece = 0
    late = lambda t: (lambda k: M.afin(k, 540 * (1 - k), 925 * (1 - k)))(1 + .05 * abs(math.sin(math.pi * 2.6 * t)) + .07 * max(0, min(1, t / abre)) + 5 * max(0, t - abre) ** 1.3)
    esc.logo(CLAUDE, 390, 590, 300, mov=late)
    for q_ in T.escribe("IA", 540, 940, 300)[0]:
        q_ = np.asarray(q_, float)
        esc.dibujo([(q_ - [540, 925]) / 100], 540, 925, 100, g=34, mov=lambda t: (lambda k: M.afin(k))(late(t)[0, 0]))
    pum(g, abre, cy=925)
    g.sin_sub = abre + .3


def a86_2(g, abre):
    """Una persona, y de cada una salen más: 2, 8, 24, 70, 170."""
    esc = g.esc["negro"] = CA.Gente()
    ni = [1, 4, 12, 35, 88]
    cu = [-1, .2, .5, .8, 1.1]
    for lado, (y0, y1) in enumerate(((40, 730), (1190, 1880))):
        s_ = [rejilla(40, y0, 1040, y1, n) for n in ni]
        for i in reversed(range(ni[-1])):  # las nuevas, por detrás de las que ya estaban
            niv = next(j for j, n in enumerate(ni) if i < n)
            x, y = s_[-1][0][i]
            k = s_[-1][1]
            sale = explota(0, 0, abre)

            def f(t, i=i, niv=niv, s_=s_):
                j = max(0, sum(t >= c for c in cu) - 1)
                de = lambda j: (*s_[j][0][i % ni[j]], s_[j][1])
                a, b = de(max(0, j - 1)), de(j)
                p = 1 - (1 - min(1, max(0, (t - cu[j]) / .2))) ** 3 if j else 1
                x, y, z = (u + (v - u) * p for u, v in zip(a, b))
                e = 9 * max(0, t - abre) ** 1.5 + .5 * max(0, t - abre)
                y += .13 * z * math.sin(12 * t + 1.7 * i)
                return x + (x - 540) * e, y + (y - 960) * e, z * (1 + 3 * max(0, t - abre))
            esc.cara((908, 1109)[lado] + i, x, y, k, a=cu[niv], dura=.16 if niv else .0, mov=ruta(x, y, k, f), g=3.4).crece = .62
    late = lambda t: (lambda k: M.afin(k, 540 * (1 - k), 960 * (1 - k)))(1 + 5 * max(0, t - abre) ** 1.3)
    pum(g, abre, cy=960)
    g.titular_centro(("BLACK MIRROR", "LO PREDIJO"), abre - .02, caja=(938, 1176), quita=.08)
    esc.logo(CLAUDE, 455, 750, 170, mov=late)


def a86_3(g, abre):
    """Él en el centro, y corros de gente que giran a su alrededor, cada uno a su lado y cada vez más deprisa. Se entra en su círculo."""
    esc = g.esc["negro"] = CA.Gente()
    cx, cy, R0 = 540, 720, 300
    hueco = (lambda x, y: math.hypot(x - cx, y - cy) - R0 - 14, lambda x, y: math.hypot(max(0, abs(x - cx) - 450), max(0, abs(y - 1276) - 186)) - 6)
    for j, (R, n, k, v) in enumerate(((385, 19, 42, 1), (502, 22, 50, -1), (630, 25, 54, 1), (765, 28, 58, -1), (905, 31, 60, 1), (1050, 35, 62, -1), (1190, 38, 62, 1))):
        for i in range(n):
            b = 2 * math.pi * i / n

            def f(t, b=b, R=R, v=v, k=k):
                w = b + v * (.55 * t + .75 * max(0, t) ** 2) * (430 / R) ** .5
                x, y = cx + R * math.cos(w), cy + R * math.sin(w)
                return x, y, cabe(x, y, k, hueco)
            x, y = cx + R * math.cos(b), cy + R * math.sin(b)
            esc.cara(1400 + 60 * j + i, x, y, k, a=-1, dura=.14, mov=ruta(x, y, k, f), g=3.4).crece = .7
    a = np.linspace(-math.pi / 2, 1.5 * math.pi, 60)
    borde = np.column_stack([cx + R0 * np.cos(a), cy + R0 * np.sin(a)])
    esc.dibujo([T.tiembla(borde - [cx, cy], 2, 80, 4) / 100], cx, cy, 100, g=13, tapa=[(borde - [cx, cy]) * 1.06 / 100])
    en, q = G.asoma(g, abre, borde[:-1], (cx - 390, cy - 455, 780))
    placa = M.redondeado(90, 1090, 900, 372, 60)
    esc.dibujo([T.tiembla(np.vstack([placa, placa[:1]]), 2.2, 90, 6) - [540, 1276]], 540, 1276, 1, g=9, tapa=[placa - [540, 1276]])
    g.titular_centro(("BLACK MIRROR", "LO PREDIJO"), abre + .24, caja=(1120, 1432), esp=en, quita=.01)
    esc.logo(CLAUDE, cx + 150, cy + 150, 170)


ROJO, AMARILLO, NARANJA, AZUL, VERDE, ROSA, MORADO = ((c[2], c[1], c[0]) for c in ((255, 74, 61), (255, 200, 46), (255, 140, 51), (76, 141, 255), (47, 181, 124), (232, 96, 159), (155, 107, 242)))
COLORES = (ROJO, AZUL, AMARILLO, VERDE, ROSA, NARANJA, MORADO)
SUAVE = lambda u: (lambda v: v * v * (3 - 2 * v))(min(1.0, max(0.0, u)))


def gira(p, w, z=1.0, x=0.0, y=0.0):
    c, s = math.cos(w) * z, math.sin(w) * z
    return np.asarray(p, float) @ np.array([[c, s], [-s, c]]) + [x, y]


def multitud(esc, sem, sitio, abre, cx, cy, paso=128, gestos=("enfadado", "furioso"), crece=.7):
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
                         mov=ruta(x, y, k, lambda t, k=k, v=v, w=w, sale=sale: (lambda p, h: (p[0], p[1] - 24 * h, k * (1 + .13 * h + 3 * max(0, t - abre))))(sale(t), abs(math.sin(v * t / 1.6 + w))))).crece = .6
        y, f = y + 117, f + 1


def bombilla(x, y, r, gira_=0.0, roto=0.0, col=AMARILLO):
    """Una bombilla de radio `r`, con su luz de color. `roto`, de 0 a 1: cuántas grietas lleva."""
    a = np.linspace(.72 * math.pi, 2.28 * math.pi, 40)
    v = np.vstack([np.column_stack([np.cos(a), np.sin(a)]), [(.42, 1.25), (-.42, 1.25)]])
    pon_ = lambda p: gira(p, gira_, r, x, y)
    o = [("r", pon_(v), col, max(5, r * .06)), ("r", pon_(M.redondeado(-.42, 1.25, .84, .5, .12)), (150, 146, 140), max(5, r * .055))]
    o += [("l", pon_([(-.42, 1.25 + h), (.42, 1.33 + h)]), CA.NEGRO, r * .05) for h in (.1, .24)]
    o += [("l", pon_([(-.2, 1.2), (-.26, .3), (-.12, .05), (0, .3), (.12, .05), (.26, .3), (.2, 1.2)]), CA.NEGRO, max(4, r * .05))]
    q = np.random.default_rng(4)
    for i in range(int(round(14 * roto))):
        w, u = 2.4 * i, .1
        p = [(0, -.1)]
        while u < .98:
            u, w = u + .2, w + q.uniform(-.35, .35)
            p.append((min(u, .97) * math.cos(w), min(u, .97) * math.sin(w)))
        o.append(("l", pon_(p), CA.NEGRO, max(4, r * .04)))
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
        return [("r", gira(fo, gi * u, 1 + 3.2 * u, x + math.cos(w) * (d + ve * u), y + math.sin(w) * (d + ve * u) + 1500 * u * u), col, 8) for w, d, fo, ve, gi in L] if u >= 0 else []
    return f


def bocadillo(x, y, w, col, dentro, z=1.0):
    """Un comentario furioso: su globo de color y, dentro, un garabato, una cruz o un golpe de voz. Sin letras."""
    pon_ = lambda p: gira(p, w, z, x, y)
    c = np.vstack([M.redondeado(-92, -62, 184, 124, 34)])
    o = [("r", pon_([(-30, 50), (26, 50), (-44, 100)]), col, 9), ("r", pon_(c), col, 9), ("p", pon_([(-26, 44), (20, 44), (-6, 60)]), col, 0)]
    if dentro == 0:
        o += [("l", pon_([(-60 + 13 * i, 26 * (-1) ** i) for i in range(10)]), CA.BLANCO, 11)]
    elif dentro == 1:
        o += [("l", pon_(p), CA.BLANCO, 16) for p in ([(-30, -32), (30, 32)], [(30, -32), (-30, 32)])]
    else:
        o += [("l", pon_([(k, -36), (k * .9, 10)]), CA.BLANCO, 16) for k in (-40, 0, 40)] + [("l", pon_([(k * .9, 34), (k * .9, 36)]), CA.BLANCO, 18) for k in (-40, 0, 40)]
    return o


def b86_1(g, abre):
    """La idea en el centro y miles de clientes furiosos que la acribillan a comentarios hasta que revienta."""
    esc = g.esc["negro"] = CA.Gente()
    cx, cy = 540, 560
    multitud(esc, 21, lambda x, y: math.hypot(x - cx, y - cy - 30) > 285 and not (905 < y < 1395), abre, cx, cy)
    r, T0 = np.random.default_rng(5), []
    for i in range(34):
        w = r.uniform(-math.pi, 0) if i % 3 else r.choice([-.25, math.pi + .25]) + r.uniform(0, .3)
        T0.append((-.3 + (abre + .22) * i / 34, w, COLORES[i % 7] if i % 2 else ROJO, i % 3, r.uniform(-.35, .35)))
    golpe_ = lambda t: sum(math.exp(-(t - a - .26) / .05) * (t >= a + .26) for a, *_ in T0)

    def f(t):
        k = golpe_(t)
        o = [] if t >= abre else bombilla(cx + 17 * k * math.sin(61 * t), cy + 15 * k * math.cos(47 * t), 165 * (1 + .1 * k), .13 * k * math.sin(40 * t), roto=max(0, t) / abre)
        for a, w, col, d, gi in T0:
            u = (t - a) / .26
            if 0 <= u < 1:
                R = 175 + 760 * (1 - u) ** 1.2
                o += bocadillo(cx + R * math.cos(w), cy + R * math.sin(w), gi, col, d, .85 + .35 * (1 - u))
            elif 1 <= u < 1.45:  # al dar, salpica
                o += [("l", [(cx + q * math.cos(w + s), cy + q * math.sin(w + s)) for q in (185 + 190 * (u - 1), 240 + 420 * (u - 1))], col, 13) for s in (-.24, 0, .24)]
        return o
    esc.vivo(f)
    esc.vivo(cachos(cx, cy, 165, abre, n=22))
    pum(g, abre, cy=cy)
    g.titular_centro(("MIS CLIENTES", "DESTROZARON", "MI IDEA"), abre - .01, caja=(940, 1350), quita=.08)
    esc.logo(CLAUDE, 40, 40, 150)


def mano(x, y, w, z, col):
    """Una mano que señala, con la punta del dedo en (x, y), y su manga de color hasta fuera de la pantalla."""
    pon_ = lambda p: gira(p, w, z, x, y)
    return [("r", pon_([(-1.95, -.62), (-9, -.78), (-9, .82), (-1.95, .66)]), col, 9),
            ("r", pon_(M.redondeado(-2.05, -.72, .34, 1.46, .1)), CA.BLANCO, 9),
            ("r", pon_(D.C((-1.75, -.5), (-1.2, -.52), (-.95, -.3), (-.2, -.24), (0, -.06), (-.2, .13), (-.85, .13), (-.74, .3), (-.86, .5), (-1.1, .62), (-1.75, .56), (-1.75, -.5))), CA.NEGRO, 9),
            ("l", pon_(D.C((-.86, .13), (-1.15, .15), (-1.22, .3), (-1.0, .33), (-.76, .31))), CA.BLANCO, 8),
            ("l", pon_(D.C((-.9, .5), (-1.12, .47), (-1.16, .36))), CA.BLANCO, 8),
            ("l", pon_(D.C((-1.5, -.5), (-1.2, -.2), (-1.0, -.02))), CA.BLANCO, 8)]


def b86_2(g, abre):
    """Una bombilla enorme, dedos que la señalan y le dan desde todas partes, grietas, y se parte en mil trozos."""
    esc = g.esc["negro"] = CA.Gente()
    cx, cy, R, parte = 540, 470, 262, abre - .13
    multitud(esc, 27, lambda x, y: y > 1400 and math.hypot(x - 540, y - 1465) > 135, abre, cx, cy)
    dedos = [(w, i) for i, w in enumerate(np.linspace(-math.pi - .32, .32, 11))]

    def f(t):
        k = sum(math.exp(-(t - a) / .06) * (t >= a) for a in np.arange(.02, parte, .1))
        o = bombilla(cx + 9 * k * math.sin(70 * t), cy + 9 * k * math.cos(53 * t), R * (1 + .025 * k), .03 * k * math.sin(40 * t), roto=max(.08, t / parte)) if t < parte else []
        for w, i in dedos:
            en = R + 34 + 95 * abs(math.sin(math.pi * (t * 5 + i * .37))) + 1500 * max(0, t - parte) ** 1.3
            o += mano(cx + en * math.cos(w), cy + en * math.sin(w), w + math.pi, 96, COLORES[i % 7])
        return o
    esc.vivo(f)
    esc.vivo(cachos(cx, cy, R, parte, n=34, v=2100))
    pum(g, abre, cy=cy)
    g.titular_centro(("MIS CLIENTES", "DESTROZARON", "MI IDEA"), abre - .01, caja=(985, 1350), quita=.08)
    esc.logo(CLAUDE, 465, 1392, 150)


def b86_3(g, abre):
    """La idea, dibujada en un papel: rotuladores de todos los colores la tachan a la vez, el papel se arruga y sale volando."""
    esc = g.esc["negro"] = CA.Gente()
    cx, cy, arruga = 540, 520, abre - .36
    multitud(esc, 33, lambda x, y: not (905 < y < 1395), abre, cx, cy)
    r = np.random.default_rng(3)
    TA_ = []
    for i in range(16):
        w = r.uniform(-.7, .7) + (math.pi if i % 2 else 0)
        c = np.array([r.uniform(-90, 90), r.uniform(-210, 190)])
        z = np.array([(-300 + 100 * j, 62 * (-1) ** j) for j in range(7)], float) * r.uniform(.75, 1.0)
        TA_.append((-.12 + (arruga + .02) * i / 16, T.remuestrea(np.clip(gira(z, w) + c, (-330, -350), (330, 350)), 12), COLORES[(0, 0, 1, 0, 6, 0, 3, 4)[i % 8]]))
    hoja = np.array([(-360, -385), (0, -392), (355, -380), (366, 0), (358, 384), (0, 392), (-355, 380), (-368, 0)], float)
    hoja = T.remuestrea(np.vstack([hoja, hoja[:1]]), 60)
    w_ = np.arctan2(hoja[:, 1], hoja[:, 0])
    bola = np.column_stack([np.cos(w_), np.sin(w_)]) * (150 + 26 * np.sin(7 * w_) + 15 * np.cos(11 * w_))[:, None]

    def f(t):
        p = SUAVE((t - arruga) / .17)
        u = max(0, t - arruga - .17)
        z, gi = 1 + 34 * u ** 1.7, 1.6 * p + 9 * u + .025 * math.sin(33 * t) * (1 - p)
        x, y = cx + 7 * math.sin(41 * t) * (1 - p), cy + 7 * math.cos(37 * t) * (1 - p)
        junta = lambda q: q * (1 - p) + p * 128 * np.tanh(q / 230) * [1, 1]
        pon_ = lambda q: gira(junta(np.asarray(q, float)), gi, z, x, y)
        o = [("r", gira(hoja * (1 - p) + bola * p, gi, z, x, y), (238, 244, 246), 10)]
        o += [("l" if k in "lr" else k, pon_(np.vstack([q, q[:1]]) if k == "r" else q), CA.NEGRO, n * 1.15) for k, q, _, n in bombilla(0, -70, 205)]
        for a, q, col in TA_:
            n = int(len(q) * (t - a) / .15)
            if n > 1:
                o.append(("l", pon_(q[:n]), col, 26))
                if n < len(q) and p == 0:  # el rotulador que la está haciendo
                    b = pon_(q[:n])[-1]
                    o += [("t", [b + [26, -34], b + [190, -250]], col, 44), ("r", [b, b + [6, -44], b + [44, -18]], CA.BLANCO, 5)]
        if p:
            o += [("l", gira(np.array(q) * p, gi, z, x, y), (120, 118, 112), 7) for q in ([(-110, -60), (-20, -10), (60, -90)], [(-20, -10), (-60, 90)], [(-20, -10), (50, 40), (120, 20)], [(50, 40), (30, 110)])]
        return o
    esc.vivo(f)
    pum(g, abre, cy=cy)
    g.titular_centro(("MIS CLIENTES", "DESTROZARON", "MI IDEA"), abre - .01, caja=(940, 1350), quita=.08)
    esc.logo(CLAUDE, 40, 40, 150)


def tele_(x, y, w, col, pantalla=CA.NEGRO, z=1.0):
    """Un televisor de los de antes: antenas, mueble de color, pantalla y dos botones. `w`: el ancho de la pantalla."""
    pon_ = lambda p: np.asarray(p, float) * w * z + [x, y]
    n = max(4, min(20, .022 * w * z))
    return [("l", pon_([(-.3, -.95), (-.04, -.56), (.26, -1.0)]), CA.BLANCO, n), ("r", pon_([(-.42, .5), (-.5, .72), (-.36, .72), (-.26, .5)]), col, n), ("r", pon_([(.42, .5), (.5, .72), (.36, .72), (.26, .5)]), col, n),
            ("r", pon_(M.redondeado(-.64, -.54, 1.28, 1.08, .12)), col, n), ("r", pon_(M.redondeado(-.52, -.42, 1.04, .84, .1)), pantalla, n)]


def placa(esc, y0=1090, alto=372):
    p = M.redondeado(90, y0, 900, alto, 60)
    c = [540, y0 + alto / 2]
    esc.dibujo([T.tiembla(np.vstack([p, p[:1]]), 2.2, 90, 6) - c], *c, 1, g=9, tapa=[p - c])


def en_tele(g, abre, cx, cy, w):
    """Él, en la pantalla de un televisor desde el fotograma 0. En `abre` se entra por ella."""
    f = M.redondeado(cx - .5 * w, cy - .4 * w, w, .8 * w, .09 * w)
    return G.asoma(g, abre, f, (cx - .66 * w, cy - .8 * w, 1.32 * w))[0]


def d86_1(g, abre):
    """Una pantalla dentro de una pantalla dentro de una pantalla, sin fin, y en la última, él."""
    esc = g.esc["negro"] = CA.Gente()
    cx, cy, w, k = 540, 640, 400, 1.72

    def f(t):
        s = 2.3 * t + .55 * max(0, t) ** 2
        o = []
        for j in range(6, -1, -1):
            z = k ** (j + s % 1)
            o += tele_(cx, cy, w * z, COLORES[(j - int(s // 1)) % 7])
        return o + tele_(cx, cy, w, ROJO)
    esc.vivo(f, amp=1.2)
    en = en_tele(g, abre, cx, cy, w)
    placa(esc)
    g.titular_centro(("BLACK MIRROR", "YA ES REAL"), abre + .24, caja=(1120, 1432), esp=en, quita=.01)
    esc.logo(CLAUDE, 760, 800, 150)


def d86_2(g, abre):
    """De la pantalla rota del televisor salen brazos hacia todas partes, y las manos llegan hasta aquí."""
    esc = g.esc["negro"] = CA.Gente()
    cx, cy = 540, 590
    esc.vivo(lambda t: tele_(cx + 6 * math.sin(50 * t), cy + 6 * math.cos(43 * t), 520, MORADO))
    # dónde llega cada mano, en qué momento sale y su color
    B_ = [(130, 210, -.55), (960, 960, -.5), (930, 200, -.3), (290, 1700, -.52), (100, 640, -.05), (985, 590, .1), (790, 1690, -.35), (540, 130, .34), (140, 960, .46)]
    B_ = [(x, y, a, COLORES[i % 7], 1.7 * i) for i, (x, y, a) in enumerate(B_)]

    def f(t):
        o = [("l", [(cx, cy), *[(cx + q * math.cos(w + .2 * (-1) ** j), cy + .75 * q * math.sin(w + .2 * (-1) ** j)) for j, q in enumerate((70, 150, 235))]], CA.BLANCO, 7) for w in np.linspace(.2, 6.1, 9)]
        for x, y, a, col, fa in reversed(B_):
            u = SUAVE((t - a) / .55)
            if u <= 0:
                continue
            se = max(0, t - abre + .2)
            v = np.array([x - cx, y - cy], float) * u * (1 + .05 * math.sin(8 * t + fa)) * (1 + 1.5 * se)
            d, L = v / np.hypot(*v), np.hypot(*v)
            n, h = np.array([-d[1], d[0]]), np.linspace(0, 1, 18)
            p = np.array([cx, cy]) + np.outer(h, v) + np.outer(46 * np.sin(h * 6 + 7 * t + fa) * np.sin(math.pi * h), n)
            z = (.6 + .95 * SUAVE((t - a) / 1.5)) * (1 + 4 * se)  # cada vez más cerca
            o.append(("t", p, col, 42 + 14 * z))
            wm, c, ci = math.atan2(d[1], d[0]), p[-1], .5 + .5 * math.sin(11 * t + fa)  # la mano se abre y se cierra
            for ab, la in ((-1.25, 66), (-.55, 100), (-.17, 112), (.2, 104), (.58, 82)):
                an = wm + ab * (1 - .35 * ci)
                q0 = c + 30 * z * np.array([math.cos(wm + ab), math.sin(wm + ab)])
                q1 = q0 + la * z * .7 * np.array([math.cos(an), math.sin(an)])
                an2 = an - (.9 * ci if ab > 0 else -.9 * ci)
                o.append(("t", [q0, q1, q1 + la * z * .42 * np.array([math.cos(an2), math.sin(an2)])], col, 25 * z))
            aa = np.linspace(0, 2 * math.pi, 22)
            k = np.column_stack([np.cos(aa), np.sin(aa)])
            o += [("r", c + 50 * z * k, col, 7), ("p", c + 45 * z * k - 14 * z * d, col, 0), ("p", c + 40 * z * k + 16 * z * d, col, 0)]
        return o
    esc.vivo(f, amp=1.2)
    placa(esc)
    pum(g, abre, cy=cy)
    g.titular_centro(("BLACK MIRROR", "YA ES REAL"), abre - .01, caja=(1120, 1432), quita=.08)
    esc.logo(CLAUDE, 465, 1500, 150)


def d86_3(g, abre):
    """Un televisor enorme, apagado, que se despierta: es un ojo. Mira a un lado y a otro, te ve, la pupila se dilata y por ella entra él."""
    esc = g.esc["negro"] = CA.Gente()
    cx, cy, w = 540, 640, 730
    aa = np.linspace(0, 2 * math.pi, 40)
    circ = np.column_stack([np.cos(aa), np.sin(aa)])

    def f(t):
        ab = .1 + .5 * SUAVE((t + .05) / .2) - .5 * SUAVE((t - .22) / .1) + .9 * SUAVE((t - .32) / .2) - .9 * math.exp(-((t - .92) / .045) ** 2)  # se entreabre, se cierra, y se abre del todo; luego, un parpadeo
        en = SUAVE((t - .3) / .15)
        te = 7 * math.sin(50 * t) * (1 - en) + 3 * math.sin(23 * t)
        x0 = cx + te
        o = sol(cx, cy, .8 * t + 1.5 * en, (MORADO, AZUL) if en > .5 else (CA.NEGRO, (70, 40, 58)))
        o += tele_(x0, cy, w, ROJO, AMARILLO if en > .5 else (62, 48, 46))
        if en < .5:  # aún sin señal
            o += [("l", [(x0 - 340, cy - 260 + ((90 * i + 1500 * t) % 540)), (x0 + 340, cy - 260 + ((90 * i + 1500 * t) % 540))], (110, 92, 90), 9) for i in range(6)]
        s = np.linspace(-1, 1, 26)
        al = lambda a_: np.vstack([np.column_stack([330 * s, -225 * a_ * (1 - s * s)]), np.column_stack([330 * s[::-1], 225 * a_ * (1 - s[::-1] ** 2)])]) + [x0, cy]
        o.append(("r", al(ab), CA.BLANCO, 12))
        mx = -120 * SUAVE((t - .42) / .1) + 240 * SUAVE((t - .62) / .1) - 120 * SUAVE((t - .92) / .06)  # mira a un lado, al otro, y a ti
        z = 1 + .28 * SUAVE((t - 1.0) / .12) + .05 * math.sin(14 * t)
        borde = lambda p: np.column_stack([np.clip(p[:, 0], x0 - 326, x0 + 326), np.clip(p[:, 1], cy - 225 * ab * (1 - ((p[:, 0] - x0) / 330) ** 2).clip(0), cy + 225 * ab * (1 - ((p[:, 0] - x0) / 330) ** 2).clip(0))])
        if ab > .16:
            c = np.array([x0 + mx, cy])
            o += [("r", borde(c + 150 * z * circ), VERDE, 10), *[("l", borde(c + np.outer(np.linspace(80, 138, 5) * z, [math.cos(k), math.sin(k)])), CA.BLANCO, 6) for k in np.linspace(0, 2 * math.pi, 15)[:-1] + t],
                  ("p", borde(c + (62 + 60 * SUAVE((t - 1.0) / .5)) * z * circ), CA.NEGRO, 0), ("p", borde(c + [-34, -40] + 20 * circ), CA.BLANCO, 0)]
        o.append(("l", np.vstack([al(ab), al(ab)[:1]]), CA.NEGRO, 15))
        o += [("l", [(x0 + 330 * k, cy - 225 * ab * (1 - k * k) - 8), (x0 + 330 * k * 1.12, cy - 225 * ab * (1 - k * k) - 62)], CA.NEGRO, 15) for k in (-.7, -.42, -.14, .14, .42, .7)]
        return o
    esc.vivo(f, amp=1.0)
    placa(esc, 1110, 372)
    pum(g, abre, cy=cy, cara=(680, 727))
    g.titular_centro(("BLACK MIRROR", "YA ES REAL"), abre - .01, caja=(1140, 1452), quita=.08)
    esc.logo(CLAUDE, 850, 1020, 150)


def euro(x, y, r, z=1.0, col=CA.NEGRO, gi=0.0, g=.13):
    """El signo del euro, a mano."""
    a = np.radians(np.linspace(48, 312, 20))
    pon_ = lambda p: gira(p, gi, r * z, x, y)
    return [("l", pon_(np.column_stack([.12 + .5 * np.cos(a), .55 * np.sin(a)])), col, max(2, g * 1.5 * r * z)), *[("l", pon_([(-.62, k), (.18, k)]), col, max(2, g * 1.2 * r * z)) for k in (-.13, .13)]]


def billete(x, y, w, gi=0.0, z=1.0, col=VERDE, dobla=0.0):
    """Un billete de color, `w` de ancho. `dobla`: cuánto ondea."""
    s = np.linspace(-.5, .5, 9)
    on = .07 * np.sin(2 * math.pi * s + dobla) if dobla else 0 * s
    pon_ = lambda p: gira(p, gi, w * z, x, y)
    c = np.vstack([np.column_stack([s, on - .26]), np.column_stack([s[::-1], on[::-1] + .26])])
    aa = np.linspace(0, 2 * math.pi, 18)
    return [("r", pon_(c), col, max(3, .035 * w * z)), ("p", pon_(np.column_stack([.17 * np.cos(aa), .17 * np.sin(aa)])), CA.BLANCO, 0), *euro(x, y, .15 * w, z, CA.NEGRO, gi, .16),
            *[("l", pon_([(k * .4, -.1), (k * .4, .1)]), CA.BLANCO, max(2, .03 * w * z)) for k in (-1, 1)]]


def moneda(x, y, r, z=1.0, col=AMARILLO, canto=1.0, gi=0.0):
    """Una moneda. `canto`, de -1 a 1: cuánto se la ve de frente mientras gira."""
    aa = np.linspace(0, 2 * math.pi, 26)
    k = max(.12, abs(canto))
    o = [("r", gira(np.column_stack([k * np.cos(aa), np.sin(aa)]), gi, r * z, x, y), col, max(3, .1 * r * z))]
    return o + ([(q, gira((np.asarray(p) - [x, y]) * [k, 1], 0, 1, x, y), c, g) for q, p, c, g in euro(x, y, .85 * r, z, CA.NEGRO, gi)] if k > .4 else [])


def derecho(g, f):
    """Una escena con letras o números: en las versiones en espejo se dibuja al revés para que se lea bien."""
    if getattr(g, "cruza", lambda x: x)(0) == 0:
        return f
    return lambda t: [(q, np.asarray(p, float) * [-1, 1] + [W, 0], c, n) for q, p, c, n in f(t)]


def sol(cx, cy, w, cols, n=14):
    """Rayos de color que giran detrás y llenan la pantalla."""
    a = np.linspace(0, 2 * math.pi, 2 * n + 1) + w
    return [("p", [(cx, cy), (cx + 2100 * math.cos(p), cy + 2100 * math.sin(p)), (cx + 2100 * math.cos(q), cy + 2100 * math.sin(q))], cols[i % len(cols)], 0) for i, (p, q) in enumerate(zip(a[:-1], a[1:]))]


MILLONES = ("4 MILLONES", "EN 24 HORAS")


def e86_1(g, abre):
    """Llueven billetes, el montón sube hasta llenar la pantalla y el estudiante sube con él, cada vez más grande."""
    esc = g.esc["negro"] = CA.Gente()
    nivel = lambda t: 1010 - 1190 * (max(0, t + .1) / (abre + .1)) ** 1.35
    r, Q = np.random.default_rng(7), []
    for j in range(24):
        y = 1890 - 88 * j
        for i in range(6):
            x = 90 + 180 * i + (90 if j % 2 else 0) + r.uniform(-24, 24)
            a = -1 if y > 1010 else (abre + .1) * ((1010 - y) / 1190) ** (1 / 1.35) - .1
            Q.append((x, y + r.uniform(-14, 14), a, r.uniform(-.5, .5), (VERDE, VERDE, (110, 200, 120), AMARILLO, VERDE, AZUL)[int(r.integers(6))], r.uniform(-300, 300)))

    def f(t):
        o = []
        for x, y, a, gi, col, dx in Q:
            u = 1 - min(1, max(0, (a - t) / .42))
            if u <= 0:
                continue
            q = 1 - u
            bo = 7 * math.sin(9 * t + x / 90) if u >= 1 else 0
            o += billete(x + dx * q, y - 1300 * q ** 1.3 + bo, 235, gi + 5 * q, 1 + .3 * q, col, 9 * t + x)
        return o
    esc.vivo(derecho(g, f), amp=1.0)

    def yo(t):
        k = 165 * (1 + .75 * SUAVE(t / abre)) * (1 + 2.5 * max(0, t - abre + .05))
        return 540 + 26 * math.sin(7 * t), max(nivel(t) - .75 * k, 1.95 * k) + 14 * math.sin(13 * t), k
    x, y, k = yo(0)
    def mov(t):
        a, b, c = yo(t)
        w, z = .14 * math.sin(9 * t), c / 165
        return np.array([[z * math.cos(w), -z * math.sin(w), a - x], [z * math.sin(w), z * math.cos(w), b - y], [0, 0, 1.0]])
    esc.cara(5004, x, y, 165, a=-1, g=9, gesto="risa", mov=mov).crece = .5
    ca = esc.cosas[-1]
    ca.pinta = lambda d, m, t, bgr, pinta=ca.pinta: pinta(d, m, t, (72, 128, 226))  # la piel, rellena

    def birrete(t):
        m = mov(t)
        pon_ = lambda p: (np.asarray(p, float) * 165) @ m[:2, :2].T + yo(t)[:2]
        bo = .12 * math.sin(17 * t)
        n = 9 * (yo(t)[2] / 165) ** .5
        return [("r", pon_([(-.72, -1.12), (.72, -1.12), (.78, -.66), (0, -.56), (-.78, -.66)]), MORADO, n), ("r", pon_([(0, -1.62), (1.35, -1.2), (0, -.8), (-1.35, -1.2)]), MORADO, n),
                ("l", pon_([(0, -1.2), (1.08 + bo / 2, -1.05), (1.1 + bo, -.5)]), AMARILLO, 1.4 * n), ("r", pon_([(1.02 + bo, -.55), (1.18 + bo, -.55), (1.24 + bo, -.2), (.98 + bo, -.2)]), AMARILLO, n * .7)]
    esc.vivo(birrete)
    placa(esc, 1080, 380)
    pum(g, abre, cy=560, cara=(592, 739))
    g.titular_centro(MILLONES, abre - .01, caja=(1112, 1428), quita=.08)
    esc.logo(CLAUDE, 850, 990, 150)


def e86_2(g, abre):
    """Una tragaperras con el logo de Claude: ruedan los números, salen cuatro millones y vomita monedas hasta tapar la pantalla."""
    esc = g.esc["negro"] = CA.Gente()
    num = {}
    for d in "0123456789":
        q = np.vstack([np.asarray(p, float) for p in T.escribe(d, 0, 0, 150)[0]])
        num[d] = [np.asarray(p, float) - (q.min(0) + q.max(0)) / 2 for p in T.escribe(d, 0, 0, 150)[0]]
    cx, X0, X1, Y0, Y1 = 520, 70, 970, 250, 1010
    para = [.35 + .1 * i for i in range(7)]
    r = np.random.default_rng(11)
    MO = [(-.75 + (abre + .72) * i / 170, r.uniform(-1, 1), r.uniform(.6, 1.25), r.uniform(0, 6), (AMARILLO, NARANJA, AMARILLO)[i % 3]) for i in range(170)]

    def f(t):
        tm = max(0, t - .95) / (abre - .95)
        dx, dy = 9 * math.sin(47 * t) * (.5 + tm), 8 * math.cos(39 * t) * (.5 + tm)
        en = lambda p: np.asarray(p, float) + [dx, dy]
        o = sol(cx, 640, .9 * t, (MORADO, AZUL))
        # la palanca
        b = .9 * max(0, math.cos(min(1, max(0, (t + .1) / .35)) * math.pi)) if t < .25 else .9 * (1 - SUAVE((t - .25) / .5)) * -1 + .9
        p1 = np.array([1012, 640 - 230 * b])
        o += [("t", en([(960, 660), (1012, 660), p1]), (150, 146, 140), 24)]
        aa = np.linspace(0, 2 * math.pi, 22)
        o.append(("r", en(p1 + 44 * np.column_stack([np.cos(aa), np.sin(aa)])), AMARILLO, 9))
        o += [("r", en(M.redondeado(X0, Y0, X1 - X0, Y1 - Y0, 90)), ROJO, 13), ("r", en(M.redondeado(X0 + 40, 470, X1 - X0 - 80, 250, 34)), CA.BLANCO, 9)]
        an = (X1 - X0 - 100) / 7
        for i, d in enumerate("4000000"):
            x, v = X0 + 50 + an * (i + .5), (para[i] - t) * 13
            s = v if v > 0 else -.16 * math.exp(-(t - para[i]) / .06) * math.sin(30 * (t - para[i]))
            for k in (-1, 0, 1):
                n = int(math.floor(s)) + k
                y = 595 + (n - s) * 215
                if 380 < y < 810:
                    c = str((int(d) + n) % 10)
                    o += [("l", en(p * [.72, .95] + [x, y]), CA.NEGRO if v > 0 else VERDE if i else ROJO, 19) for p in num[c]]
        o += [("p", en([(X0 + 34, a), (X1 - 34, a), (X1 - 34, b_), (X0 + 34, b_)]), ROJO, 0) for a, b_ in ((292, 474), (716, 905))]
        for i in range(12):  # las luces, que corren
            q = en((X0 + 70 + i * (X1 - X0 - 140) / 11, 428))
            o.append(("p", q + 15 * np.column_stack([np.cos(aa), np.sin(aa)]), AMARILLO if (i + int(t * 14)) % 3 else CA.BLANCO, 0))
        o += [("l", en([(X0 + 40 + 0, a), (X1 - 40, a)]), CA.BLANCO, 9) for a in (472, 718)]
        o += [("l", en([(X0 + 50 + an * i, 474), (X0 + 50 + an * i, 716)]), (150, 146, 140), 5) for i in range(1, 7)]
        o += [("r", en(M.redondeado(cx - 230, 820, 460, 130, 40)), CA.NEGRO, 11)]
        for a, lado, ve, fa, col in MO:  # las monedas: salen de la boca y vienen hacia aquí
            u = t - a
            if u < 0:
                continue
            z = .55 + 1.7 * u * ve + 5 * max(0, t - abre) + .5 * tm
            x, y = cx + lado * (180 + 720 * u * ve), 890 - 780 * ve * u * (1 - .1 * abs(lado)) + 1700 * u * u
            if -300 < x < 1380 and y < 2200:
                o += moneda(x, y, 70, z, col, math.cos(9 * u + fa), .4 * math.sin(fa))
        return o
    esc.vivo(derecho(g, f), amp=1.0)
    placa(esc, 1130, 380)
    pum(g, abre, cy=700, cara=(592, 739))
    g.titular_centro(MILLONES, abre - .01, caja=(1162, 1478), quita=.08)
    esc.logo(CLAUDE, 445, 268, 146)


def e86_3(g, abre):
    """Él en la pantalla de un portátil del que salen billetes disparados hacia aquí, cada vez más y más grandes. Se entra por la pantalla."""
    esc = g.esc["negro"] = CA.Gente()
    cx, cy, w = 540, 600, 520
    r = np.random.default_rng(5)
    Q = [(i * 2.39996 + r.uniform(-.2, .2), r.uniform(0, 1), r.uniform(-4, 4), (VERDE, VERDE, AMARILLO, VERDE, ROSA, VERDE, AZUL)[i % 7], r.uniform(.8, 1.2)) for i in range(190)]

    def f(t):
        s = .75 * t + .28 * max(0, t) ** 2
        o = []
        for u, b, gi, col, e in sorted((((s * e + fa) % 1, b, gi, col, e) for b, fa, gi, col, e in Q), key=lambda q: q[0]):
            R = 230 + 1250 * u ** 1.5
            o += billete(cx + R * math.cos(b), cy + 60 + 1.25 * R * math.sin(b), 170, gi * (.4 + u), .5 + 2.7 * u ** 1.2, col, 8 * t + b)
        k = 1 + .015 * math.sin(26 * t)
        pon_ = lambda p: np.asarray(p, float) * w * k + [cx, cy]
        return o + [("r", pon_([(-.6, .47), (.6, .47), (.76, .66), (-.76, .66)]), AZUL, 12), ("l", pon_([(-.5, .53), (.5, .53)]), CA.BLANCO, 9), ("l", pon_([(-.55, .58), (.55, .58)]), CA.BLANCO, 9),
                    ("r", pon_(M.redondeado(-.58, -.48, 1.16, .96, .08)), AZUL, 12), ("r", pon_(M.redondeado(-.5, -.4, 1.0, .8, .05)), CA.NEGRO, 9)]
    esc.vivo(derecho(g, f), amp=1.0)
    en = en_tele(g, abre, cx, cy, w)
    placa(esc)
    g.titular_centro(MILLONES, abre + .24, caja=(1122, 1430), esp=en, quita=.01)
    esc.logo(CLAUDE, 790, 800, 150)


ESCENAS = {1: (a86_1, a86_2, a86_3), 2: (b86_1, b86_2, b86_3), 4: (d86_1, d86_2, d86_3), 5: (e86_1, e86_2, e86_3)}


def gancho_nuevo(g, OP, abre, fin):
    if g.hook in ESCENAS:
        return ESCENAS[g.hook][OP - 1](g, abre)
    """Los ganchos del 27-12 (el del hook 3 va aparte): el título en un bloque, una escena grande y un golpe de cámara; de cada uno, dos ediciones."""
    tit, una, dos = {
        1: (("MILES DE", "CLIENTES", "FALSOS"), dict(img="a86-1.png", alto=770, golpe="izq"), dict(img="a86-2.png", alto=600, golpe="recuadro", marco=False)),
        2: (("MIS CLIENTES", "DESTROZARON", "MI IDEA"), dict(img="b86-1.png", alto=770, golpe="baja"), dict(img="b86-2.png", alto=575, golpe="zambulle", marco=False)),
        4: (("BLACK MIRROR", "YA ES REAL"), dict(img="d86-1.png", alto=744, golpe="sube", marco=False), dict(img="d86-2.png", alto=572, golpe="zambulle", marco=False)),
        5: (("4 MILLONES", "EN 24 HORAS"), dict(img="e86-1.png", alto=750, golpe="der"), dict(img="e86-2.png", alto=560, golpe="recuadro", marco=False))}[g.hook]
    # al caer en su recuadro, un poco más de plano: la barbilla y el pelo, siempre dentro
    cae_, titular_ = G.zambulle, g.titular_centro
    G.zambulle = lambda g_, a_, b_: cae_(g_, a_, b_, x0=150, arriba=312)
    try:
        G.escena(g, OP, abre, fin, tit, una, dos)
    finally:
        G.zambulle = cae_
        g.titular_centro = titular_


def sin_estrellas(g):
    """este gancho, sin la frase de las estrellas de GitHub. Se quita la toma 1 de la imagen, la voz y los subtítulos; las carpetas del vídeo no se tocan."""
    import pausas
    a, n = g.tr[1]["t"], g.tr[1]["n"]
    g.tr = [dict(q, n=0, t=-10 ** 6) if i == 1 else dict(q, t=q["t"] - (n if q["t"] > a else 0)) for i, q in enumerate(g.tr)]
    dentro = lambda w: a / 30 - .1 <= w["t"] and w["f"] < (a + n) / 30 + .06
    g.pal = [w if w["t"] < a / 30 - .1 else dict(w, t=max(a / 30, w["t"] - n / 30), f=w["f"] - n / 30) for w in g.pal if not dentro(w)]
    g.cuerpo, g.dt, g.dura = g.cuerpo + n / 30, g.dt - n / 30, g.dura - n / 30
    f = Path(g.audio)
    sal = f.with_name(f"{f.stem}-sin-estrellas.wav")
    if not sal.exists() or sal.stat().st_mtime < f.stat().st_mtime:
        x, k = pausas.lee(f), 192
        pausas.guarda(pausas.funde(x[:a * 1600 + k], x[(a + n) * 1600:], k), sal)
    g.audio = sal


def monta():
    g = Guia("podcast-100-clientes", arregla, "cine")
    CORTO = g.hook == 2 and bool(G.opcion(g, 1, 2, 3, 4, 5))
    if CORTO:
        sin_estrellas(g)
    toma, c, hk = g.toma, g.c, g.hk
    PA = VIDEOS / "podcast-100-clientes/pantallas"
    cj = json.loads((PA / "cajas-n.json").read_text())
    s = lambda n: PA / f"{n}.png"
    TA = Taller(g)
    H_ = g.hook
    # otros dibujos para las versiones B a E (solo en el motor con recetas); en la A, los aprobados
    def alt(nombre, n=2):
        """Otro dibujo para lo mismo. El motor da a la E los sitios de la B: aquí se reparten."""
        if not hasattr(g, "alt"):
            return 0
        import varia
        m = len(g.alts) - g.sueltas
        k = g.alt(nombre, n)
        if varia.LETRA == "E" and n == 2 and nombre not in varia.FUERZA:
            k = g.alts[nombre] = 0 if m in (0, 4, 8, 13) else 3 - k if k else 1 + m % 2
        return k

    # ── los tiempos ──
    OP = G.opcion(g, 1, 2, 3, 4, 5)  # el gancho nuevo: 0, el de antes; 1, la escena sola; 2, su cara con la imagen
    GA = OP == 2 and g.hook == 3
    abre = {1: 1.46, 2: 1.26, 3: 1.6, 4: 1.7, 5: 1.7}[g.hook] if OP else .5
    sale_ga = abre + .72
    k1 = toma(2 if CORTO else 1)
    ent_gh, baja, sal_pf = c(3.36), c(4.62), c(9.36)
    sal_ci, ent_ci = c(14.52), c(17.72)
    ent_uni, sal_uni = c(23.3), c(24.22)
    ent_po, sal_po = c(26.72), c(27.96)
    ent_id, sal_id = c(34.0), c(35.12)
    cierra = g.dura - .52
    # con espejo: lo que señala algo de una ventana se endereza con ella, la de abajo se aparta de los botones y la línea no cruza las letras al entrar
    ESP = getattr(g, "cruza", lambda x: x)(0) != 0
    so = getattr(g, "sobre", lambda v_, tz: tz)

    # ── él ──
    zs = {1: 1.24, 3: 1.1, 4: 1.0, 5: 1.0, 6: [(toma(6), 1.16, .012), (c(20.86), 1.34, .012), (c(21.86), 1.2, .012)], 7: 1.06,
          8: [(toma(8), 1.2, .012), (c(28.36), 1.34, .012), (c(31.04), 1.12, .012), (c(33.34), 1.26, .012), (c(35.7), 1.1, .012)], 9: [(toma(9), 1.24, .012), (c(40.2), 1.0, .012)]}
    de_hook = [0] if H_ == 1 else [i for i, q in enumerate(g.tr) if q["n"] and q["t"] / M.FPS < k1 - .05]
    zs.update({i: 1.16 for i in de_hook})
    if CORTO:
        zs[2] = 1.24
    prota = g.persona([zs.get(i, 1.0) for i in range(len(g.tr))], fondo=lambda t: .5)
    prota.solo = g.tomas(range(10))
    for i, q in ((1, .3), (3, .3), (6, .27), (8, .27), (9, .28)):
        if i not in de_hook:
            TA.aparta(prota, i, q)
    for i in de_hook:
        TA.aparta(prota, i, .3)
    if CORTO:
        TA.aparta(prota, 2, .3)
    e9 = prota.enc[9][-1]
    prota.enc[9][-1] = (e9[0], e9[1], g.caras[9][0], *e9[3:])

    # ── las pantallas ──
    quieta = lambda *e: M.Interfaz([[(t, s(n)) for t, n in e]], lambda t: 0.0, dura=.08)
    esc = {"cl": quieta((0, "logo-claude")), "gh": quieta((0, "gh0d"), (c(2.6), "gh1d"), (c(3.02), "gh2d")),
           # las caritas se dibujan en tres golpes al entrar cada tarjeta (pantallas/hace_caritas.py)
           "pf": quieta((0, "pf1c0"), *[(c(a) + .05 + .13 * (j - 1) if j else c(a), f"pf{k}c{j}") for k, a in (((1, 4.1), (2, 4.3), (3, 4.5), (4, 4.7), (5, 4.9)) if CORTO else ((1, 5.0), (2, 5.4), (3, 6.12), (4, 7.5), (5, 8.5))) for j in range(k == 1, 4)]),
           "uni": quieta((0, "foto-uni")), "haw": quieta((0, "foto-haw")), "cal": quieta((0, "foto-cal")),
           "co": quieta((0, "co1"), (c(25.0), "co2"), (c(25.36), "co3")), "podio": quieta((0, "podio")),
           "pd": quieta((0, "pd0c"), (c(29.28), "pd1c")), "di": quieta((0, "di0"), (c(32.2), "di1nc")),
           "ideal": quieta((0, "id0"), (c(33.8), "id1"), (c(34.36), "id2"), (c(34.76), "id3")), "red5": quieta((0, "pf3c3")), "seg": quieta((0, "seg0"), (c(42.4), "seg1"))}

    def corte(t):
        """Lo que haya dibujado la línea antes del corte `t` se va con él."""
        x = [f for f in g.L if f.b <= t + .02 and not f.borra]
        if x:
            max(x, key=lambda f: f.b).borra = (t - .02, .02)

    # ── 1 · el arranque ──
    # la foto, en vertical y con el perro ENTERO (del cuerno a la barbilla, con aire): ninguna cara cortada, ni de persona ni de animal
    PERRO = (60, 390, 820, 1170)

    def sello(x, y, r):
        """La X de «no», en la esquina de la foto: nunca encima de los ojos ni del hocico."""
        return D.C((x - r, y - .94 * r), (x + .06 * r, y + .04 * r), (x + .96 * r, y + r)), D.C((x + .94 * r, y - r), (x, y + .02 * r), (x - r, y + .95 * r))

    def escena_gancho():
        """Claude, que habla, y en su globo, el producto tachado. Leído el título, la cámara se mete en la foto y sale con ella pequeña al lado de él."""
        q = (abre + .02, .1)
        lo = (170, 356, 240)
        TA.quieto(g.portal("ga-lo", "negro", "cl", (lo[0], lo[1], lo[2], lo[2] * 16 / 9), [("entrar", 900, .5)], lambda p: M.redondeado(*lo, lo[2], lo[2] * .22), abre=(-2, -1.9), cierra=(abre + .7, abre + .71)))
        R, qq, _, pt = TA.marco(PERRO, 548, 240, 336, forma="caja", r=40)
        p = g.portal("ga-pr", "negro", "uni", R, [("entrar", abre, .52)], qq, abre=(-2, -1.9), cierra=(abre + .9, abre + .91))
        g.pinta([TA.orla(p, 2.4, 5)], -1, .001, "fuera:ga-pr", (abre + .6, .01), 13, crece=.4)
        g.pinta([D.L((542, 440), (470, 476), (542, 512))], -1, .001, "fuera:ga-pr", (abre + .6, .01), 13, crece=.4)
        for i, eq in enumerate(sello(846, 568, 160)):
            g.pinta([T.tiembla(eq, 5, 160, 8 + i)], .22 + .2 * i, .16, "dentro:ga-pr", (sale_ga - .13, .11), 34, crece=.35)

    LW, lx, ly = 148, 842, 536
    TITULO = {3: ("LA IA ME AVISÓ,", "NO SE", "VENDERÁ")}.get(H_)
    if OP and H_ != 3:
        gancho_nuevo(g, OP, abre, k1 - .01)
    elif OP == 1:
        # Claude, con el pulgar hacia abajo; y hacia donde apunta el pulgar cae la cámara, hasta él
        g.esc["negro"] = lam = G.Lamina()
        lam.logo(PA / "logo-claude.png", 96, 340, 300)
        en_, qg = G.cae(g, abre)
        tz, tp = G.pulgar(430, 340, 400)
        g.pinta(tz, -1, .001, en_, qg, 20, tapa=tp)
        g.titular_centro(TITULO, abre + .5, caja=(870, 1360), esp=en_, quita=.01)
        g.sin_sub = abre + .4
    else:
        c0 = g.arranque_reel(abre, caja=(1218, 572), aire=900, vuelta=.62, luego=max(k1 - .4, abre + .9), z=.82) if GA else g.arranque_reel(abre, caja=(500, 820), aire=60, vuelta=.62, luego=max(k1 - .4, abre + .9))
        c0.cierra = (k1 - .01, k1)
    if GA:
        escena_gancho()
        TA.quieto(c0)  # el recuadro no se abre: por donde se entra es la foto
        c0.cierra = (abre + .7, abre + .71)
        g.L.pop()
        g.L[-1].borra = (abre - .02, .1)
    if not OP:
        g.L[0].p, g.L[1].p = (enmarca(c0, 1, i, 3.4, 17, 6, 17, 44, "derecha", MARCO_REEL) for i in (1, 2))
    for d_, a, b in (("negro", -2, abre + .46), ("prota", abre + .46, k1 - .005))[1 if OP else 0:]:
        TA.quieto(g.portal("cl-" + d_, d_, "cl", (lx, ly, LW, LW * 16 / 9), [("entrar", 900, .5)], lambda p: M.redondeado(lx, ly, LW, LW, LW * .22), abre=(a, a + .001), cierra=(b, b + .004)))
    lineas = {1: [("LE ENSEÑÉ MI IDEA", 276, 78), ("A 1.000 CLIENTES", 372, 84), ("QUE NO", 1370, 90), ("EXISTEN", 1474, 108)],
              2: [("A MI MADRE", 250, 80), ("LE ENCANTÓ MI IDEA", 366, 76), ("A 1.000 CLIENTES", 1370, 80), ("FALSOS, NO", 1466, 104)],
              3: [("LA IA ME DIJO", 252, 92), ("QUE MI PRODUCTO", 360, 84), ("NO SE", 1370, 90), ("VENDERÍA", 1474, 108)],
              4: [("1.000 CLIENTES", 252, 92), ("FALSOS ME DIJERON", 360, 80), ("QUE NO LO", 1370, 88), ("VENDIERA", 1474, 104)],
              5: [("ASÍ SUPE QUE", 276, 80), ("NADIE IBA A", 372, 88), ("COMPRAR", 1370, 100), ("MI PRODUCTO", 1480, 92)]}[H_]
    if GA:
        g.titular_centro(TITULO, abre - .04, caja=(742, 1184))
        g.sin_sub = sale_ga + .3  # con la foto a pantalla entera, el subtítulo caería en el hocico
    elif not OP:
        g.titular(lineas, -1, dur=.001, quita=(k1 - .005, .004), esp="pantalla")
    q1 = k1 - .006
    HX, HY = {1: 624, 3: 598, 4: 664, 5: 598}.get(H_, 580), 744  # en estos inclina la cabeza hacia el dibujo
    if not OP:
        g.raya(aro(lx + LW / 2, ly + LW / 2, LW * .7, LW * .68, 7, 1.15), 1.0, 1.3, "en:prota", con=.02, nuevo=True, g=9)

    def tele(a, rota, b):
        """El televisor de 2017, y cómo se le agrieta el cristal."""
        g.raya(T.tiembla(np.vstack([D.caja(HX, HY, 320, 214, 24), [(HX + 24, HY), (HX + 194, HY)]]), 1.6, 80, 4), a, a + .34, "en:prota", con=.02, nuevo=True, g=11, queda=(b, .004))
        g.pinta([D.L((HX + 110, HY + 214), (HX + 90, HY + 246)), D.L((HX + 210, HY + 214), (HX + 230, HY + 246))] + T.escribe("2017", HX + 160, HY + 62, 92, semilla=5)[0], a + .16, .24, "en:prota", (b, .004), 11)
        g.raya(T.tiembla(np.array([(HX + 196, HY + 4), (HX + 176, HY + 50), (HX + 214, HY + 84), (HX + 170, HY + 130), (HX + 200, HY + 166), (HX + 182, HY + 212)], float), 1.0, 60, 9), rota, rota + .24, "en:prota", con=.03, g=8, queda=(b, .004))

    def pupitre(x, y, h, a, b, d, esp="en:prota"):
        """El portátil del estudiante."""
        g.raya(T.tiembla(np.vstack([D.caja(x, y, h * 1.45, h, 16), [(x + 20, y)]]), 1.6, 80, 14), a, a + .36, esp, con=.1, nuevo=d != "fin", g=11, queda=(b, .004))
        g.pinta([D.L((x - 36, y + h + 30), (x, y + h), (x + h * 1.45, y + h), (x + h * 1.45 + 36, y + h + 30), (x - 36, y + h + 30))], a + .22, .2, esp, (b, .004), 10)
        w = h * .62
        TA.quieto(g.portal("cl-" + d, "prota", "cl", (x + h * .725 - w / 2, y + h * .19, w, w * 16 / 9), [("entrar", 900, .5)], lambda p: M.redondeado(x + h * .725 - w / 2, y + h * .19, w, w, w * .22), abre=(a + .3, a + .42), cierra=(b, b + .004)))
    if H_ == 1 and not OP:
        tele(1.24, 1.62, q1)
    if H_ == 2 and not OP:
        m_ = hk("destrozaron") + .1
        g.pinta(D.pon("bombilla", HX + 160, HY + 262, 250), .84, .3, "en:prota", (q1, .004), 11)
        g.raya(T.rayajo(HX + 50, HY + 20, 220, 220, 6, 6), m_ + .3, m_ + .74, "en:prota", con=.1, g=14)
    if H_ == 3:
        m_ = hk("Esto") - .06
        if GA:
            TA.crece("h3", "uni", PERRO, 652, 730, 254, sale_ga, .54, forma="caja", r=30, cierra=(m_, m_ + .01), queda=(m_, .004))
            g.L[-1].nuevo = True
        else:
            TA.abre("h3", "uni", *((PERRO, 652, 730, 254, abre + .84) if OP else ((60, 470, 1000, 980), HX - 12, HY, 322, hk("producto") - .2)), m_, forma="caja", r=30, dura=.3 if OP else .4)
        if OP:
            for i, eq in enumerate(sello(896, 786, 50)):
                g.raya(eq, hk("falsos") - .1 + .2 * i, hk("falsos") + .06 + .2 * i, "en:prota", con=.03, nuevo=True, g=17, queda=(m_, .004))
        else:
            g.raya(T.rayajo(HX + 10, HY + 40, 270, 200, 6, 6), hk("falsos") - .1, hk("falsos") + .34, "en:prota", con=.1, g=12)
        corte(m_)
        pupitre(HX + 10, HY + 10, 190, m_ + .02, q1, "pu")
    if H_ == 4:
        m_ = hk("estudiante") - .3
        if not OP:
            tele(hk("2017") - .2, hk("2017") + .4, m_)
        corte(m_)
        pupitre(HX + 10, HY + 10, 190, m_ + .02, q1, "pu")
    if H_ == 5:
        m_ = hk("millones") - .4
        if not OP:
            TA.abre("h5", "red5", (44, 110, 992, 1120), HX - 12, HY - 4, 322, 1.36, m_, forma="caja", r=30, dura=.4)
        corte(m_)
        g.pinta(D.pon("moneda", HX + 150, HY + 176, 170), m_ + .06, .24, "en:prota", (q1, .004), 11)
        g.pinta(T.escribe("4 M", HX + 150, HY + 200, 84, semilla=8)[0], hk("millones"), .2, "en:prota", (q1, .004), 12)
        g.raya(subraya(HX + 40, HY + 304, 230, 9), hk("horas") - .3, hk("horas") + .1, "en:prota", con=.02, nuevo=True, g=10)
    corte(k1)

    # ── 2 · 80.000 estrellas: el contador, y se entra; se baja a la red social ──
    ke, kc = alt("estrellas"), alt("contador")
    if CORTO:  # directo a la red social: se abre a su lado y se entra
        # quién lo hace, que no se dice: «esta IA», con su logo, y de él sale la red social
        g.pinta(T.escribe("ESTA IA", 862, 224, 63, semilla=12)[0], k1 - .03, .15, "en:prota", (baja, .06), 10)
        TA.quieto(g.portal("cl-ia", "prota", "cl", (566, 202, 106, 188.44), [("entrar", 900, .5)], lambda p: M.redondeado(566, 202, 106, 106, 24), abre=(k1 - .03, k1 + .08), cierra=(baja + .5, baja + .504)))
        TA.abre("gh", "pf", (44, 110, 992, 1120), 664, 378, 352, k1 + .24, baja + .6, antes=T.curva([(640, 312), (655, 345), (720, 371), (1000, 373)]), forma="caja", r=30, mueve=[("entrar", baja, .56)], fuera="prota", esp="fuera:gh", hasta=baja + .5)
    else:
        R, qq, bo, pt = TA.marco((0, 0, 1080, 640), 664, 370, 352, forma="caja", r=30)
        gh = g.portal("gh", "prota", "gh", R, [("entrar", ent_gh, .58)], qq, abre=(k1 + .04, k1 + .2), cierra=(baja + .6, baja + .61))
        g.raya(TA.orla(gh), k1 + .04, k1 + .44, "fuera:gh", con=.02, nuevo=True, g=9)
        g.pinta([TA.orla(gh)], k1 + .43, .004, "fuera:gh", (ent_gh + .5, .004), 9, crece=.4)
        b = cj["gh2"][0]
        g.raya(so(gh, senala(ke, *pt(186, 425), 33, 34, 21, 1.2)), c(2.74), c(3.1), "fuera:gh", con=.02, nuevo=True, g=8, borra=(ent_gh + .04, .1))
        g.raya(recuadra(kc, *b, 60, 22), ent_gh + .5, c(4.4), "dentro:gh", con=.02, nuevo=True, g=12, borra=(baja - .08, .1))
        g.pasos.append(Paso("baja", "gh", "pf", baja, .56))
    kf = alt("perfiles")
    for i, (n, a, d) in enumerate((("pf1", 5.12, .4), ("pf2", 5.66, .4), ("pf3", 6.4, .8), ("pf4", 7.66, .5), ("pf5", 8.6, .72))):
        if i in (1, 3):
            continue
        b = cj[n][-1]
        g.raya(recuadra(kf, *b, 50, 23 + i, 2.0, 5), c(a), c(a + d), "en:pf", con=.02 if not i or kf else .1, nuevo=kf > 0 or CORTO and not i, g=12, hasta=sal_pf + .02 if i == 4 else None)

    # ── 3 · todo el mundo comenta: los perfiles, a su lado, y globos en la pared ──
    f3 = toma(4) - .006
    TA.crece("red", "pf", (44, 110, 992, 1120), 664, 350, 352, sal_pf, .6, forma="caja", r=30, cierra=(f3 - .002, f3), queda=(f3, .004))
    g.L[-1].nuevo = True  # si no, subía desde el plano de abajo y cruzaba la ventana
    ko = alt("globos")
    for i, (x, y, w, a) in enumerate(((90, 300, 190, 10.02), (330, 262, 250, 10.46), (120, 470, 150, 10.86))):
        gl = T.tiembla(np.vstack([globo(x, y, w, 104, 30, 34), [(x + 30, y)]]), 1.6, 80, 30 + i) if ko != 2 else aro(x + w / 2, y + 52, w / 2, 58, 30 + i, 1.1)
        if i == 1:
            g.pinta([gl], c(a), .3, "en:prota", (f3, .004), 11, detras=True)
        else:
            g.raya(gl, c(a), c(a + .42), "en:prota", con=.1 if i else .02, nuevo=not i, g=11, detras=True, queda=(f3, .004))
        g.pinta(D.pon("corazon", x + w / 2, y + 84, 64) if ko == 1 else [D.L((x + 34, y + 38), (x + w - 34, y + 38)), D.L((x + 34, y + 68), (x + w * .62, y + 68))], c(a + .22), .14, "en:prota", (f3, .004), 9, detras=True)
    corte(f3)

    # ── 4 · una tienda de disfraces para perros: la cuerda y las tres fotos ──
    f4 = toma(5) - .006
    kp = alt("pinzas")
    XF, YF, WF, HF = (84, 404, 724), 366, 272, 236
    g.raya(T.tiembla(T.curva([(-20, 300), (220, 344), (540, 356), (860, 344), (1100, 300)]), 1.8, 90, 41), c(11.8), c(12.62), "en:prota", con=.02, nuevo=True, detras=True, g=11, queda=(f4, .004))
    for i, (n, ry, a) in enumerate((("haw", 560, 12.7), ("cal", 480, 13.04), ("uni", 470, 13.34))):
        x, y = XF[i], YF + (0, 10, 0)[i]
        TA.quieto(g.portal("cu-" + n, "prota", n, TA.marco((60, ry, 1000, 1000 * HF / WF), x, y, WF, forma="caja", r=14)[0], [("entrar", 900, .5)], TA.marco((60, ry, 1000, 1000 * HF / WF), x, y, WF, forma="caja", r=14)[1], abre=(c(a), c(a) + .16), cierra=(f4 - .002, f4), detras=True))
        bo = TA.marco((60, ry, 1000, 1000 * HF / WF), x, y, WF, forma="caja", r=14)[2]
        if i == 2:
            g.raya(bo, c(a), c(a + .4), "en:prota", con=.1, g=9, detras=True, queda=(f4, .004))
        else:
            g.pinta([bo], c(a), .24, "en:prota", (f4, .004), 9, detras=True)
        g.pinta([[D.caja(x + WF / 2 - 9, y - 32, 18, 52, 5)], [D.arco(x + WF / 2, y - 2, 15), D.arco(x + WF / 2, y - 2, 5)], [D.L((x + 14, y + 30), (x + 48, y - 20)), D.L((x + WF - 14, y + 30), (x + WF - 48, y - 20))]][kp], c(a), .1, "en:prota", (f4, .004), 9, detras=True)
    corte(f4)

    # ── 5 · miles de posibles clientes: él es la película, y se llena el cine ──
    RC = (230, 180, 620, 620 * 16 / 9)  # alejado, para que se le vea la cabeza entera en la pantalla
    sala = lambda p: M.redondeado(230 * (1 - p), 270 * (1 - p), 620 + 460 * p, 560 + 1360 * p, 12)
    f5 = toma(6) - .006
    ci = g.portal("cine", "hondo", "prota", RC, [("salir", sal_ci, .64), ("entrar", ent_ci, .6)], sala, pega=g.mundo.e["cine"], cierra=(f5 - .002, f5))
    g.raya(TA.orla(ci), sal_ci + .1, sal_ci + .66, "fuera:cine", con=.02, nuevo=True, g=12)
    g.pinta([TA.orla(ci)], sal_ci + .65, .004, "fuera:cine", (ent_ci + .4, .004), 12, crece=.4)
    for f, (y, r, n) in enumerate(((930, 40, 8), (1066, 48, 7), (1420, 62, 5), (1580, 76, 4))):
        w = 1080 / n
        for i in range(n):
            x = w * (i + (.5 if f % 2 else .42)) + 5 * math.sin(3 * i + f)
            pel = [D.arco(x, y, r * .82, r), T.tiembla(T.curva([(x - r * 1.7, y + r * 2.1), (x - r * 1.2, y + r * 1.2), (x, y + r * 1.04), (x + r * 1.2, y + r * 1.2), (x + r * 1.7, y + r * 2.1)]), 1.2, 60, i)]
            g.pinta(pel[:1] if f == 1 else pel, c(15.0) + .56 * f + .05 * ((i * 3) % n), .2, "cine", (ent_ci + .5, .004), 8 + f)
    for f, (y, a) in enumerate(((900, 15.18), (1430, 16.4))):
        g.raya(T.tiembla(T.curva([(60 if f % 2 else 1020, y + 110), (540, y + 128), (1020 if f % 2 else 60, y + 110)]), 1.6, 90, 50 + f), c(a), c(a + .52), "cine", con=.1, g=9)
    corte(f5)

    # ── 6 · me gusta, es caro, es mi favorito: las tres fotos, una a una ──
    f6 = toma(7) - .006
    c1, c2 = c(20.86), c(21.86)
    VX, VW = 664, 352
    RG = (40, 480, 1000, 1240)
    _, bo, pt = TA.abre("v-haw", "haw", RG, VX, 330, VW, toma(6) + .06, c1 - .006, forma="caja", r=26, dura=.44, con=.02)
    cresta = [(470, 690), (520, 590), (560, 730), (660, 690), (610, 870), (725, 830), (690, 1000), (815, 975), (780, 1130), (905, 1110), (850, 1270), (975, 1260), (910, 1400), (1010, 1440)]
    cre = np.array([pt(*p) for p in cresta])
    kc = alt("cresta")
    g.raya([T.tiembla(cre, 1.2, 60, 61), aro(*((cre.min(0) + cre.max(0)) / 2), 104, 138, 61, 1.15), T.une(*[aro(p[0], p[1], 20, 20, 61 + i, 1.05) for i, p in enumerate(cre[1::4])])][kc], c(19.62), c(20.42), "en:prota", con=.1, g=14, queda=(c1 - .006, .004))
    corte(c1)
    _, bo, pt = TA.abre("v-cal", "cal", RG, VX, 330, VW, c1 + .02, c2 - .006, forma="caja", r=26, dura=.32, con=.02)
    ex, ey = VX + 34, 636
    g.raya([T.tiembla(np.array([(ex + 290, ey), (ex + 50, ey), (ex, ey + 48), (ex + 50, ey + 96), (ex + 290, ey + 96), (ex + 290, ey)], float), 1.4, 80, 62), aro(ex + 172, ey + 49, 122, 58, 62, 1.15), T.marco(ex + 36, ey, 270, 96, 22, 1, 4, "derecha", 62, 1.6)][alt("precio")], c(21.26), c(21.56), "en:prota", con=.1, g=11, queda=(c2 - .006, .004))
    g.pinta(T.escribe("39 €", ex + 172, ey + 18, 62, semilla=6)[0], c(21.4), .14, "en:prota", (c2 - .006, .004), 11)
    corte(c2)
    R, qq, bo, pt = TA.marco(RG, VX, 330, VW, forma="caja", r=26)
    un = g.portal("v-uni", "prota", "uni", R, [("entrar", ent_uni, .58), ("salir", sal_uni, .52)], qq, abre=(c2 + .02, c2 + .18), cierra=(c(24.8), c(24.82)))
    g.raya(TA.orla(un), c2 + .02, c2 + .42, "fuera:v-uni", con=.02, nuevo=True, g=9)
    g.pinta([TA.orla(un)], c2 + .41, .004, "fuera:v-uni", (c(24.8), .004), 9, crece=.4)
    cor = lambda x, y, r: T.curva([(x, y + r), (x - r * 1.1, y - r * .1), (x - r * .6, y - r * .9), (x, y - r * .3), (x + r * .6, y - r * .9), (x + r * 1.1, y - r * .1), (x, y + r)])
    ku = alt("favorito")
    g.raya(T.tiembla(cor(850, 420, 130), 2.0, 80, 63) if not ku else T.tiembla(np.vstack([D.pon("estrella", 850, 540, 240)[0]] * 1), 2.0, 80, 63) if ku == 1 else T.une(T.tiembla(cor(800, 380, 86), 2.0, 80, 63), T.tiembla(cor(920, 520, 70), 2.0, 80, 64)), ent_uni + .52, sal_uni - .02, "dentro:v-uni", con=.1, nuevo=ku > 0 or ESP, g=14, hasta=sal_uni + .3)

    # ── 7 · miles y miles de comentarios ──
    f7 = toma(8) - .006
    TA.abre("co", "co", (0, 0, 1080, 420), VX, 420, VW, c(24.84), f7, forma="caja", r=26, dura=.36, con=.02)
    for i, (x, y, w) in enumerate(((70, 470, 190), (90, 310, 230), (370, 290, 220))):
        g.raya(T.tiembla(np.vstack([globo(x, y, w, 88, 26, 30), [(x + 26, y)]]), 1.6, 80, 70 + i), c(24.98 + .28 * i), c(25.25 + .28 * i), "en:prota", con=.1, g=10, detras=True, queda=(f7, .004))
        g.pinta([D.L((x + 28, y + 32), (x + w - 28, y + 32)), D.L((x + 28, y + 58), (x + w * .6, y + 58))], c(25.1 + .24 * i), .1, "en:prota", (f7, .004), 8, detras=True)
    corte(f7)

    # ── 8 · tú lo analizas: el podio de votos, y se entra ──
    f8 = c(28.36)
    R, qq, bo, pt = TA.marco((0, 60, 1080, 1300), VX, 330, VW, forma="caja", r=26)
    po = g.portal("podio", "prota", "podio", R, [("entrar", ent_po, .58), ("salir", sal_po, .38)], qq, abre=(toma(8) + .06, toma(8) + .24), cierra=(f8 - .004, f8 - .002))
    g.raya(TA.orla(po), toma(8) + .06, toma(8) + .48, "fuera:podio", con=.02, nuevo=True, g=9)
    g.pinta([TA.orla(po)], toma(8) + .47, .004, "fuera:podio", (f8 - .004, .004), 9, crece=.4)
    b = cj["podio"][2]
    kv = alt("podio")
    g.raya(recuadra(kv, *b, 44, 81, 2.4, 8), ent_po + .5, c(27.84), "dentro:podio", con=.02, nuevo=True, g=13, hasta=sal_po + .2)
    corte(f8)

    # ── 9 · el que te compra: el pedido de Marta ──
    f9 = c(31.04)
    _, bo, pt = TA.abre("pd", "pd", (0, 0, 1080, 1440), VX, 330, VW, f8 + .04, f9 - .006, forma="caja", r=26, dura=.44, con=.02)
    k_ = VW / 1080
    b = cj["pd1"][1]
    g.raya(so(next(q for q in g.por if q.n == "pd"), senala(alt("pedido"), *pt(b[0] + b[2] / 2, b[1] + b[3] / 2), b[2] * k_ * .53, 50, 82, 1.2)), c(29.3), c(29.7), "en:prota", con=.1, g=10)
    corte(f9)

    # ── 10 · le puedes entrevistar ──
    f10 = c(33.34)
    di, bo, pt = TA.abre("di", "di", (0, 0, 1080, 300), 186, 1372, 700, f9 + .1, f10 - .006, forma="caja", r=34, dura=.44, con=.02)
    b = cj["di1"][0]
    g.raya(so(di, [subraya(*pt(b[0], b[1] + b[3] + 4), b[2] * .648, 84), aro(*pt(b[0] + b[2] / 2, b[1] + b[3] / 2), b[2] * .37, b[3] * .52, 84, 1.15), T.marco(*pt(b[0] - 14, b[1] - 8), (b[2] + 28) * .648, (b[3] + 18) * .648, 18, 1, 4, "derecha", 84, 1.8)][alt("pregunta")]), c(32.44), c(32.92), "en:prota", con=.1, g=11)
    corte(f10)

    # ── 11 · el cliente ideal: su ficha, y se entra ──
    f11 = c(35.7)
    R, qq, bo, pt = TA.marco((0, 40, 1080, 1240), VX, 330, VW, forma="caja", r=26)
    idl = g.portal("ideal", "prota", "ideal", R, [("entrar", ent_id, .54), ("salir", sal_id, .5)], qq, abre=(f10 + .02, f10 + .2), cierra=(f11 - .004, f11 - .002))
    g.raya(TA.orla(idl), f10 + .02, f10 + .42, "fuera:ideal", con=.02, nuevo=True, g=9)
    g.pinta([TA.orla(idl)], f10 + .41, .004, "fuera:ideal", (f11 - .004, .004), 9, crece=.4)
    b = cj["id3"]
    ki = alt("ideal")
    g.raya(recuadra(ki, *b[3], 50, 86), c(34.6), sal_id + .06, "dentro:ideal", con=.1, nuevo=ESP or ki > 0, g=13, hasta=sal_id + .2)
    corte(f11)

    # ── 12 · lo hizo un estudiante chino con la IA ──
    f12 = toma(9) - .006
    pupitre(734, 566, 172, f11 + .06, f12, "fin")
    bx, by = 720, 330
    kb = alt("bandera")
    g.raya(T.tiembla(np.array([(bx, by + 190), (bx, by), (bx + 200, by), (bx + 200, by + 126), (bx, by + 126)], float), 1.6, 80, 88) if not kb else T.tiembla(np.vstack([[(bx, by + (190 if kb == 1 else 154)), (bx, by - 6)], T.curva([(bx, by - 6), (bx + 60, by - 22), (bx + 130, by + 4), (bx + 206, by - 12)]), T.curva([(bx + 206, by + 118), (bx + 130, by + 134), (bx + 60, by + 110), (bx, by + 126)])]), 1.6, 80, 88), c(36.5), c(36.9), "en:prota", con=.1, g=11, queda=(f12, .004))
    g.pinta(D.pon("estrella", bx + 48, by + 82, 64) + [q for x, y in ((104, 34), (122, 56), (120, 82), (100, 102)) for q in D.pon("estrella", bx + x, by + y, 20)], c(36.72), .2, "en:prota", (f12, .004), 8)
    g.raya(senala(alt("con-ia"), 734 + 125, 652, 82, 78, 89, 1.2), c(37.7), c(38.08), "en:prota", con=.1, g=11)
    corte(f12)

    # ── 13 · el cierre: a él también le sale el cuerno ──
    TA.abre("ult", "uni", (40, 480, 1000, 1100), VX, 340, VW, c(38.9), c(40.18), forma="caja", r=26, dura=.44, con=.02)
    corte(c(40.2))
    hx, hy = 540, 640
    g.raya(T.tiembla(np.array([(hx - 62, hy), (hx - 20, hy - 120), (hx + 10, hy - 270), (hx + 36, hy - 120), (hx + 62, hy), (hx - 62, hy)], float), 1.6, 90, 91), c(40.5), c(41.0), "en:prota", con=.02, nuevo=True, detras=True, g=12, queda=(cierra + .5, .004))
    kh = alt("cuerno")
    g.pinta([D.L((hx - 46, hy - 46), (hx + 46, hy - 70)), D.L((hx - 28, hy - 100), (hx + 34, hy - 126)), D.L((hx - 10, hy - 162), (hx + 24, hy - 180))] if not kh else
            [T.curva([(hx - 48, hy - 40), (hx + 6, hy - 34), (hx + 46, hy - 74)]), T.curva([(hx - 30, hy - 96), (hx + 6, hy - 92), (hx + 34, hy - 130)]), T.curva([(hx - 12, hy - 158), (hx + 6, hy - 156), (hx + 22, hy - 184)])] if kh == 1 else
            D.pon("estrella", hx + 104, hy - 190, 56) + D.pon("estrella", hx - 96, hy - 120, 44) + D.pon("estrella", hx + 92, hy - 70, 34), c(40.96), .2, "en:prota", (cierra + .5, .004), 9, detras=True)
    sg = cierra + .1
    bx, by, bw = 240, 1440, 494
    g.esc["cierre"] = M.Lisa()  # con el gancho nuevo, «negro» es su lámina: el cierre vuelve a un negro limpio, y en su sitio de siempre
    NEGRO = "cierre" if OP else "negro"
    TA.quieto(g.portal("seg", NEGRO, "seg", (bx, by, bw, bw * 16 / 9), [("entrar", 900, .5)], lambda p: M.redondeado(bx, by, bw, bw * 26 / 108, 40), abre=(sg, sg + .16), cierra=(99, 99.01)))
    final = g.portal("final", NEGRO, "prota", (0, 0, W, H), [("salir", cierra, .52, M.al_reves(curva_recorte))], cuadro_reel(226, 1110), radio=44, borroso=True)
    g.raya(enmarca(final, 2, 1, 3.4, 17, 6, 17, 44, "derecha", MARCO_REEL), c(41.2), cierra + .06, "fuera:final", con=.1, queda=99)
    g.raya(T.marco(bx - 8, by - 8, bw + 16, bw * 26 / 108 + 16, 46, 1, 5, "derecha", 78, 2.0), cierra + .12, cierra + .4, "pantalla", con=.02, nuevo=True, g=11, queda=99)

    g.L.sort(key=lambda f: f.a)
    v = g.video("negro", escenas=esc, sitios={"prota": (0, 0), "gh": (0, 0), "pf": (0, 1), "hondo": (0, -1)}, sub_y=.67)
    v.t = dict(corto=CORTO, abre=abre, sale_ga=sale_ga if GA else 0, op=OP, k1=k1, ent_gh=ent_gh, baja=baja, sal_pf=sal_pf, sal_ci=sal_ci, ent_ci=ent_ci, c1=c1, c2=c2, ent_uni=ent_uni, sal_uni=sal_uni, ent_po=ent_po, sal_po=sal_po, ent_id=ent_id, sal_id=sal_id, cierra=cierra, sg=sg)
    return v


def sonido(v):
    """Un sonido distinto en cada viaje de la cámara, y poco más. El cine se llena con un murmullo de asientos."""
    g, k = v.g, v.t
    c, toma, hk = g.c, g.toma, g.hk
    llega = lambda t, n=8, velo=1.0: pop(t + .05, n, -21, velo)
    foto = lambda t, velo=1.0: suelto("foley-paper-paper-3", t, -20, .05, .4, velo)
    asiento = lambda t, f, n=-24: S("asiento", t, tono(.12, f, f * .7, brillo=.12, fuerza=lambda u: np.clip(u / .05, 0, 1) * (1 - u) ** 2), n)
    L = [
        # la puerta del gancho, 12 dB por debajo de lo suyo (-11): «el bzz que suena está demasiado alto» (27-12)
        suelto("click-mechanical-click-3", k["abre"] - .1, -21, 0, .3, ancla="inicio"), *([paso(v, "dentro", k["abre"], k["abre"] + .52), paso(v, "fuera", k["sale_ga"], k["sale_ga"] + .54), raya(.24, 9, .16, -17), raya(.44, 10, .16, -17)] if k["sale_ga"] else [paso(v, *(({(1, 1): "abre", (1, 2): "abre", (1, 3): "dentro", (2, 1): "baja", (2, 2): "dentro", (4, 1): "sube", (4, 2): "grave", (5, 1): "abre", (5, 2): "abre", (5, 3): "dentro"}.get((g.hook, k["op"]), "sube"), k["abre"], k["abre"] + .52) if k["op"] else ("abre", k["abre"], k["abre"] + .46)))]),
        # el lápiz a toda velocidad, cada vez más deprisa, y el golpe
        *([raya(t, 7 + i % 4, .16, -20) for i, t in enumerate((.02, .2, .37, .53, .68, .82, .95, 1.07, 1.18, 1.28))] if (g.hook, k["op"]) in ((1, 1), (1, 3)) else []),
        *([q for i, t in enumerate((.2, .5, .8, 1.1)) for q in (llega(t, 5 + i, 1 + .1 * i), raya(t + .03, 8 + i, .18, -20))] if (g.hook, k["op"]) == (1, 2) else []),
        *([q for i, t in enumerate(np.arange(.02, 1.2, .13)) for q in (S("golpe", t, golpe(.16, 190 + 25 * (i % 4), 80, .5), -21), raya(t + .02, 6 + i % 5, .1, -21))] if (g.hook, k["op"]) in ((2, 1), (2, 2)) else []),
        *([raya(.06 * i, 5 + i % 6, .15, -20) for i in range(15)] + [S("papel", .9, rafaga(.28, 9), -17)] if (g.hook, k["op"]) == (2, 3) else []),
        *([S("cristal", k["abre"] - (.12 if k["op"] == 2 else 0), rafaga(.32, 21, 1.6), -17)] if g.hook == 2 and k["op"] in (1, 2) else []),
        *([llega(t, 5 + i % 4, .85 + .07 * i) for i, t in enumerate(np.arange(.1, 1.6, .2))] if g.hook == 4 and k["op"] in (1, 3) else []),
        *([raya(t, 6 + i % 5, .2, -20) for i, t in enumerate(np.arange(.02, 1.5, .17))] if (g.hook, k["op"]) == (4, 2) else []),
        *([llega(t, 4 + i % 5, .8 + .05 * i) for i, t in enumerate(np.arange(.05, 1.65, .14))] if g.hook == 5 and k["op"] else []),
        *([S("pum", k["abre"] + .03, golpe(.34, 120, 48, .2), -19)] if g.hook in (1, 2, 4, 5) and (g.hook, k["op"]) not in ((1, 3), (4, 1), (5, 3)) and k["op"] else []),
        *{1: lambda: [llega(1.3, 6, .9), raya(1.62, 9, .22, -17)], 2: lambda: [llega(.9, 6), raya(hk("destrozaron") + .4, 10, .4, -17)]}.get(g.hook if not k["op"] else 0, lambda: [])(),
        llega(k["k1"] + .06, 8, .95), *([] if k["corto"] else [tecla(c(2.62)), tecla(c(3.04), velo=1.0), paso(v, "dentro", k["ent_gh"], k["ent_gh"] + .58)]), paso(v, "baja", k["baja"], k["baja"] + .56),
        *[llega(c(t), 5, .9 + .07 * i) for i, t in enumerate((5.42, 6.14, 8.52))], paso(v, "fuera", k["sal_pf"], k["sal_pf"] + .6), *[llega(c(t), 3, 1 + .08 * i) for i, t in enumerate((10.06,))],
        raya(c(12.0), 11, .5), foto(c(12.7)), foto(c(13.04), 1.12), foto(c(13.34), 1.24),
        paso(v, "grave", k["sal_ci"], k["sal_ci"] + .64), *[asiento(c(15.1 + .5 * i), 300 - 24 * i) for i in range(5)], paso(v, "camara", k["ent_ci"], k["ent_ci"] + .6),
        foto(toma(6) + .06, .92), raya(c(19.7), 12, .6), foto(k["c1"] + .02, 1.08), raya(c(21.3), 7, .24), foto(k["c2"] + .02, 1.2), paso(v, "sube", k["ent_uni"], k["ent_uni"] + .58),
        suelto("foley-correct-correct-1", c(23.98), -20, 0, .6, ancla="inicio"), paso(v, "recoge", k["sal_uni"], k["sal_uni"] + .52), llega(c(24.88), 8), tecla(c(25.38), velo=1.0),
        llega(toma(8) + .08, 6, .95), paso(v, "remolino", k["ent_po"], k["ent_po"] + .58), raya(c(27.3), 8, .3), paso(v, "papel", k["sal_po"], k["sal_po"] + .38), llega(c(28.44), 8, 1.05),
        clic(c(29.28), -17), llega(c(31.16), 5, .9), tecla(c(32.2)), raya(c(32.5), 8, .3),
        llega(c(33.38), 6, 1.05), paso(v, "puerta", k["ent_id"], k["ent_id"] + .54), paso(v, "hoja-metal", k["sal_id"], k["sal_id"] + .5),
        raya(c(35.8), 9, .3), llega(c(36.06), 3), raya(c(36.56), 7, .3), suelto("foley-correct-correct-3", c(37.8), -21, 0, .5), foto(c(38.96), .95), raya(c(40.56), 9, .4), llega(c(41.0), 5, 1.2),
        llega(k["sg"], 6, 1.0), clic(c(42.4), -17), paso(v, "cierra", k["cierra"], k["cierra"] + .52),
    ]
    return suena(v, L, k["abre"] + .3, [])
