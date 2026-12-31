"""«Casi abro una tienda que no iba a funcionar», el autor de pie. Los cinco hooks y el cuerpo entero.

EL RECORRIDO. Qué traza la línea y en qué se convierte. Lo que se repite es la tienda de jamón, y las caras de la gente inventada:

  una herramienta     el marco del recuadro -> la tienda -> el estudiante con su birrete -> el logo de la IA
  80.000 estrellas    la estrella, con su cuenta -> la ventana del código
  una red social      él se encoge y es el centro -> la línea va y viene y teje la red -> se llena de caras que comentan -> el paquete
  una tienda          se entra por él -> la tienda -> el jamón -> el torii
  mil japoneses       él se encoge a una ventana -> la multitud -> el niño, la mujer y el abuelo, con sus gustos -> el abuelo saluda inclinándose
  tu tienda           la cámara se va al lado: el escaparate, con todos delante, y por la puerta se entra
  uno dice            la cara -> la etiqueta de 500 € -> el jamón, tachado
  otro dice           la cara -> el corazón -> el jamón -> la cola en la puerta de la tienda
  un informe          cae y es la hoja -> el círculo se reparte: los que sí, los que no, y por qué
  entrar a ellos      por el círculo se vuelve a él -> las caras -> rodea una
  entrevistarlos      él se encoge a una pantalla y enfrente está el cliente -> el micrófono -> los globos
  comenta             el globo del comentario -> el vídeo -> el recuadro se cierra como empezó
"""
import cv2
from guia import *  # noqa: F403
import caras as CA
import dibujos as D
import gancho as G
import motor as M
import trazo as T
import varia as VA

MAL = {}


def arregla(ws):
    for w in ws:
        p = w["p"].strip()
        w["p"] = MAL.get(p, p)
    for i in range(len(ws) - 1, 0, -1):  # «80» y «.000», en una
        if ws[i]["p"].startswith(".") and ws[i]["p"][1:2].isdigit():
            ws[i - 1].update(p=ws[i - 1]["p"] + ws[i]["p"], f=ws[i]["f"])
            del ws[i]
    if ws and ws[0]["p"][:1].islower() and ws[0]["t"] < .1:
        ws[0]["p"] = ws[0]["p"][:1].upper() + ws[0]["p"][1:]
    return ws


def ritmo_y(p):
    """Para una raya que cae con la cámara: su altura sigue la curva del `Paso`, siempre por delante."""
    l, y = T.largos(p), np.maximum.accumulate(p[:, 1])
    return lambda x: float(np.interp(y[0] + (y[-1] - y[0]) * curva_paso(x), y + np.arange(len(y)) * 1e-6, l) / l[-1])


def brota(plano, t0, dura, k0=.3, x=.3, y=.36):
    """Su pantalla entera sale pequeña de un punto (x, y) y crece hasta llenarlo todo: la cabeza va siempre entera. Hasta `t0`, negro."""
    pinta = plano.pinta

    def nuevo(dst, m, t):
        if t >= t0 + dura:
            return pinta(dst, m, t)
        h, w = dst.shape[:2]
        k = k0 + (1 - k0) * (1 - (1 - max(0, (t - t0) / dura)) ** 3)
        s = M.afin(k, x * w * (1 - k), y * h * (1 - k))
        if t >= t0:
            pinta(dst, s @ m, t)
            z = np.zeros((h, w), np.uint8)
            cv2.fillPoly(z, [np.round(M.aplica(s, M.redondeado(0, 0, w, h, .05 * w)) * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)
            z = z[..., None].astype(np.float32) / 255
            dst[:] = (dst * z + np.array((17, 13, 14), np.float32) * (1 - z)).astype(np.uint8)
        else:
            dst[:] = (17, 13, 14)
    plano.pinta = nuevo


def tinta(lam):
    """El color de la opción 3: formas planas debajo de los trazos y de los logos de la lámina, pensadas como se ven. Devuelve `forma(puntos, color, a, b, mov)` y `mv`, que pone un movimiento pensado como se ve a los trazos y a los logos."""
    fs, base, fondo = [], lam.pinta, lam.bgr
    E = np.array([[-1, 0, W], [0, 1, 0], [0, 0, 1.0]]) if RE.ESPEJO else np.eye(3)

    def pinta(dst, m, t):
        f = np.empty_like(dst)
        f[:] = fondo
        for z, c, a, b, mov in fs:
            if a <= t < b:
                p = M.aplica(m @ E @ (mov(t) if mov else np.eye(3)), np.asarray(z(t) if callable(z) else z, float))
                cv2.fillPoly(f, [np.round(p * 16).astype(np.int32)], c(t) if callable(c) else c, cv2.LINE_AA, 4)
        lam.bgr = f
        base(dst, m, t)
        lam.bgr = fondo
    lam.pinta = pinta
    return (lambda z, c, a=-9.0, b=9e9, mov=None: fs.append((z, c, a, b, mov))), (lambda f: lambda t: E @ f(t) @ E)


def gira(cx, cy, a=0.0, k=1.0, dx=0.0, dy=0.0):
    """Girar `a` radianes y crecer `k` alrededor de (cx, cy), y moverse."""
    c, s = k * math.cos(a), k * math.sin(a)
    return M.afin(1, cx + dx, cy + dy) @ np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]]) @ M.afin(1, -cx, -cy)


def fogonazo(g, t):
    """Un golpe de luz tapa el corte de la lámina a él, que sale entero desde el primer fotograma."""
    g.fog.append(M.Fogonazo(M.entre(t), .3))
    g.pasos.append(M.Paso("gancho", "negro", "prota", M.entre(t), 1e-5))
    return "en:negro", (M.entre(t), .001)


# ── los ganchos dibujados a pantalla llena (brief 2): sin emojis, a rotulador y sin parar ──
giro = lambda a=0.0, k=1.0, x=0.0, y=0.0, ky=None: np.array([[k * math.cos(a), -(ky or k) * math.sin(a), x], [k * math.sin(a), (ky or k) * math.cos(a), y], [0, 0, 1.0]])
NARANJA, AMBAR, AZUL, VERDE, ROSA, MORADO, _ = CA.TINTAS  # los rotuladores de las caras
ROJO_R = (60, 60, 235)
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


def caja_(w, h, r=.28):
    c = np.asarray(M.redondeado(-w / 2, -h / 2, w, h, r), float)
    return np.vstack([c, c[:1]])


def hueco_titulo(me, y0=196, y1=690):
    """El título, en su caja limpia: todo lo que cruza pasa por detrás."""
    c = caja_(9.9, (y1 - y0) / 100, .5)
    me.pon([c], 540, (y0 + y1) / 2, 100, g=11, tapa=[c])


PRUEBA = ("PRUEBA TU", "PRODUCTO", "CON IA")


def bloque(g, en, abre, tx):
    g.titular_centro(tx, abre + .5, caja=(236, 650), alto=180, esp=en, quita=.01)
    g.sin_sub = abre + .4


def rayos_(n, r0, r1, giro_=0.0):
    return [D.L((r0 * math.cos(a), r0 * math.sin(a)), (r1 * math.cos(a), r1 * math.sin(a))) for a in [2 * math.pi * i / n + giro_ for i in range(n)]]


def estrella_(n, r0, r1):
    p = [((r1 if i % 2 else r0) * math.cos(math.pi * i / n), (r1 if i % 2 else r0) * math.sin(math.pi * i / n)) for i in range(2 * n)]
    return np.array(p + p[:1], float)


def choque(g, abre, LG):
    """Gancho, 1: la prueba de choque. El producto va lanzado contra el muro de Claude, se aplasta, rebota, y sale aprobado: los tics llenan la pantalla."""
    me, sin = Mesa(g), math.sin
    en, q = G.cae(g, abre, hacia=(0, 1))
    PUM, SI, Y = .46, 1.06, 1640
    tiem = lambda t: 30 * math.exp(-(t - PUM) / .12) * sin(75 * t) if t > PUM else 0.0
    # los tics, que lo van llenando todo por detrás desde el producto
    az = np.random.default_rng(94)
    ps = sorted([(150 * i + 90 + 60 * (j % 2), 90 + 165 * j) for i in range(7) for j in range(12)], key=lambda p: math.hypot(p[0] - 380, p[1] - 1400))
    for n, (x, y) in enumerate(ps):
        t0, v = SI + .1 + .72 * n / len(ps), az.uniform(-.25, .25)
        me.pon([D.L((-.42, -.02), (-.1, .32), (.48, -.4))], x, y, 118, a=t0, dura=.05, g=26, color=VERDE, mov=lambda t, t0=t0, v=v, x=x: giro(v + .12 * sin(8 * t + x), max(.02, bota(t, t0, .2))))
    # la velocidad: rayas que pasan hasta el golpe
    for i in range(9):
        me.pon([D.L((-1.3, 0), (1.3, 0))], 540, 800 + 88 * i, 110, a=-1, b=PUM, g=9, mov=lambda t, i=i: giro(0, 1, 900 - (2600 * (t + .3) + 397 * i) % 1900, 0))
    me.pon([D.L((-8, 0), (8, 0))], 540, Y, 100, g=15, mov=lambda t: giro(0, 1, 0, .4 * tiem(t)))
    # el muro, con Claude
    mu = [(np.array([(-1.15, -9.0), (1.4, -9.0), (1.4, 0), (-1.15, 0), (-1.15, -9.0)]))]
    muro = lambda t: giro(.03 * bota(t, PUM, .16) * (t > PUM), 1, tiem(t), 0)
    me.pon([*mu, *[D.L((-1.15, -k), (1.4, -k)) for k in (1.5, 3, 4.5, 6, 7.5)], *[D.L((x, -k), (x, -k - 1.5)) for k, x in ((0, .2), (1.5, -.4), (1.5, .8), (3, .2), (7.5, .2), (6, -.4), (6, .8))]], 940, Y, 100, g=11, tapa=mu, lleno=mu, tinta=NARANJA, mov=muro)
    me.logo(LG / "logo-claude.png", 940, Y - 525, 224, eje=(940, Y), mov=muro)
    me.pon([D.L((-1.15, -2.6), (-.6, -2.9), (-.75, -3.4), (-.1, -3.7)), D.L((-1.15, -2.2), (-.7, -1.9), (-.5, -1.2), (0, -1.0))], 940, Y, 100, a=PUM, dura=.08, g=13, color=CA.NEGRO, mov=muro)

    def coche(t):
        if t < PUM:
            u = max(0, (t + .1) / (PUM + .1))
            return giro(-.05, 1 + .16 * u, -440 + 670 * u ** 1.7, -8 * abs(sin(26 * t)), ky=1 - .1 * u)
        if t < PUM + .09:  # aplastado, y un instante parado
            return giro(0, .62, 330, 0, ky=1.24)
        u = llega(t, PUM + .09, .42)
        b = bota(t, SI, .24)
        return giro(-.55 * sin(math.pi * u) + .07 * sin(9 * t) * (u == 1), .62 + .38 * min(1, 3 * u) + .3 * b, 330 - 330 * u - 4 * b, -330 * sin(math.pi * u) - 50 * abs(sin(9 * (t - SI))) * (t > SI), ky=1.24 - .24 * min(1, 3 * u) + .3 * b)
    # el producto, en su carrito de pruebas
    X0 = 400
    me.pon("paquete", X0, Y - 74, 440, g=15, lleno=[D.TAPA["paquete"]], tinta=AMBAR, mov=lambda t: M.afin(1, 0, 74) @ coche(t) @ M.afin(1, 0, -74))
    for s in (-1, 1):
        me.pon([D.arco(0, 0, .62), D.arco(0, 0, .2), D.L((-.5, 0), (.5, 0))], X0 + s * 140, Y - 62, 100, g=13, tapa=[D.arco(0, 0, .62)], lleno=[D.arco(0, 0, .62)], tinta=AZUL, mov=lambda t, s=s: M.afin(1, -s * 140, 62) @ coche(t) @ M.afin(1, s * 140, -62) @ giro(18 * min(t, PUM) - 6 * max(0, t - PUM) * (t < SI)))
    # el golpe: el fogonazo dibujado y los cascotes
    me.pon([estrella_(9, 1.5, 3.2)], 760, Y - 300, 100, a=PUM, b=PUM + .3, dura=.001, g=16, tapa=[estrella_(9, 1.5, 3.2)], lleno=[estrella_(9, 1.5, 3.2)], tinta=ROSA, mov=lambda t: giro(.4 * (t - PUM), .5 + 1.1 * llega(t, PUM, .12) - 1.4 * llega(t, PUM + .16, .14)))
    for i in range(12):
        d, v = -2.7 + .19 * i, 900 + 90 * (i * 5 % 7)
        r = caja_(.7, .5, .1)
        me.pon([r], 800, Y - 320, 100, a=PUM, dura=.001, g=9, tapa=[r], lleno=[r], tinta=NARANJA, mov=lambda t, d=d, v=v, i=i: giro(9 * (t - PUM) * (-1) ** i, 1, v * math.cos(d) * (t - PUM), v * sin(d) * (t - PUM) + 1900 * (t - PUM) ** 2))
    # aprobado
    sello = lambda t: giro(-.12 + .05 * sin(9 * t), .3 + .7 * bota(t, SI, .16) + 1.6 * (1 - llega(t, SI, .1)))
    o = D.arco(0, 0, 1.72)
    me.pon([o, D.L((-.85, 0), (-.2, .7), (.95, -.75))], X0 - 30, Y - 300, 100, a=SI, dura=.001, g=30, tapa=[o], lleno=[o], tinta=VERDE, mov=lambda t: M.afin(1, 0, -60 - 50 * abs(sin(9 * (t - SI)))) @ sello(t))
    hueco_titulo(me)
    bloque(g, en, abre, PRUEBA)


def rebobina(g, abre, LG):
    """Gancho, 2: el producto despega y revienta; se rebobina, llega Claude, y esta vez vuela: la cámara sube con él."""
    me, sin = Mesa(g), math.sin
    en, q = G.cae(g, abre, hacia=(0, -1))
    BUM, PARA, VUELVE, OTRA, X0, Y = .32, .7, .8, 1.16, 540, 1660
    tau = lambda t: t if t < PARA else PARA if t < VUELVE else PARA * (1 - llega(t, VUELVE, .3)) if t < OTRA else 0.0
    rot = lambda t: max(0.0, tau(t) - BUM)  # cuánto lleva reventado
    vuela = lambda t: max(0.0, t - OTRA - .16)
    sube = lambda t: -230 * (tau(t) / BUM) ** 1.6 if tau(t) < BUM else -230
    alto = lambda t: 5200 * vuela(t) ** 1.7
    # el cielo: baja cuando el cohete sube de verdad
    az = np.random.default_rng(7)
    for i in range(34):
        x, y, h, c = az.uniform(40, 1040), az.uniform(-3300, 700), az.uniform(50, 120), (AMBAR, ROSA, AZUL, MORADO)[i % 4]
        me.pon("estrella", x, y, h, g=8, lleno=[np.asarray(D.BANCO["estrella"][0], float)], tinta=c, mov=lambda t, i=i: giro(.2 * sin(6 * t + i), 1, 0, alto(t)))
    for i in range(10):
        me.pon([D.L((0, -1.6), (0, 1.6))], 70 + 104 * i, 960, 100, a=OTRA + .3, dura=.001, g=11, mov=lambda t, i=i: giro(0, 1, 0, (3800 * t + 517 * i) % 2300 - 1300))
    me.pon([D.L((-8, 0), (8, 0))], 540, Y + 70, 100, g=15, mov=lambda t: giro(0, 1, 0, alto(t)))
    # las piezas del cohete: cada una sabe por dónde sale volando
    vib = lambda t: 9 * sin(80 * t) * (tau(t) < BUM or t > OTRA)

    def parte(dx, dy, vx, vy, w):
        def f(t):
            e = rot(t)
            return giro(w * e, 1 + .16 * bota(t, OTRA, .2) * (t > OTRA), vx * e + vib(t), sube(t) + (vy * e + 900 * e * e) + dy * .16 * (t > OTRA) - 10 * bota(t, OTRA + .2, .5) * (t > OTRA + .2) + 26 * sin(9 * t) * (t > OTRA + .5))
        return f
    # el fuego
    for k, c in ((1.0, NARANJA), (.6, AMBAR)):
        fu = [T.une(D.C((-1.0, 0), (-1.25, 1.2), (-.4, 2.0), (0, 3.4)), D.C((0, 3.4), (.4, 2.0), (1.25, 1.2), (1.0, 0)))]
        me.pon(fu, X0, Y - 60, 100, g=11, tapa=fu, lleno=fu, tinta=c, mov=lambda t, k=k: parte(0, 0, 0, 0, 0)(t) @ giro(.05 * sin(40 * t), k if tau(t) < BUM and t < VUELVE or t > OTRA + .1 else .01, 0, 0, ky=k * (.35 + .4 * (tau(t) / BUM) + 1.5 * llega(t, OTRA + .1, .3) + .16 * sin(50 * t)) if tau(t) < BUM and t < VUELVE or t > OTRA + .1 else .01))
    for s in (-1, 1):
        al = [D.L((s * 1.35, -2.6), (s * 2.6, -.7), (s * 2.5, .35), (s * 1.3, -.4), (s * 1.35, -2.6))]
        me.pon(al, X0, Y - 60, 100, g=14, tapa=al, lleno=al, tinta=ROSA, mov=parte(0, 0, s * 1250, -300, s * 9))
    for s in (-1, 1):  # el cuerpo, en dos mitades
        cu = T.une(D.C((0, 0), (s * .8, 0), (s * 1.35, -.1)), D.C((s * 1.35, -.1), (s * 1.75, -2.4), (s * 1.55, -4.4), (s * 1.1, -5.2)), D.L((s * 1.1, -5.2), (0, -5.2)))
        me.pon([cu], X0, Y - 60, 100, g=15, tapa=[cu], lleno=[cu], tinta=AZUL, mov=parte(0, 0, s * 760, -700, s * 5))
    na = [T.une(D.C((-1.1, -5.2), (-.75, -6.3), (0, -7.2)), D.C((0, -7.2), (.75, -6.3), (1.1, -5.2)), D.L((1.1, -5.2), (-1.1, -5.2)))]
    me.pon(na, X0, Y - 60, 100, g=15, tapa=na, lleno=na, tinta=ROSA, mov=parte(0, 0, 160, -1500, 4))
    me.pon("paquete", X0, Y - 120, 290, g=13, lleno=[D.TAPA["paquete"]], tinta=AMBAR, mov=parte(0, 0, -240, -900, -5))
    # Claude espera arriba a la derecha y en la segunda se pone a los mandos
    me.logo(LG / "logo-claude.png", 890, 900, 200, b=OTRA - .1, mov=lambda t: giro(.1 * sin(8 * t), 1 + .05 * sin(11 * t)))
    va = lambda t: llega(t, OTRA - .1, .14) ** 2
    me.logo(LG / "logo-claude.png", X0, Y - 480, 200, a=OTRA - .1, mov=lambda t: M.afin(1, 350 * (1 - va(t)), -280 * (1 - va(t))) @ parte(0, -420, 0, 0, 0)(t))
    me.pon(rayos_(12, 1.5, 2.5), X0, Y - 480, 100, a=OTRA + .04, b=OTRA + .24, dura=.001, g=18, color=AMBAR, mov=lambda t: giro(0, 1 + 1.2 * llega(t, OTRA + .04, .2)))
    # el estallido, que también vuelve atrás
    for k, c in ((1.0, ROJO_R), (.62, AMBAR)):
        e_ = estrella_(11, 2.6, 4.7)
        me.pon([e_], X0, Y - 560, 100, a=BUM, b=OTRA, dura=.001, g=17, tapa=[e_], lleno=[e_], tinta=c, mov=lambda t, k=k: giro(.5 * rot(t), max(.01, k * (1.25 * min(1, rot(t) / .07) - 2.6 * max(0, rot(t) - .1)))))
    # el símbolo de rebobinar
    rb = lambda t: giro(0, bota(t, PARA - .02, .12) * (1 - llega(t, OTRA - .1, .1)) + .001, -24 * sin(30 * t))
    fl = [D.L((x, 0), (x + 1.9, -1.35), (x + 1.9, 1.35), (x, 0)) for x in (-1.95, -.05)]
    me.pon(fl, X0, 1250, 135, a=PARA - .02, b=OTRA, dura=.001, g=22, tapa=fl, lleno=fl, tinta=MORADO, mov=rb)
    for i in range(7):
        me.pon([D.L((-6, 0), (6, 0))], 540, 780 + 160 * i, 100, a=VUELVE, b=OTRA - .04, dura=.001, g=7, mov=lambda t, i=i: giro(0, 1, 70 * sin(50 * t + i), 60 * sin(37 * t + 2 * i)))
    hueco_titulo(me)
    bloque(g, en, abre, PRUEBA)


def tomatazos(g, abre, LG):
    """Gancho, 3: un público entero de clientes de la IA le tira tomates al producto; Claude lo cambia, y se vuelven locos: corazones y monedas hasta llenarlo todo."""
    me, sin = Mesa(g), math.sin
    X0, Y0, CAMBIO = 540, 1610, 1.04
    en, q = G.cae(g, abre, hacia=(0, 1))
    ps = [(132 + 204 * i, y, 60 if y < 200 else 80) for y in (112, 806, 1004, 1202, 1400, 1598, 1796) for i in range(5)]
    for n, (x, y, r) in enumerate(ps):
        if math.hypot(x - X0, y - 1330) < 405:
            continue  # ahí va el producto: ninguna cara cortada
        t1 = CAMBIO + .02 + .14 * math.hypot(x - X0, y - 1300) / 900
        grita = lambda t, n=n: giro(.09 * sin(17 * t + n), 1 + .05 * sin(21 * t + 2 * n), 0, -12 * abs(sin(13 * t + n)))
        salta = lambda t, n=n, t1=t1: giro(.12 * sin(9 * t + n), 1 + .3 * math.sin(math.pi * llega(t, t1, .2)), 0, (-12 if y < 200 else -36) * abs(sin(8.5 * (t - t1) + .4 * n)))
        me.cara(n * 3 + 2, x, y, r, gesto=("furioso", "enfadado")[n % 2], b=t1, mov=grita)
        me.cara(n * 3 + 2, x, y, r, a=t1, dura=.001, gesto=("risa", "contento")[n % 2], mov=salta)
    empuja = [.06 + .1 * i for i in range(9)]
    dirs = [(-1, -.5), (1, -.7), (-1, .35), (1, .3), (0, -1), (-1, -.9), (1, -.2), (-.6, .8), (.8, -1)]

    def caja(t):
        x = sum(-34 * dx * math.exp(-(t - k) / .06) for k, (dx, _) in zip(empuja, dirs) if t >= k)
        a = sum(-.09 * dx * math.exp(-(t - k) / .08) for k, (dx, _) in zip(empuja, dirs) if t >= k)
        u = bota(t, CAMBIO, .26)
        k = 1 - .1 * llega(t, .1, .8) * (t < CAMBIO) + (.17 * u if t >= CAMBIO else 0)
        return giro(a + .07 * sin(9 * t) * (t > CAMBIO), k, x, -80 * abs(sin(8 * (t - CAMBIO))) * (t > CAMBIO))
    # un redondel limpio detrás, para que se vea siempre
    lim = D.arco(0, 0, 3.4)
    me.pon([lim], X0, 1330, 100, g=13, tapa=[lim], mov=lambda t: giro(0, 1 + .03 * sin(8 * t) + .05 * (t > CAMBIO)))
    me.pon(rayos_(16, 2.9, 3.5), X0, 1330, 100, a=CAMBIO, dura=.001, g=20, color=AMBAR, mov=lambda t: giro(1.4 * t, bota(t, CAMBIO, .2)))
    me.pon("paquete", X0, Y0, 500, g=17, b=CAMBIO, lleno=[D.TAPA["paquete"]], tinta=(120, 130, 140), mov=caja)
    me.pon("paquete", X0, Y0, 500, g=17, a=CAMBIO, dura=.001, lleno=[D.TAPA["paquete"]], tinta=VERDE, mov=caja)
    # los tomates: vuelan, revientan y se quedan pegados
    man = estrella_(8, .62, 1.0)
    for i, (k, (dx, dy)) in enumerate(zip(empuja, dirs)):
        px, py = X0 + 125 * dx * (.5 + .1 * (i % 5)), 1390 + 130 * dy
        va = lambda t, k=k, dx=dx, dy=dy: giro(9 * t, 1.25 - .25 * llega(t, k - .26, .26), 640 * dx * (1 - llega(t, k - .26, .26)), (640 * dy - 100) * (1 - llega(t, k - .26, .26)))
        me.pon([D.arco(0, 0, .62), D.L((-.22, -.6), (0, -.36), (.22, -.6))], px, py, 92, a=k - .26, b=k, dura=.001, g=10, tapa=[D.arco(0, 0, .62)], lleno=[D.arco(0, 0, .62)], tinta=ROJO_R, mov=va)
        me.pon([man], px, py, 92, a=k, b=CAMBIO, dura=.001, g=9, tapa=[man], lleno=[man], tinta=ROJO_R, mov=lambda t, k=k, px=px, py=py: M.afin(1, X0 - px, Y0 - py) @ caja(t) @ M.afin(1, px - X0, py - Y0) @ giro(k * 20, 1 + .7 * math.exp(-(t - k) / .05)))
    me.logo(LG / "logo-claude.png", X0, 1410, 190, eje=(X0, Y0), mov=lambda t: caja(t) @ M.afin(1, 0, 0))
    # y luego el cariño: corazones y monedas que saltan del público
    for i in range(26):
        t0, d = CAMBIO + .1 + .028 * i, 2.399 * i
        nom, c = (("corazon", ROJO_R), ("moneda", AMBAR))[i % 2]
        ll = [D.TAPA[nom]] if nom in D.TAPA else [np.asarray(D.BANCO[nom][0], float)]
        me.pon(nom, X0 + 640 * math.cos(d), 1330 + 720 * sin(d), 120, a=t0, dura=.001, g=9, tapa=ll, lleno=ll, tinta=c, mov=lambda t, t0=t0, d=d: giro(.3 * sin(9 * t + d), bota(t, t0, .16) * (1 - .15 * llega(t, t0, .5)), -330 * math.cos(d) * llega(t, t0, .5) ** 2, -330 * sin(d) * llega(t, t0, .5) ** 2 - 70 * sin(math.pi * llega(t, t0, .5))))
    hueco_titulo(me)
    bloque(g, en, abre, PRUEBA)


def _entre(k):
    """Lo que aparece de golpe nace entre dos fotogramas: si cae justo en uno, ese enseña el hueco sin el dibujo."""
    if k.get("a", -1) > 0 and k.get("dura", 1) <= .001:
        k["a"] = (math.ceil(k["a"] * 60 - 1e-6) - .5) / 60
    return k


def entra(g, me, abre, x, y, r, desde=None, lado=0.0):
    """A él se entra por el dibujo: un redondel de la escena en el que aparece, y la cámara se mete por ahí. Su cara, entera dentro."""
    X, w = me.x(x), 2.1 * r
    return G.asoma(g, abre, D.arco(X, y, r), (X - (.5 + lado) * w, y - .42 * w * M.H / W, w), desde=abre - .16 if desde is None else desde)


def aro_(me, x, y, r, a, color=CA.BLANCO):
    """El borde del redondel por el que se entra."""
    me.pon([D.arco(0, 0, 1.03)], x, y, r, a=a, dura=.001, g=20, color=color)


def ficha(me, ps, x, y, h, tono, mov=None, extra=(), g=15, **k):
    """Una forma rellena a rotulador, con sus rayas `extra` encima."""
    ps = [np.asarray(p, float) for p in ps]
    return me.pon([*ps, *extra], x, y, h, mov=mov, tapa=ps, lleno=ps, tinta=tono, g=g, **_entre(k))


def cosa(me, nom, x, y, h, tono, mov=None, vuelta=False, **k):
    """Un dibujo del banco relleno, con los pies en (x, y); `vuelta`, mirando al otro lado."""
    s = [-1 if vuelta else 1, 1]
    q, ll = [np.asarray(z, float) * s for z in D.BANCO[nom]], [np.asarray(D.TAPA[nom] if nom in D.TAPA else D.BANCO[nom][0], float) * s]
    return me.pon(q, x, y, h, mov=mov, tapa=ll, lleno=ll, tinta=tono, **{"g": max(6, .032 * h), **_entre(k)})


def inunda(me, t0, color, x=540, y=1290):
    """El fondo cambia de color de golpe, desde un punto."""
    ficha(me, [D.arco(0, 0, 1)], x, y, 100, color, lambda t: giro(0, max(.01, 24 * llega(t, t0, .26) ** 1.5)), a=t0, dura=.001)


def llena(me, noms, t0, t1, x0, y0, h, dx, dy, hueco=0, tarda=.36, cae=False, ya=1960):
    """La pantalla se llena de cosas que salen de (x0, y0), o que caen de arriba y se amontonan (`cae`), y no dejan de moverse."""
    ps = [(dx * (i + .25 + .5 * (j % 2)), ya - dy * j) for j in range(int(ya / dy) + 1) for i in range(int(1080 / dx) + 1)]
    ps = [p for p in ps if math.hypot(p[0] - x0, p[1] - .5 * h - y0) > hueco]
    ps.sort(key=(lambda p: -p[1] + 60 * math.sin(p[0])) if cae else (lambda p: math.hypot(p[0] - x0, p[1] - y0)))
    for n, (x, y) in enumerate(ps):
        ti, (nom, c) = t0 + (t1 - t0) * (n / len(ps)) ** .85, noms[(n * 5 + n // 7) % len(noms)]

        def va(t, x=x, y=y, ti=ti, n=n):
            u = llega(t, ti, tarda)
            if cae:
                return giro((1 - u) * 2 * (-1) ** n + .1 * math.sin(10 * t + n), 1 + .2 * math.exp(-max(0, t - ti - tarda) / .06) * (u >= 1), 0, -(y + 300) * (1 - u * u) - 8 * abs(math.sin(10 * t + n)) * (u >= 1))
            e = 1 - (1 - u) ** 2
            return giro((1 - e) * 4 * (-1) ** n + .12 * math.sin(10 * t + n), .4 + .6 * e + .35 * math.sin(math.pi * u), (x0 - x) * (1 - e), (y0 - y) * (1 - e) - 260 * math.sin(math.pi * u) - 10 * abs(math.sin(10 * t + n)) * (u >= 1))
        cosa(me, nom, x, y, h, c, va, a=ti, dura=.001)


def quieto_no(t, t0, f=70, k=24, d=.12):
    """El temblor de un golpe en `t0`."""
    return k * math.exp(-(t - t0) / d) * math.sin(f * t) if t > t0 else 0.0


# el cuerpo oficial del claudito (24 x 21 celdas), el mismo que usan los ganchos de la vertical; aquí en décimas de celda, con el (0, 0) entre los pies
CLAU_ = (np.array([(3, 0), (21, 0), (21, 1), (23, 1), (23, 2), (24, 2), (24, 15), (23, 15), (23, 16), (22, 16), (22, 21), (19, 21), (19, 16), (16, 16), (16, 21), (13, 21), (13, 16), (11, 16), (11, 21), (8, 21), (8, 16), (5, 16), (5, 21), (2, 21), (2, 16), (1, 16), (1, 15), (0, 15), (0, 2), (1, 2), (1, 1), (3, 1), (3, 0)], float) - [12, 21]) / 10
CLAU_OJOS = {"normal": lambda o: [(o, 5, 2, 3)], "sorpresa": lambda o: [(o - .5, 4.5, 3, 4)], "feliz": lambda o: [(o, 5, 2, 1), (o - 1, 6, 1, 1.4), (o + 2, 6, 1, 1.4)], "plano": lambda o: [(o - .5, 6.4, 3, 1)]}


def clau_ojos(me, x, y, an, mov, ojos="normal", pie=0.0, late=None, **k):
    """Los dos ojos negros y rectangulares; `late(t)`, cuánto se abren."""
    for o in (6, 15):
        cx, cy = (o + 1 - 12) / 10 * an / 2.4, (6.5 - 21) / 10 * an / 2.4 + pie
        for a, b, w, h in CLAU_OJOS[ojos](o):
            z = (np.array([(a, b), (a + w, b), (a + w, b + h), (a, b + h), (a, b)], float) - [o + 1, 6.5]) / 10
            ficha(me, [z], x, y, an / 2.4, CA.NEGRO, lambda t, cx=cx, cy=cy: mov(t) @ giro(0, 1, cx, cy, ky=(late(t) if late else 1) * (.15 if ojos == "normal" and (t + .003 * x) % 1.1 > 1.03 else 1)), g=3, color=CA.NEGRO, **k)


def clau(me, x, y, an, tono, mov, ojos="normal", pie=0.0, late=None, **k):
    """Un claudito macizo de `an` de ancho, con los pies `pie` por debajo de (x, y)."""
    ficha(me, [CLAU_], x, y, an / 2.4, tono, lambda t: mov(t) @ M.afin(1, 0, pie), **{"g": max(9, .024 * an), **k})
    k.pop("g", 0)
    clau_ojos(me, x, y, an, mov, ojos, pie, late, **k) if ojos else None


PREDICE = ("LA IA PREDICE", "TU PRÓXIMO", "PRODUCTO")
COSAS = (("taza", NARANJA), ("bolsa", VERDE), ("camiseta", ROSA), ("vestido", MORADO), ("paquete", AMBAR))


def tragaperras(g, abre, LG):
    """Gancho, 1: una tragaperras de productos; Claude clava los tres iguales, y premio."""
    me, sin = Mesa(g), math.sin
    X0, Y0, PREMIO = 540, 1220, 1.04
    en, q = entra(g, me, abre, X0, Y0, 172)
    inunda(me, PREMIO, AMBAR, X0, Y0)
    llena(me, (("moneda", (90, 215, 255)), ("estrella", CA.BLANCO)), PREMIO, PREMIO + .55, X0, Y0, 120, 170, 175)
    maq = lambda t: giro(.02 * sin(37 * t) + .03 * sin(20 * t) * (t > PREMIO), 1 + .05 * bota(t, PREMIO, .2) * (t > PREMIO), 5 * sin(53 * t), -16 * abs(sin(13 * t)) * (t > PREMIO))
    ej = lambda dx, dy, f: (lambda t: M.afin(1, -dx, -dy) @ maq(t) @ M.afin(1, dx, dy) @ f(t))
    # la palanca
    pal = lambda t: ej(430, 60, lambda t: giro(0, 1))(t) @ np.diag([1, math.cos(2.6 * math.sin(math.pi * llega(t, -.05, .4))), 1.0])
    ficha(me, [np.array([(-.2, 0), (-.2, -3.4), (.2, -3.4), (.2, 0), (-.2, 0)], float)], X0 + 430, Y0 + 60, 100, (128, 120, 114), pal, g=12)
    ficha(me, [D.arco(0, -3.7, .62)], X0 + 430, Y0 + 60, 100, ROJO_R, pal)
    ficha(me, [np.array([(-4.1, 6.0), (-4.1, -3.9), (-3.2, -4.8), (3.2, -4.8), (4.1, -3.9), (4.1, 6.0), (-4.1, 6.0)], float)], X0, Y0, 100, MORADO, maq, g=20)
    ficha(me, [caja_(7.6, 4.5, .5)], X0, Y0, 100, CA.NEGRO, maq, g=18)
    for r, (dx, t1) in enumerate(((-246, .46), (0, .74), (246, PREMIO))):
        ficha(me, [caja_(2.3, 4.0, .3)], X0 + dx, Y0, 100, (214, 240, 250), ej(dx, 0, lambda t: np.eye(3)), g=12)

        def fase(t, t1=t1):  # el rodillo: gira deprisa y se clava con un rebote
            return 13.5 * (t - t1) if t < t1 else -.22 * math.exp(-(t - t1) / .07) * math.cos(34 * (t - t1))
        for p, (nom, c) in enumerate(COSAS):
            def va(t, p=p, dx=dx, fase=fase, t1=t1):
                th = (2 * math.pi * (p - 2) / 5 + fase(t) + math.pi) % (2 * math.pi) - math.pi
                if math.cos(th) < .34:
                    return M.afin(1e-3, 0, -5000)
                b = 1 + .16 * abs(sin(9 * t)) * (t > PREMIO)
                return ej(dx, 75, lambda t: np.eye(3))(t) @ M.afin(1, 0, 150 * sin(th)) @ np.diag([b, math.cos(th) * b, 1.0])
            cosa(me, nom, X0 + dx, Y0 + 75, 152, c, va, g=9, color=CA.NEGRO)
    me.logo(LG / "logo-claude.png", X0, Y0 + 420, 230, eje=(X0, Y0), mov=maq)
    for i in range(8):  # las luces
        for s in (-1, 1):
            ficha(me, [D.arco(0, 0, .2)], X0 + s * 368, Y0 - 330 + 120 * i, 100, AMBAR, lambda t, i=i, s=s: maq(t) @ giro(0, 1.3 if int(16 * t + i) % 2 else .6), g=6)
    for i in range(10):
        me.pon([D.L((3.0, 0), (4.6, 0))], X0, Y0, 100, a=PREMIO, b=PREMIO + .26, dura=.001, g=24, color=ROJO_R, mov=lambda t, i=i: giro(.628 * i, .8 + 1.4 * llega(t, PREMIO, .26)))
    aro_(me, X0, Y0, 172, abre - .14, CA.NEGRO)
    hueco_titulo(me)
    bloque(g, en, abre, PREDICE)


def bola(g, abre, LG):
    """Gancho, 2: una bola de cristal enorme; dentro los productos pasan volando, y de golpe se ve el que viene."""
    me, sin = Mesa(g), math.sin
    X0, Y0, R, VE = 540, 1200, 392, 1.0
    en, q = entra(g, me, abre, X0, Y0, R - 14)
    inunda(me, VE, MORADO, X0, Y0)
    for i in range(16):
        co = [np.array([(3.6, -.32), (22, -1.7), (22, 1.7), (3.6, .32), (3.6, -.32)], float)]
        me.pon(co, X0, Y0, 100, a=VE, dura=.001, g=1, color=AMBAR, lleno=co, tinta=AMBAR, mov=lambda t, i=i: giro(.3927 * i + .9 * t, bota(t, VE, .24) + .01)) if i % 2 else None
    for i in range(14):  # las estrellas que le dan vueltas
        cosa(me, "estrella", X0, Y0, 84, (AMBAR, ROSA, AZUL)[i % 3], lambda t, i=i: giro(4 * t + i, 1 + .3 * sin(12 * t + i), (470 + 60 * (i % 3)) * math.cos(.449 * i + 2.2 * t), (470 + 60 * (i % 3)) * sin(.449 * i + 2.2 * t)))
    pul = lambda t: giro(0, 1 + .025 * sin(15 * t) + .05 * math.exp(-max(0, t - VE) / .08) * (t > VE), 7 * sin(50 * t) * llega(t, .3, .6) * (t < VE), 0)
    base = [np.array([(-2.5, 3.2), (2.5, 3.2), (3.7, 6.0), (-3.7, 6.0), (-2.5, 3.2)], float)]
    ficha(me, base, X0, Y0, 100, NARANJA, extra=[D.L((-2.9, 4.0), (2.9, 4.0))], g=20)
    ficha(me, [D.arco(0, 0, R / 100)], X0, Y0, 100, AZUL, pul, g=22, b=VE)
    ficha(me, [D.arco(0, 0, R / 100)], X0, Y0, 100, (214, 240, 250), pul, g=22, a=VE, dura=.001)
    for i in range(3):  # la niebla de dentro
        me.pon([D.arco(0, 0, 3.3 - .7 * i, a=20, b=250)], X0, Y0, 100, g=12, b=VE, mov=lambda t, i=i: giro((9 - 2 * i) * t * (-1) ** i))
    n = 9
    for i in range(n):  # los que pasan
        nom, c = COSAS[(i * 2) % 5]
        t0, t1 = -.12 + (VE + .12) * (i / n) ** .9, -.12 + (VE + .12) * ((i + 1) / n) ** .9
        cosa(me, nom, X0, Y0 + 170, 340, c, lambda t, t0=t0, t1=t1, i=i: (lambda u: giro(.5 * (-1) ** i * (1 - 2 * u), .5 + .7 * sin(math.pi * (.12 + .76 * u)), 300 * (2 * u - 1) * (-1) ** i, -40 * sin(math.pi * u)))((t - t0) / (t1 - t0)), a=t0, b=t1, dura=.001)
    cosa(me, "camiseta", X0, Y0 + 230, 460, ROSA, lambda t: giro(.07 * sin(9 * t), .3 + .7 * bota(t, VE, .2) + .05 * sin(13 * t), 0, -20 * abs(sin(9 * t))), a=VE, dura=.001, g=19, color=CA.NEGRO)
    cosa(me, "corona", X0, Y0 - 215, 90, AMBAR, lambda t: giro(.1 * sin(11 * t), bota(t, VE + .16, .2) + .01, 0, -34 * abs(sin(9 * t))), a=VE + .16, dura=.001, g=10, color=CA.NEGRO)
    me.pon([D.arco(0, 0, 3.2, a=195, b=250)], X0, Y0, 100, g=26, mov=pul)  # el brillo
    me.logo(LG / "logo-claude.png", X0, Y0 + 495, 190, mov=lambda t: giro(.1 * sin(9 * t), 1 + .06 * sin(13 * t)))
    aro_(me, X0, Y0, R - 14, abre - .14)
    hueco_titulo(me)
    bloque(g, en, abre, PREDICE)


def caja_sorpresa(g, abre, LG):
    """Gancho, 3: una caja enorme con una interrogación no aguanta más: Claude la abre, y sube el producto que viene."""
    me, sin = Mesa(g), math.sin
    X0, Y, PUM = 540, 1790, .392
    en, q = entra(g, me, abre, X0, Y - 250, 180)
    inunda(me, PUM, AZUL, X0, Y - 500)
    for i in range(9):
        a = math.radians(198 + 18 * i)
        co = [np.array([(0, 0), (22 * math.cos(a - .07), 22 * sin(a - .07)), (22 * math.cos(a + .07), 22 * sin(a + .07)), (0, 0)])]
        me.pon(co, X0, Y - 480, 100, a=PUM, dura=.001, g=1, color=AMBAR, lleno=co, tinta=AMBAR, mov=lambda t: giro(.12 * sin(5 * t), .05 + llega(t, PUM, .2)))
    vib = lambda t: giro((.05 * sin(44 * t)) * llega(t, -.1, .5) * (t < PUM) + .015 * sin(21 * t), 1 + (.05 * sin(31 * t) if t < PUM else .07 * math.exp(-(t - PUM) / .1)), 0, -40 * abs(sin(17 * t)) * (t < PUM) + quieto_no(t, PUM))
    for i in range(26):  # lo que salta de la caja, sin parar
        nom, c = (("estrella", AMBAR), ("corazon", ROSA), ("moneda", AMBAR), ("rayo", VERDE))[i % 4]
        t0, d = PUM + .05 * i, -1.57 + 1.0 * sin(2.4 * i)
        cosa(me, nom, X0, Y - 480, 120, c, lambda t, t0=t0, d=d, i=i: (lambda e: giro(7 * e * (-1) ** i, 1, 1300 * math.cos(d) * e, 1900 * sin(d) * e + 1500 * e * e))(max(0, t - t0)), a=t0, b=t0 + 1.4, dura=.001)
    sube = lambda t: 1 - (1 - llega(t, PUM + .02, .4)) ** 3
    cosa(me, "camiseta", X0, Y - 480, 560, ROSA, lambda t: giro(.09 * sin(8 * t), .3 + .7 * sube(t) + .07 * sin(math.pi * sube(t)), 0, 330 - 350 * sube(t) - 34 * abs(sin(8 * t)) * (sube(t) > .98)), a=PUM, dura=.001, g=20)
    cu = [np.array([(-3.9, 0), (-3.9, -5.0), (3.9, -5.0), (3.9, 0), (-3.9, 0)], float)]
    ficha(me, cu, X0, Y, 100, NARANJA, vib, g=22)
    for s in (-1, 1):  # las dos solapas
        so = [np.array([(0, 0), (s * -3.9, 0), (s * -3.9, -.9), (0, -.9), (0, 0)], float)]
        ficha(me, so, X0 + s * 390, Y - 500, 100, AMBAR, lambda t, s=s: M.afin(1, -s * 390, 500) @ vib(t) @ M.afin(1, s * 390, -500) @ giro(s * (2.5 * bota(t, PUM, .22) * (t > PUM) + (.1 * abs(sin(30 * t)) if t < PUM else .12 * sin(12 * t)))), g=20)
    me.pon(palabra("?", 3.4, -2.9), X0, Y, 100, g=46, b=PUM, mov=vib)
    me.logo(LG / "logo-claude.png", X0 - 290, Y - 100, 150, b=PUM, eje=(X0, Y), mov=vib)
    me.logo(LG / "logo-claude.png", X0, Y - 250, 290, a=PUM, b=abre - .04, eje=(X0, Y), mov=lambda t: vib(t) @ M.afin(1, 0, -250) @ giro(.1 * sin(10 * t), (.5 + .5 * bota(t, PUM, .2)) * (1 + .05 * sin(13 * t))) @ M.afin(1, 0, 250))
    aro_(me, X0, Y - 250, 180, abre - .14)
    hueco_titulo(me)
    bloque(g, en, abre, PREDICE)


JAPON = ("UNA TIENDA", "DE JAMÓN", "EN JAPÓN")
CREMA, SOL, CARNE, GRASA = (222, 240, 248), (52, 30, 206), (96, 104, 214), (196, 222, 246)


def noren(g, abre, LG):
    """Gancho, 1: la puerta de una tienda japonesa, a pantalla llena; se abren las cortinas y dentro no hay sushi, hay jamones."""
    me, sin = Mesa(g), math.sin
    X0, Y0, YA = 540, 1000, .42
    en, q = entra(g, me, abre, X0, 1450, 230)
    fo = [caja_(9.0, 12.0, .2) + [0, 5.0]]
    ficha(me, fo, X0, Y0, 100, AMBAR, g=1)
    for j, (y, n) in enumerate(((1360, 4), (1720, 3))):  # las filas de jamones, colgados
        for i in range(n):
            x = 540 + (i - (n - 1) / 2) * (232 if n == 4 else 300)
            ti = YA + .06 + .07 * abs(i - (n - 1) / 2) + .1 * j
            me.pon([D.L((0, 0), (0, -1.8))], x, y - 235, 100, g=13)
            f = lambda t, i=i, j=j, ti=ti: M.afin(1, 0, -240) @ giro(.24 * sin(9 * t + 1.7 * i + j), 1 + .18 * bota(t, ti, .2) * (t > ti)) @ M.afin(1, 0, 240)
            hj = 250 if n == 4 else 290
            me.pon([D.L((0, -1.2), (0, -240 / (.44 * hj)))], x, y, .44 * hj, g=13, mov=f)
            jamon_(me, x, y, hj, f)
    # el torii
    ro = ROJO_R
    for s in (-1, 1):
        ficha(me, [np.array([(-.5, 0), (.5, 0), (.62, 12), (-.62, 12), (-.5, 0)], float)], X0 + s * 440, 800, 100, ro, g=20)
    ficha(me, [np.array([(-5.2, -.4), (5.2, -.4), (5.2, .4), (-5.2, .4), (-5.2, -.4)], float)], X0, 930, 100, ro, g=20)
    ondea = lambda t: 8 * sin(11 * t)

    def tela(s):  # cada cortina: se recoge hacia su lado
        def f(t):
            u = bota(t, YA, .34) if t > YA else .05 * abs(sin(16 * t))
            a, b, n = 16 + 372 * (.0 + .78 * u), 392, 9
            xs = np.linspace(a, b, n)
            bajo = np.stack([xs, 1760 - 300 * u * np.linspace(1, .2, n) + 16 * np.sin(np.arange(n) * 1.9 + 12 * t)], 1)
            p = np.vstack([[(a, 970), (b, 970)], bajo[::-1], [(a, 970)]])
            p = [(me.x(X0 + s * x), y) for x, y in p]
            r = [("r", p, CREMA, 18)]
            w = 1 - .78 * u  # medio sol en cada una
            so = [(me.x(X0 + s * (a + 250 * w * math.cos(q_))), 1330 + 250 * sin(q_) + ondea(t)) for q_ in np.linspace(-math.pi / 2, math.pi / 2, 24)]
            r.append(("p", so, SOL, 1))
            return r
        return f
    for s in (-1, 1):
        me.lam.vivo(tela(s), amp=0)
    te = [np.array([(-5.6, -1.2), (0, -.8), (5.6, -1.2), (5.3, .2), (0, .5), (-5.3, .2), (-5.6, -1.2)], float)]
    ficha(me, te, X0, 800, 100, ro, lambda t: giro(0, 1, 0, 5 * sin(14 * t)), g=22)
    me.logo(LG / "logo-claude.png", X0, 850, 190, mov=lambda t: giro(.09 * sin(11 * t), 1 + .06 * sin(15 * t)))
    for s in (-1, 1):  # los farolillos
        f = lambda t, s=s: giro(.22 * sin(8 * t + s))
        ficha(me, [D.arco(0, 1.5, .95, 1.15)], X0 + s * 330, 880, 100, AMBAR if False else ROSA, f, extra=[D.L((0, 0), (0, .35)), D.L((-.9, 1.2), (.9, 1.2)), D.L((-.9, 1.8), (.9, 1.8))], g=14)
    aro_(me, X0, 1450, 230, abre - .14)
    hueco_titulo(me)
    bloque(g, en, abre, JAPON)


def jamon_(me, x, y, h, mov=None, **k):
    """El jamón, colgado de la pezuña: con su carne y su tocino. El (0, 0), en el centro de la maza."""
    piel = [T.une(D.C((0, 1.0), (-.62, .95), (-.72, .2), (-.42, -.32)), D.C((-.42, -.32), (-.2, -.7), (-.14, -.9), (-.12, -1.25)), D.L((-.12, -1.25), (.12, -1.25)), D.C((.12, -1.25), (.14, -.9), (.2, -.7), (.42, -.32)), D.C((.42, -.32), (.72, .2), (.62, .95), (0, 1.0)))]
    s = .44 * h
    ficha(me, piel, x, y, s, (60, 96, 176), mov, g=max(9, .055 * h), **k)
    ficha(me, [D.arco(0, .3, .42, .5)], x, y, s, CARNE, mov, g=max(6, .03 * h), color=GRASA, extra=[D.arco(0, .3, .22, .28, 200, 380)], **k)


def lluvia_jamon(g, abre, LG):
    """Gancho, 2: la bandera de Japón a pantalla llena con una tienda delante; empiezan a llover jamones y no se ve otra cosa."""
    me, sin = Mesa(g), math.sin
    X0, Y0, YA = 540, 1300, -.1
    en, q = entra(g, me, abre, X0, Y0 + 20, 240)
    ficha(me, [caja_(24, 40, .1)], X0, Y0, 100, CREMA, g=1)
    sol = lambda t: giro(0, 1 + .04 * sin(14 * t))
    ficha(me, [D.arco(0, 0, 4.6)], X0, Y0, 100, SOL, sol, g=1, color=SOL)
    golpes = [YA + .3 + .11 * i for i in range(12)]
    ti_ = lambda t: giro(.02 * sin(25 * t), 1, 0, 0, ky=1 - .1 * sum(math.exp(-(t - a) / .05) for a in golpes if t > a))
    cosa(me, "tienda", X0, Y0 + 330, 600, AMBAR, ti_, g=20, color=CA.NEGRO)
    for i, a in enumerate(golpes):  # los que rebotan en el toldo
        jamon_(me, X0, Y0 - 330, 260, lambda t, a=a, i=i: (lambda e, u: giro(5 * e * (-1) ** i + .4 * (-1) ** i, 1, 170 * sin(2.1 * i) + (-1) ** i * 900 * max(0, e), -1100 * (1 - u ** 1.6) * (e <= 0) - 1500 * max(0, e) + 3600 * max(0, e) ** 2))(t - a, llega(t, a - .3, .3)), a=a - .3, dura=.001)
    ps = [(90 + 180 * (i + .5 * (j % 2)), 1920 - 172 * j) for j in range(12) for i in range(6)]
    for n, (x, y) in enumerate(ps):
        t0 = .2 + 1.2 * (n / len(ps)) ** .8
        if math.hypot(x - X0, y - Y0 - 20) < 200:
            t0 = max(t0, 1.2)
        jamon_(me, x, y, 250, lambda t, t0=t0, y=y, n=n: (lambda u: giro((1 - u) * 3 * (-1) ** n + .5 * sin(2.3 * n) + .1 * sin(11 * t + n), 1 + .2 * math.exp(-max(0, t - t0 - .3) / .06) * (u >= 1), 0, -(y + 300) * (1 - u ** 1.7) - 12 * abs(sin(11 * t + n)) * (u >= 1)))(llega(t, t0, .3)), a=t0, dura=.001)
    me.logo(LG / "logo-claude.png", X0 - 95, Y0 + 160, 190, eje=(X0, Y0 + 330), b=1.44, mov=ti_)
    me.logo(LG / "logo-claude.png", X0, Y0 + 20, 290, a=1.44, b=abre - .04, mov=lambda t: giro(.1 * sin(12 * t), (.6 + .4 * bota(t, 1.44, .2)) * (1 + .05 * sin(15 * t))))
    aro_(me, X0, Y0 + 20, 240, abre - .14)
    hueco_titulo(me)
    bloque(g, en, abre, JAPON)


def catana(g, abre, LG):
    """Gancho, 3: un jamón enorme delante del sol de Japón; un corte de catana lo abre en dos y salen volando las lonchas."""
    me, sin = Mesa(g), math.sin
    X0, Y0, ZAS = 540, 1400, .36
    en, q = entra(g, me, abre, X0, Y0, 215)
    ficha(me, [caja_(24, 40, .1)], X0, Y0, 100, CREMA, g=1)
    ficha(me, [D.arco(0, 0, 4.9)], X0, Y0, 100, SOL, lambda t: giro(0, 1 + .03 * sin(12 * t) + .12 * bota(t, ZAS, .2) * (t > ZAS)), g=1, color=SOL)
    # las lonchas
    for i in range(44):
        t0, d = ZAS + .024 * i, 2.399 * i
        lo = [T.une(D.C((-1.0, 0), (-.7, -.6), (.5, -.55), (1.0, -.1)), D.C((1.0, -.1), (.7, .5), (-.5, .6), (-1.0, 0)))]
        ficha(me, lo, X0, Y0, 105, CARNE, lambda t, t0=t0, d=d, i=i: (lambda e: giro(5 * e * (-1) ** i + d, .3 + 1.5 * min(1, 2.4 * e), 980 * math.cos(d) * e, 1250 * sin(d) * e + 260 * e * e))(max(0, t - t0)), a=t0, dura=.001, g=11, color=GRASA, extra=[D.C((-.6, .1), (-.2, -.2), (.2, .2), (.6, -.05))])
    # las dos mitades: (0, 0) en el centro de la maza
    iz = T.une(D.C((0, 3.9), (-2.9, 3.8), (-3.6, 1.0), (-2.3, -1.4)), D.C((-2.3, -1.4), (-1.1, -3.3), (-.8, -4.2), (-.7, -5.4)), D.L((-.7, -5.4), (0, -5.4)))
    corte_ = lambda s: [np.array([(0, 3.9), (0, -5.4)], float)]
    for s in (-1, 1):
        z = iz * [-s, 1]
        z = np.vstack([z, z[:1]])
        hu = [np.asarray(T.une(D.C((0, 3.2), (-.95, 3.0), (-1.2, .6), (0, -1.6)), D.L((0, -1.6), (0, 3.2))), float) * [-s, 1]]

        def mita(t, s=s):
            u = bota(t, ZAS + .03, .24) if t > ZAS + .03 else 0.0
            v = 1 + .03 * sin(18 * t)
            return giro(s * (.3 * u + .05 * sin(13 * t) * (u > 0)) + .03 * sin(15 * t) * (u == 0), v, s * (300 * u + 90 * max(0, t - ZAS)), -26 * abs(sin(9 * t)) + quieto_no(t, ZAS))
        ficha(me, [z], X0, Y0, 100, (60, 96, 176), mita, g=22, color=CA.NEGRO)
        ficha(me, hu, X0, Y0, 100, CARNE, mita, g=16, color=GRASA)
        ficha(me, [caja_(1.9, .62, .2) + [0, -4.5]] if s < 0 else [caja_(1.9, .62, .2) + [0, -4.5]], X0, Y0, 100, ROJO_R, mita, b=ZAS, g=12) if s > 0 else None
    # la catana: entra, corta de arriba abajo y se va
    hoja = [np.array([(-.22, -7.4), (.26, -6.7), (.26, 1.6), (-.22, 1.6), (-.22, -7.4)], float)]

    def cat(t):
        u = llega(t, ZAS - .12, .16)
        esp = giro(.75 + .08 * sin(17 * t), 1, 300, -330 + 26 * sin(14 * t))
        if t < ZAS - .12:
            return esp
        e = llega(t, ZAS + .1, .3)
        return giro(.75 * (1 - u) - .9 * u - 1.2 * e, 1.1, 300 - 560 * u - 900 * e, -330 + 900 * u + 500 * e)
    ficha(me, hoja, X0, Y0, 100, CA.BLANCO, cat, g=16, color=CA.NEGRO, extra=[D.L((.02, -6.4), (.02, 1.5))])
    ficha(me, [caja_(1.5, .4, .15) + [0, 1.8]], X0, Y0, 100, AMBAR, cat, g=14, color=CA.NEGRO)
    ficha(me, [caja_(.62, 2.6, .2) + [0, 3.3]], X0, Y0, 100, MORADO, cat, g=14, color=CA.NEGRO, extra=[D.L((-.3, 2.6 + .5 * i), (.3, 3.0 + .5 * i)) for i in range(4)])
    me.pon([D.L((2.4, -7.6), (-2.4, 6.6))], X0, Y0, 100, a=ZAS - .02, b=ZAS + .12, dura=.001, g=60, color=CA.BLANCO, mov=lambda t: giro(0, 1 + 2 * llega(t, ZAS, .12)))
    # el toldo de la tienda, debajo del título
    for i in range(11):
        to = [np.vstack([[(-.5, -1.0), (.5, -1.0)], D.arco(0, .55, .5, .42, 0, 180)])]
        ficha(me, [np.vstack([to[0], to[0][:1]])], 40 + 100 * i, 760, 100, ROJO_R if i % 2 else CREMA, lambda t, i=i: giro(0, 1, 0, 0, ky=1 + .1 * sin(13 * t + .7 * i)), g=14, color=CA.NEGRO)
    me.logo(LG / "logo-claude.png", 175, 960, 200, mov=lambda t: giro(.1 * sin(11 * t), 1 + .07 * sin(14 * t)))
    aro_(me, X0, Y0, 215, abre - .14)
    hueco_titulo(me)
    bloque(g, en, abre, JAPON)


def gancho(g, GN, abre, f0, LG):
    """Los ganchos nuevos (menos este gancho): el título en un bloque centrado y UNA escena. Se piensan como se ven: lo que va sobre el negro sale del derecho también con espejo (`de`, `izq`)."""
    if GN[0] in "34":
        return {"41": tragaperras, "42": bola, "43": caja_sorpresa, "31": noren, "32": lluvia_jamon, "33": catana}[GN](g, abre, LG)
    if GN[0] == "2":
        return {"21": choque, "22": rebobina, "23": tomatazos}[GN](g, abre, LG)
    de = lambda tz: T.recto(tz, W / 2)
    izq = lambda x, w: W - x - w if RE.ESPEJO else x
    linea = lambda *q, s=3, amp=2: T.tiembla(T.remuestrea(D.L(*q), 14), amp, 90, s)
    lam = g.esc["negro"] = G.Lamina()
    logo = lambda x, y, w, **k: lam.logo(LG / "logo-claude.png", izq(x, w), y, w, **k)
    pon = lambda tz, en, q, gr=14, a=-1, dur=.001, **k: g.pinta(de(tz), a, dur, en, q, gr, crece=.4, **k)
    letra = lambda s, x, y, h, k=4: T.escribe(s, x, y, h, semilla=k)[0]

    if GN == "12":  # la lápida de la tienda, y él debajo desde el primer fotograma; cae una flor y el recuadro se abre
        en, q = G.recuadro(g, abre, abre + .76, cierra=f0)
        q = (abre + .22, .01)
        lap = T.une(D.L((320, 776), (320, 480)), T.curva([(320, 480), (350, 370), (440, 310), (540, 298), (640, 310), (730, 370), (760, 480)]), D.L((760, 480), (760, 776)))
        pon([T.tiembla(T.remuestrea(lap, 14), 2.2, 90, 4), linea((150, 778), (930, 778), s=6)], en, q, 18)
        logo(480, 336, 120)
        pon(letra("MI TIENDA", 540, 500, 58), en, q, 11)
        pon(letra("RIP", 540, 600, 138, 6), en, q, 18)
        cae_ = lambda t: M.afin(1, 0, -720 * (1 - min(1, max(0, (t - .3) / .3)) ** 2))
        fx, fy = 850, 640
        pon([T.tiembla(T.curva([(fx, fy + 34), (fx - 8, fy + 90), (fx + 6, 774)]), 1.6, 80, 4), T.tiembla(T.curva([(fx, 740), (fx + 34, 712), (fx + 54, 716)]), 1.4, 60, 5), D.arco(fx, fy, 15), *[T.tiembla(D.arco(fx + 32 * math.cos(a), fy + 32 * math.sin(a), 18), 1.2, 50, 6 + i) for i, a in enumerate(np.radians(range(0, 360, 72)))]], en, q, 10, mov=cae_)
        g.titular_centro(("CASI ABRO", "UNA TIENDA", "SIN FUTURO"), abre, caja=(826, 1180), esp=en)
        g.sin_sub = abre + .4

    if GN == "51":  # el local en alquiler, y un stop con el logo de Claude que le cae delante; la cámara baja hasta él
        en, q = G.cae(g, abre)
        pon(D.pon("tienda", 392, 860, 420), en, q, 15)
        ro = M.redondeado(190, 352, 404, 104, 20)
        pon([T.tiembla(T.remuestrea(G.cierra(ro), 14), 2, 90, 5)], en, q, 14, tapa=de([G.cierra(ro)])[0])
        pon(letra("SE ALQUILA", 392, 382, 45), en, q, 9)
        cae_ = lambda t: M.afin(1, 0, -900 * (1 - min(1, max(0, (t + .06) / .36)) ** 2) - 16 * math.sin(math.pi * min(1, max(0, (t - .32) / .16))))
        x, y, R = 752, 500, 178
        oc = np.array([(x + R * math.cos(a), y + R * math.sin(a)) for a in np.radians(np.arange(22.5, 383, 45))])
        dn = (np.asarray(oc) - [x, y]) * .86 + [x, y]
        palo = np.array([(x - 15, 840), (x + 15, 840), (x + 15, 878), (x - 15, 878), (x - 15, 840)], float)
        pon([T.tiembla(T.remuestrea(palo, 14), 1.6, 90, 7)], en, q, 12, tapa=de([palo])[0], mov=cae_)
        pon([T.tiembla(T.remuestrea(oc, 14), 2, 90, 8), T.tiembla(T.remuestrea(dn, 14), 1.4, 90, 9)], en, q, 14, tapa=de([oc])[0], mov=cae_)
        pon(letra("STOP", x, y - 38, 76, 7), en, q, 15, mov=cae_)
        logo(x - 75, 690, 150, mov=cae_)
        g.titular_centro(("UNA IA ME", "FRENÓ EL", "ALQUILER"), abre, caja=(944, 1440), esp=en, quita=.1)
        g.sin_sub = abre + .4

    if GN == "52":  # el contrato a punto de firmarse, y el no de Claude; él debajo desde el primer fotograma
        en, q = G.zambulle(g, abre, abre + .52)
        x0, y0, x1, y1 = 250, 300, 830, 784
        pon([linea((x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0))], en, q, 16)
        pon(letra("CONTRATO DE", 540, 340, 53) + letra("ALQUILER", 540, 420, 76, 6), en, q, 10)
        pon([linea((300, y), (780, y), s=int(y)) for y in (540, 588)], en, (.42, .01), 9)
        pon(letra("FIRMA", 372, 712, 40, 7) + [linea((450, 752), (780, 752), s=9)], en, (.42, .01), 8)
        golpe_ = lambda cx, cy, t0: lambda t: M.afin(*(lambda k: (k, cx * (1 - k), cy * (1 - k)))(1 + 1.6 * (1 - min(1, max(0, (t - t0) / .14)))))
        logo(306, 520, 220, a=.42, mov=golpe_(izq(416, 0), 630, .42))
        no_ = G.cierra(M.redondeado(546, 520, 262, 220, 30))
        pon([T.tiembla(T.remuestrea(no_, 14), 2, 90, 5)], en, q, 16, a=.42, tapa=lambda t: de([no_])[0] if t >= .42 else np.zeros((3, 2)), mov=golpe_(W / 2, 630, .42))
        pon(letra("NO", 677, 556, 146, 8), en, q, 24, a=.42, mov=golpe_(W / 2, 630, .42))
        g.titular_centro(("UNA IA ME", "FRENÓ EL", "ALQUILER"), abre, caja=(826, 1184), esp=en)
        g.sin_sub = abre + .4


    ve = lambda z: np.asarray(z, float) * [-1, 1] + [W, 0] if RE.ESPEJO else np.asarray(z, float)  # una forma (un hueco, una tapa), donde se ve
    traza = lambda z, s=5, amp=2.2: T.tiembla(T.remuestrea(np.asarray(z, float), 14), amp, 90, s)
    pin = lambda x, y, k: np.vstack([D.arco(x, y, k, a=150, b=390), [(x, y + 2.1 * k)], D.arco(x, y, k, a=150, b=390)[:1]])

def monta():
    g = Guia("de-pie-100-clientes", arregla, "red")
    en, toma, hk = g.en, g.toma, g.hk
    LG = g.B / "pantallas"

    # ── los tiempos ──
    OP = G.opcion(g, 1, 2, 3, 4, 5)  # los hooks con el gancho nuevo: 1, la escena en grande sola; 2, su cara con la imagen
    GN = f"{g.hook}{OP}" if OP else ""
    GA = GN == "11"  # el primero que se hizo, con sus piezas aquí abajo
    abre = {"11": 1.7, "12": 1.66, "21": 2.0, "22": 2.0, "31": 1.85, "32": 1.85, "41": 1.85, "42": 1.85, "51": 1.6, "52": 1.6, "23": 2.05, "33": 1.85, "43": 1.85}.get(GN, .5)
    f0 = toma(1) - .004
    sal_red, ent_red = toma(2) - .06, toma(4) - .34
    sal_pla, va_tie, ent_tie = toma(5) - .06, toma(6) - .16, toma(7) - .34
    otro = en("otro") - .16
    baja = en("final") - .3
    ent_inf = toma(10) - .34
    sal_cha, ent_cha = en("entrevistarlos") - .1, toma(11) - .3
    cierra = g.dura - .52

    # ── él ──
    K = dict(fondo=lambda t: .5)
    zs = {0: 1.08, 1: 1.2, 2: 1.2, 3: 1.2, 4: 1.24, 5: 1.0, 6: 1.0, 7: [(toma(7), 1.08, .01), (otro, 1.26, .01)], 8: 1.14}
    prota = g.persona([zs.get(i, 1.08) for i in range(16)], **K)
    prota.solo = g.tomas(range(9))

    def aparta(per, i, q, sube=0.0):
        """La cara de la toma `i` a la fracción `q` del ancho (lo que deje el zoom)."""
        e = per.enc[i]
        per.enc[i] = [(k, z, cx + (.5 - q) / z, cy - sube, p) for k, z, cx, cy, p in e] if isinstance(e, list) else (e[0], e[1] + (.5 - q) / e[0], e[2] - sube, *e[3:])
    for i in (1, 4, 7, 8):
        aparta(prota, i, .27)
    cerca = g.plano("cerca", [(-1, 1.2, .01), (toma(11), 1.08, .01)], solo=(10, 11))
    for i in (10, 11):
        aparta(cerca, i, .27)

    esc = {"cl": M.Interfaz([[(0, LG / "logo-claude.png")]], lambda t: 0.0)}

    def quieto(por):
        por.mueve, por.p = [], lambda t: 0.0
        return por

    def icono(n, donde, x, y, w, a, b, entra=.001):
        quieto(g.portal(n, donde, "cl", (x, y, w, w * 16 / 9), [("entrar", 900, .5)], lambda p: M.redondeado(x, y, w, w, w * .2), abre=(a, a + entra), cierra=(b, b + .004), viaja=donde != "negro"))
        return T.tiembla(T.marco(x - 9, y - 9, w + 18, w + 18, w * .22, 1, 5, "izquierda" if x < 400 else "derecha", int(y), 2.0), 1.2, 80, 3)

    def gestos(x, y, r, animo, mira=-.3):
        def f(t):
            o = T.gestos(np.array([x, y], float), r, 0, mira, parpadea(t + x / 97))
            if f_(animo)(t) < 0:
                o[2] = np.column_stack([o[2][:, 0], 2 * (y + .42 * r) - o[2][:, 1]])
            return o
        return [lambda t, i=i: f(t)[i] for i in range(3)]

    def cara(esp, x, y, r, a, quita, lleva=None, animo=1, g_=9, linea=False, dur=.18, **k):
        """Una cara, con lo que lleve puesto. `linea`: la traza la línea."""
        aro = T.tiembla(D.arco(x, y, r, a=-90, b=270), 1.6, 80, int(x + y))
        if linea:
            g.raya(aro, a, a + dur, esp, g=g_ + 1, queda=quita, **{"con": .14, **k})
        lleva = (lleva,) if isinstance(lleva, str) else lleva or ()
        junto = [q for d in lleva if d not in D.TAPA for q in D.pon(d, x, y, r, amp=1.2)]
        g.pinta(([] if linea else [aro]) + gestos(x, y, r, animo) + junto, a + dur * .7, .2, esp, quita, g_, vivo=.35)
        for d in lleva:
            if d in D.TAPA:
                g.pinta(D.pon(d, x, y, r, amp=1.2), a + dur * .8, .16, esp, quita, g_, tapa=D.tapa(d, x, y, r))

    def cabecitas(ps, r, animo=lambda k: 1):
        """Muchas caras pequeñas, de una vez: lista de trazos para `masa=True`."""
        o = []
        for k, (x, y) in enumerate(ps):
            q = .30 * r * animo(k)
            o += [T.tiembla(D.arco(x, y, r, a=-90, b=270), 1.0, 60, k), D.arco(x - .34 * r, y - .16 * r, 2.6), D.arco(x + .34 * r, y - .16 * r, 2.6), D.C((x - .4 * r, y + .34 * r), (x, y + .34 * r + q), (x + .4 * r, y + .34 * r))]
        return o

    # 1 · el arranque del reel, con el logo de Claude y el título desde el primer fotograma
    LW = 176
    LOGOS = {1: (712, 540), 2: (96, 540), 3: (712, 540)}[g.aspecto]
    if GA:
        # la tienda, cerrada con dos tablones, y Claude, que es quien la para. Leído el título, la cámara se abre: era un dibujo que está a su lado
        g.esc["negro"] = G.Lamina()
        s_ = .34
        cx, cy, cw, ch = 672, 880, 258, 192
        def corte(p, cx=cx, cy=cy, cw=cw, ch=ch):
            e = p ** 2.2
            return M.redondeado(cx * (1 - e), cy * (1 - e), cw + (W - cw) * e, ch + (H - ch) * e, 26 * (1 - e) + 1)
        c = g.portal("ga", "prota", "negro", (cx - s_ * 160, cy - s_ * 240, s_ * W, s_ * H), [("salir", abre, .56)], corte, abre=(-2, -1.9), viaja=True)
        brota(g.esc["prota"], abre + .35, .24)
        qg = (f0, .001)
        ga = "dentro:ga"
        g.pinta(D.pon("tienda", 540, 780, 520), -1, .001, ga, qg, 14, crece=.4)
        for i, (x0, y0, x1, y1) in enumerate(((190, 330, 890, 750), (890, 330, 190, 750))):
            d_ = np.array([x1 - x0, y1 - y0], float)
            d_ /= np.hypot(*d_)
            n_ = np.array([-d_[1], d_[0]]) * 34
            for k_, (a_, b_) in enumerate(((np.array([x0, y0], float), np.array([540., 540]) - d_ * 128), (np.array([540., 540]) + d_ * 128, np.array([x1, y1], float)))):
                tb = np.array([a_ + n_, b_ + n_, b_ - n_, a_ - n_, a_ + n_])
                cl = a_ + d_ * 34 if k_ == 0 else b_ - d_ * 34
                g.pinta([T.tiembla(T.remuestrea(tb, 14), 2, 90, 4 + i + 2 * k_), D.arco(*cl, 7)], .16 + .2 * i + .1 * k_, .1, ga, qg, 15, tapa=tb, crece=.4)
        lg = M.redondeado(440, 440, 200, 200, 44)
        g.pinta([T.tiembla(np.vstack([lg, lg[:2]]), 1.4, 80, 3)], -1, .001, ga, qg, 13, tapa=lg, crece=.4)
        y0_, y1_ = g.titular_centro(("CASI ABRO", "UNA TIENDA", "SIN FUTURO"), abre + .13, caja=(850, 1350), alto=160, esp=ga, quita=.1)
        g.raya(T.subrayado(230, y1_ + 6, 620, True), .1, abre - .3, ga, con=.02, nuevo=True, g=15, queda=(abre + .13, .1), borra=(abre + .13, .1))
        g.raya(T.tiembla(T.remuestrea(np.vstack([corte(0), corte(0)[:2]]), 12), 2, 90, 3), abre + .5, abre + .8, "en:prota", con=.02, nuevo=True, g=11, queda=(f0, .004))
        g.sin_sub = abre + .4
    elif GN:
        gancho(g, GN, abre, f0, LG)
    else:
        c = g.arranque_reel(abre, caja=(480, 860), aire=100, vuelta=.62, luego={1: lambda: hk("negocio") - .06, 2: lambda: hk("producto") - .06, 3: lambda: hk("tienda") - .06, 4: lambda: hk("IA") + .3, 5: lambda: hk("estudiante") - .06}[g.hook]())
    if GA or not GN:
        c.cierra = (f0, f0 + .002)
    for esc_, a, b in (("negro", -2, abre + .46), ("prota", abre + .46, f0))[1 if GN else 0:]:
        aro = icono("cl-" + esc_, esc_, *LOGOS, LW, a, b)
    lineas = {1: [("CASI ABRO", 262, 82), ("UNA TIENDA", 356, 82), ("QUE NO IBA", 1370, 74), ("A FUNCIONAR", 1458, 86)],
              2: [("1.000 PERSONAS", 262, 80), ("FALSAS HAN VISITADO", 354, 80), ("MI TIENDA ANTES", 1370, 74), ("DE ABRIRLA", 1458, 86)],
              3: [("ESTA IA ME DIJO", 272, 74), ("DÓNDE NO", 366, 74), ("ABRIR", 1370, 74), ("MI TIENDA", 1458, 86)],
              4: [("MI TIENDA YA", 262, 82), ("TIENE QUEJAS", 356, 82), ("Y TODAVÍA", 1370, 74), ("NO HA ABIERTO", 1458, 86)],
              5: [("IBA A ALQUILAR", 262, 82), ("UN LOCAL", 356, 82), ("Y UNA IA", 1370, 74), ("ME FRENÓ", 1458, 86)]}[g.hook]
    if not GN:
        g.titular(lineas, -1, dur=.001, quita=(f0, .001))
    q1h = (f0, .004)
    P1 = "en:prota"

    def dib(d, x, y, h, a, b, nuevo=False, **k):
        """Un dibujo del banco: el contorno lo traza la línea, y el resto sale con él."""
        o = D.pon(d, x, y, h, **k)
        g.raya(o[0], a, b, P1, con=.02 if nuevo else .1, nuevo=nuevo, g=11, queda=q1h)
        if len(o) > 1:
            g.pinta(o[1:], b - .08, .18, P1, q1h, 9)

    def estudiante(x, y, r, a, **k):
        cara(P1, x, y, r, a, q1h, ("birrete", "gafas"), linea=True, dur=.24, **k)

    if g.hook == 1:
        if not GN:
            dib("tienda", 800, 1010, 210, hk("negocio") - .06, hk("negocio") + .3, True)
        estudiante(180, 850, 84, hk("estudiante") - .06 if not GN else abre + .82, con=.02, nuevo=True)
        g.pinta(D.pon("portatil", 180, 1100, 130), hk("sacó") - .06 if not GN else abre + 1.12, .3, P1, q1h, 9)
        g.raya(aro, hk("IA") - .1, hk("IA") + .16, P1, con=.02, nuevo=True, g=10)
        g.pinta(D.rayos(LOGOS[0] + LW / 2, LOGOS[1] + LW / 2, 128, 162, 8, 0, 360), hk("locura") - .06, .16, P1, q1h, 9)
    if GN[:1] == "2":
        g.raya(aro, hk("IA") - .12, hk("IA") + .16, P1, con=.02, nuevo=True, g=10)
        dib("bombilla", 184, 1010, 200, hk("con") - .06, hk("herramienta") + .1)
        g.pinta(D.rayos(184, 880, 118, 150, 5, 200, 340), hk("herramienta") + .1, .16, P1, q1h, 9)
    elif g.hook == 2:
        dib("paquete", 804, 760, 200, hk("producto") - .06, hk("producto") + .3, True)
        g.raya(T.recto(T.curva([(748, 860), (764, 806), (812, 792), (852, 830), (840, 876), (806, 906), (802, 950)]), 800), hk("sabes") - .06, hk("si") + .14, P1, con=.12, g=15, queda=(hk("vender") - .06, .06))
        g.pinta(T.recto([D.arco(802, 986, 7)], 800), hk("si") + .1, .08, P1, (hk("vender") - .06, .06), 15)
        g.raya(D.pon("tic", 756, 970, 130)[0], hk("vender") - .04, hk("vender") + .16, P1, con=.1, g=15, queda=q1h)
        eq = D.pon("equis", 860, 960, 100)
        g.raya(eq[0], hk("no", 2) - .1, hk("no", 2) + .02, P1, con=.08, g=15, queda=q1h)
        g.raya(eq[1], hk("no", 2) + .08, hk("no", 2) + .2, P1, con=.05, g=15, queda=q1h)
        g.raya(aro, hk("IA") - .12, hk("IA") + .16, P1, con=.02, nuevo=True, g=10)
        dib("bombilla", 184, 1010, 200, hk("con") - .06, hk("herramienta") + .1)
        g.pinta(D.rayos(184, 880, 118, 150, 5, 200, 340), hk("herramienta") + .1, .16, P1, q1h, 9)
    if GN[:1] == "3":  # lo que ya ha dicho no se repite: Japón, y lo que viene después
        dib("torii", 184, 1140, 140, abre + .58, abre + .84, True)
        estudiante(800, 860, 80, hk("estudiante") + .06, con=.02, nuevo=True)
        g.raya(aro, hk("IA") - .1, hk("IA") + .16, P1, con=.12, g=10)
        dib("ojo", 800, 1080, 90, hk("predice") - .1, hk("predice") + .2)
    elif g.hook == 3:
        dib("tienda", 190, 790, 190, hk("tienda") - .06, hk("tienda") + .26, True)
        dib("jamon", 184, 950, 110, hk("jamón") - .04, hk("jamón") + .2)
        dib("torii", 184, 1140, 140, hk("Japón") - .1, hk("Japón") + .16)
        estudiante(800, 860, 80, hk("estudiante") - .06, con=.02, nuevo=True)
        g.raya(aro, hk("IA") - .1, hk("IA") + .16, P1, con=.12, g=10)
        dib("ojo", 800, 1080, 90, hk("predice") - .1, hk("predice") + .2)
    if GN[:1] == "4":
        g.raya(D.pon("tic", 762, 960, 140)[0], hk("funcionar") - .04, hk("funcionar") + .18, P1, con=.02, nuevo=True, g=15, queda=q1h)
        eq = D.pon("equis", 862, 948, 100)
        g.raya(eq[0], hk("no") - .16, hk("no") - .04, P1, con=.08, g=15, queda=q1h)
        g.raya(eq[1], hk("no") + .02, hk("no") + .14, P1, con=.05, g=15, queda=q1h)
    elif g.hook == 4:
        g.raya(aro, hk("IA") + .28, hk("puede") + .24, P1, con=.02, nuevo=True, g=10)
        dib("ojo", 190, 690, 110, hk("predecir") - .06, hk("predecir") + .24, True)
        dib("paquete", 190, 920, 170, hk("siguiente") + .1, hk("producto") + .14)
        g.raya(D.pon("tic", 762, 960, 140)[0], hk("funcionar") - .04, hk("funcionar") + .18, P1, con=.02, nuevo=True, g=15, queda=q1h)
        eq = D.pon("equis", 862, 948, 100)
        g.raya(eq[0], hk("no") - .16, hk("no") - .04, P1, con=.08, g=15, queda=q1h)
        g.raya(eq[1], hk("no") + .02, hk("no") + .14, P1, con=.05, g=15, queda=q1h)
    if g.hook == 5:
        estudiante(800, 640, 88, hk("estudiante") - .06 if not GN else abre + .58, con=.02, nuevo=True)
        dib("paquete", 804, 990, 190, hk("producto") - .06 if not GN else abre + .86, hk("producto") + .3 if not GN else abre + 1.02)
        g.raya(aro, hk("IA") - .1, hk("IA") + .18, P1, con=.02, nuevo=True, g=10)
        g.raya(T.recto(T.curva([(136, 880), (152, 826), (200, 812), (240, 850), (228, 896), (194, 926), (190, 970)]), 188), hk("preguntarle") - .06, hk("preguntarle") + .3, P1, con=.1, g=15, queda=(hk("clientes") - .1, .06))
        g.pinta(T.recto([D.arco(190, 1006, 7)], 188), hk("preguntarle") + .26, .08, P1, (hk("clientes") - .1, .06), 15)
        g.raya(D.dialogo(84, 780, 210, 130, 1, 34), hk("clientes") - .08, hk("clientes") + .24, P1, con=.02, nuevo=True, g=10, queda=q1h)
        g.pinta(D.letras(116, 826, 146, 2, 40, .6, 7), hk("clientes") + .1, .16, P1, q1h, 9)
        g.pinta(D.multitud(96, 1020, 44, 78, 5, 3, 76, 5), hk("clientes"), .4, P1, q1h, 6, masa=True)

    # 2 · 80.000 estrellas en GitHub
    q2 = (sal_red - .02, .06)
    k_ = g.alt('estrellas', 1)
    if k_ == 0:
        est = D.pon("estrella", 800, 730, 380)[0]
        g.raya(est, toma(1) + .03, en("80.000") - .04, P1, con=.02, nuevo=True, g=12, queda=q2)
    else:
        # la copa, encima de la cuenta
        copa = T.une(T.curva([(712, 440), (722, 560), (770, 620), (790, 634)]), [(790, 634), (790, 682), (738, 706)], [(738, 706), (862, 706), (810, 682), (810, 634)], T.curva([(810, 634), (830, 620), (878, 560), (888, 440)]), [(888, 440), (712, 440)])
        g.raya(T.tiembla(copa, 1.6, 90, 6), toma(1) + .03, en("80.000") - .04, P1, con=.02, nuevo=True, g=12, queda=q2)
        g.pinta([T.curva([(714, 466), (654, 470), (660, 560), (738, 584)]), T.curva([(886, 466), (946, 470), (940, 560), (862, 584)])] + D.pon("estrella", 800, 580, 100), en("80.000") - .1, .2, P1, q2, 10)
    a8 = en("80.000")
    g.cuenta([(s, a8 + .07 * i) for i, s in enumerate(("10.000", "25.000", "40.000", "60.000", "80.000"))], 762, 98, P1, q2, x=790)
    g.pinta([p for i, (x, y, h) in enumerate(((600, 420, 70), (1000 - 14, 400, 60), (610, 700, 56), (990, 690, 66), (800, 330, 52))) for p in D.pon("estrella", x, y, h, semilla=i)], en("estrellas") - .06, .3, P1, q2, 8)
    dv = D.pon("portatil", 800, 1160, 190) if g.alt("github") else D.pon("codigo", 800, 1160, 210)
    g.raya(dv[0], en("estrellas") + .1, en("GitHub") - .06, P1, con=.12, g=10, hasta=q2[0], recoge=.2)
    g.pinta(dv[1:], en("en"), .2, P1, q2, 10)

    # 3 · la red social: él es el centro; la línea va y viene, y se llena de gente que comenta
    R_, hx, hy, hr = "red", 540, 660, 156
    q3 = (ent_red + .56, .004)
    hub = T.tiembla(D.arco(hx, hy, hr, a=-90, b=270), 1.6, 90, 7)
    red = g.en_forma("red", hub, (hx, hy), hr, 470, [("salir", sal_red, .6), ("entrar", ent_red, .62)], toma(2) + 1.0, abre=(-1, -.9), cierra=(ent_red + .64, ent_red + .641), pega=g.mundo.e[R_])
    g.raya(T.tiembla(D.arco(hx, hy, hr + 7, a=-90, b=270), 1.6, 90, 7), sal_red + .1, sal_red + .5, R_, con=.02, nuevo=True, g=10, queda=q3)
    NO = [(210, 370), (540, 334), (870, 370), (932, 660), (870, 950), (540, 1000), (210, 950), (148, 660)]
    NR = 64
    otra_red = g.alt("red")
    if otra_red:  # dos columnas de perfiles, con su foto cuadrada
        NO = [(186, 330), (894, 330), (894, 560), (894, 790), (894, 1020), (186, 1020), (186, 790), (186, 560)]

    def cabo(p):
        v = np.array(p, float) - [hx, hy]
        u = v / np.hypot(*v)
        return [tuple(np.array([hx, hy]) + u * (hr + 9)), tuple(np.array(p) - u * (NR + 4))]
    def nudo(i, p):
        a, b = cabo(p)
        u = math.degrees(math.atan2(hy - p[1], hx - p[0]))
        if otra_red:
            q = M.redondeado(p[0] - NR, p[1] - NR, 2 * NR, 2 * NR, 26)
            q = np.roll(q, -int(np.hypot(*(q - b).T).argmin()), 0)
            return [[a, b], T.tiembla(np.vstack([q, q[:1]]), 1.6, 70, 60 + i), [b, a]]
        return [[a, b], T.anillo(*p, NR, NR, 1.0, math.radians(u), 60 + i, 2, 0), [b, a]]
    a3, b3 = sal_red + .5, en("comentan") - .06
    g.raya(T.tiembla(T.une(*[q for i, p in enumerate(NO) for q in nudo(i, p)]), 1.0, 90, 5), a3, b3, R_, con=.04, g=9, queda=q3)
    LL = ("gorra", "gafas", None, "pelo-loco", None, "gorra", "gafas", None)
    for n_, z in ((0, NO),):
        g.pinta([q for i, p in enumerate(z) for q in gestos(*p, NR, 1) + (D.pon(LL[n_ + i], *p, NR, amp=1.2) if LL[n_ + i] and LL[n_ + i] not in D.TAPA else [])], a3 + (b3 - a3) * .9 / 8, (b3 - a3) * 1.0, R_, q3, 8, vivo=.35)
    for i in (0, 5):
        g.pinta(D.pon("gorra", *NO[i], NR, amp=1.2), a3 + (b3 - a3) * (i + 1) / 8, .14, R_, q3, 8, tapa=D.tapa("gorra", *NO[i], NR))
    GL = [(282, 262, -1), (612, 236, -1), (934, 250, -1), (930, 520, -1), (926, 830, -1), (618, 890, -1), (276, 840, -1), (206, 540, -1)]
    if otra_red:
        GL = [(264, 236, -1), (716, 236, 1), (716, 470, 1), (716, 700, 1), (716, 930, 1), (264, 930, -1), (264, 700, -1), (264, 470, -1)]
    for k, i in enumerate((1, 3, 5, 6) if otra_red else (0, 4, 6)):
        x, y, l = GL[i]
        x = min(x, 900)
        g.pinta([D.dialogo(x, y, 108, 66, l, 20), D.L((x + 24, y + 26), (x + 84, y + 26)), D.L((x + 24, y + 44), (x + 62, y + 44))], en("comentan") - .06 + .16 * k, .12, R_, q3, 7.4, tapa=D.dialogo(x, y, 108, 66, l, 20))
    pq = D.pon("paquete", 540, 1240, 140)
    g.pinta(pq, en("tu") - .04, .4, R_, q3, 9)

    # 4 · una tienda de jamón en Japón
    q4 = (sal_pla + .02, .06)
    if not g.alt("puesto"):
        ti = D.pon("tienda", 800, 1180, 320)
        g.raya(ti[0], en("quieres") - .06, en("tienda") - .06, P1, con=.02, nuevo=True, g=11, queda=q4)
        g.pinta(ti[1:], en("abrir"), .3, P1, q4, 9)
        ja = D.pon("jamon", 800, 800, 190)
        g.pinta(ja, en("jamón") - .1, .34, P1, q4, 9.6)
    else:
        # un puesto de mercado, con los jamones colgados
        pu = T.une([(660, 1180), (660, 940), (630, 940), (690, 800), (910, 800), (970, 940), (940, 940), (940, 1180), (660, 1180)])
        g.raya(T.tiembla(pu, 1.6, 90, 7), en("quieres") - .06, en("tienda") - .06, P1, con=.02, nuevo=True, g=11, queda=q4)
        g.pinta([D.L((660, 940), (940, 940)), D.L((640, 1096), (960, 1096)), T.une(*[D.arco(664 + 68 * k, 940, 34, 26, a=180, b=0) for k in range(5)])] + [D.L((690 + 44 * k, 804), (630 + 68 * k, 936)) for k in range(1, 5)] + [D.L((700 + 50 * k, 1112), (700 + 50 * k, 1166)) for k in range(5)], en("abrir"), .3, P1, q4, 8.4)
        g.pinta([q for x in (730, 870) for q in D.pon("jamon", x, 1088, 104)], en("jamón") - .1, .34, P1, q4, 8.4)
    k_ = g.alt('japon', 1)
    if k_ == 0:
        to = D.pon("torii", 800, 560, 250)
        g.raya(to[0], en("en", 2) - .02, en("Japón") + .12, P1, con=.16, g=11, hasta=q4[0], recoge=.2)
        g.pinta(to[1:], en("Japón") - .06, .22, P1, q4, 10)
    else:
        # el monte Fuji, con su nieve y su sol
        fu = T.une(T.curva([(964, 560), (900, 480), (850, 390), (836, 360)]), [(836, 360), (764, 360)], T.curva([(764, 360), (750, 390), (700, 480), (636, 560)]), [(636, 560), (964, 560)])
        g.raya(T.tiembla(fu, 1.6, 90, 7), en("en", 2) - .02, en("Japón") + .12, P1, con=.16, g=11, hasta=q4[0], recoge=.2)
        g.pinta([D.L((728, 432), (760, 460), (782, 430), (804, 462), (826, 428), (872, 432)), D.arco(930, 340, 44)], en("Japón") - .06, .22, P1, q4, 9)

    # 5 · mil japoneses de distintas edades, gustos y costumbres
    PL, TI = "plaza", "escaparate"
    g.mundo.lado(PL, R_, 0, 1.5)
    g.mundo.lado(TI, PL, 1, 0)
    g.mundo.salta(ent_red + .8, PL)
    q5 = (va_tie + .6, .004)
    Re = (92, 262, 232, 232 * 16 / 9)
    ven = g.portal("plaza", "hondo", "prota", Re, [("salir", sal_pla, .62)], radio=26, pega=g.mundo.e[PL], cierra=(va_tie + .6, va_tie + .601))
    g.raya(enmarca(ven, 1, 9, 2.6, 13, 5, 16, 26, "derecha"), sal_pla + .04, sal_pla + .5, "fuera:plaza", con=.02, nuevo=True, queda=q5, g=9)
    if g.alt("japoneses"):
        g.pinta(cabecitas([(410 + 88 * c + 44 * (f_ % 2), 318 + 84 * f_) for f_ in range(4) for c in range(7 - f_ % 2)], 34), en("genera") - .02, .8, PL, q5, 6.4, masa=True)
    else:
        g.pinta(D.multitud(410, 320, 77, 118, 8, 3, 104, 4), en("genera") - .02, .8, PL, q5, 6.4, masa=True)
    suelo = 1196
    g.raya(T.tiembla(D.L((1000, suelo + 6), (80, suelo + 6)), 2, 90, 6), en("mil") + .1, en("japoneses") + .3, PL, con=.12, g=9, queda=q5)
    sal = lambda t: .42 * suave((t - en("costumbres")) / .26) * (1 - suave((t - en("costumbres") - .62) / .22))
    TR = [(210, 270, "gorra", "disco"), (530, 390, None, "corazon"), (850, 350, "gafas", "taza")]
    if g.alt("gustos"):  # otras edades y otros gustos
        TR = [(210, 310, "auriculares", "disco"), (530, 280, None, "taza"), (850, 390, "gafas", "corazon")]
    for i, (x, h, ll, gu) in enumerate(TR):
        a = en("distintas") - .04 + .24 * i
        f = Figura(g, PL, x, suelo, h, lambda t, x=x, h=h, i=i: (x - .25 * h + (150 * sal(t) if i == 2 else 0), suelo - .36 * h), lambda t, x=x, h=h, i=i: (x + .25 * h + (90 * sal(t) if i == 2 else 0), suelo - .36 * h), inclina=(lambda t: sal(t)) if i == 2 else 0.0)
        g.raya(f.trazo, a, a + .3, PL, con=.12, g=9, queda=q5)
        q0 = f(0)
        cx, cy, r = *q0.cara, q0.r
        pelo = [T.curva([(cx - r * .98, cy + 1.0 * r), (cx - 1.16 * r, cy), (cx - .7 * r, cy - .92 * r), (cx, cy - 1.18 * r), (cx + .7 * r, cy - .92 * r), (cx + 1.16 * r, cy), (cx + .98 * r, cy + 1.0 * r)]), T.curva([(cx - .86 * r, cy - .3 * r), (cx, cy - .56 * r), (cx + .86 * r, cy - .3 * r)])] if i == 1 else []
        baston = [D.C((x + .25 * h - 14, suelo - .40 * h), (x + .25 * h + 14, suelo - .44 * h), (x + .25 * h + 16, suelo - .36 * h)), D.L((x + .25 * h + 16, suelo - .38 * h), (x + .25 * h + 18, suelo))] if i == 2 else []
        g.pinta([lambda t, f=f, k=k: g.gesto(f, t, 0.0, .1)[k] for k in range(3)] + pelo + baston, a + .22, .2, PL, q5, 8.4, vivo=.35)
        if ll:
            g.pinta(D.pon(ll, *q0.cara, q0.r, amp=1.2), a + .26, .14, PL, q5, 8, mov=lambda t, f=f, q0=q0: M.afin(1, *(f(t).cara - q0.cara)), tapa=D.tapa(ll, *q0.cara, q0.r) if ll in D.TAPA else None)
    g.pinta([q for x, h, _, gu in TR for q in D.pon(gu, x, suelo - h - 46, 110)], en("gustos") - .16, .5, PL, q5, 9)

    # 6 · y a todos les enseña tu tienda: el escaparate, con todos delante; por la puerta se entra
    g.mundo.va(va_tie, TI, .6)
    q6 = (ent_tie + .6, .004)
    SU = 1070
    k_ = g.alt('escaparate', 1)
    if k_ == 0:
        fach = T.une([(120, SU), (160, SU), (160, 520), (110, 500), (190, 330), (890, 330), (970, 500), (920, 520), (920, SU), (120, SU)])
        g.raya(T.tiembla(fach, 1.8, 90, 8), va_tie + .16, en("todos") + .22, TI, con=.1, g=11, queda=q6)
        g.pinta([T.une(*[D.arco(171.5 + 122.9 * k, 502, 61.4, 44, a=180, b=0) for k in range(7)])] + [D.L((233 + 122.9 * k, 502), (290 + 100 * k, 332)) for k in range(6)], en("todos"), .3, TI, q6, 9)
    else:
        # la misma tienda, con su tejado japonés y sus farolillos
        fach = T.une([(120, SU), (170, SU), (170, 520)], T.curva([(170, 520), (120, 520), (76, 480)]), T.curva([(76, 480), (190, 446), (300, 330)]), [(300, 330), (780, 330)], T.curva([(780, 330), (890, 446), (1004, 480)]), T.curva([(1004, 480), (960, 520), (910, 520)]), [(910, 520), (910, SU), (120, SU)])
        g.raya(T.tiembla(fach, 1.8, 90, 8), va_tie + .16, en("todos") + .22, TI, con=.1, g=11, queda=q6)
        g.pinta([D.L((170, 520), (910, 520))] + [D.L((300 + 120 * k, 340), (300 - 60 + 150 * k, 512)) for k in range(5)] + [p for x in (120, 960) for p in (D.L((x, 512), (x, 548)), D.arco(x, 592, 32, 44), D.L((x - 30, 580), (x + 30, 580)), D.L((x - 30, 606), (x + 30, 606)))], en("todos"), .3, TI, q6, 8.4)
    vx, vy, vw, vh = 212, 600, 350, 320
    g.pinta([T.marco(vx, vy, vw, vh, 12, 1, 0, "izquierda", 14, 2)] + D.pon("jamon", vx + vw / 2 - 6, vy + vh - 40, 190), en("todos") + .24, .5, TI, q6, 9.4)
    dx, dy, dw, dh = 640, 600, 220, SU - 600
    g.portal("puerta", "hondo", "prota", (dx, dy, dw, dw * 16 / 9), [("entrar", ent_tie, .62)], lambda p: M.redondeado(dx, dy, dw, dh + (dw * 16 / 9 - dh) * p, 8 * (1 - p) + 1), R0=(dx + dw / 2 - 1080 * .125, dy - 20, 1080 * .25 * 1.1, 1920 * .25 * 1.1), abre=(en("tu", 2) - .1, en("tu", 2) + .06), pega=g.mundo.e[TI], cierra=(ent_tie + .62, ent_tie + .621))
    g.raya(T.marco(dx - 6, dy - 6, dw + 12, dh + 10, 10, 1, 0, "derecha", 24, 2), en("tu", 2) - .08, en("tienda", 2) + .12, "fuera:puerta", con=.1, g=10, queda=q6)
    g.pinta(D.multitud(130, 1200, 84, 90, 11, 1, 150, 9), en("a") - .02, .4, TI, q6, 7, masa=True)

    # 7 · uno dice que es muy caro
    q7 = (otro, .004)
    X_ = 800
    caro = en("caro") - .16
    cara(P1, X_, 460, 118, toma(7) + .3, q7, "gafas", animo=lambda t: -1 if t > caro - .5 else 1, g_=10, linea=True, con=.02, nuevo=True, dur=.26)
    k_ = g.alt('caro', 1)
    mx = 34 if VA.LETRA == "D" else 0  # en la D la punta de la etiqueta rozaba las gafas
    if k_ == 0:
        et = D.pon("etiqueta", X_ - 6 + mx, 830, 200)
        g.raya(et[0], en("500") - .1, en("500") + .3, P1, con=.16, g=11, queda=q7)
        g.pinta(et[1:], en("500") + .2, .1, P1, q7, 9)
    else:
        # el tique de la compra
        tq = T.une([(668, 650), (988, 650), (988, 832)], [(988 - 40 * k, 832 + (26 if k % 2 else 0)) for k in range(1, 9)], [(668, 832), (668, 650)])
        g.raya(T.tiembla(tq, 1.4, 90, 6), en("500") - .1, en("500") + .3, P1, con=.16, g=11, queda=q7)
        g.pinta([D.L((700, 808), (840, 810)), D.L((890, 808), (950, 808))], en("500") + .2, .1, P1, q7, 9)
    ph, py_, pdx = (92, 690, 24) if not VA.LETRA else (70, 696, 38) if k_ == 0 else (82, 692, 28)  # que quepa entre el agujero y el borde
    g.titular([("500 €", py_, ph, en("500") + .02, .3)], 0, quita=q7, esp=P1, x=X_ + pdx + mx)
    if not g.alt("bolsillo"):
        ja = D.pon("jamon", X_, 1170, 260)
        g.raya(ja[0], en("un", 3) - .06, en("jamón", 2) + .1, P1, con=.16, g=11, queda=q7)
        g.pinta(ja[1:], en("jamón", 2), .2, P1, q7, 9)
        eq = D.pon("equis", X_, 1190, 300)
        g.raya(eq[0], en("muy") - .02, en("muy") + .16, P1, con=.1, g=17, queda=q7)
        g.pinta([eq[1]], caro + .06, .2, P1, q7, 17)
    else:
        # el jamón, y su cartera, vacía: sale una mosca
        g.pinta(D.pon("jamon", X_ - 6, 1006, 130), en("un", 3) - .06, .3, P1, q7, 9)
        ca = T.une([(936, 1050), (936, 1190), (664, 1190), (664, 1034), (906, 1034), (936, 1050)], [(936, 1050), (664, 1050)])
        g.raya(T.tiembla(ca, 1.6, 90, 7), en("jamón", 2) - .06, en("jamón", 2) + .26, P1, con=.16, g=12, queda=q7)
        g.pinta([D.caja(866, 1096, 70, 50, 12), D.arco(890, 1121, 7)], en("muy") - .1, .12, P1, q7, 9)
        g.pinta([T.curva([(760, 1128), (732, 1086), (716, 1118), (748, 1146), (770, 1110), (752, 1080)]), D.arco(752, 1072, 7), D.L((744, 1070), (728, 1058)), D.L((760, 1070), (776, 1058))], caro - .02, .24, P1, q7, 9)

    # y otro, que le encanta: ya está esperando en la puerta
    q8 = (toma(8) - .004, .004)
    q8a = (en("estaba") - .1, .1)
    cara(P1, X_, 440, 118, otro + .03, q8, "pelo-loco", g_=10, linea=True, con=.1, dur=.26)
    k_ = g.alt('encanta', 1)
    if k_ == 0:
        co = D.pon("corazon", X_, 850, 250)[0]
        g.raya(co, en("encanta") - .1, en("encanta") + .26, P1, con=.14, g=13, queda=q8a)
    else:
        # tres corazones que le suben
        co = [D.pon("corazon", *q)[0] for q in ((X_ - 96, 900, 130), (X_ + 8, 760, 180), (X_ + 126, 900, 110))]
        g.raya(co[1], en("encanta") - .1, en("encanta") + .22, P1, con=.14, g=12, queda=q8a)
        g.pinta([co[0], co[2]], en("encanta") + .1, .24, P1, q8a, 11)
    g.pinta(D.pon("jamon", X_, 1160, 220), en("jamón", 3) - .1, .34, P1, q8a, 9.6)
    if not g.alt("espera"):
        ti = D.pon("tienda", X_ + 6, 1040, 290)  # la cola, en la puerta
        g.raya(ti[0], en("estaba") - .04, en("esperando") + .1, P1, con=.12, g=11, queda=q8)
        g.pinta(ti[1:], en("esperando"), .3, P1, q8, 9)
        g.pinta([T.monigote(664 + 58 * k, 1226, 150, [.15, .5, 0, .8, .3][k], 11 + k) for k in range(5)], en("esperando") + .14, .6, P1, q8, 8)
    else:
        # los días tachados en el calendario, hasta que abre la tienda
        g.raya(T.tiembla(T.une(T.marco(662, 640, 280, 270, 24, 1, 0, "derecha", 14, 2), [(942, 706), (662, 706)]), 1.4, 90, 6), en("estaba") - .04, en("esperando") + .1, P1, con=.12, g=11, queda=q8)
        dias = [(712 + 60 * c, 752 + 56 * f_) for f_ in range(3) for c in range(4)]
        g.pinta([D.L((718 + 84 * k, 618), (718 + 84 * k, 664)) for k in (0, 2)] + [D.L((x - 14, y - 14), (x + 14, y + 14)) for x, y in dias[:-1]] + [D.L((x + 14, y - 14), (x - 14, y + 14)) for x, y in dias[:-1]], en("esperando"), .6, P1, q8, 8, masa=True)
        g.pinta([D.arco(*dias[-1], 24, a=-90, b=270)], en("abran") - .04, .14, P1, q8, 10)
        g.pinta(D.pon("tienda", X_, 1196, 220), en("abran") + .04, .34, P1, q8, 9)

    # 8 · y así con mil: la multitud; y cae a la hoja del informe
    q9 = (baja + .7, .004)
    if not g.alt("mil"):
        mu = D.multitud(610, 420, 78, 150, 6, 5, 138, 21)
        g.pinta(mu, toma(8) + .02, .6, P1, q9, 7, masa=True)
        g.raya(T.anillo(X_, 700, 236, 470, 1.04, -1.4, 17, 3.0), toma(8) + .04, en("ellos") + .1, P1, con=.1, g=11)
    else:
        # un corro de caras que va creciendo
        co_ = [(784 + r_ * math.cos(a_), 720 + 1.5 * r_ * math.sin(a_)) for r_, n_ in ((0, 1), (72, 6), (138, 12), (200, 17)) for a_ in np.linspace(0, 2 * math.pi, n_, endpoint=False) + r_]
        g.pinta(cabecitas(co_, 25), toma(8) + .02, .7, P1, q9, 6.6, masa=True)
        g.raya(T.anillo(784, 720, 236, 344, 1.04, -1.4, 17, 3.0), toma(8) + .04, en("ellos") + .1, P1, con=.1, g=11)
    IN = "informe"
    g.mundo.lado(IN, TI, 0, 2)
    g.mundo.salta(ent_tie + .9, IN)
    hx0, hy0, hw, hh = 180, 270, 720, 930
    cae = T.tiembla(T.curva([(860, 260 - H), (980, 700 - H), (1000, 1300 - H), (990, -200), (940, 120), (hx0 + hw - 4, hy0 + 90)]), 3, 120, 31)
    g.pasos.append(Paso("baja", "prota", "hondo", baja, .58, fino=3))
    g.raya(cae, baja - .04, baja + .46, IN, con=.02, nuevo=True, ritmo=ritmo_y(cae), recoge=.3)
    qi = (ent_inf + .56, .004)
    hoja = T.une([(hx0 + hw, hy0 + 90), (hx0 + hw, hy0 + hh), (hx0, hy0 + hh), (hx0, hy0), (hx0 + hw - 90, hy0), (hx0 + hw, hy0 + 90), (hx0 + hw - 90, hy0 + 90), (hx0 + hw - 90, hy0)])
    g.raya(T.tiembla(hoja, 1.8, 90, 8), baja + .47, en("informe") + .16, IN, con=.02, g=11, queda=qi)
    px, py, pr = 540, 580, 176
    g.pinta(D.letras(hx0 + 70, hy0 + 74, 330, 2, 46, .6, 7), en("informe") - .1, .24, IN, qi, 9)
    pie = T.tiembla(D.arco(px, py, pr, a=-90, b=270), 1.6, 90, 9)
    g.raya(pie, en("cuántos") - .1, toma(9) + .06, IN, con=.12, g=11, queda=qi)
    corte_ = np.radians([-90, 50])
    bo = [(px + pr * math.cos(a), py + pr * math.sin(a)) for a in corte_]

    ray = [T.une([bo[0], (px, py), bo[1]])]
    for a in np.radians(np.arange(62, 268, 15)):
        ray.append(D.L((px + 34 * math.cos(a), py + 34 * math.sin(a)), (px + (pr - 20) * math.cos(a), py + (pr - 20) * math.sin(a))))
    if g.alt("tarta"):  # ocho caras: a tres les gusta y a cinco no
        ray = [T.une([bo[0], (px, py), bo[1]])] + cabecitas([(px + 118 * math.cos(a), py + 118 * math.sin(a)) for a in np.radians(np.arange(8) * 45 - 67.5)], 33, lambda k: 1 if k < 3 else -1)
    g.pinta(ray, en("ellos", 2) - .06, .5, IN, (ent_inf - .1, .08), 9)
    cara(IN, 330, 900, 74, en("comprarían") - .1, qi, "pelo-loco", g_=9)
    k_ = g.alt('comprarian', 1)
    if k_ == 0:
        g.raya(D.pon("tic", 330, 1130, 130)[0], en("comprarían") + .16, en("comprarían") + .4, IN, con=.12, g=16, queda=qi)
    else:
        # se lleva su bolsa
        g.raya(T.tiembla(T.une([(270, 1050), (390, 1050), (404, 1184), (256, 1184), (270, 1050)]), 1.4, 80, 6), en("comprarían") + .16, en("comprarían") + .4, IN, con=.12, g=11, queda=qi)
        g.pinta([D.arco(330, 1050, 34, 40, a=180, b=360)] + D.pon("tic", 330, 1124, 64), en("comprarían") + .34, .14, IN, qi, 10)
    cara(IN, 740, 900, 74, en("los") - .06, qi, "gafas", animo=-1, g_=9)
    eq = D.pon("equis", 740, 1120, 110)
    g.raya(eq[0], en("no", 1) - .04, en("no", 1) + .1, IN, con=.1, g=16, queda=(en("por", 3) - .06, .08))
    g.pinta([eq[1]], en("no", 1) + .13, .14, IN, (en("por", 3) - .06, .08), 16)
    if VA.N:  # en la aprobada, media equis se queda encima del precio
        g.L[-1].borra = (en("por", 3) - .06, .08)
    if g.alt("porque"):  # lo que ha contestado
        g.pinta([D.dialogo(612, 1010, 250, 132, 1, 34)], en("por", 3) - .02, .3, IN, qi, 9)
        XP, YP = 737, 1048
    else:
        XP, YP = (754, 1060) if not VA.LETRA else (760, 1064)
        et = D.pon("etiqueta", 734, 1150, 130)
        g.pinta(et, en("por", 3) - .02, .3, IN, qi, 9)
    g.titular([("500 €", YP, 43 if VA.LETRA else 56, en("no", 2) - .1, .2)], 0, quita=qi, esp=IN, x=XP)
    g.en_forma("pie", D.arco(px, py, pr - 3, a=-90, b=270), (px, py), pr - 3, 470, [("entrar", ent_inf, .64)], ent_inf + .3, dentro="cerca", abre=(ent_inf - .1, ent_inf + .02), pega=g.mundo.e[IN], tarda=1.5)

    # 10 · puedes entrar a los que más te llaman la atención
    C1 = "en:cerca"
    GX, GY = (684, 856), (440, 670, 900)
    q10 = (sal_cha + .02, .08)
    ata = en("atención") - .1
    a10, b10 = toma(10) + .34, en("clientes") + .1
    LC = ("gafas", "gorra", None, "pelo-loco", "auriculares", "gafas")
    marco_ = T.tiembla(T.une(T.marco(588, 318, 366, 712, 34, 1, 0, "derecha", 41, 2.4)), 1.2, 90, 4)
    g.raya(marco_, a10 - .04, en("todo") + .3, C1, con=.02, nuevo=True, g=11, queda=q10)
    TX, TY = 856, 670
    if not g.alt("perfiles"):
        for i in range(6):
            cara(C1, GX[i % 2], GY[i // 2], 62, a10 + .3 + (b10 - a10 - .3) * i / 6, q10 if i == 3 else (ata, .12), LC[i], g_=8, dur=.18, animo=-1 if i in (1, 4) else 1)
    else:
        # la lista de contactos, cada uno con lo suyo
        TX, TY = 676, 590
        for i in range(4):
            y = 426 + 164 * i
            cara(C1, 676, y, 56, a10 + .3 + (b10 - a10 - .3) * i / 4, q10 if i == 1 else (ata, .12), ("gorra", "pelo-loco", "gafas", "auriculares")[i], g_=8, dur=.18, animo=-1 if i == 2 else 1)
            g.pinta(D.letras(764, y - 14, 160, 2, 38, .6, 5 + i), a10 + .5 + (b10 - a10 - .3) * i / 4, .16, C1, q10, 7.4)
    k_ = g.alt('atencion', 1)
    if k_ == 0:
        lup = T.lupa(TX, TY, 104)
        g.raya(lup, en("más", 2) - .1, en("llaman") + .24, C1, con=.12, g=12, queda=q10)
    else:
        # el cursor, y el aro que lo elige
        g.raya(T.anillo(TX, TY, 92, 88, 1.3, -.8, 42, 2.0), en("más", 2) - .1, en("llaman") + .16, C1, con=.12, g=12, queda=q10)
        g.pinta([T.cursor(TX + 44, TY + 50, 120)], en("llaman") + .1, .16, C1, q10, 11)

    # 11 · y entrevistarlos: él en una pantalla, el cliente enfrente
    CH = "charla"
    g.mundo.lado(CH, IN, 0, 2)
    g.mundo.salta(ent_inf + .9, CH)
    qc = (ent_cha + .6, .004)
    Rc = (84, 380, 400, 400 * 16 / 9)
    vc = g.portal("charla", "hondo", "cerca", Rc, [("salir", sal_cha, .6), ("entrar", ent_cha, .6)], radio=30, pega=g.mundo.e[CH])
    g.raya(enmarca(vc, 1, 9, 2.6, 13, 5, 16, 30, "derecha"), sal_cha + .04, sal_cha + .46, "fuera:charla", con=.02, nuevo=True, queda=qc, g=10)
    fx, fy, fh = 790, 1190, 640
    cli = Figura(g, CH, fx, fy, fh, (fx - 130, fy - 330), (fx + 150, fy - 240))
    g.raya(cli.trazo, sal_cha + .46, sal_cha + .84, CH, con=.06, g=10, queda=qc)
    k0 = cli(0)
    g.pinta([lambda t, i=i: g.gesto(cli, t, .5 * abs(math.sin(9 * (t - g.dt))), -.4)[i] for i in range(3)] + D.pon("pelo-loco", *k0.cara, k0.r, amp=1.2), sal_cha + .72, .2, CH, qc, 9, vivo=.35)
    mx, my = 590, 800  # el micrófono, de su pantalla al cliente
    k_ = g.alt('entrevista', 1)
    if k_ == 0:
        mic = T.une([(488, 960), (mx - 26, my + 40)], [(mx - 26, my + 40), (mx - 36, my + 14)], D.arco(mx + 10, my - 4, 44, a=170, b=530), [(mx - 6, my + 38), (488, 996)])
        g.raya(T.tiembla(mic, 1.2, 80, 5), en("personalmente") - .06, en("personalmente") + .24, CH, con=.14, g=10, queda=qc)
    else:
        # la libreta de las preguntas, entre los dos
        li = T.une(T.marco(506, 830, 150, 200, 14, 1, 0, "derecha", 5, 1.6), [(656, 866), (506, 866)])
        g.raya(T.tiembla(li, 1.2, 80, 5), en("personalmente") - .06, en("personalmente") + .24, CH, con=.14, g=10, queda=qc)
        g.pinta([D.L((530 + 34 * k, 814), (530 + 34 * k, 846)) for k in range(4)] + D.letras(528, 902, 106, 3, 42, .6, 9), en("personalmente") + .1, .2, CH, qc, 8)
    g.pinta([D.dialogo(520, 300, 250, 170, 1, 40)] + D.letras(560, 358, 170, 2, 52, .6, 7), en("personalmente") + .16, .3, CH, qc, 9.4)

    # 12 · comenta: el globo del comentario, y el vídeo de cómo usarlos
    a11 = ent_cha + .5
    if not g.alt("comenta"):
        g.raya(D.dialogo(566, 380, 440, 220, -1, 46), a11, a11 + .34, C1, con=.02, nuevo=True, g=11, queda=(99, .1))
    else:
        # la casilla de comentar, con su teclado
        g.raya(T.tiembla(T.marco(566, 416, 440, 142, 66, 1, 0, "derecha", 21, 2), 1.4, 90, 6), a11, a11 + .34, C1, con=.02, nuevo=True, g=11, queda=(99, .1))
        g.pinta([D.caja(574 + 54 * k + 20 * (f_ % 2), 596 + 52 * f_, 42, 40, 9) for f_ in range(3) for k in range(8 - f_ % 2)], a11 + .24, .3, C1, (99, .1), 6.4)
    g.titular([("CLIENTES", 456, 64, en("clientes", 2) - .06, .3)], 0, esp=C1, x=786, quita=(99, .1))
    k_ = g.alt('video', 1)
    if k_ == 0:
        pl = D.pon("play", 790, 990, 230)
        g.raya(pl[0], en("paso") - .06, en("cómo") + .16, C1, con=.14, g=11, queda=(99, .1))
        g.pinta(pl[1:], en("cómo") + .04, .14, C1, (99, .1), 11)
    else:
        # el móvil, con el vídeo dentro
        g.raya(T.tiembla(T.marco(700, 830, 180, 330, 30, 1, 0, "derecha", 12, 2), 1.4, 90, 5), en("paso") - .06, en("cómo") + .16, C1, con=.14, g=11, queda=(99, .1))
        g.pinta(T.recto([D.L((764, 940), (764, 1036), (836, 988), (764, 940))], 790) + [D.L((720, 1096), (860, 1096)), D.arco(756, 1096, 9)], en("cómo") + .04, .14, C1, (99, .1), 10)

    # 13 · se cierra como empezó
    corte = cuadro_reel(420, 1026)
    pose = lambda p: M.afin(.965 + .035 * p, W / 2 * .035 * (1 - p), 100 * (1 - p))
    g.esc["cierre"] = M.Lisa()  # con el gancho nuevo, «negro» es su lámina: el cierre vuelve a un negro limpio, y en su sitio de siempre
    final = g.portal("final", "cierre" if GN else "negro", "cerca", (0, 0, W, H), [("salir", cierra, .5, M.al_reves(curva_recorte))], corte, radio=44, pose=pose, borroso=True)
    g.raya(enmarca(final, 2, 1, 3.4, 17, 6, 17, 44, "derecha", MARCO_REEL), cierra - .06, cierra + .34, "fuera:final", con=.04, nuevo=True, hasta=g.dura + 1, recoge=.2)

    for t in (f0, ent_red + .56, otro, toma(8) - .004):  # lo último que dibuja la línea en cada toma se va con el corte
        max((q for q in g.L if q.b <= t), key=lambda q: q.b).borra = (t, .004)

    v = g.video("negro", escenas=esc, sitios={"prota": (0, 0), "cerca": (0, 0), "hondo": (0, 1)}, sub_y=.67)
    v.t = dict(GN=GN, abre=abre, sal_red=sal_red, ent_red=ent_red, sal_pla=sal_pla, va_tie=va_tie, ent_tie=ent_tie, otro=otro, baja=baja, ent_inf=ent_inf, sal_cha=sal_cha, ent_cha=ent_cha, cierra=cierra, caro=caro, ata=ata)
    return v


def sonido(v):
    """Uno distinto en cada transición y silencio en lo demás. De los cuatro sonidos que faltan en este Mac no se usa ninguno."""
    g, q = v.g, v.t
    en, toma, hk = g.en, g.toma, g.hk

    def mio(nombre, nivel, t0, t1, *ss):
        import guia
        guia.PASOS[nombre] = lambda d: (nivel, list(ss))
        return paso(v, nombre, t0, t1)
    L = [
        suelto("click-mechanical-click-3", q["abre"] - .1, -21, 0, .3, ancla="inicio"), paso(v, *{"41": ("dentro", q["abre"], q["abre"] + .52), "42": ("dentro", q["abre"], q["abre"] + .52), "43": ("dentro", q["abre"], q["abre"] + .52), "31": ("dentro", q["abre"], q["abre"] + .52), "32": ("dentro", q["abre"], q["abre"] + .52), "33": ("dentro", q["abre"], q["abre"] + .52), "11": ("fuera", q["abre"], q["abre"] + .56), "21": ("baja", q["abre"], q["abre"] + .52), "22": ("dentro", q["abre"], q["abre"] + .52), "51": ("baja", q["abre"], q["abre"] + .52), "52": ("dentro", q["abre"], q["abre"] + .5), "23": ("baja", q["abre"], q["abre"] + .52)}.get(q["GN"], ("abre", q["abre"], q["abre"] + .46))),
        *{"41": lambda: [suelto("click-mechanical-click-2", 0.46, -14, 0, .34, .6), suelto("click-mechanical-click-2", 1.02, -12, 0, .34, .6), pop(1.5, 1, -19)], "42": lambda: [*[tic(.1 + .22 * i, -17, .9 + .06 * i) for i in range(4)], suelto("click-mechanical-click-2", 1.0, -12, 0, .34, .6), pop(1.45, 1, -19)], "43": lambda: [suelto("click-mechanical-click-2", 0.4, -12, 0, .34, .6), pop(0.85, 1, -19), pop(1.35, 3, -19)], "31": lambda: [raya(.42, 9, .3, -16), pop(0.9, 1, -19), pop(1.35, 3, -19)], "32": lambda: [suelto("click-mechanical-click-2", 0.2, -15, 0, .34, .6), pop(0.85, 1, -19), pop(1.3, 3, -19)], "33": lambda: [raya(.26, 9, .14, -13), pop(1.0, 1, -19), pop(1.45, 3, -19)], "23": lambda: [*[pop(.08 + .3 * i, 1 + i, -20, .8) for i in range(3)], suelto("foley-correct-correct-1", 1.08, -18, 0, .4, ancla="inicio")], "12": lambda: [pop(.62, 5, -18)], "21": lambda: [suelto("click-mechanical-click-2", .44, -12, 0, .34, .6), suelto("foley-correct-correct-1", 1.08, -18, 0, .4, ancla="inicio")], "22": lambda: [suelto("click-mechanical-click-2", .32, -12, 0, .34, .6), raya(.8, 9, .3, -17), suelto("click-mechanical-click-2", 1.18, -14, 0, .3)], "51": lambda: [suelto("click-mechanical-click-2", .34, -15, 0, .3)], "52": lambda: [suelto("click-mechanical-click-2", .56, -15, 0, .3)]}.get(q["GN"], list)(),
        *({1: lambda: [*([raya(.16, 9, .1, -17), raya(.36, 10, .1, -17)] if q["GN"] == "11" else [] if q["GN"] else [raya(hk("negocio"), 9, .3)]), pop(hk("estudiante") + .1, 1, -21), suelto("foley-computer-phone-keyboard-3", hk("sacó") + .1, -21, .1, .3), raya(hk("IA") - .06, 6, .22), pop(hk("locura"), 6, -20, 1.1)],
           2: lambda: [raya(hk("IA") - .06, 6, .22)] if q["GN"] else [raya(hk("producto"), 9, .3), raya(hk("vender"), 7, .16), suelto("foley-error-error-corto", hk("no", 2) + .06, -22, 0, .3, .9, ancla="inicio"), raya(hk("IA") - .06, 6, .22), suelto("click-mechanical-click-2", hk("herramienta") + .1, -18, 0, .3)],
           3: lambda: [raya(hk("tienda"), 9, .3), pop(hk("jamón"), 3, -21), pop(hk("Japón"), 5, -21), pop(hk("estudiante") + .1, 1, -21), raya(hk("IA") - .06, 6, .22), tic(hk("predice"), -20)],
           4: lambda: [raya(hk("puede"), 7, .24), pop(hk("predecir") + .1, 6, -21), raya(hk("producto") - .1, 8, .24), suelto("foley-correct-correct-1", hk("funcionar") + .1, -21, 0, .4, ancla="inicio")],
           5: lambda: [pop(hk("estudiante") + .1, 1, -21), raya(hk("producto"), 9, .3), raya(hk("IA") - .06, 6, .22), raya(hk("preguntarle"), 7, .26), *[pop(hk("clientes") + .1 * i, 3, -23, .85 + .08 * i) for i in range(4)]]}[g.hook]()),
        raya(toma(1) + .06, 9, .32), *[suelto("foley-correct-correct-5", en("80.000") + .07 * i, -23, 0, .24, 1 + .08 * i, ancla="inicio") for i in range(5)], suelto("foley-computer-phone-keyboard-3", en("GitHub"), -21, .1, .3),
        mio("aleja-suave", -10, q["sal_red"], q["sal_red"] + .6, S("", .3, bib("whoosh-soft-slide-02-short-02", 0, 1.0, baja=.3, corte=(90, 6000)), 0, "cima"), S("", .36, golpe(.4, 88, 40, .1), 1, graves=True)),
        *[pop(en("personas") - .24 + .2 * i, 1, -22, .85 + .07 * i) for i in range(5)], *[pop(en("comentan") + .13 * i, 8, -22, .9 + .1 * i) for i in range(3)],
        paso(v, "dentro", q["ent_red"], q["ent_red"] + .62),
        raya(en("abrir"), 9, .34), pop(en("jamón"), 3, -21), pop(en("Japón"), 5, -21, 1.1),
        paso(v, "mecanismo", q["sal_pla"], q["sal_pla"] + .62), *[pop(en("mil") + .12 * i, 3, -23, .85 + .08 * i) for i in range(4)],
        *[raya(en("distintas") + .24 * i, 6 + i, .2, -22) for i in range(3)], *[tic(en("gustos") - .1 + .13 * i, -21, .9 + .1 * i) for i in range(3)],
        paso(v, "lado", q["va_tie"], q["va_tie"] + .6), paso(v, "puerta", q["ent_tie"], q["ent_tie"] + .62),
        pop(toma(7) + .4, 2, -21), suelto("foley-correct-correct-3", en("500") + .1, -22, 0, .3, .8, ancla="inicio", tipo="tono"), raya(en("muy"), 6, .16, -17), raya(q["caro"] + .1, 6, .16, -17),
        pop(q["otro"] + .1, 4, -21, 1.1), suelto("foley-brillo-fairy-magic-sparkle-mixkit-871", en("encanta"), -23, 0, .7), suelto("foley-clock-wooden-clock-3", en("esperando") - .1, -20, 0, .6, ancla="inicio"), raya(en("abran") - .1, 9, .26),
        *[pop(toma(8) + .1 + .12 * i, 3, -23, .85 + .08 * i) for i in range(4)],
        paso(v, "baja", q["baja"], q["baja"] + .58), suelto("foley-paper-paper-3", en("informe"), -20, 0, .4),
        suelto("foley-correct-correct-1", en("comprarían") + .2, -21, 0, .4, ancla="inicio"), suelto("foley-error-error-corto", en("no", 1) + .06, -22, 0, .3, .9, ancla="inicio"),
        paso(v, "remolino", q["ent_inf"], q["ent_inf"] + .64), raya(toma(10) + .4, 9, .34), *[pop(en("puedes") + .12 * i, 1, -22, .85 + .08 * i) for i in range(4)],
        raya(en("llaman"), 7, .26), suelto("click-mechanical-click-2", q["ata"] + .06, -18, 0, .3), paso(v, "fino", q["sal_cha"], q["sal_cha"] + .6),
        raya(q["sal_cha"] + .6, 9, .3), suelto("click-mechanical-click-6", en("personalmente") + .1, -20, 0, .3), pop(en("personalmente") + .5, 8, -20),
        paso(v, "recoge", q["ent_cha"], q["ent_cha"] + .6), pop(en("clientes", 2), 5, -20), clic(en("cómo") + .14, -18), paso(v, "cierra", q["cierra"], q["cierra"] + .5),
    ]
    menor = lambda x: x.tipo in ("rotulador", "pop", "tic") or x.tipo.startswith(("foley-correct-correct-5", "foley-computer-phone-keyboard"))
    deja = [x for x in L if not menor(x)]
    for x in sorted((x for x in L if menor(x)), key=lambda x: (x.tipo == "rotulador", x.t)):
        if all(abs(x.t - y.t) >= .44 for y in deja):
            deja.append(x)
    return suena(v, sorted(deja, key=lambda x: x.t), q["abre"] + .3)
