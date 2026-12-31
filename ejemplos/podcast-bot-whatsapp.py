"""«Un cliente quiso comprar y mi bot no le dejó», el autor sentado en el podcast. Cámara y ventanas de podcast, con otras imágenes y otro orden.

EL RECORRIDO. Todo pasa en la tienda de ropa, con sus prendas; cada pieza que le falta al bot es una etiqueta numerada.

  un menú               el recuadro se abre; el menú sale del logo de WhatsApp
  te escribe            cae un aviso y por él se entra al chat: el vestido, en azul, en la M
  responde el bot       la app se encoge a un móvil: el 1 y el 2
  se va a otra          la cámara se aleja: él en su escaparate, ella cruza a la tienda de al lado
  1 IA                  la tarjeta de Claude entra por la ranura del móvil, y por él se entra al chat
  se inventa el precio  la prenda y una cifra que cambia sola, tachada
  el catálogo           la cámara cae a él: prendas, precios, unidades; se encoge, y con él contesta
  2 CEREBRO             el catálogo, dentro de un cerebro
  una foto              se abre a toda la pantalla
  3 OJOS                y es un cristal de unas gafas; en el otro pasan las prendas hasta dar con la misma
  4 COBRO               de lado al chat: quedan 4, el enlace; se encoge a un tique
  5 SEGUIMIENTO         la pantalla bloqueada: la hora corre hasta el día siguiente
  mil piezas            la foto del vestido se aleja y son mil
  6 UN HUMANO           la llamada, con él dentro; el presupuesto y su firma
  un equipo             el muro de chats que se contestan solos, con él en el centro
  sígueme               las seis etiquetas colgadas y el botón
"""
from guia import *  # noqa: F403
import gancho as G
import caras as CA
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

    def pinta(self, dst, m, t):
        """La del motor se salta los huecos cuando el muro va volteado: con espejo se pinta del derecho y se voltea entero."""
        if m[0, 0] >= 0:
            return super().pinta(dst, m, t)
        w = dst.shape[1]
        z = np.empty_like(dst)
        super().pinta(z, np.array([[-1, 0, w], [0, 1, 0], [0, 0, 1.0]]) @ m, t)
        dst[:] = z[:, ::-1]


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

    def etiqueta(self, n, txt, a, t, hasta, esp="en:prota", x=76, yc=318, h=84, detras=True, mov=None, con=.1, lado="izq", suelto_=False):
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
        # `suelto_`: sobre una pantalla, que con espejo ya se endereza entera, las letras no se enderezan otra vez
        le = (lambda z: [np.array(q, float, subok=False) for q in z]) if suelto_ else (lambda z: z)
        G.pinta([D.arco(x + 36, yc, 9)] + le(T.escribe(str(n), x + 112, yc - 38, 76, semilla=n)[0]), a + .3, .14, esp, (hasta, .004), 10, detras=detras, **({"mov": mov} if mov else {}))
        G.pinta(le(T.escribe(txt, xn + h * an / 2, yc - h / 2, h, semilla=40 + n)[0]), t, .28, esp, (hasta, .004), max(8, h * .11), detras=detras, **({"mov": mov} if mov else {}))


def subraya(x, y, w, semilla=1):
    """Un subrayado de ida y vuelta que entra y sale por la derecha."""
    return T.tiembla(T.curva([(x + w, y), (x + w * .5, y - 5), (x + 8, y + 2), (x, y + 9), (x + w * .45, y + 13), (x + w * .9, y + 12)]), 1.6, 80, semilla)


def senala(k, x, y, rx, ry, sem, vueltas=1.2):
    """Tres maneras de señalar lo mismo: un aro, un subrayado o un recuadro."""
    if k == 1:
        return subraya(x - rx, y + ry * .86, 2 * rx, sem)
    if k == 2:
        return T.marco(x - rx, y - ry, 2 * rx, 2 * ry, min(26, ry * .5), 1, 4, "derecha", sem, 2.0)
    return aro(x, y, rx, ry, sem, vueltas)


def aspa(x, y, rx, ry, sem):
    return T.tiembla(np.array([(x - rx, y - ry), (x + rx, y + ry), (x + rx, y - ry), (x - rx, y + ry)], float), 1.8, 70, sem)


def derecho(p):
    return T.recto(p) if hasattr(T, "recto") else p


def visto(x, y, l):
    """Una marca de visto, que se lee del derecho también con espejo."""
    return derecho(T.tiembla(np.array([(x - l * .5, y), (x - l * .14, y + l * .4), (x + l * .56, y - l * .46)], float), 1.4, 60, 5))


def aro(x, y, rx, ry, semilla=14, vueltas=1.25):
    return T.anillo(x, y, rx, ry, vueltas, -.7, semilla, 1.6)
# <<< común


def arregla(ws):
    if ws and ws[0]["p"][:1].islower() and ws[0]["t"] < .1:
        ws[0]["p"] = ws[0]["p"][:1].upper() + ws[0]["p"][1:]
    return ws


class Ventas:
    """Las ventas que no paran de entrar, encima de él: una columna de avisos, el nuevo arriba y los demás bajan. Va con los fogonazos, que se pintan sobre el cuadro ya hecho."""
    t = -5.0  # para el motor, un fogonazo de antes de empezar

    def __init__(self, ruta, x, y, w, hasta_y, a, b, cada=.2):
        im = cv2.imread(str(ruta))
        self.im = [im[300 * i:300 * i + 300] for i in range(6)]
        self.x, self.y, self.w, self.fin, self.a, self.b, self.cada = x, y, w, hasta_y, a, b, cada

    def pinta(self, img, t):
        if not self.a <= t < self.b:
            return img
        S = img.shape[1] / W
        h, r = self.w * 300 / 1080, .19
        paso_ = h * 1.09
        n = int((t - self.a) / self.cada)
        ll = lambda j: float(suave(min(1, max(0, (t - self.a - j * self.cada) / .15))))
        baja = 0.0
        for j in range(n, -1, -1):
            e = ll(j)
            y = self.y + paso_ * baja
            baja += e
            if y > self.fin:
                break
            z = e
            w_, h_ = round(self.w * z * S), round(h * z * S)
            if h_ < 4:
                continue
            x0, y0 = round((self.x + self.w * (1 - z) / 2) * S), round(y * S)
            if RE.ESPEJO:
                x0 = img.shape[1] - x0 - w_
            c = cv2.resize(self.im[j % 6], (w_, h_), interpolation=cv2.INTER_AREA)
            c = c[:, ::-1] if RE.ESPEJO else c
            m = np.zeros((h_, w_), np.uint8)
            cv2.fillPoly(m, [np.round(M.redondeado(0, 0, w_ - 1, h_ - 1, r * h_) * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)
            f = np.clip((self.fin * S - (y0 + np.arange(h_))) / (16 * S), 0, 1)  # las de abajo se deshacen antes de llegar a los logos
            m = (m / 255 * min(1, e * 1.6) * min(1, (self.b - t) / .1))[..., None] * f[:, None, None]
            d = img[y0:y0 + h_, x0:x0 + w_]
            d[:] = (d * (1 - m) + c * m).astype(np.uint8)
        return img


def ventas_lamina(lam, ruta, x, y, w, hasta, cada=.2):
    """Lo mismo en la lámina, y se va con ella. En el fotograma 0 la pila ya llega abajo."""
    h = w * 300 / 1080
    ts = [-1.33 + cada * j for j in range(int((hasta + 1.33) / cada) + 1)]
    ll = lambda k, t: float(suave(min(1, max(0, (t - k) / .15))))

    def mov(j):
        def f(t):
            z = max(.02, ll(ts[j], t))  # crece desde arriba al paso que baja la pila: nunca se pisan
            return M.afin(z, (x + w / 2) * (1 - z), y * (1 - z) + 1.09 * h * sum(ll(k, t) for k in ts[j + 1:]))
        return f
    for j, k in enumerate(ts):
        lam.foto(ruta, x, y, w, reg=(0, 300 * (j % 6), 1080, 300), r=.19 * h, a=k, b=k + 1.33, mov=mov(j))


def con_aire(nombre, hace, **k):
    """Una escena con él un poco más pequeño en su recuadro: el pelo y la barbilla, dentro y con aire."""
    antes = getattr(G, nombre)
    setattr(G, nombre, lambda *a, **q: antes(*a, **{**q, **k}))
    try:
        return hace()
    finally:
        setattr(G, nombre, antes)


VERDE_WA, ROJO_X = (102, 211, 37), (60, 60, 245)  # de color va la línea, no los rellenos
giro = lambda a=0.0, k=1.0, x=0.0, y=0.0: np.array([[k * math.cos(a), -k * math.sin(a), x], [k * math.sin(a), k * math.cos(a), y], [0, 0, 1.0]])
llega = lambda t, t0, d=.2: min(1.0, max(0.0, (t - t0) / d))
bota = lambda t, t0, d=.26: (lambda u: 1 + 1.9 * (u - 1) ** 3 + .9 * (u - 1) ** 2)(llega(t, t0, d))  # crece de 0 a 1, pasándose un poco


class Mesa:
    """Un gancho dibujado a pantalla llena sobre `caras.Gente`. Todo se piensa como se ve, también con espejo: la x, los movimientos y las letras."""

    def __init__(self, g):
        self.lam = g.esc["negro"] = CA.Gente()
        self.s = np.diag([-1.0, 1.0, 1.0]) if RE.ESPEJO else np.eye(3)
        self.x = (lambda x: W - x) if RE.ESPEJO else (lambda x: x)

    def mov(self, f):
        return (lambda t: self.s @ f(t) @ self.s) if f else None

    def pon(self, q, x, y, h, mov=None, tapa=None, lleno=(), tinta=None, **k):
        """`q`: un nombre del banco o trazos en su caja (1 = `h`), con el (0, 0) en (x, y); `mov`, sobre ese punto; `lleno`, lo que va a rotulador del color `tinta`."""
        if isinstance(q, str):
            q, tapa = D.BANCO[q], [D.TAPA[q]] if q in D.TAPA else tapa
        vira = lambda zs: [np.asarray(z, float) * [self.s[0, 0], 1] for z in zs or ()]
        d = self.lam.dibujo(T.recto([np.asarray(z, float) for z in q], 0), self.x(x), y, h, mov=self.mov(mov), tapa=vira(tapa), **k)
        d.lleno, d.tinta = [z * h + [self.x(x), y] for z in vira(lleno)], tinta or d.tinta
        return d

    def cara(self, sem, x, y, r, mov=None, **k):
        return self.lam.cara(sem, self.x(x), y, r, mov=self.mov(mov), **k)

    def logo(self, ruta, x, y, w, mov=None, **k):
        """El logo, con su centro en (x, y); `mov`, sobre ese punto o sobre `eje`."""
        ex, ey = k.pop("eje", (x, y))
        f = self.mov(mov)
        return self.lam.logo(ruta, self.x(x) - w / 2, y - w / 2, w, mov=(lambda t: M.afin(1, self.x(ex), ey) @ f(t) @ M.afin(1, -self.x(ex), -ey)) if f else None, **k)


def palabra(s, h=1.0, y=0.0, sem=4):
    """Una palabra a mano en su caja: centrada, con su mitad en `y` y `h` de alto."""
    return [np.asarray(z, float) / 100 for z in T.escribe(s, 0, 100 * y - 50 * h, 100 * h, semilla=sem)[0]]


def bocadillo(w, h, lado):
    """Un globo de chat en su caja, con el (0, 0) en el centro."""
    return np.asarray(G.cierra(D.dialogo(-50 * w, -50 * h, 100 * w, 100 * h, lado, 30)), float) / 100


def esto_no_funciona(g, abre):
    """Gancho: una clienta pregunta por un vestido y el bot le suelta HOLA, HOLA, HOLA. Ella se va enfadando, el bot acaba tachado y la cámara sube hasta él."""
    me, sin = Mesa(g), math.sin
    en, q = G.cae(g, abre, hacia=(0, -1))
    PUM = 1.3
    temblor = lambda t: 26 * math.exp(-(t - PUM) / .13) * sin(70 * t) if t > PUM else 0.0
    cae = lambda t: max(0.0, t - PUM - .16)  # y con el golpe se viene todo abajo, sin parar hasta que entra él
    enfado = lambda t: .25 + .75 * llega(t, .2, 1.1)
    # la clienta, cada vez más enfadada
    for ges, a, b in (("dudando", -.1, .52), ("enfadado", .52, .98), ("furioso", .98, 9e9)):
        me.cara(18, 284, 432, 114, busto=True, gesto=ges, a=a, b=b, dura=.3 if a < 0 else .001, g=9, mov=lambda t: giro(.05 * sin(13 * t) * enfado(t), 1 + .14 * llega(t, .98, .12), 9 * sin(47 * t) * llega(t, .9, .2) + temblor(t), 10 * sin(8 * t)))
    glo = bocadillo(4.3, 3.1, -1)
    cam, lle = ([z / 100 + [-.75, 0] for z in zs] for zs in encaja("vestido", 210, 250))  # el mismo del que habla el cuerpo
    dice = lambda t: giro(.03 * sin(9 * t), 1 + .03 * sin(11 * t), temblor(t), 6 * sin(7 * t))
    me.pon([glo, *[z + [1.3, 0] for z in palabra("?", 1.8, 0, 6)]], 744, 420, 100, a=-.12, dura=.3, g=12, tapa=[glo], mov=dice)
    me.pon(cam, 744, 420, 100, a=-.06, dura=.26, g=12, color=(255, 150, 80), mov=dice)
    # el bot, con el logo en la barriga, que da un brinco con cada HOLA
    ts = (.06, .36, .66, .96)
    brinco = lambda t: -46 * sum(sin(math.pi * llega(t, k - .06, .24)) for k in ts)
    bot = lambda t: giro(.05 * sin(10 * t) * (t < PUM) + .17 * llega(t, PUM, .1) + .5 * cae(t), 1, temblor(t), brinco(t) if t < PUM else 60 * cae(t))
    me.pon("robot", 540, 1850, 600, a=-.12, dura=.3, g=17, mov=bot)
    me.logo(G.PANT / "logo-whatsapp.png", 540, 1722, 150, mov=bot, eje=(540, 1850))
    # sus respuestas, siempre la misma
    for i, (t0, x, y, k) in enumerate(zip(ts, (196, 884, 190, 890), (1290, 1330, 1580, 1620), (1.0, 1.0, .92, .92))):
        z = bocadillo(3.3, 1.75, 1 if x < 540 else -1)
        me.pon([z, *palabra("HOLA", .92, 0, 3 + i)], x, y, 100, a=t0, dura=.12, g=12, color=VERDE_WA, tapa=[z], mov=lambda t, t0=t0, x=x, k=k, i=i: giro(.05 * sin(12 * t + 2 * i) + (-1) ** i * 1.1 * cae(t - .05 * i), k * max(.02, bota(t, t0)), (540 - x) * (1 - llega(t, t0, .18)) + temblor(t), (1500 - y) * (1 - llega(t, t0, .18)) + 7 * sin(9 * t + i) + 900 * cae(t - .05 * i) ** 2))
    # el golpe: el bot, tachado
    for j, z in enumerate(G.sello(0, 0, 100)):
        me.pon([np.asarray(z, float) / 100], 540, 1560, 285, a=PUM + .09 * j, dura=.1, g=44, color=ROJO_X, mov=lambda t: giro(0, 1, temblor(t), 5 * sin(12 * t)))
    g.titular_centro(("ESTO NO", "FUNCIONA"), abre + .5, caja=(742, 1160), alto=230, esp=en, quita=.01)
    g.sin_sub = abre + .46


SEIS = ("claude", "cerebro", "ojo", "billete", "campana", "humano")  # las seis piezas del cuerpo: IA, cerebro, ojos, cobro, seguimiento y un humano
NARANJA, AMBAR, AZUL, VERDE, ROSA, MORADO, _ = CA.TINTAS  # los rotuladores de las caras
TINTA = dict(claude=NARANJA, cerebro=ROSA, ojo=AZUL, billete=VERDE, campana=AMBAR, humano=MORADO, moneda=AMBAR)
VENDER = ("6 PIEZAS", "PARA VENDER", "POR WHATSAPP")


def encaja(q, w, h):
    """Un dibujo del banco (o la persona) centrado y al tamaño justo de una caja, 100 = 1: sus trazos y lo que va a rotulador."""
    if q == "humano":
        c = CA.cara(33, "contento")
        q, ll = c.trazos, c.lleno
    else:
        ll = list(D.BANCO[q][:2]) if q == "cerebro" else [D.TAPA[q]] if q in D.TAPA else []
        q = D.BANCO[q]
    p = np.vstack([np.asarray(z, float) for z in q])
    a, b = p.min(0), p.max(0)
    k = min(w / (b[0] - a[0]), h / (b[1] - a[1]))
    pone = lambda zs: [(np.asarray(z, float) - (a + b) / 2) * k for z in zs]
    return pone(q), pone(ll)


def caja_(w, h, r=.28):
    c = np.asarray(M.redondeado(-w / 2, -h / 2, w, h, r), float)
    return np.vstack([c, c[:1]])


def pieza(me, nom, x, y, w, h, mov, luz=None, g=12, aire=.8, **k):
    """Una pieza: su caja y su dibujo a rotulador. Desde `luz`, la caja entera se enciende de su color."""
    c = caja_(w, h)
    q, ll = encaja(nom, w * aire, h * aire)
    me.pon([c], x, y, 100, g=g, tapa=[c], mov=mov, **k)
    me.pon(q, x, y, 100, g=g, mov=mov, lleno=ll, tinta=TINTA[nom], **k)
    if luz is not None:
        me.pon([c], x, y, 100, g=g, mov=mov, a=luz, dura=.001, lleno=[c], tinta=TINTA[nom])
        me.pon(q, x, y, 100, g=g, mov=mov, a=luz, dura=.001, lleno=ll, tinta=CA.NEGRO)


def hueco_titulo(me, y0=196, y1=690):
    """El título, en su caja limpia: todo lo que cruza pasa por detrás."""
    c = caja_(9.9, (y1 - y0) / 100, .5)
    me.pon([c], 540, (y0 + y1) / 2, 100, g=11, tapa=[c])


def seis_encajan(g, abre):
    """Gancho, 1: las seis piezas salen de golpe de las esquinas y los lados y al chocar en el centro son el cuerpo del bot; se encienden una a una, el bot crece y las monedas llenan la pantalla."""
    me, sin = Mesa(g), math.sin
    en, q = G.cae(g, abre, hacia=(0, 1))
    PUM, X0, Y0 = .5, 540, 1400
    luces = [PUM + .24 + .15 * i for i in range(6)]
    crece = lambda t: 1 + sum(.026 * bota(t, k, .16) for k in luces)
    tiem = lambda t: 24 * math.exp(-(t - PUM) / .12) * sin(75 * t) if t > PUM else 0.0
    baila = lambda t: 30 * abs(sin(7.5 * (t - PUM - .3))) * llega(t, PUM + .3, .15)
    # crece desde la antena, que se queda justo debajo del título
    todo = lambda t: giro(.055 * sin(7.5 * (t - PUM)) * llega(t, PUM + .2, .2), crece(t) + .1 * math.exp(-max(0, t - PUM) / .08) * (t > PUM), tiem(t), 610 * (crece(t) - 1) + 24 - baila(t))
    ahi = lambda dx, dy, f=None: (lambda t: M.afin(1, -dx, -dy) @ todo(t) @ M.afin(1, dx, dy) @ (f(t) if f else np.eye(3)))
    # la lluvia de monedas: se amontonan de abajo arriba, detrás del bot y del título, hasta llenarlo todo
    az = np.random.default_rng(87)
    for j in range(17):
        for i in range(9):
            t0 = PUM + .12 + 1.45 * (j / 16) ** .85 + .16 * az.random()
            x, y, v = 128 * i + 28 + 26 * (j % 2) + az.uniform(-14, 14), 1925 - 116 * j + az.uniform(-12, 12), az.uniform(-3, 3)
            me.pon("moneda", x, y, 122, a=t0 - .34, dura=.001, g=7, lleno=[D.TAPA["moneda"]], tinta=AMBAR, mov=lambda t, t0=t0, y=y, v=v: giro(v * (1 - llega(t, t0 - .34, .34)), 1, 0, -(y + 130) * (1 - llega(t, t0 - .34, .34) ** 1.6) - 16 * abs(sin(9 * t + v)) * (t > t0)))
    # la cabeza, los brazos y las piernas salen del cuerpo con el golpe
    sale = lambda d: (lambda t: max(.02, bota(t, PUM + d, .22)))
    cab = [D.caja(-1.9, -2.3, 3.8, 2.3, .5), *[D.arco(k, -1.3, .3) for k in (-.8, .8)], D.C((-.6, -.62), (0, -.36), (.6, -.62)), D.L((0, -2.3), (0, -2.85)), D.arco(0, -3.02, .18)]
    s1, sb = sale(.02), sale(.06)
    for s in (-1, 1):
        me.pon([D.C((0, 0), (s * .7, -.2), (s * 1.15, -1.1)), D.arco(s * 1.2, -1.36, .27)], X0 + s * 322, Y0 - 60, 100, a=PUM + .04, dura=.12, g=22, tapa=[D.arco(s * 1.2, -1.36, .27)], mov=ahi(s * 322, -60, lambda t, s=s: giro(s * .5 * sin(11 * t) * llega(t, PUM + .3, .1), sb(t))))
        me.pon([D.L((0, 0), (0, 1.1), (s * .55, 1.1))], X0 + s * 150, Y0 + 300, 100, a=PUM + .04, dura=.12, g=22, mov=ahi(s * 150, 300))
    me.pon(cab, X0, Y0 - 300, 100, a=PUM, dura=.1, g=15, tapa=[cab[0]], lleno=[cab[1], cab[2], cab[-1]], tinta=VERDE_WA, mov=ahi(0, -300, lambda t: giro(0, s1(t))))
    # las piezas: x, y, ancho y alto en el cuerpo, y de dónde salen
    hueco = ((-160, -200, 3.2, 2.0), (160, -200, 3.2, 2.0), (-215, 0, 2.1, 2.0), (215, 0, 2.1, 2.0), (-160, 200, 3.2, 2.0), (160, 200, 3.2, 2.0))
    fuera = ((-410, -1290), (410, -1290), (-470, -280), (470, -280), (-380, 330), (380, 330))
    for i, (nom, (dx, dy, w, h), (fx, fy)) in enumerate(zip(SEIS, hueco, fuera)):
        def va(t, dx=dx, dy=dy, fx=fx, fy=fy, i=i):
            u = llega(t, -.12, PUM + .12) ** 3.4  # en el fotograma 0 ya asoman y ya se mueven
            return giro((1 - u) * (-1) ** i * (.3 + .7 * t) + .06 * sin(20 * t + i) * math.exp(-abs(t - luces[i]) / .1), 1 + .35 * (1 - u) + .16 * math.exp(-max(0, t - luces[i]) / .07) * (t >= luces[i]), (fx - dx) * (1 - u), (fy - dy) * (1 - u))
        pieza(me, nom, X0 + dx, Y0 + dy, w, h, ahi(dx, dy, va), luz=luces[i])
    me.logo(G.PANT / "logo-whatsapp.png", X0, Y0, 186, mov=lambda t: todo(t) @ giro(0, 1 + .1 * sin(16 * t) * (t < PUM)))
    # el chispazo del choque
    for i in range(14):
        a = 2 * math.pi * i / 14 + .1
        me.pon([D.L((math.cos(a) * 4.3, math.sin(a) * 4.3), (math.cos(a) * 5.9, math.sin(a) * 5.9))], X0, Y0, 100, a=PUM - .01, dura=.04, b=PUM + .24, g=20, color=VERDE_WA, mov=lambda t: giro(0, 1 + 1.6 * llega(t, PUM, .24)))
    hueco_titulo(me)
    g.titular_centro(VENDER, abre + .5, caja=(236, 650), alto=180, esp=en, quita=.01)
    g.sin_sub = abre + .4


def seis_capas(g, abre):
    """Gancho, 2: un móvil con WhatsApp se abre por capas, como un despiece, y dentro lleva las seis; se cierra de un golpe y por su pantalla se entra a él."""
    me, sin = Mesa(g), math.sin
    PX, PY, FIN = 540, 1270, abre - .5
    pol = M.redondeado(PX - 245, PY - 436, 490, 872, 50)
    en, q = G.asoma(g, abre, pol, (PX - 245, PY - 436, 490), desde=abre - .2)
    junta = lambda t: 1 - llega(t, FIN, .2) ** 2
    suelta = lambda i, t: bota(t, .02 + .16 * i, .22) * junta(t)  # las capas se sueltan una a una, de arriba abajo
    abierto = lambda t: bota(t, .0, .28) * junta(t)
    golpe = lambda t: 22 * math.exp(-(t - FIN - .2) / .09) * sin(80 * t) if t > FIN + .2 else 0.0
    vuelta = lambda t: math.cos(4.1 * t)

    def capa(i):
        def f(t):
            e = abierto(t)
            y = sum(suelta(k, t) for k in range(i)) * 158 - 456 * e
            return np.array([[1 + .55 * e, -.42 * vuelta(t) * e, golpe(t)], [.11 * vuelta(t) * e, 1 - .74 * e, y + 8 * sin(6 * t + i) * e], [0, 0, 1.0]])
        return f
    caja = caja_(4.9, 8.72, .5)
    for i in range(6, 0, -1):
        f, nom = capa(i), SEIS[i - 1]
        me.pon([caja], PX, PY, 100, g=9, tapa=[caja], lleno=[caja], tinta=TINTA[nom], mov=f)
        q_, ll = encaja(nom, 3.4, 2.6)
        # el dibujo va de pie sobre su capa, que tumbado no se reconoce; salta al soltarse la suya
        me.pon(q_, PX, PY, 100, g=17, lleno=ll, tinta=CA.NEGRO, mov=lambda t, f=f, i=i: giro(.12 * sin(8 * t + i), max(.02, .68 * suelta(i - 1, t) + .5 * sin(math.pi * llega(t, .06 + .16 * (i - 1), .3))), (-1) ** i * 190 * vuelta(t) + golpe(t), f(t)[1, 2] + 40 * abierto(t)))
    f0 = capa(0)
    me.pon([caja, D.L((-.5, -4.0), (.5, -4.0))], PX, PY, 100, g=15, tapa=[caja], mov=f0)
    me.logo(G.PANT / "logo-whatsapp.png", PX, PY, 270, b=abre - .1, mov=lambda t: giro(.08 * sin(9 * t), 1 - .42 * abierto(t) + .06 * sin(14 * t), golpe(t), f0(t)[1, 2] - 20 * abierto(t)))
    hueco_titulo(me, 190, 640)
    g.titular_centro(VENDER, abre + .5, caja=(226, 604), alto=164, esp=en, quita=.01)
    g.sin_sub = abre + .4


def engranaje(r, n=9, d=.2):
    p = []
    for i in range(n):
        for k, q in ((-.3, r), (-.18, r + d), (.18, r + d), (.3, r)):
            a = 2 * math.pi * (i + k) / n
            p.append((q * math.cos(a), q * math.sin(a)))
    return np.array(p + p[:1], float)


def seis_maquina(g, abre):
    """Gancho, 3: la máquina de WhatsApp se traga las seis piezas, se hincha y escupe billetes; el último llena la pantalla y el autor es el retrato que lleva dentro."""
    me, sin = Mesa(g), math.sin
    MX, MY, PUM, CX, CY, R = 540, 1420, 1.12, 540, 1270, 262
    en, q = G.asoma(g, abre, D.arco(CX, CY, R, n=48), (me.x(CX) - .47 * 560 if not RE.ESPEJO else me.x(CX) - .53 * 560, CY - .40 * 996, 560), desde=abre - .16)
    entra = [.1 + .16 * i for i in range(6)]  # cuándo se traga cada una
    trago = lambda t: sum(math.exp(-(t - k) / .07) for k in entra if t >= k)
    hincha = lambda t: .3 * llega(t, PUM - .22, .2) ** 2 * (t < PUM) - .12 * math.exp(-max(0, t - PUM) / .09) * (t >= PUM)
    maq = lambda t: np.array([[1.17 + .05 * trago(t) + hincha(t), 0, 9 * sin(62 * t) * (.5 + 1.4 * (t > PUM - .22))], [0, 1.17 - .05 * trago(t) + hincha(t) * .7, 6 * sin(51 * t)], [0, 0, 1.0]])
    con = lambda dx, dy, f=None: (lambda t: M.afin(1, -dx, -dy) @ maq(t) @ M.afin(1, dx, dy) @ (f(t) if f else np.eye(3)))
    # los engranajes, girando a los lados, detrás de la caja
    for s in (-1, 1):
        e = engranaje(1.35, 9, .32)
        me.pon([e, D.arco(0, 0, .45)], MX + s * 350, MY + 130, 100, g=13, tapa=[e], lleno=[e], tinta=AZUL if s < 0 else MORADO, mov=con(s * 350, 130, lambda t, s=s: giro(s * (5 * t + 6 * max(0, t - PUM + .3)), 1)))
    # las seis piezas, que entran por los dos lados al embudo
    for i, nom in enumerate(SEIS):
        s, k = (-1) ** (i + 1), entra[i]

        def va(t, s=s, k=k):
            u = llega(t, k - .42, .42)
            return giro(s * 2.2 * (1 - u) ** 2, 1.25 - .8 * u ** 3, s * 560 * (1 - u) ** 1.2, -430 + 380 * u ** 2.4 - 70 * sin(math.pi * u) + 40)
        pieza(me, nom, MX, MY - 180, 2.5, 2.3, va, g=12, b=k)
    # la máquina: el embudo y la caja con WhatsApp
    emb = np.array([(-2.7, -3.7), (2.7, -3.7), (1.0, -2.0), (-1.0, -2.0), (-2.7, -3.7)])
    me.pon([emb], MX, MY, 100, g=15, tapa=[emb], lleno=[emb], tinta=AMBAR, mov=con(0, 0))
    cu = caja_(6.2, 4.6, .5)
    me.pon([cu, D.L((-2.2, 2.3), (-2.2, 2.9), (-2.8, 2.9)), D.L((2.2, 2.3), (2.2, 2.9), (2.8, 2.9))], MX, MY + 30, 100, g=16, tapa=[cu], lleno=[cu], tinta=VERDE, mov=con(0, 30))
    me.logo(G.PANT / "logo-whatsapp.png", MX, MY + 30, 300, mov=con(0, 30, lambda t: giro(.07 * sin(30 * t), 1)))
    # escupe: los billetes salen disparados a todas partes, cada vez más grandes
    for i in range(26):
        a, d = PUM + .025 * i, 2.399 * i + .4
        me.pon("billete", MX, MY + 80, 150, a=a, dura=.001, g=8, lleno=[D.TAPA["billete"]], tinta=VERDE, mov=lambda t, a=a, d=d, i=i: giro((-1) ** i * 3 * (t - a) + .5 * sin(d), .3 + 2.6 * (t - a), 1500 * math.cos(d) * (t - a), 1500 * sin(d) * (t - a) + 700 * (t - a) ** 2))
    # y el último viene hacia ti
    ul = lambda t: .06 + .94 * bota(t, PUM + .38, .42)
    me.pon("billete", CX, CY + 500, 1000, a=PUM + .38, dura=.001, g=20, lleno=[D.TAPA["billete"]], tinta=VERDE, mov=lambda t: M.afin(1, 0, -500) @ giro(1.2 * (1 - llega(t, PUM + .38, .36)) + .05 * sin(11 * t), ul(t) * (1 + .05 * sin(9 * t))) @ M.afin(1, 0, 500))
    hueco_titulo(me)
    g.titular_centro(VENDER, abre + .5, caja=(236, 650), alto=180, esp=en, quita=.01)
    g.sin_sub = abre + .4


# ── este gancho (27-12): la misma composición que vio el autor, con el chat, el cartel y los avisos dibujados ──
V_VERDE, V_ROJO, V_AMARILLO, V_NEGRO = (96, 158, 46), (52, 52, 214), (60, 205, 250), CA.NEGRO


def rotulo(s, x, y, ancho, alto, col, g):
    """Una línea escrita a mano que cabe en `ancho` × `alto`, centrada en (x, y)."""
    q = [np.asarray(p, float) for p in T.escribe(s.replace("¡", "!"), 0, 0, 100)[0]]
    if s[0] == "¡":  # la letra del motor no la tiene: la de cerrar, dada la vuelta
        c = np.vstack(q[:2])
        q[:2] = [c.min(0) + c.max(0) - p for p in q[:2]]
    v = np.vstack(q)
    a, b = v.min(0), v.max(0)
    k = min(ancho / (b[0] - a[0]), alto / (b[1] - a[1]))
    return [("l", (p - (a + b) / 2) * k + [x, y], col, g) for p in q]


def mueve(piezas, A):
    return [(k, M.aplica(A, np.asarray(p, float)), c, n) for k, p, c, n in piezas]


def recto_(g, f):
    """En las versiones en espejo, lo que lleva letras se dibuja al revés para que se lea bien."""
    if getattr(g, "cruza", lambda x: x)(0) == 0:
        return f
    return lambda t: [(k, np.asarray(p, float) * [-1, 1] + [W, 0], c, n) for k, p, c, n in f(t)]


def en_x(g, x, w):
    return x if getattr(g, "cruza", lambda q: q)(0) == 0 else W - x - w


def d87_2(g, abre, fin):
    """Él y el chat en el que el bot vende un coche por un euro, dibujado."""
    esc = g.esc["negro"] = CA.Gente()
    en, q = G.zambulle(g, abre, fin)
    PRE, RES = rotulo("¿UN COCHE A 1 €?", 540, 373, 740, 82, CA.BLANCO, 13), rotulo("¡VENDIDO!", 604, 577, 470, 88, V_NEGRO, 15)
    late = lambda t: 1 + .035 * math.sin(2 * math.pi * t / .5)
    sube = lambda t: 5 * math.sin(2 * math.pi * t / .8)

    def f(t):
        z = late(t)
        return [("r", M.redondeado(90, 262, 900, 416, 44), (66, 44, 22), 13),
                *mueve([("r", M.redondeado(122, 290, 836, 166, 44), V_VERDE, 8), *PRE], M.afin(1, 0, sube(t))),
                *mueve([("r", M.redondeado(318, 492, 572, 166, 44), V_AMARILLO, 8), *RES], M.afin(z, 604 * (1 - z), 575 * (1 - z)))]
    esc.vivo(recto_(g, f), amp=.8)
    esc.logo(G.PANT / "logo-whatsapp.png", en_x(g, 134, 152), 499, 152, mov=lambda t: M.afin(1, 0, -sube(t)))
    g.titular_centro(("LA IA", "SALE CARA"), abre + .5, caja=(max(702, 740), 1184), esp=en, quita=.01)
    g.sin_sub = abre + .4


def aviso_venta(i):
    """Un aviso de venta, dibujado en su tarjeta de 1080 × 300. El logo va aparte."""
    return [("r", M.redondeado(8, 8, 1064, 284, 58), (246, 250, 252), 14), *rotulo("NUEVA VENTA", 655, 96, 660, 78, V_NEGRO, 13),
            *rotulo(("39 €", "52 €", "24 €", "75 €", "18 €", "46 €")[i % 6], 655, 212, 400, 92, V_VERDE, 17)]


class VentasDibujadas(Ventas):
    """Los mismos avisos que entran a su lado cuando sube la persiana, con la tarjeta dibujada."""

    def __init__(self, x, y, w, hasta_y, a, b, cada=.2):
        lo = cv2.imread(str(G.PANT / "logo-whatsapp.png"))
        lo = cv2.resize(lo[:lo.shape[1]], (184, 184), interpolation=cv2.INTER_AREA)
        z = np.zeros((184, 184), np.uint8)
        cv2.fillPoly(z, [np.round(M.redondeado(1, 1, 181, 181, 40)).astype(np.int32)], 255, cv2.LINE_AA)
        self.im = []
        for i in range(6):
            im = np.full((300, 1080, 3), 250, np.uint8)
            CA.Vivo(lambda t, i=i: aviso_venta(i), amp=0).pinta(im, np.eye(3), 0, None)
            M.mezcla(im[58:242, 56:240], lo, z)
            self.im.append(im)
        self.x, self.y, self.w, self.fin, self.a, self.b, self.cada = x, y, w, hasta_y, a, b, cada


def e87_1(g, abre, fin):
    """La persiana echada, el cartel de cerrado que se balancea y las ventas que no paran de entrar. La persiana sube y detrás está él."""
    esc = g.esc["negro"] = CA.Gente((58, 50, 44))
    en, q = G.cae(g, abre, dura=.6)
    CER = rotulo("CERRADO", 540, 556, 750, 176, CA.BLANCO, 25)

    def f(t):
        o = []
        for i in range(25):  # las lamas, que tiemblan un poco
            y = 80 * i + 3 * math.sin(31 * t + 1.7 * i)
            o += [("p", [(-20, y), (W + 20, y), (W + 20, y + 50), (-20, y + 50)], (92, 78, 66), 0), ("l", [(-20, y + 50), (W + 20, y + 50)], (30, 25, 22), 9)]
        a = .055 * math.sin(2 * math.pi * t / .9)  # cuelga del clavo
        c, s = math.cos(a), math.sin(a)
        A = np.array([[c, -s, 540 - c * 540 + s * 250], [s, c, 250 - s * 540 - c * 250], [0, 0, 1.0]])
        o += mueve([("l", [(230, 412), (540, 250), (850, 412)], CA.BLANCO, 10), ("r", M.redondeado(112, 408, 856, 296, 34), V_ROJO, 14), *CER], A)
        b = np.linspace(0, 2 * math.pi, 18)
        return o + [("r", np.column_stack([540 + 17 * np.cos(b), 250 + 17 * np.sin(b)]), V_AMARILLO, 5)]
    esc.vivo(recto_(g, f), amp=.8)
    # los avisos, con los mismos tiempos y el mismo sitio que antes
    x, y, w, cada = 200, 1236, 680, .2
    k, h = w / 1080, w * 300 / 1080
    ts = [-1.33 + cada * j for j in range(int((abre + .6 + 1.33) / cada) + 1)]
    ll = lambda a, t: float(suave(min(1, max(0, (t - a) / .15))))

    def mov(j):
        def m(t):
            z = max(.02, ll(ts[j], t))
            return M.afin(z, (x + w / 2) * (1 - z), y * (1 - z) + 1.09 * h * sum(ll(a, t) for a in ts[j + 1:]))
        return m
    for j, a in enumerate(ts):
        mv, pz = mov(j), mueve([(p, d, c, n * k) for p, d, c, n in aviso_venta(j)], M.afin(k, x, y))
        esc.vivo(recto_(g, lambda t, mv=mv, pz=pz: mueve(pz, mv(t))), amp=.5, a=a, b=a + 1.33)
        esc.logo(G.PANT / "logo-whatsapp.png", en_x(g, x + 56 * k, 184 * k), y + 58 * k, 184 * k, a=a, b=a + 1.33, mov=mv)
    g.titular_centro(("MI TIENDA CIERRA", "Y SIGUE", "VENDIENDO"), abre + .6, caja=(800, 1200), esp=en, quita=.01)
    g.fog.append(VentasDibujadas(655, 252, 312, 530, abre + .4, fin))
    g.sin_sub = abre + .46


def gancho_nuevo(g, OP, abre, k1):
    """Los ganchos del 27-12: el título en un bloque, una escena grande y un golpe de cámara; de cada uno, dos ediciones."""
    N, fin = G.PANT, k1 - .01
    if g.hook == 2 and OP in (1, 2, 3):
        return (seis_encajan, seis_capas, seis_maquina)[OP - 1](g, abre)
    if g.hook == 2:
        return con_aire("zambulle", lambda: G.escena(g, OP, abre, fin, ("6 PIEZAS", "PARA VENDER", "POR WHATSAPP"), dict(img="b87-1.png", alto=754, golpe="izq"), dict(img="b87-2.png", alto=520, golpe="zambulle", marco=False)), x0=150, arriba=325)
    if g.hook == 3 and OP == 1:
        return esto_no_funciona(g, abre)
    if g.hook == 3:
        return G.escena(g, OP, abre, fin, ("ESTO NO ES", "UN BOT"), dict(img="c87-1.png", alto=770, golpe="sube"), dict(img="c87-2.png", alto=520, golpe="recuadro", marco=False))
    if (g.hook, OP) in ((4, 2), (5, 1)):
        return (d87_2 if OP == 2 else e87_1)(g, abre, fin)
    if g.hook == 4:
        tit = ("LA IA", "SALE CARA") if OP == 2 else ("EL OLVIDO DE", "ESTE BOT", "SALIÓ CARO")
        return G.escena(g, OP, abre, fin, tit, dict(img="coche-1.png", alto=600, golpe="der"), dict(img="chat-1.png", alto=500, golpe="zambulle"))
    g.esc["negro"] = lam = G.Lamina()
    tit = {1: ("MI BOT", "NO LE DEJÓ", "COMPRAR"), 5: ("MI TIENDA CIERRA", "Y SIGUE", "VENDIENDO")}[g.hook]
    if g.hook == 1 and OP == 1:
        # la clienta quiere el vestido y el bot le suelta «Opción no válida»; la cámara se aleja y el chat se queda a su lado
        w, h = 760, 760 * 930 / 1080
        m = lam.foto(N / "chat-no.png", 160, 262, w, reg=(0, 0, 1080, 930), r=44)
        en, q = G.encoge(g, abre, (590, 744, 320, 320 * h / w), (160, 262, w), fin)
        g.pinta([G.marco(m)], -1, .001, en, (abre - .02, .1), 13)
        g.titular_centro(tit, abre, caja=(985, 1420), quita=.12)
    if g.hook == 1 and OP == 2:
        # él y el vestido que no le dejaron comprar, tachado
        en, q = G.zambulle(g, abre, fin)
        m = lam.foto(N / "vestido.jpg", 480, 250, 214, reg=(180, 40, 760, 1720), r=26)
        lam.logo(N / "logo-whatsapp.png", 226, 392, 200)
        g.pinta([G.marco(m)], -1, .001, en, q, 13)
        g.pinta(G.sello(587, 500, 104), .2, .3, en, q, 34)
        g.titular_centro(tit, abre + .5, caja=(764, 1186), esp=en, quita=.01)
        g.sin_sub = abre + .36
    if g.hook == 5:
        if OP == 1:
            lam.foto(N / "cartel.png", 0, 0, W, r=0)
            # la persiana echada, el cartel de cerrado y una venta que entra; la persiana sube y detrás está él
            en, q = G.cae(g, abre, dura=.6)
            g.titular_centro(tit, abre + .6, caja=(800, 1200), esp=en, quita=.01)
            # «muchísimas notificaciones de nueva venta, llegando sin parar durante todo el gancho»: debajo del título y, cuando sube la persiana, a su lado
            ventas_lamina(lam, N / "ventas.png", 200, 1236, 680, abre + .6)
            g.fog.append(Ventas(N / "ventas.png", 655, 252, 312, 530, abre + .4, fin))
            g.sin_sub = abre + .46
        else:
            en, q = G.zambulle(g, abre, fin)
            # él y su puerta con el cartel de cerrado, y una venta que entra por WhatsApp
            m = lam.foto(N / "cartel.png", 220, 256, 640, reg=(60, 220, 960, 540), r=30)
            g.pinta([G.marco(m)], -1, .001, en, q, 13)
            a = 0.0
            lam.foto(N / "aviso.png", 200, 640, 680, reg=(0, 0, 1080, 300), r=50)  # ya en su sitio: el título se lee entero desde el fotograma 0
            g.titular_centro(tit, abre + .5, caja=(862, 1186), esp=en, quita=.01)
            g.sin_sub = abre + .36


def monta():
    g = Guia("podcast-bot-whatsapp", arregla, "calle")
    if g.hook == 3 and RE.R["num"] == 4:
        # este gancho, a 1,02 en vez de 1,12: «siento que es demasiado rápido» (27-12). No a 1,0 porque ya va así este gancho. La receta de los demás vídeos no cambia
        RE.VEL = RE.R["vel"] = 1.02
    toma, c, hk = g.toma, g.c, g.hk
    PA = VIDEOS / "podcast-bot-whatsapp/pantallas"
    cj = json.loads((PA / "cajas-n.json").read_text())
    s = lambda n: PA / f"{n}.png"
    TA = Taller(g)
    # otros dibujos para las versiones B a E, y lo que señala dentro de una ventana, del derecho con el espejo (solo en el motor con recetas)
    def alt(nombre, n=1):
        """El reparto del motor da a la E los mismos sitios que a la B: aquí deja iguales otros, y en los que comparten sale el otro dibujo."""
        if not hasattr(g, "alt"):
            return 0
        import varia
        m = len(g.alts) - g.sueltas
        k = g.alt(nombre, n)
        if varia.LETRA == "E" and n == 2 and nombre not in varia.FUERZA:
            k = g.alts[nombre] = 0 if m in (0, 4, 8, 13) else 3 - k if k else 1 + m % 2
        return k
    XB = 172 if getattr(g, "cruza", lambda x: x)(0) else 67  # las ventanas de abajo: con espejo, lejos de los botones de Reels
    so = getattr(g, "sobre", lambda v_, tz: tz)
    ws = g.pal_a if g.hook > 1 else g.pal

    def q(p, cerca):
        """El segundo de la palabra `p` del cuerpo que se dice más cerca del segundo `cerca` del hook 1."""
        cerca = getattr(g, "reloj", lambda t: t)(cerca)
        k = [w for w in ws if w["p"].strip(".,¿?¡!:").lower() == p.lower()]
        w = min(k, key=lambda w: abs(w["t"] - cerca))
        assert abs(w["t"] - cerca) < .5, (p, cerca, w["t"])
        return w["t"] + g.dt

    # ── los tiempos ──
    OP = G.opcion(g, 1, 2, 3, 4, 5)  # el gancho nuevo: 0, el de antes; 1, la escena sola; 2, su cara con la imagen
    abre = {1: 1.56, 2: 1.7, 3: 1.4, 4: 1.7, 5: 1.6}[g.hook] if OP else .5
    abre = {(3, 1): 1.95, (2, 1): 2.3, (2, 2): 2.35, (2, 3): 2.3}.get((g.hook, OP), abre)  # Gancho: el título, medio segundo más quieto («demasiado rápido», 27-12)
    k1 = toma(1)
    ent_av = q("clienta", 3.56) - .06
    sal_app = c(5.4)
    sal_calle, ent_calle = c(9.2), c(10.3)
    ranura = q("IA", 12.22) - .3
    ent_ia, sal_ia = c(12.74), q("como", 14.56) - .02
    pre = [q("precio", 16.16) + .42 + .23 * i for i in range(5)]
    baja1 = c(17.7)
    sal_cat = c(21.34)
    ent_fo, sal_fo = c(29.24), c(30.14)
    ent_chat = c(36.5)
    sal_tiq = c(38.86)
    ent_lock, sal_lock = q("seguimiento", 41.98) - .02, c(43.04)
    ent_mil, sal_mil = q("mil", 44.9) - .4, c(46.12)
    sal_ll, ent_ll = q("llamar", 48.58) - .16, c(49.56)
    sal_mu, ent_mu = c(51.72), c(55.8)
    cierra = g.dura - .52

    # ── él: un corte, un tamaño ──
    zs = {0: 1.16, 1: 1.0, 2: [(toma(2), 1.18, .012), (q("Para", 7.52) - .04, 1.34, .012)], 3: 1.0, 4: 1.22, 5: 1.22, 6: 1.3, 7: [(toma(7), 1.16, .012), (q("Y", 21.38) + .9, 1.36, .012)], 8: 1.12,
          9: [(toma(9), 1.38, .012), (q("Y", 28.42), 1.14, .012)], 10: 1.0, 11: 1.12, 12: 1.2, 13: 1.32, 14: [(toma(14), 1.32, .012), (c(43.64), 1.12, .012), (q("y", 46.44), 1.36, .012), (c(48.2), 1.0, .012), (c(49.3), 1.18, .012)], 15: 1.0, 16: [(toma(16), 1.0, .012), (c(56.0), 1.26, .012)], 17: 1.0}
    prota = g.persona([zs.get(i, 1.0) for i in range(len(g.tr))], fondo=lambda t: .5)
    prota.solo = g.tomas(range(18))
    for i in (0, 2, 4, 5, 7, 8, 12, 13, 14, 16):
        TA.aparta(prota, i, .3, .045 if i in (4, 5, 8, 12, 13) else 0)
    TA.aparta(prota, 6, .46)
    TA.aparta(prota, 9, .3)
    if g.hook == 4:  # las otras tomas de este arranque, a la izquierda como la primera: la ventana no le toca las gafas
        for i, q_ in enumerate(g.tr):
            if q_["n"] and .1 < q_["t"] / M.FPS < g.cuerpo + g.dt - .05:
                prota.enc[i] = (1.16, *g.caras[i], .012)
                TA.aparta(prota, i, .27)

    # ── las pantallas ──
    quieta = lambda *e: M.Interfaz([[(t, s(n)) for t, n in e]], lambda t: 0.0, dura=.08)
    horas = [q("seguimiento", 41.98) + .2 + .12 * i for i in range(6)]
    esc = {"wa": quieta((0, "logo-whatsapp")), "cl": quieta((0, "logo-claude")), "menu": quieta((0, "b2")), "cochat": quieta((0, "co0"), (3.9, "co1")), "okchat": quieta((0, "ok0"), (3.7, "ok1")),
           "webs": quieta((0, "k0"), (q("tienes", 3.96) + .06, "k1"), (q("azul", 4.78) - .04, "k2"), (sal_app + .2, "b0"), (q("ventas", 6.54) - .16, "b1"), (q("facturas", 8.06) - .2, "b2"),
                          (c(10.0), "i0"), (ranura + .42, "i1"), (q("y", 13.64) - .1, "i2"), (q("responda", 14.06) - .02, "i3"), (c(17.0), "cat0"), (q("precios", 20.54) - .1, "cat1"), (q("stock", 21.06) - .1, "cat2"), (sal_cat + .16, "cat3"),
                          (c(34.0), "s0"), (q("contesta", 35.62) - .06, "s1"), (q("le", 37.94) if False else c(37.98), "s2"), (sal_tiq + .24, "tique")),
           "prec": quieta((0, "p0"), *[(t, f"p{i + 1}") for i, t in enumerate(pre)]),
           "regla": quieta((0, "r0"), (c(23.3), "r1")),
           "otra": quieta((0, "e0"), (toma(9) + .3, "e1"), (q("Y", 28.42), "e2"), (q("una", 29.3) - .16, "e3")),
           "fo": quieta((0, "fo")), "olmo": quieta((0, "o0"), (c(46.2), "o1")),
           "lock": quieta((0, "l0"), *[(t, f"l{i + 1}") for i, t in enumerate(horas)], (q("siguiente", 42.8) - .04, "l7")),
           "llam": quieta((0, "llam")), "presu": quieta((0, "presu")), "duda": quieta((0, "d0"), (c(56.62), "d1")), "seg": quieta((0, "seg0"), (q("sígueme", 61.14) + .06, "seg1")),
           "ropa": M.Interfaz([[(0, s("g-camisa"))], [(0, s("g-vaquero"))], [(0, s("g-azul"))]], claves((c(32.4), 0), (c(32.75), 1), (c(34.1), 1), (c(34.45), 2)), 0.0, dura=.08)}
    leja = claves((ent_mil + .56, 0), (sal_mil - .12, 1))
    esc["mil"] = Mil(s("fo"), lambda t: math.exp(-math.log(25) * float(leja(t))))
    HU = [(-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, -1), (-1, 1), (1, 1), (0, -2), (-1, -2), (1, -2), (0, 2), (-1, 2), (1, 2), (-2, 0), (2, 0), (-2, -1), (2, -1), (-2, 1), (2, 1)]
    resp = {h: sal_mu + .5 + .16 * i for i, h in enumerate(HU)}
    apaga = claves((q("humano", 54.84) - .3, 1), (q("humano", 54.84) + .1, .34))
    muro = esc["muro"] = Muro({h: [(-9, s(f"w{i % 8}a")), (resp[h], s(f"w{i % 8}b"))] for i, h in enumerate(HU)}, luz=lambda h, t: float(apaga(t)), sube=40)

    def corte(t, *no):
        """Lo que haya dibujado la línea antes del corte `t` se va con él."""
        x = [f for f in g.L if f.b <= t + .02]
        x = [f for f in x if not f.borra]
        if x:
            max(x, key=lambda f: f.b).borra = (t - .02, .02)

    # ── 1 · el arranque: el recuadro, los dos logos en fila y el menú que sale del de WhatsApp ──
    def icono(n, cual, donde, x, y, w, a, b, entra=.001, flota=None, cierre=.004):
        p = TA.quieto(g.portal(n, donde, cual, (x, y, w, w * 16 / 9), [("entrar", 900, .5)], lambda p: M.redondeado(x, y, w, w, w * .22), abre=(a, a + entra), cierra=(b, b + cierre), **({"flota": flota} if flota else {})))
        return T.tiembla(T.marco(x - 8, y - 8, w + 16, w + 16, w * .24, 1, 5, "derecha", int(y), 2.0), 1.2, 80, 3)
    LW = 148
    lx, ly = {1: (674, 536), 2: (674, 536), 3: (674, 536)}[g.aspecto]
    if OP:
        gancho_nuevo(g, OP, abre, k1)
    else:
        c0 = g.arranque_reel(abre, caja=(500, 820), aire=60, vuelta=.62, luego=k1 - .5)
        c0.cierra = (k1 - .01, k1)
        g.L[0].p, g.L[1].p = (enmarca(c0, 1, i, 3.4, 17, 6, 17, 44, "derecha", MARCO_REEL) for i in (1, 2))
    for d_, a, b in (("negro", -2, abre + .46), ("prota", abre + .46, k1 - .005))[(2 if (g.hook, OP) == (3, 1) else 1) if OP else 0:]:
        aw = icono("wa-" + d_, "wa", d_, lx, ly, LW, a, b)
        ac = icono("cl-" + d_, "cl", d_, lx + LW + 20, ly, LW, a, b)
    lineas = {1: [("UN CLIENTE", 252, 88), ("QUISO COMPRAR", 356, 84), ("Y MI BOT", 1370, 84), ("NO LE DEJÓ", 1470, 112)],
              2: [("MI BOT DE WHATSAPP", 252, 84), ("CONTESTABA A TODOS", 352, 84), ("Y NO VENDÍA", 1370, 84), ("NADA", 1470, 112)],
              3: [("PENSABA QUE TENÍA", 276, 80), ("UN BOT DE WHATSAPP", 372, 84), ("TENÍA", 1370, 84), ("UN MENÚ", 1470, 112)],
              4: [("A ESTE BOT SE LE", 252, 84), ("OLVIDÓ UNA COSA", 352, 84), ("Y SALIÓ", 1370, 84), ("CARO", 1470, 112)],
              5: [("MI TIENDA CIERRA", 252, 84), ("A LAS 8 Y SIGUE", 352, 84), ("VENDIENDO POR", 1370, 78), ("WHATSAPP", 1466, 100)]}[g.hook]
    if not OP:
        g.titular(lineas, -1, dur=.001, quita=(k1 - .005, .004), esp="pantalla")
    q1 = k1 - .006
    if g.hook == 1 and not OP:
        me = hk("menú") - .06
        a_l = T.curva([(1004, 300), (1008, 420), tuple(aw[0])])
        g.raya(T.tiembla(T.marco(lx - 14, ly - 14, 2 * LW + 48, LW + 28, 46, 1, 5, "derecha", 7, 2.0), 1.2, 80, 3), hk("WhatsApp") + .5, me - .02, "en:prota", con=.05, g=9)
        TA.abre("menu", "menu", (150, 372, 900, 1000), 580, 744, 306, me, q1 - .001, pico=0, r=30, forma="caja", dura=.42)
        sub = T.subrayado(120, 1606, 700, True) * [-1, 1] + [940, 0]
        g.raya(T.une(T.curva([(1004, 760), (1008, 1100), (1000, 1420), (960, 1590), tuple(sub[0])]), sub), hk("perdiendo") - .1, hk("clientes") + .16, "en:prota", con=.06, g=10)
    # los otros arranques: cada uno enseña lo suyo debajo de los logos
    HX, HY, HW = 580, 744, 306
    if g.hook > 1 and not OP:
        g.raya(T.tiembla(T.marco(lx - 14, ly - 14, 2 * LW + 48, LW + 28, 46, 1, 5, "derecha", 7, 2.0), 1.2, 80, 3), 1.02, 1.36, "en:prota", con=.05, g=9)

    def seis(a, hasta):
        """Las seis etiquetas, de dos en dos filas."""
        for i in range(6):
            x, y = HX + 52 + 100 * (2 - i % 3 if XB != 67 else i % 3), HY + 6 + 164 * (i // 3)
            g.pinta([T.tiembla(np.array([(x, y), (x + 42, y + 32), (x + 42, y + 136), (x - 42, y + 136), (x - 42, y + 32), (x, y)], float), 1.2, 80, i), *T.escribe(str(i + 1), x, y + 48, 62, semilla=i + 1)[0]], a + .1 * i, .2, "en:prota", (hasta, .004), 9)
    if g.hook == 2:
        t2 = hk("tienda") - .32
        if not OP:
            seis(hk("6") - .04, t2)
        TA.abre("ropa2", "fo", (200, 30, 680, 1000), HX, HY - 20, HW, hk("tienda") - .3, q1 - .001, r=26, forma="caja", dura=.4)
    if g.hook == 3 and not OP:
        b = hk("bot") - .04
        TA.abre("menu", "menu", (150, 372, 900, 1000), HX, HY, HW, hk("tienda") - .06, q1 - .001, r=30, forma="caja", dura=.42)
        g.raya(T.rayajo(HX + 10, HY + 30, HW - 20, 250, 7, 6), b, b + .3, "en:prota", con=.1, g=14)
    if g.hook == 4:
        TA.abre("cochat", "cochat", (24, 372, 1032, 810), HX - 20, HY + 6, HW + 20, hk("chatbot", 2) - .1, hk("Le") - .02, r=28, forma="caja", dura=.42)
        pass
        g.pinta(D.pon("coche", HX + 150, HY + 120, 112), hk("coche") - .1, .3, "en:prota", (hk("chatbot", 2) - .12, .004), 9)
        g.pinta(T.escribe("1 €", HX + 150, HY + 170, 120, semilla=3)[0], hk("euro") - .2, .24, "en:prota", (hk("chatbot", 2) - .12, .004), 13)
        g.raya(T.rayajo(HX + 60, HY + 162, HW - 90, 84, 5, 6), hk("coche", 2) - .1, hk("coche", 2) + .3, "en:prota", con=.1, g=13, borra=(hk("Le") - .06, .04))
        seis(hk("seis") - .06, q1)
    if g.hook == 5:
        n5 = hk("gracias") - .06
        if not OP:
            g.pinta(D.pon("tienda", HX + 150, HY + 196, 196), hk("tienda") - .1, .4, "en:prota", (n5, .004), 9)
            g.pinta(T.escribe("2", HX + 150, HY + 226, 104, semilla=2)[0], hk("dos") - .04, .16, "en:prota", (hk("10") - .06, .004), 13)
        if not OP:
            g.pinta(T.escribe("10", HX + 150, HY + 226, 104, semilla=5)[0], hk("10") - .04, .2, "en:prota", (n5, .004), 13)
        TA.abre("okchat", "okchat", (24, 372, 1032, 810), HX - 10, HY, HW + 10, n5 + .04, q1 - .001, r=28, forma="caja", dura=.4)
        if OP == 2:
            g.L[-1].nuevo = True  # si no, venía desde arriba y tachaba los logos
    corte(k1)

    # ── 2 · llega un WhatsApp: el aviso, y por él se entra al chat ──
    CAB = (0, 140, 1080, 206)
    AX, AY, AW = 70, 270, 940
    cae = lambda t: (0.0, -420 * (1 - suave((t - k1 - .02) / .22)) ** 2)
    R, qq, bo, pt = TA.marco(CAB, AX, AY, AW, forma="caja", r=56)
    av = TA.quieto(g.portal("aviso", "prota", "webs", R, [("entrar", 900, .5)], qq, abre=(k1, k1 + .001), cierra=(ent_av + .62, ent_av + .625), flota=cae))
    # se entra por la inicial de Carla: el aviso no crece, y su cara queda libre hasta que sale de plano
    OX, OY, OR = getattr(g, "cruza", lambda x: x)(174), 359, 62
    av = g.portal("inicial", "prota", "webs", (OX - OR, OY - OR * 16 / 9, 2 * OR, OR * 32 / 9), [("entrar", ent_av, .62)], lambda p: M.redondeado(OX - OR, OY - OR - OR * 7 / 9 * p, 2 * OR, 2 * OR * (1 + 7 / 9 * p), OR * (1 - p) + .5), abre=(ent_av + .04, ent_av + .14), cierra=(sal_app - .02, sal_app - .01))
    g.raya(bo, k1 + .16, ent_av + .1, "fuera:inicial", con=.02, nuevo=True, g=10, borra=(ent_av + .34, .1))
    bx, by, bw, bh = cj["k2"][0]
    g.raya(T.marco(bx + 6, by + 6, bw - 12, 658, 40, 1, 4, "arriba-izq", 11, 2.4), q("este", 4.2) - .02, q("azul", 4.78) + .02, "en:webs", con=.1, g=12)
    ltx = bx + bw + 118
    g.raya(aro(ltx, by + 360, 96, 96, 15, 1.2), q("talla", 5.16) - .06, q("talla", 5.16) + .2, "en:webs", con=.1, g=11, queda=(sal_app + .1, .1))
    g.pinta(T.escribe("M", ltx, by + 310, 100, semilla=3)[0], q("talla", 5.16) + .06, .16, "en:webs", (sal_app + .1, .1), 12)

    # ── 3 · la app se encoge a un móvil a su lado: el bot tonto y sus números ──
    TEL = (0, 60, W, 1560)
    f3 = toma(3) - .006
    MX, MY, MW = 664, 350, 352
    p_, bo, pt = TA.crece("movil", "webs", TEL, MX, MY, MW, sal_app, forma="caja", r=48, cierra=(f3 - .002, f3), queda=(f3, .004))
    # su altavoz, y las dos teclas
    g.pinta([D.L((MX + 130, MY + 22), (MX + 222, MY + 22))], sal_app + .56, .1, "en:prota", (f3, .004), 10)
    ka = alt("teclas", 2)
    for n, pal, seg, sem in (("1", "1", 7.26, 14), ("2", "2", 8.82, 16)):
        bx, by, bw, bh = cj["b2"][2 * int(n) - 1]
        ln = {"1": "escribe 1", "2": "escribe 2"}[n]
        x_ = bx + bw / 2
        g.raya(so(p_, senala(ka, *pt(x_, by + bh / 2), 36, 38, sem)), q(pal, seg) - .14, q(pal, seg) + .18, "en:prota", con=.16, g=9)

    corte(f3)

    # ── 4 · se va a otra tienda: la cámara se aleja, él en el escaparate, y ella cruza a la de al lado ──
    f4 = ent_calle + .6
    SU = 1190
    VX, VY, VW, VH = 96, 640, 400, 500
    RV = (VX, VY - 120, VW, VW * 16 / 9)
    es = g.portal("esca", "hondo", "prota", RV, [("salir", sal_calle, .64), ("entrar", ent_calle, .6)], lambda p: M.redondeado(VX + (RV[0] - VX) * p, VY + (RV[1] - VY) * p, VW, VH + (RV[3] - VH) * p, 10), pega=g.mundo.e["calle"], cierra=(f4 + .02, f4 + .03))
    g.raya(TA.orla(es), sal_calle + .02, sal_calle + .5, "fuera:esca", con=.02, nuevo=True, g=11, queda=(f4, .004))

    def tienda(x, w):
        t_ = T.une([(x - 30, 600), (x + 20, 480), (x + w - 20, 480), (x + w + 30, 600)], *[D.arco(x + w + 30 - (w + 60) / 5 * (i + .5), 600, (w + 60) / 10, 38, a=0, b=180) for i in range(5)])
        return [T.tiembla(t_, 1.6, 90, 6), D.L((x - 10, 640), (x - 10, SU)), D.L((x + w + 10, 640), (x + w + 10, SU))]
    g.pinta(tienda(96, 400), sal_calle + .1, .3, "calle", (f4, .004), 9)
    to = tienda(604, 380)[0]
    to = np.roll(to, -int(np.argmax(to[:, 0] + to[:, 1])), 0)
    g.raya(T.une([(40, SU)], [(560, SU + 2), (994, SU), (994, 640)], to), sal_calle + .5, q("otra", 9.94) + .02, "calle", con=.1, g=11, queda=(f4, .004))
    ka = alt("vecina", 2)
    puerta_ = [D.L((640, SU), (640, 700), (800, 700), (800, SU)), D.arco(778, 950, 9)]
    dentro_ = [[*puerta_, *D.pon("vestido", 890, 1040, 270)], [*puerta_, *D.pon("camiseta", 892, 880, 160), *D.pon("vestido", 892, SU - 30, 210)], [D.L((640, 760), (954, 760), (954, 1010), (640, 1010), (640, 760)), *D.pon("camiseta", 722, 960, 150), *D.pon("vestido", 874, 990, 200)]][ka]
    g.pinta([*tienda(604, 380)[1:], *dentro_], q("otra", 9.94) - .1, .26, "calle", (f4, .004), 9)
    anda = claves((sal_calle + .5, 0), (q("tienda", 10.06) + .16, 1))
    cc = [D.arco(0, 0, 62)] + T.escribe("C", 0, -38, 76, semilla=4)[0]
    g.pinta(cc, sal_calle + .2, .14, "calle", (f4, .004), 11, mov=lambda t: M.afin(1, 440 + 280 * float(anda(t)), SU - 84 - 90 * abs(math.sin(math.pi * 2 * float(anda(t))))))
    corte(f4)

    # ── 5 · le conectas una IA: la tarjeta de Claude entra en la ranura del móvil ──
    f5 = c(15.2)
    NY = 520
    mete = claves((ranura - .04, 0), (ranura + .3, 1))
    a5 = toma(4) + .12
    CW = 176
    cx_ = MX + MW / 2 - CW / 2
    icono("cl-tarj", "cl", "prota", cx_, 262, CW, a5 + .14, ranura + .28, .16, flota=lambda t: (0.0, 262 * float(mete(t)) ** 1.4), cierre=.08)
    R, qq, bo, pt = TA.marco((0, 100, W, 1060), MX, NY, MW, forma="caja", r=48)
    m2 = g.portal("movil2", "prota", "webs", R, [("entrar", ent_ia, .62), ("salir", sal_ia, .6)], qq, abre=(a5, a5 + .18), cierra=(f5 - .002, f5))
    g.raya(TA.orla(m2), a5, a5 + .4, "fuera:movil2", con=.02, nuevo=True, g=9)
    g.pinta([TA.orla(m2)], a5 + .39, .004, "fuera:movil2", (f5, .004), 9, crece=.4)
    ry = NY - 14
    g.raya(D.L((MX + 60, ry), (MX + 292, ry)), q("bot", 11.7) - .1, q("bot", 11.7) + .1, "fuera:movil2", con=.1, g=13)
    ka = alt("enchufe", 2)
    if ka == 1:
        g.pinta([D.arco(MX + 176, NY - 6, r_, a=215, b=325) for r_ in (52, 92, 132)], ranura + .3, .18, "fuera:movil2", (ent_ia + .3, .1), 10)
    elif ka == 2:
        g.pinta([*D.pon("rayo", MX + 40, NY - 26, 92), *D.pon("rayo", MX + 312, NY - 26, 92)], ranura + .3, .16, "fuera:movil2", (ent_ia + .3, .1), 10)
    else:
        g.pinta([D.L((MX + 176 + 214 * math.cos(a), NY + 250 * math.sin(a) * .5 - 20), (MX + 176 + 256 * math.cos(a), NY + 300 * math.sin(a) * .5 - 40)) for a in np.radians([-150, -125, -55, -30])], ranura + .3, .12, "fuera:movil2", (ent_ia + .3, .1), 10)
    TA.etiqueta(1, "IA", ranura - .1, q("IA", 12.22), f5, "fuera:movil2", yc=330, h=104)
    b0, b1 = cj["i3"]
    ka = alt("entiende", 2)
    ent_ = [lambda: subraya(b0[0] + 50, b0[1] + b0[3] - 26, b0[2] - 100, 18), lambda: T.marco(b0[0] + 8, b0[1] + 8, b0[2] - 16, b0[3] - 16, 50, 1, 5, "derecha", 18, 2.2),
            lambda: T.une(T.tiembla(D.L((b0[0] + 90, b0[1] + 14), (b0[0] + 14, b0[1] + 14), (b0[0] + 14, b0[1] + b0[3] - 14), (b0[0] + 90, b0[1] + b0[3] - 14)), 1.6, 80, 18), T.tiembla(D.L((b0[0] + b0[2] - 90, b0[1] + b0[3] - 14), (b0[0] + b0[2] - 14, b0[1] + b0[3] - 14), (b0[0] + b0[2] - 14, b0[1] + 14), (b0[0] + b0[2] - 90, b0[1] + 14)), 1.6, 80, 19))][ka]()
    g.raya(ent_, q("lenguaje", 13.1) - .1, q("humano", 13.38) + .2, "dentro:movil2", con=.1, g=12)
    g.raya(T.marco(b1[0], b1[1], b1[2], b1[3], 56, 1, 6, "derecha", 19, 2.2), q("responda", 14.06) + .1, sal_ia + .04, "dentro:movil2", con=.12, g=12, hasta=sal_ia + .2)
    corte(f5)

    # ── 6 · se inventa el precio: la prenda y una cifra que cambia sola ──
    f6 = baja1 + .6
    P6 = (0, 0, 1080, 380)
    p6, bo, pt = TA.abre("precio", "prec", P6, XB, 1372, 829, q("preguntan", 15.56) - .1, f6, forma="caja", r=30, dura=.42, con=.02)
    g.raya(so(p6, subraya(*pt(505, 128), 175, 21)), q("precio", 16.16) - .06, q("precio", 16.16) + .2, "en:prota", con=.1, g=9)
    x_, y_ = pt(770, 240)
    tacha = [T.rayajo(x_ - 215, y_ - 84, 430, 170, 7, 6), aspa(x_, y_, 210, 78, 6), T.une(aro(x_, y_, 226, 88, 6, 1.1), T.tiembla(np.array([(x_ + 170, y_ - 66), (x_ - 180, y_ + 66)], float), 1.6, 70, 7))][alt("inventa", 2)]
    tacha = so(p6, tacha)
    g.raya(tacha, pre[4] + .08, baja1 - .02, "en:prota", con=.08, g=13, queda=(f6, .004))
    ini = np.asarray(tacha)[-1]

    # ── 7 · la cámara cae a la página del catálogo ──
    xl = 1040
    if hasattr(g, "alt"):
        import varia
        xl -= 26 * (varia.LETRA in "CD")  # las suyas se quedan paradas medio segundo en el filo
    linea = T.tiembla(T.curva([(ini[0], ini[1] - H), (900, -200), (xl, 60), (xl + 6, 420), (xl + 4, 640 + 260 * (xl < 1040))]), 3, 120, 31)
    g.pasos.append(Paso("baja", "prota", "webs", baja1, .6))
    g.raya(linea, baja1 - .02, baja1 + .48, "en:webs", con=.02, ritmo=ritmo_y(linea), recoge=.4)
    filas = [cj["cat0"][i] for i in range(3)]
    ka = alt("catalogo", 2)
    fila_ = lambda i, bx, by, bw, bh: [lambda: T.marco(bx, by, bw, bh, 48, 1, 3, "derecha", 11 + i, 1.8), lambda: subraya(bx + 20, by + bh - 6, bw - 40, 11 + i), lambda: T.tiembla(D.L((bx + 120, by), (bx, by), (bx, by + bh), (bx + 120, by + bh)), 1.8, 80, 11 + i)][ka]()
    g.raya(T.une(*[fila_(i, *f_) for i, f_ in enumerate(filas)]), q("cargas", 18.78) - .1, q("catálogo", 19.88) + .3, "en:webs", con=.1, g=11, hasta=q("precios", 20.54) - .16)
    n2 = cj["cat2"]
    pr, st = [n2[3 * i + 2] for i in range(3)], [n2[3 * i + 1] for i in range(3)]
    ka, kb_ = alt("precios", 2), alt("stock", 2)
    ap = [senala(ka, b[0] + b[2] / 2, b[1] + b[3] / 2, b[2] / 2 + 24, 56, 23 + i, 1.1) for i, b in enumerate(pr)]
    g.raya(ap[0], q("precios", 20.54) - .08, q("precios", 20.54) + .14, "en:webs", con=.08, g=11, hasta=q("stock", 21.06) - .06)
    g.pinta(ap[1:], q("precios", 20.54) + .1, .26, "en:webs", (q("stock", 21.06) - .06, .1), 11)
    ae = [senala(kb_, b[0] + b[2] / 2, b[1] + b[3] / 2, b[2] / 2 + 24, 48, 33 + i, 1.1) for i, b in enumerate(st)]
    g.raya(ae[0], q("stock", 21.06) - .06, q("stock", 21.06) + .12, "en:webs", con=.08, g=11, hasta=sal_cat + .04)
    g.pinta(ae[1:], q("stock", 21.06) + .06, .2, "en:webs", (sal_cat, .08), 11)

    # ── 8 · y reglas: le piden rebaja, y contesta con el precio del catálogo ──
    f8 = toma(8) - .006
    CAT = (40, 376, 1000, 860)
    p8, bo, pc = TA.crece("cata", "webs", CAT, 664, 430, 352, sal_cat, forma="caja", r=30, cierra=(f8 - .002, f8), queda=(f8, .004))
    p9, bo8, pr8 = TA.abre("regla", "regla", (24, 376, 1032, 296), XB, 1372, 829, q("reglas", 21.9) + .34, f8, pico=0, r=30, forma="caja", dura=.4, con=.1)
    b = cj["cat3"][0]
    ka = alt("rebaja", 2)
    g.raya(so(p8, senala(ka, *pc(b[0] + b[2] / 2, b[1] + b[3] / 2), 86, 40, 41)), c(23.0), c(23.3), "en:prota", con=.1, g=9, queda=(f8, .004))
    ra = cj["r1"][1]
    x9, y9 = pr8(ra[0] + 345, ra[1] + ra[3] / 2)
    if XB != 67:  # con espejo, la burbuja se lee del derecho: su precio cae al otro lado de la ventana
        x9 = 2 * XB + 829 - x9
    g.raya(T.une(T.tiembla(T.curva([(1010, 560), (1036, 760), (1030, 1200), (960, 1420), (x9 + 70, y9 - 20)]), 1.6, 90, 42), senala(ka, x9, y9, 66, 34, 43)), c(23.34), c(23.9), "en:prota", con=.06, g=10, queda=(f8, .004))
    corte(f8)

    # ── 9 · su segundo cerebro: el catálogo, dentro de uno ──
    f9 = toma(9) - .006
    BX, BY = 836, 620
    an_ = np.radians(np.linspace(0, 360, 145))
    lob = lambda k: 1 + .055 * np.abs(np.sin(4.5 * an_)) * k
    cer = np.column_stack([BX + 182 * np.cos(an_) * lob(1.6), BY + 232 * np.sin(an_) * lob(1.6)])
    cer = np.roll(cer[:-1], -29, 0)
    cer = np.vstack([cer, cer[:1]])
    ka = alt("cerebro", 2)
    if ka == 1:  # un pensamiento
        cer = np.column_stack([BX + 176 * np.cos(an_) * (1 + .16 * np.abs(np.sin(3.5 * an_))), BY + 214 * np.sin(an_) * (1 + .16 * np.abs(np.sin(3.5 * an_)))])
    if ka == 2:  # una bombilla
        u_ = np.radians(np.linspace(118, 422, 120))
        cer = np.vstack([np.column_stack([BX + 186 * np.cos(u_), BY - 50 + 196 * np.sin(u_)]), [(BX + 66, BY + 206), (BX - 66, BY + 206)]])
        cer = T.remuestrea(np.vstack([cer, cer[:1]]), 8)
    if ka:
        cer = np.roll(cer[:-1], -int(np.argmax(cer[:-1, 1])), 0)
        cer = np.vstack([cer, cer[:1]])
    kb = .322
    TA.quieto(g.portal("cere", "prota", "webs", (BX - 196 - 40 * kb, BY - 178 - 376 * kb, W * kb, H * kb), [("entrar", 900, .5)], lambda p: cer, abre=(toma(8) + .01, toma(8) + .2), cierra=(f9 - .002, f9)))
    if ka == 1:
        g.pinta([D.arco(BX - 118, BY + 274, 26), D.arco(BX - 168, BY + 326, 15)], toma(8) + .5, .2, "en:prota", (f9, .004), 10)
    elif ka == 2:
        g.pinta([D.L((BX - 66, BY + 234), (BX + 66, BY + 234)), D.L((BX - 50, BY + 262), (BX + 50, BY + 262))] + [D.L((BX + 214 * math.cos(a), BY - 50 + 224 * math.sin(a)), (BX + 250 * math.cos(a), BY - 50 + 262 * math.sin(a))) for a in np.radians([-88, -60])], toma(8) + .5, .3, "en:prota", (f9, .004), 10)
    else:
        g.pinta([T.curva(p) for p in ([(BX + 6, BY - 236), (BX - 12, BY - 206), (BX + 8, BY - 180), (BX - 4, BY - 150)], [(BX - 170, BY - 96), (BX - 132, BY - 112), (BX - 120, BY - 150)], [(BX + 172, BY - 90), (BX + 134, BY - 108), (BX + 118, BY - 150)],
                                      [(BX - 150, BY + 128), (BX - 104, BY + 122), (BX - 78, BY + 160)], [(BX + 156, BY + 118), (BX + 112, BY + 126), (BX + 84, BY + 168), (BX + 40, BY + 160)])], toma(8) + .5, .3, "en:prota", (f9, .004), 10)
    g.raya(T.tiembla(cer, 1.6, 90, 44) if ka else T.une(T.tiembla(cer, 1.6, 90, 44), T.curva([tuple(cer[-1]), (BX + 70, BY + 300), (BX + 44, BY + 352)])), toma(8) + .04, q("cerebro", 25.54) + .1, "en:prota", con=.02, nuevo=True, g=11, queda=(f9, .004))
    TA.etiqueta(2, "CEREBRO", toma(8) + .02, q("segundo", 25.22) - .1, f9)
    corte(f9)

    # ── 10 · la clienta no sabe el nombre, y manda una foto ──
    z10 = q("Y", 28.42)
    p10, bo, pt = TA.abre("nosabe", "otra", (24, 376, 860, 296), XB, 1372, 829, toma(9) + .06, z10 - .01, dura=.44, con=.02, base=.09, pico=30)
    b = cj["e1"][0]
    g.raya(so(p10, subraya(*pt(b[0] + 40, b[1] + b[3] - 24), 600, 26)), q("nombre", 27.56) - .1, q("vestido", 28.02) + .1, "en:prota", con=.06, g=10)
    corte(z10)
    fb = cj["e3"][0]
    _, bo, pt = TA.abre("manda", "otra", (24, 376, 880, 1120), 664, 360, 352, z10 + .06, ent_fo + .64, dura=.4, con=.02, esp="fuera:foto")
    # la foto se abre a toda la pantalla, y luego es uno de los dos cristales de sus gafas
    x_, y_ = pt(fb[0] + 22, fb[1] + 22)
    w_ = 800 * 352 / 880
    h_ = 1060 * 352 / 880
    RF = (x_, y_ + h_ / 2 - w_ * 8 / 9, w_, w_ * 16 / 9)
    g.portal("foto", "prota", "fo", RF, [("entrar", ent_fo, .6)], lambda p, y_=y_: M.redondeado(RF[0], y_ + (RF[1] - y_) * p, w_, h_ + (RF[3] - h_) * p, 16 * (1 - p) + 1), abre=(ent_fo - .05, ent_fo - .02), cierra=(sal_fo - .01, sal_fo - .005))
    g.raya(T.marco(270, 330, 540, 1130, 40, 1, 6, "arriba-izq", 27, 2.6), ent_fo + .5, sal_fo - .1, "en:fo", con=.1, g=13, borra=(sal_fo - .06, .08))

    # ── 11 · darle ojos: unas gafas. En un cristal la foto, y en el otro pasan las prendas de la tienda ──
    f11 = toma(12) - .006
    XG = XB - 67 and 64
    G1, G2, GR = (268 + XG, 1520), (650 + XG, 1520), 140
    wi, ki = GR * W / 1101 * .92, 300 / W

    def cristal(n, dentro, cen, mueve, **k):
        o = D.arco(*cen, GR)
        return g.portal(n, "prota", dentro, (cen[0] - wi / 2, cen[1] - wi * 8 / 9, wi, wi * 16 / 9), mueve, lambda p: o, R0=(cen[0] - 540 * ki, cen[1] - 905 * ki, W * ki, H * ki), vivo=1, tarda=1.5, **k)
    cristal("cr1", "fo", G1, [("salir", sal_fo, .6)], cierra=(f11 - .002, f11))
    cristal("cr2", "ropa", G2, [("entrar", 900, .6)], abre=(q("ojos", 30.68) + .3, q("ojos", 30.68) + .5), cierra=(f11 - .002, f11))
    gaf = T.une(D.arco(*G1, GR + 6, a=0, b=360), T.curva([(G1[0] + GR + 6, G1[1]), (G1[0] + 191, G1[1] - 46), (G2[0] - GR - 6, G2[1])]), D.arco(*G2, GR + 6, a=180, b=540))
    q11 = (f11, .004)
    g.raya(T.tiembla(gaf, 1.4, 90, 9), c(30.7), c(31.14), "fuera:cr2", con=.02, nuevo=True, g=12, queda=q11)
    g.pinta([T.curva([(G1[0] - GR - 4, G1[1] - 20), (84 + XG, 1468), (64 + XG, 1430)]), T.curva([(G2[0] + GR + 4, G2[1] - 20), (836 + XG, 1462), (892 + XG, 1420)])], c(31.1), .14, "fuera:cr2", q11, 12)
    TA.etiqueta(3, "OJOS", c(31.3), c(31.4), f11, "fuera:cr2", h=58, detras=False)
    k_ = 300 / W * 1190 / 190 * 1.0
    ve = D.pon("vestido", 0, 0, 100)
    # lo que compara: de un cristal al otro
    salta = lambda a, b, y0: T.tiembla(T.curva([a, ((a[0] + b[0]) / 2, y0), b]), 1.6, 90, 28)
    ka = alt("compara", 2)
    c1_, c2_ = [(aro(G1[0], G1[1] - 4, 74, 104, 51, 1.1), aro(G2[0], G2[1] - 4, 78, 104, 52, 1.1)), (T.marco(G1[0] - 76, G1[1] - 104, 152, 206, 20, 1, 4, "derecha", 51, 1.8), T.marco(G2[0] - 80, G2[1] - 104, 160, 206, 20, 1, 4, "arriba-izq", 52, 1.8)), (subraya(G1[0] - 70, G1[1] + 96, 140, 51), subraya(G2[0] - 70, G2[1] + 96, 140, 52))][ka]
    g.raya(T.une(c1_, salta((G1[0] + 60, G1[1] - 66), (G2[0] - 60, G2[1] - 66), 1386), c2_), q("compare", 32.16) - .02, q("clienta", 33.14) + .06, "fuera:cr2", con=.02, nuevo=True, g=10)
    g.raya(aro(G2[0], G2[1], GR + 24, GR + 24, 33, 2.0), c(34.36), c(34.8), "fuera:cr2", con=.08, g=13, queda=q11)
    corte(f11)

    # ── 12 · le contesta: el chat a su lado, y por él se entra; queda en stock, y el enlace de pago ──
    co = TA.crece("contesta", "webs", (0, 100, 1080, 1060), 664, 480, 352, ent_chat, sale=False, forma="caja", r=30, abre=(toma(12) + .04, toma(12) + .22), cierra=(sal_tiq - .02, sal_tiq - .01))[0]
    R, _, bo, pt = TA.marco((0, 100, 1080, 1060), 664, 480, 352, forma="caja", r=30)
    orla_co = TA.orla(co)
    if hasattr(g, "alt"):
        import varia
        if varia.LETRA in ("B", "D"):  # a pantalla llena, el borde del chat no se queda en el filo: sale con la propia entrada
            def orla_co(t, f=TA.orla(co)):
                q = f(t)
                m = (q.min(0) + q.max(0)) / 2
                return m + (q - m) * (1 + .12 * max(0, co.p(t) - .6) / .4)
    g.raya(orla_co, toma(12) + .04, toma(12) + .44, "fuera:contesta", con=.02, nuevo=True, g=9, hasta=ent_chat + .1)
    g.pinta([orla_co], toma(12) + .43, .004, "fuera:contesta", (ent_chat + .2, .1), 9, crece=.4)
    b = cj["s1"][1]
    g.raya(senala(alt("quedan", 2), b[0] + b[2] / 2, b[1] + b[3] / 2, 70, 76, 53, 1.3), q("stock", 37.48) - .1, q("stock", 37.48) + .2, "en:webs", con=.1, g=12)
    b = cj["s2"][3]
    g.raya(T.marco(*b, 28, 2, 8, "derecha", 55, 2.4, 10), q("link", 38.34) - .06, sal_tiq - .06, "en:webs", con=.12, g=12, hasta=sal_tiq + .1)

    # se cobra: el chat se encoge a un tique
    f12 = toma(13) - .006
    TX, TY, TW = 664, 390, 352
    kt = TW / W
    Rt = (TX, TY, TW, TW * 16 / 9)
    HT = 1470 * kt

    def papel(p):
        x, y, w, h = Rt[0], Rt[1], TW, HT + (Rt[3] - HT) * p
        n = 11
        d = 15 * (1 - p)
        bajo = [(x + w - w * i / (2 * n), y + h - (d if i % 2 else 0)) for i in range(2 * n + 1)]
        return np.vstack([[(x, y), (x + w, y)], bajo, [(x, y)]])
    ti = g.portal("tiq", "prota", "webs", Rt, [("salir", sal_tiq, .62)], papel, cierra=(f12 - .002, f12))
    g.raya(lambda t: T.remuestrea(np.asarray(ti.poligono(t), float), 14), sal_tiq + .08, sal_tiq + .56, "fuera:tiq", con=.02, nuevo=True, g=9, queda=(f12, .004))
    TA.etiqueta(4, "COBRO", sal_tiq + .4, sal_tiq + .56, f12, "fuera:tiq")
    corte(f12)

    # ── 13 · al día siguiente: la pantalla bloqueada, y la hora corre ──
    f13 = c(43.64)
    R, qq, bo, pt = TA.marco((0, 200, W, 1010), MX, 420, MW, forma="caja", r=48)
    no = g.portal("noche", "prota", "lock", R, [("entrar", ent_lock, .6), ("salir", sal_lock, .56)], qq, abre=(toma(13) + .02, toma(13) + .2), cierra=(f13 - .002, f13))
    g.raya(TA.orla(no), toma(13) + .04, toma(13) + .44, "fuera:noche", con=.02, nuevo=True, g=9)
    g.pinta([TA.orla(no)], toma(13) + .43, .004, "fuera:noche", (f13, .004), 9, crece=.4)
    TA.etiqueta(5, "SEGUIMIENTO", q("IA", 41.3) - .06, q("que", 41.5) - .02, f13, "fuera:noche")
    b = cj["l7"][0]
    g.raya(T.anillo(540, 580, 440, 210, 2.2, -.6, 56, 3.0), horas[0] - .04, q("siguiente", 42.8) - .06, "dentro:noche", con=.12, g=12)
    g.raya(T.marco(*b, 70, 1, 8, "derecha", 57, 2.4), q("siguiente", 42.8) - .02, sal_lock, "dentro:noche", con=.14, g=12, borra=(sal_lock + .02, .1))
    corte(f13)

    # ── 14 · mil piezas: la foto del vestido se aleja, y son mil ──
    f14 = q("y", 46.44) - .006
    a14 = q("alguien", 43.62) + .06
    _, bo, pt = TA.abre("pide", "olmo", (24, 376, 860, 296), XB, 1372, 829, a14, f14, dura=.4, con=.02, base=.09, pico=30, esp="fuera:mil")
    Rm = (690, 322, 300, 300 * 16 / 9)
    g.portal("mil", "prota", "mil", Rm, [("entrar", ent_mil, .58), ("salir", sal_mil, .3)], abre=(q("escribir", 44.12) - .08, q("escribir", 44.12) + .1), cierra=(f14 - .002, f14), radio=30)
    g.raya(T.marco(*Rm, 34, 1, 5, "derecha", 58, 2.0), q("escribir", 44.12) - .06, ent_mil + .08, "fuera:mil", con=.1, g=9, queda=(f14, .004))
    corte(f14)
    # el bot no debe contestar
    f15 = c(48.2) - .006
    p13, bo, pt = TA.abre("calla", "olmo", (600, 370, 480, 260), 664, 640, 352, q("tu", 46.74) - .06, f15, izq=True, pico=44, dura=.34, con=.02)
    x_, y_ = pt(cj["o1"][0][0] + cj["o1"][0][2] / 2, cj["o1"][0][1] + cj["o1"][0][3] / 2)
    calla_ = [T.une(T.anillo(x_, y_, 124, 124, 1.0, -.8, 41, 1.6, .02), [(x_ + 88, y_ - 88), (x_ - 86, y_ + 88)]), aspa(x_, y_, 116, 92, 41), T.rayajo(x_ - 130, y_ - 66, 260, 132, 6, 41)][alt("calla", 2)]
    g.raya(so(p13, calla_), q("no", 47.04) - .02, q("responder", 47.38) + .1, "en:prota", con=.1, g=14, queda=(f15, .004))
    corte(f15)

    # ── 15 · llama a un humano: él, en la pantalla de la llamada ──
    LLX, LLY, LLW = 250, 420, 580
    RL = (LLX, LLY, LLW, LLW * 16 / 9)
    ll = g.portal("llama", "llam", "prota", RL, [("salir", sal_ll, .62), ("entrar", ent_ll, .5)], radio=56, cierra=(ent_ll + .51, ent_ll + .52))
    g.raya(TA.orla(ll), sal_ll + .04, sal_ll + .5, "fuera:llama", con=.02, nuevo=True, g=11, queda=(ent_ll + .5, .004))
    TA.etiqueta(6, "UN HUMANO", q("a", 48.88) - .16, q("humano", 48.98) - .1, ent_ll + .5, "fuera:llama", yc=314, con=.02, suelto_=True)
    f16 = toma(15) - .006
    PR = (0, 0, W, 1720)
    a16 = c(50.0)
    p14, bo, pt = TA.abre("presu", "presu", PR, 664, 306, 352, a16, f16, forma="caja", r=16, dura=.4, con=.02)
    fx, fy = pt(150, 1530)
    fir = T.tiembla(T.curva([(fx, fy), (fx + 26, fy - 62), (fx + 44, fy - 4), (fx + 70, fy - 44), (fx + 92, fy - 2), (fx + 118, fy - 40), (fx + 146, fy - 6), (fx + 236, fy - 30)]), 1.0, 60, 7)
    ka = alt("presupuesto", 2)
    fir = [fir, visto(fx + 120, fy - 40, 150), derecho(T.une(T.anillo(fx + 120, fy - 50, 78, 74, 1.1, -.7, 8, 1.6), visto(fx + 118, fy - 52, 74)))][ka]
    g.raya(so(p14, fir) if not ka else fir, q("personalizado", 50.4) - .02, q("personalizado", 50.4) + .5, "en:prota", con=.1, g=9, queda=(f16, .004))
    corte(f16)

    # ── 16 · un equipo de agentes: el muro de chats que se contestan solos, con él en el centro ──
    rc = muro.caja(0, 0)
    mu = g.portal("muro", "muro", "prota", rc, [("salir", sal_mu, .66), ("entrar", ent_mu, .6)], cierra=(ent_mu + .62, ent_mu + .63))
    mn = lambda h, k, a_: T.marco(*muro.caja(*h), 28, 1, 6, k, a_, 2.2)
    ce = lambda h: np.array([muro.caja(*h)[0] + 160, muro.caja(*h)[1] + 284])
    g.raya(TA.orla(mu), sal_mu + .02, sal_mu + .5, "fuera:muro", con=.02, nuevo=True, g=11, hasta=c(52.9))
    ka = alt("repetitivo", 2)
    rep = lambda k: [lambda: mn((1, k), "derecha", 71 + k), lambda: visto(*(ce((1, k)) + [0, 20]), 190), lambda: aro(*ce((1, k)), 140, 230, 71 + k, 1.1)][ka]()
    g.raya(rep(-1) if ka == 1 else T.une(*[rep(k) for k in (-1, 0, 1)]), c(52.8), q("repetitivo", 53.68) + .3, "fuera:muro", con=.1, g=11)
    if ka == 1:
        for j_, k in enumerate((0, 1)):
            g.pinta([rep(k)], q("repetitivo", 53.68) + .1 + .22 * j_, .18, "fuera:muro", (q("humano", 54.84) - .3, .1), 11)
    g.raya(T.une(T.marco(*rc, 30, 2, 8, "arriba-izq", 74, 2.6, 12)), q("humano", 54.84) - .3, q("esté", 55.1) + .2, "fuera:muro", con=.02, nuevo=True, g=13, queda=(ent_mu + .5, .004))
    f17 = toma(17) - .006
    _, bo, pt = TA.abre("duda", "duda", (30, 372, 1030, 1000), 664, 500, 352, c(56.16), f17, dura=.34, con=.02)
    b = cj["d1"][1]
    corte(f17)

    # ── 17 · el cierre: las seis piezas colgadas de una barra, y el botón de seguir ──
    ya = 268
    g.raya(T.tiembla(T.curva([(70, ya + 6), (540, ya - 4), (1010, ya + 4)]), 1.6, 90, 75), toma(17) + .06, toma(17) + .44, "en:prota", con=.02, nuevo=True, detras=True, g=12, queda=99)
    ka = alt("colgadas", 2)
    for i in range(6):
        x = 122 + 167 * (5 - i if XB != 67 else i)
        a = [57.52, 57.9, 58.28, 58.6, 58.88, 59.3][i]
        bal = lambda t, x=x, a=a: gira(x, ya, 15 * math.exp(-2.6 * max(0, t - c(a))) * math.sin(9 * max(0, t - c(a))))
        g.pinta([D.L((x, ya), (x, ya + [26, 42, 48][ka])), [T.tiembla(np.array([(x, ya + 26), (x + 52, ya + 62), (x + 52, ya + 172), (x - 52, ya + 172), (x - 52, ya + 62), (x, ya + 26)], float), 1.2, 80, i), D.arco(x, ya + 110, 68), D.caja(x - 56, ya + 48, 112, 128, 14)][ka], *T.escribe(str(i + 1), x, ya + 78, 70, semilla=i + 1)[0]], c(a), .2, "en:prota", 99, 9.5, detras=True, mov=bal)
    sg = cierra + .1
    bx, by, bw = 240, 1420, 494
    g.esc["cierre"] = M.Lisa()  # con el gancho nuevo, «negro» es su lámina: el cierre vuelve a un negro limpio, y en su sitio de siempre
    NEGRO = "cierre" if OP else "negro"
    for d_ in (NEGRO,):
        TA.quieto(g.portal("seg", d_, "seg", (bx, by, bw, bw * 16 / 9), [("entrar", 900, .5)], lambda p: M.redondeado(bx, by, bw, bw * 26 / 108, 40), abre=(sg, sg + .16), cierra=(99, 99.01)))
    g.raya(T.marco(bx - 8, by - 8, bw + 16, bw * 26 / 108 + 16, 46, 1, 5, "derecha", 78, 2.0), q("sígueme", 61.14) - .1, q("sígueme", 61.14) + .2, "pantalla", con=.02, nuevo=True, g=11, queda=99)
    # se cierra como empezó
    corte_ = cuadro_reel(226, 1110)
    final = g.portal("final", NEGRO, "prota", (0, 0, W, H), [("salir", cierra, .52, M.al_reves(curva_recorte))], corte_, radio=44, borroso=True)
    g.raya(enmarca(final, 2, 1, 3.4, 17, 6, 17, 44, "derecha", MARCO_REEL), q("efectiva", 60.5) + .1, cierra + .06, "fuera:final", con=.02, nuevo=True, queda=99)

    v = g.video("negro", escenas=esc, sitios={"prota": (0, 0), "webs": (0, 1), "ropa": (1, 1), "hondo": (0, -1)}, sub_y=.67)
    v.q = q
    v.t = dict(abre=abre, op=OP, k1=k1, ent_av=ent_av, sal_app=sal_app, sal_calle=sal_calle, ent_calle=ent_calle, ranura=ranura, ent_ia=ent_ia, sal_ia=sal_ia, pre=pre, baja1=baja1, sal_cat=sal_cat, ent_fo=ent_fo, sal_fo=sal_fo, ent_chat=ent_chat,
               sal_tiq=sal_tiq, ent_lock=ent_lock, horas=horas, ent_mil=ent_mil, sal_mil=sal_mil, sal_ll=sal_ll, ent_ll=ent_ll, sal_mu=sal_mu, sal_lock=sal_lock, ent_mu=ent_mu, resp=sorted(resp.values()), sg=sg, cierra=cierra, a5=a5, z10=z10, a14=a14, a16=a16)
    return v


def sonido(v):
    """Un sonido distinto en cada viaje de la cámara; las seis etiquetas son una escala que sube. Lo demás, casi callado."""
    g, k = v.g, v.t
    q, c, toma, hk = v.q, g.c, g.toma, g.hk
    nota = lambda n, t: S("pieza", t, tono(.32, *[(392, 440, 494, 587, 659, 784)[n - 1]] * 2, brillo=.18, fuerza=lambda u: np.clip(u / .04, 0, 1) * (1 - u) ** 2), -22)
    llega = lambda t, n=8, velo=1.0: pop(t + .05, n, -21, velo)
    tecla = lambda t, velo=1.0: suelto("click-mechanical-click-1", t, -19, 0, .2, velo)
    L = [
        # la puerta del gancho, 12 dB por debajo de lo suyo (-11): «el bzz que suena está demasiado alto» (27-12)
        suelto("click-mechanical-click-3", k["abre"] - .1, -21, 0, .3, ancla="inicio"), paso(v, {(2, 1): "recoge", (2, 2): "dentro", (3, 1): "sube", (3, 2): "abre", (4, 1): "lado", (4, 2): "baja", (1, 1): "fuera", (1, 2): "sube", (5, 1): "puerta", (5, 2): "dentro"}.get((g.hook, k["op"]), "abre"), k["abre"], k["abre"] + (.52 if k["op"] else .46), -23 if (g.hook, k["op"]) == (5, 1) else None),
        *{(3, 1): lambda: [*[pop(t + .04, 5, -19, .9 + .08 * i) for i, t in enumerate((.06, .36, .66, .96))], suelto("foley-error-error-corto", 1.32, -17, 0, .3, .9, ancla="inicio")],
           (2, 1): lambda: [suelto("click-mechanical-click-2", .44, -13, 0, .34, .7), *[pop(.78 + .15 * i, 5, -20, .8 + .09 * i) for i in range(6)]],
           (2, 2): lambda: [*[tic(.1 + .16 * i, -20, .8 + .08 * i) for i in range(6)], suelto("click-mechanical-click-2", k["abre"] - .36, -13, 0, .34, .7)],
           (2, 3): lambda: [*[tecla(.1 + .16 * i, .8 + .07 * i) for i in range(6)], suelto("click-mechanical-click-2", 1.06, -12, 0, .34, .7), *[pop(1.2 + .12 * i, 5, -21, .8 + .1 * i) for i in range(4)]]}.get((g.hook, k["op"]), list)(),
        *{1: lambda: [llega(hk("menú")), raya(hk("perdiendo") + .02, 7, .3)]}.get(g.hook if not k["op"] else 0, lambda: [])(),
        suelto("foley-menu-videogame-ui-sound-3", k["k1"] + .1, -17, 0, .5), paso(v, "dentro", k["ent_av"], k["ent_av"] + .62), raya(q("este", 4.2), 9, .3), pop(q("azul", 4.78), 3, -20, 1.1),
        paso(v, "mecanismo", k["sal_app"], k["sal_app"] + .62), llega(q("ventas", 6.54) - .16, 5), tecla(q("1", 7.26) + .06), llega(q("facturas", 8.06) - .2, 5, 1.1), tecla(q("2", 8.82) + .06, 1.12),
        paso(v, "grave", k["sal_calle"], k["sal_calle"] + .64), suelto("foley-correct-correct-1", q("tienda", 10.06) + .1, -22, 0, .6, ancla="inicio"),
        paso(v, "puerta", k["ent_calle"], k["ent_calle"] + .6), pop(k["a5"] + .1, 2, -21, .9), suelto("click-mechanical-click-2", k["ranura"] + .3, -15, 0, .34, .7), nota(1, q("IA", 12.22) + .16),
        paso(v, "remolino", k["ent_ia"], k["ent_ia"] + .62), llega(q("responda", 14.06) - .02, 8, 1.1), paso(v, "fuera", k["sal_ia"], k["sal_ia"] + .6),
        llega(q("preguntan", 15.56) - .1, 6, .9), *[tecla(t + .02, .9 + .12 * i) for i, t in enumerate(k["pre"][::2])], raya(k["pre"][4] + .1, 12, .16, -17),
        paso(v, "baja", k["baja1"], k["baja1"] + .6), *[tic(q("precios", 20.54) + .13 * i, -20, .9 + .1 * i) for i in (1,)],
        paso(v, "recoge", k["sal_cat"], k["sal_cat"] + .62), llega(q("reglas", 21.9) + .36, 8, .95), raya(c(23.44), 8, .34),
        nota(2, q("cerebro", 25.54) - .04), llega(toma(9) + .28, 8, 1.05), suelto("foley-camera-flash-camera-shutter", q("una", 29.3) - .14, -20, 0, .4),
        paso(v, "sube", k["ent_fo"], k["ent_fo"] + .6), paso(v, "papel", k["sal_fo"], k["sal_fo"] + .66), nota(3, c(31.6)), raya(q("compare", 32.16) + .1, 8, .3), 
        S("percha", c(34.14), soplo(.36, 900, 2600, loma((.5, 1, .2)), ancho=.6, semilla=12), -18), suelto("foley-correct-correct-3", c(34.5), -20, 0, .5),
        paso(v, "hoja-metal", k["ent_chat"], k["ent_chat"] + .62), llega(q("contesta", 35.62) - .06, 8, .9), llega(c(38.0), 5, .95), raya(q("link", 38.34), 8, .3), suelto("foley-computer-phone-iphone-lock", k["sal_tiq"] - .04, -18, 1.3, .4),
        paso(v, "camara", k["sal_tiq"], k["sal_tiq"] + .62), nota(4, k["sal_tiq"] + .6), nota(5, q("que", 41.5)),
        paso(v, "fino", k["ent_lock"], k["ent_lock"] + .6), *[tic(t, -20, .8 + .08 * i) for i, t in enumerate(k["horas"][::3])], suelto("foley-menu-videogame-ui-sound-3", q("siguiente", 42.8), -17, 0, .5, 1.1),
        paso(v, "sube", k["sal_lock"], k["sal_lock"] + .56), llega(k["a14"], 6, .9), paso(v, "dentro", k["ent_mil"], k["ent_mil"] + .58), *[pop(k["ent_mil"] + .7 + .3 * i, 3, -22, .8 + .2 * i) for i in range(2)],
        paso(v, "salto", k["sal_mil"], k["sal_mil"] + .3), llega(q("tu", 46.74), 5, .9), raya(q("no", 47.04) + .04, 10, .24, -17), suelto("foley-error-error-corto", q("responder", 47.38) + .06, -21, 0, .3, .9, ancla="inicio"),
        *[suelto("foley-correct-correct-1", k["sal_ll"] - .1 + d, -20, 0, .4, 1.35, ancla="inicio", tipo="timbre") for d in (0, .2)], paso(v, "mecanismo", k["sal_ll"], k["sal_ll"] + .62), nota(6, q("humano", 48.98) + .1),
        paso(v, "recoge", k["ent_ll"], k["ent_ll"] + .5), suelto("foley-paper-paper-3", k["a16"] + .06, -20, .05, .4),
        paso(v, "grave", k["sal_mu"], k["sal_mu"] + .66), *[pop(t, 5, -23, .85 + .06 * (i % 6)) for i, t in enumerate(k["resp"][:12:4])], paso(v, "remolino", k["ent_mu"], k["ent_mu"] + .6),
        llega(c(56.2), 8, .9), *[tic(c(a) + .06, -20, .9 + .1 * i) for i, a in enumerate((57.52, 58.28, 58.88))],
        llega(k["sg"], 6, 1.0), clic(q("sígueme", 61.14) + .06, -17), paso(v, "cierra", k["cierra"], k["cierra"] + .52),
    ]
    return suena(v, L, k["abre"] + .3, [])
