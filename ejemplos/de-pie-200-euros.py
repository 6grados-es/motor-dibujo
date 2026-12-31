"""«Le pago 600 € a Claude y trabaja como tres personas», el autor de pie. Los cinco hooks y el cuerpo entero.

EL RECORRIDO. Qué traza la línea y en qué se convierte. El robot es siempre el mismo agente; el que lleva auriculares es Jarvis:

  lo que pago         el marco del recuadro -> los dos logos, cada uno con su dinero -> el calendario del mes
  no es software      la ventana de programa, tachada -> el vídeo, tachado -> la nómina
  un equipo           las caras de los agentes detrás de sus portátiles -> el Mac
  Jarvis              él se encoge a una ventana -> Jarvis -> la tarea vuela y se reparte entre los agentes
  cada mañana         el sol sale -> el robot -> el periódico
  vídeos              la claqueta -> los vídeos se apilan
  presentaciones      la pizarra: dentro está él, y por ella se entra
  y otro, y otro      el informe -> el mensaje -> el sobre
  un ordenador        él se encoge al monitor -> los agentes alrededor
  cuánto costaría     la cámara se va al lado: cuatro personas, cada una con su oficio y su precio -> la duda, y por ella se vuelve
  una nómina          el billete -> la nómina, que no llega
  contratar           la persona -> su contrato firmado
  tareas repetitivas  cae: la rueda que da vueltas -> la cámara al lado: dos personas y su corazón, y por él se entra
  lo que importa      dos caras unidas -> la bolsa -> los cascos -> la estrella -> él se encoge y enfrente hay una persona
  aprender            el birrete sobre su pelo -> el corazón, el tic y el candado -> el recuadro se cierra como empezó
"""
import cv2
from guia import *  # noqa: F403
import caras as CA
import dibujos as D
import gancho as G
import motor as M
import trazo as T

MAL = {"mandarle": "mandarles"}


def arregla(ws):
    for i in range(1, len(ws) - 1):  # «aprender más IA de forma humana»: oyó «ya»
        if ws[i]["p"].strip() == "ya" and ws[i - 1]["p"].strip() == "más":
            ws[i]["p"] = "IA"
    for w in ws:
        p = w["p"].strip()
        w["p"] = MAL.get(p, p)
    if ws and ws[0]["p"][:1].islower() and ws[0]["t"] < .1:
        ws[0]["p"] = ws[0]["p"][:1].upper() + ws[0]["p"][1:]
    return ws


def ritmo_y(p):
    """Para una raya que cae con la cámara: su altura sigue la curva del `Paso`, siempre por delante."""
    l, y = T.largos(p), np.maximum.accumulate(p[:, 1])
    return lambda x: float(np.interp(y[0] + (y[-1] - y[0]) * curva_paso(x), y + np.arange(len(y)) * 1e-6, l) / l[-1])


def estampa(g, de, en, q, s, x, y, h, w, a, ang=-.12, gr=20):
    """Un sello con su palabra que cae de golpe en `a`, algo torcido. (x, y): su centro; `w`: el ancho del marco."""
    e = -1 if RE.ESPEJO else 1
    cx = W - x if RE.ESPEJO else x
    c, n = math.cos(ang * e), math.sin(ang * e)
    mov = lambda t: (lambda k: M.afin(1, cx, y) @ np.array([[k * c, -k * n, 0], [k * n, k * c, 0], [0, 0, 1.0]]) @ M.afin(1, -cx, -y))(1 + 1.4 * (1 - min(1, max(0, (t - a) / .14))))
    m = G.cierra(M.redondeado(x - w / 2, y - .95 * h, w, 1.9 * h, 20))
    g.pinta(de([T.tiembla(T.remuestrea(m, 14), 2, 90, 5)]), a, .001, en, q, gr * .8, crece=.4, mov=mov, tapa=lambda t: de([m])[0] if t >= a else np.zeros((3, 2)))
    g.pinta(de(T.escribe(s, x, y - h / 2, h, semilla=6)[0]), a, .001, en, q, gr, crece=.4, mov=mov)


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


def bloque(g, en, abre, tx):
    g.titular_centro(tx, abre + .5, caja=(236, 650), alto=180, esp=en, quita=.01)
    g.sin_sub = abre + .4


def rayos_(n, r0, r1, giro_=0.0):
    return [D.L((r0 * math.cos(a), r0 * math.sin(a)), (r1 * math.cos(a), r1 * math.sin(a))) for a in [2 * math.pi * i / n + giro_ for i in range(n)]]


def estrella_(n, r0, r1):
    p = [((r1 if i % 2 else r0) * math.cos(math.pi * i / n), (r1 if i % 2 else r0) * math.sin(math.pi * i / n)) for i in range(2 * n)]
    return np.array(p + p[:1], float)


MIS = ("MIS AGENTES", "POR 600 €")
_ROBOT = ([D.caja(-.36, -1.0, .72, .46, .1), D.caja(-.27, -.5, .54, .34, .06), D.L((0, -1.0), (0, -1.12)), D.arco(0, -1.17, .05), D.arco(-.15, -.79, .055), D.arco(.15, -.79, .055), D.C((-.13, -.64), (0, -.59), (.13, -.64)), D.L((-.12, -.16), (-.12, 0)), D.L((.12, -.16), (.12, 0)), D.L((-.27, -.42), (-.44, -.26)), D.L((.27, -.42), (.44, -.26))])


def robot(me, x, y, h, color, mov, **k):
    """Un agente entero, a rotulador, con los pies en (x, y)."""
    return me.pon(_ROBOT, x, y, h, tapa=_ROBOT[:2], lleno=_ROBOT[:2], tinta=color, mov=mov, **{"g": max(6, .034 * h), **k})


COLORES = (NARANJA, AZUL, VERDE, ROSA, AMBAR, MORADO)


def iman(g, abre, LG):
    """Gancho, 1: los 600 euros son un imán: los agentes salen volando de todos lados y se le pegan hasta llenar la pantalla."""
    me, sin = Mesa(g), math.sin
    en, q = G.cae(g, abre, hacia=(0, 1))
    X0, Y0 = 540, 1270
    ps = sorted([(x, y) for j in range(9) for x in [90 + 180 * i + 90 * (j % 2) for i in range(6)] for y in [640 + 172 * j] if math.hypot(x - X0, (y - 90 - Y0) * .92) > 330 and x < 1060], key=lambda p: math.hypot(p[0] - X0, p[1] - 90 - Y0))
    ts = [-.24 + 1.72 * (n / len(ps)) ** .8 for n in range(len(ps))]
    golpe = lambda t: sum(.05 * math.exp(-(t - k) / .05) for k in ts[::3] if t >= k)
    for n in range(4):  # las ondas del imán
        me.pon([D.arco(0, 0, 3.6)], X0, Y0, 100, g=9, color=AMBAR, mov=lambda t, n=n: giro(0, 1 + 1.6 * ((1.6 * t + n / 4) % 1)))
    for n in reversed(range(len(ps))):
        (x, y), t1 = ps[n], ts[n]
        d = math.atan2(y - 90 - Y0, x - X0) + .5 * (-1) ** n
        va = lambda t, t1=t1, d=d, n=n: (lambda u: giro((1 - u) * 3 * (-1) ** n + .13 * sin(13 * t + n) * (u >= 1), 1 + .25 * (1 - u) + .25 * math.exp(-max(0, t - t1) / .06) * (t >= t1), 1150 * math.cos(d) * (1 - u), 1250 * sin(d) * (1 - u) - 10 * abs(sin(11 * t + n)) * (u >= 1)))(llega(t, t1 - .5, .5) ** 2.2)
        robot(me, x, y, 176, COLORES[(n * 5 + n // 6) % 6], va)
    pul = lambda t: giro(.07 * sin(16 * t), 1 + golpe(t) + .03 * sin(9 * t), 7 * sin(47 * t), 6 * sin(39 * t))
    # el imán: una herradura con las puntas hacia arriba
    arr = [(-2.7, -2.5), (-1.2, -2.5), (-1.2, .2)]
    aro = np.vstack([arr, D.arco(0, .2, 1.2, a=180, b=0)[::1] if False else [(1.2 * math.cos(a), .2 + 1.2 * math.sin(a)) for a in np.linspace(math.pi, 0, 16)], [(1.2, -2.5), (2.7, -2.5), (2.7, .2)], [(2.7 * math.cos(a), .2 + 2.7 * math.sin(a)) for a in np.linspace(0, math.pi, 24)], [(-2.7, -2.5)]])
    fon = D.arco(0, 0, 3.2)
    me.pon([fon], X0, Y0, 100, g=10, tapa=[fon], mov=pul)
    me.pon([aro], X0, Y0, 100, g=17, tapa=[aro], lleno=[aro], tinta=ROJO_R, mov=pul)
    for s in (-1, 1):
        pu = np.array([(s * 1.2, -2.5), (s * 2.7, -2.5), (s * 2.7, -1.7), (s * 1.2, -1.7), (s * 1.2, -2.5)])
        me.pon([pu], X0, Y0, 100, g=14, tapa=[pu], lleno=[pu], tinta=CA.BLANCO, mov=pul)
    me.pon(palabra("600 €", 1.0, 2.0), X0, Y0, 100, g=19, mov=pul)
    me.logo(LG / "logo-claude.png", X0, Y0 - 60, 190, eje=(X0, Y0), mov=pul)
    hueco_titulo(me, 196, 600)
    g.titular_centro(MIS, abre + .5, caja=(236, 560), alto=172, esp=en, quita=.01)
    g.sin_sub = abre + .4


def oficina(g, abre, LG):
    """Gancho, 2: un agente en su mesa; la cámara se va hacia atrás a tirones y hay dos, seis, una oficina entera de agentes. Cae el precio."""
    me, sin = Mesa(g), math.sin
    en, q = G.cae(g, abre, hacia=(0, 1))
    X0, Y0, PUM = 540, 1290, 1.42
    ks = ((.0, 1.0), (.3, .52), (.64, .33), (.98, .205))

    def cam(t):
        k = 1.05 - .1 * t
        for (t0, _), (_, a), (_, b) in zip(ks[1:], ks, ks[1:]):
            k *= (b / a) ** (1 - (1 - llega(t, t0, .2)) ** 3)
        return k * (1 + .07 * math.exp(-max(0, t - PUM) / .07) * (t > PUM))
    celdas = sorted([(i, j) for j in range(-6, 6) for i in range(-3, 4)], key=lambda c: c[1])
    for i, j in celdas:
        r = max(abs(i) * 1.0, abs(j) * .8)
        t0 = -9 if r == 0 else .3 + .3 * (r - .8) * .62 if r < 1.1 else min(1.5, .52 + .24 * (r - 1))
        dx, dy = 800 * i, 760 * j
        ab = lambda t, t0=t0, dx=dx, dy=dy, f=None: M.afin(cam(t), dx * cam(t), dy * cam(t)) @ giro(0, max(.02, bota(t, t0, .16)))
        col, fa = COLORES[(i * 2 + j * 3) % 6], 2.1 * i + 1.3 * j
        robot(me, X0, Y0 + 210, 600, col, lambda t, ab=ab, fa=fa: ab(t) @ giro(.05 * sin(11 * t + fa), 1, 0, -26 * abs(sin(12 * t + fa))), a=t0, dura=.001, g=20)
        me_ = [np.array([(-3.3, .5), (3.3, .5), (3.3, 1.0), (-3.3, 1.0), (-3.3, .5)], float)]
        me.pon([*me_, D.L((-2.8, 1.0), (-2.8, 2.9)), D.L((2.8, 1.0), (2.8, 2.9))], X0, Y0 + 90, 100, a=t0, dura=.001, g=20, tapa=me_, lleno=me_, tinta=(70, 90, 130), mov=ab)
        po = [caja_(2.7, 1.8, .2) + [0, -.42]]
        me.pon(po, X0, Y0 + 90, 100, a=t0, dura=.001, g=18, tapa=po, lleno=po, tinta=(90, 82, 78), mov=ab)
        for s in (-1, 1):  # las manos, tecleando
            me.pon([D.arco(0, 0, .3)], X0 + s * 175, Y0 + 120, 100, a=t0, dura=.001, g=18, tapa=[D.arco(0, 0, .3)], lleno=[D.arco(0, 0, .3)], tinta=col, mov=lambda t, s=s, dx=dx, dy=dy, t0=t0, fa=fa: M.afin(1, -s * 175, 0) @ M.afin(cam(t), dx * cam(t), dy * cam(t)) @ M.afin(1, s * 175, -34 * abs(sin(24 * t + 1.6 * s + fa))) @ giro(0, max(.02, bota(t, t0, .16))))
    me.logo(LG / "logo-claude.png", X0, Y0 + 48, 150, eje=(X0, Y0), b=PUM, mov=lambda t: giro(0, cam(t)))
    # el precio, de un golpe
    et = np.array([(-3.9, -1.5), (3.0, -1.5), (4.3, 0), (3.0, 1.5), (-3.9, 1.5), (-3.9, -1.5)], float)
    cae_ = lambda t: giro(-.09 + .04 * sin(9 * t), 1 + 2.2 * (1 - llega(t, PUM - .1, .1)) - .1 * math.exp(-max(0, t - PUM) / .06) + .05 * sin(8 * t))
    me.pon([et, D.arco(3.3, 0, .22)], X0, Y0 + 20, 106, a=PUM - .1, dura=.001, g=20, tapa=[et], lleno=[et], tinta=ROJO_R, mov=cae_)
    me.pon(palabra("600 €", 1.7), X0 - 70, Y0 + 20, 106, a=PUM - .1, dura=.001, g=30, mov=lambda t: M.afin(1, 70, 0) @ cae_(t) @ M.afin(1, -70, 0))
    me.logo(LG / "logo-claude.png", X0, Y0 + 370, 190, a=PUM, mov=lambda t: giro(.08 * sin(9 * t), bota(t, PUM, .2)))
    hueco_titulo(me, 196, 600)
    g.titular_centro(MIS, abre + .5, caja=(236, 560), alto=172, esp=en, quita=.01)
    g.sin_sub = abre + .4


def avalancha(g, abre, LG):
    """Gancho, 3: una puerta con su precio que no aguanta más: revienta, y salen agentes hasta taparlo todo."""
    me, sin = Mesa(g), math.sin
    en, q = G.cae(g, abre, hacia=(0, 1))
    PUM, X0, Y0 = .42, 540, 1640
    tiem = lambda t: 26 * math.exp(-(t - PUM) / .16) * sin(70 * t) if t > PUM else 7 * sin(60 * t) * llega(t, 0, .4)
    me.pon([D.L((-8, 0), (8, 0))], 540, Y0, 100, g=15, mov=lambda t: giro(0, 1, 0, .4 * tiem(t)))
    ma = [np.array([(-2.9, 0), (-2.9, -8.9), (2.9, -8.9), (2.9, 0), (-2.9, 0)], float)]
    me.pon(ma, X0, Y0, 100, g=18, tapa=ma, lleno=ma, tinta=(70, 90, 130), mov=lambda t: giro(0, 1, tiem(t), 0))
    # los que empujan desde dentro, y los que ya no caben
    az = np.random.default_rng(97)
    dest = [(100 + 176 * i + 88 * (j % 2), 1900 - 178 * j) for j in range(8) for i in range(6)]
    n_ = len(dest)
    ts = [PUM + .02 + 1.02 * (n / n_) ** .9 for n in range(n_)]
    for n in reversed(range(n_)):
        (x, y), t0, v = dest[n], ts[n], az.uniform(4, 9) * (-1) ** n

        def va(t, x=x, y=y, t0=t0, v=v, n=n):
            u = llega(t, t0, .44)
            e = 1 - (1 - u) ** 1.6
            return giro(v * (1 - e) + .12 * sin(12 * t + n) * (u >= 1), .75 + .25 * e + .75 * sin(math.pi * u), (X0 - x) * (1 - e), (1330 - y) * (1 - e) - 330 * sin(math.pi * u) - 12 * abs(sin(10 * t + n)) * (u >= 1))
        robot(me, x, y, 190, COLORES[(n * 5 + n // 6) % 6], va, a=t0, dura=.001)
    # la puerta: se hincha a golpes y sale volando hacia ti
    ho = [np.array([(-2.5, 0), (-2.5, -8.5), (2.5, -8.5), (2.5, 0), (-2.5, 0)], float)]
    gol = lambda t: sum(math.exp(-(t - k) / .05) for k in (.02, .16, .29) if t >= k)

    def puerta(t):
        if t < PUM:
            return giro(.02 * sin(60 * t) + .03 * gol(t), 1 + .06 * gol(t), tiem(t), 0)
        e = t - PUM
        return giro(5.5 * e, 1 + 1.3 * e, 1900 * e, -1500 * e + 1500 * e * e)
    me.pon([*ho, D.arco(1.95, -4.0, .2)], X0, Y0, 100, g=18, tapa=ho, lleno=ho, tinta=ROJO_R, mov=puerta)
    me.pon(palabra("600 €", 1.35, -2.4), X0, Y0, 100, g=24, mov=puerta)
    me.logo(LG / "logo-claude.png", X0, Y0 - 610, 230, eje=(X0, Y0), mov=puerta)
    for i in range(10):
        a = 2 * math.pi * i / 10 + .2
        me.pon([D.L((3.6 * math.cos(a), 4.6 * math.sin(a)), (5.2 * math.cos(a), 6.4 * math.sin(a)))], X0, Y0 - 430, 100, a=PUM, b=PUM + .2, dura=.001, g=20, color=AMBAR, mov=lambda t: giro(0, 1 + 1.5 * llega(t, PUM, .2)))
    me.logo(LG / "logo-claude.png", X0, 1230, 270, a=1.36, mov=lambda t: giro(.08 * sin(9 * t), 1.0 * bota(t, 1.36, .24) + .001))
    hueco_titulo(me, 196, 600)
    g.titular_centro(MIS, abre + .5, caja=(236, 560), alto=172, esp=en, quita=.01)
    g.sin_sub = abre + .4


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


PAGAN = ("LOS AGENTES", "SE PAGAN", "SOLOS")


def balanza(g, abre, LG):
    """Gancho, 1: el coste pesa más que nadie, hasta que los agentes empiezan a echar monedas y lo mandan por los aires."""
    me, sin = Mesa(g), math.sin
    X0, Y0, ZAS = 540, 1270, .82
    en, q = entra(g, me, abre, X0, Y0 + 430, 180)
    inunda(me, ZAS + .06, VERDE, 860, 1400)
    ang = lambda t: -.3 + .05 * sin(17 * t) * (t < ZAS) + .09 * llega(t, .1, .6) if t < ZAS else -.21 + .56 * bota(t, ZAS, .2) + .025 * sin(12 * t)
    pie = [np.array([(0, -.2), (1.95, 6.5), (-1.95, 6.5), (0, -.2)], float)]
    tab = lambda t: giro(ang(t))
    # el coste, sentado a la izquierda
    et = [caja_(4.0, 3.6, .5) + [0, -1.8]]

    def peso(t):
        if t < ZAS:
            return M.afin(1, 244, 0) @ tab(t) @ M.afin(1, -244, -20)
        e = t - ZAS
        return M.afin(1, 244, 0) @ tab(ZAS) @ M.afin(1, -244, -20) @ giro(-7 * e, 1 + .9 * e, -1500 * e, -3000 * e + 1100 * e * e)
    # las monedas que caen en la derecha y se amontonan
    for i in range(29):
        t0 = -.2 + .055 * i
        px, py = 112 + 72 * (i % 5) + 14 * (i // 5 % 2), -30 - 68 * (i // 5)

        def va(t, t0=t0, px=px, py=py):
            u = llega(t, t0, .22)
            p = M.aplica(tab(t), np.array([[px, py]], float))[0]
            v = 1 - u
            return giro(6 * v + ang(t), 1 + .3 * v, p[0] * u + 340 * v, p[1] * u + 470 * v - 420 * sin(math.pi * u) + (-24 * abs(sin(13 * t + i)) if u >= 1 and t > ZAS else 0))
        cosa(me, "moneda", X0, Y0, 150, AMBAR, va, a=t0, dura=.001)
    ficha(me, et, X0 - 244, Y0, 102, ROJO_R, peso, extra=palabra("600 €", .93, -1.8), g=22)
    ta = [caja_(10.0, .62, .25)]
    ficha(me, ta, X0, Y0, 100, AZUL, tab, g=18)
    ficha(me, pie, X0, Y0, 100, MORADO, g=20)
    me.logo(LG / "logo-claude.png", X0, Y0 + 430, 200, b=abre - .04, mov=lambda t: giro(.1 * sin(9 * t), 1 + .08 * sin(13 * t)))
    # los agentes: dos abajo, que las lanzan
    for i, (x, h, c) in enumerate(((905, 310, NARANJA), (175, 310, AZUL))):
        clau(me, x, 1925, h, c, lambda t, i=i: giro(.12 * sin(19 * t + 2 * i), 1, 0, -60 * abs(sin(14 * t + i))), g=13)
    for i in range(9):
        me.pon([D.L((2.0, 0), (3.6, 0))], X0 - 330, Y0 + 60, 100, a=ZAS, b=ZAS + .24, dura=.001, g=24, color=AMBAR, mov=lambda t, i=i: giro(.698 * i, .7 + 1.4 * llega(t, ZAS, .24)))
    aro_(me, X0, Y0 + 430, 180, abre - .14)
    hueco_titulo(me)
    bloque(g, en, abre, PAGAN)


def hucha(g, abre, LG):
    """Gancho, 2: los agentes llenan una hucha a tal velocidad que se infla, revienta, y todo es dinero."""
    me, sin = Mesa(g), math.sin
    X0, Y0, PUM = 540, 1300, 1.12
    en, q = entra(g, me, abre, X0, Y0, 300, desde=1.5)
    llena(me, (("moneda", AMBAR), ("billete", VERDE), ("moneda", AMBAR)), PUM, PUM + .42, X0, Y0, 150, 190, 190, tarda=.3)
    kk = lambda t: (.62 + .62 * llega(t, -.1, PUM + .1) ** 1.3) * (1 + .05 * sin(30 * t) * llega(t, .3, .8))
    cer = lambda t: giro(.05 * sin(23 * t), kk(t), quieto_no(t, PUM), 0, ky=kk(t) * (1 + .05 * sin(24 * t)))
    for s in (-1, 1):  # patas y orejas
        ficha(me, [caja_(1.0, 1.7, .3)], X0 + 0, Y0, 100, ROSA, lambda t, s=s: cer(t) @ giro(0, 1, 185 * s, 330), b=PUM, g=17)
        ficha(me, [np.array([(0, 0), (s * 1.6, -1.5), (s * 1.7, .5), (0, 0)], float)], X0, Y0, 100, ROSA, lambda t, s=s: cer(t) @ giro(.1 * sin(20 * t), 1.1, s * 210, -270), b=PUM, g=17)
    cu = [D.arco(0, 0, 4.1, 3.55)]
    ficha(me, cu, X0, Y0, 100, ROSA, cer, b=PUM, g=22)
    me.pon([D.L((-1.1, -3.05), (1.1, -3.05))], X0, Y0, 100, g=30, color=CA.NEGRO, b=PUM, mov=cer)
    for s in (-1, 1):
        for r, c in ((.62, CA.BLANCO), (.34, CA.NEGRO)):
            ficha(me, [D.arco(0, 0, r)], X0, Y0, 100, c, lambda t, s=s: cer(t) @ giro(0, 1 + .5 * llega(t, .3, .8), s * 170, -105), g=8, b=PUM)
    ficha(me, [D.arco(0, 0, 1.45, 1.05)], X0, Y0, 100, (190, 150, 255), lambda t: cer(t) @ giro(0, 1, 0, 60), extra=[D.arco(-.5, 0, .2, .32), D.arco(.5, 0, .2, .32)], b=PUM, g=17)
    me.logo(LG / "logo-claude.png", X0, Y0 + 245, 150, eje=(X0, Y0), b=PUM, mov=cer)
    for n, t0, x in ((0, .5, 190), (1, .78, 860), (2, .95, 560)):  # las grietas
        me.pon([D.L((0, 0), (.5, .6), (.2, 1.1), (.8, 1.7), (.5, 2.3))], X0, Y0, 100, a=t0, dura=.06, b=PUM, g=16, color=CA.NEGRO, mov=lambda t, x=x, n=n: cer(t) @ giro(.4 * (n - 1), 1, x - 540, (-60, -60, -330)[n]))
    # los agentes, en las cuatro esquinas, y sus monedas
    esq = ((140, 1030, NARANJA), (940, 1030, AZUL))
    for i in range(26):
        t0, (x, y, _) = -.24 + .052 * i, esq[i % 2]

        def va(t, t0=t0, x=x, y=y):
            u = llega(t, t0, .28)
            tx, ty = 0, -305 * kk(t)
            return giro(9 * u, 1 - .45 * u ** 3, (x - X0) * (1 - u) + tx * u, (y - 215 - Y0) * (1 - u) + ty * u - 60 * sin(math.pi * u))
        cosa(me, "moneda", X0, Y0, 120, AMBAR, va, a=t0, b=min(PUM, t0 + .28), dura=.001) if t0 < PUM else None
    for k, c in ((1.0, ROSA), (.62, CA.BLANCO)):
        ficha(me, [estrella_(13, 3.4, 6.0)], X0, Y0, 100, c, lambda t, k=k: giro(1.2 * (t - PUM), max(.01, k * (1.4 * llega(t, PUM, .08) - 1.5 * llega(t, PUM + .1, .16)))), a=PUM, b=PUM + .27, dura=.001, g=18)
    for i, (x, y, c) in enumerate(esq):
        clau(me, x, y, 236, c, lambda t, i=i: giro(.14 * sin(17 * t + 2 * i), 1, 0, -44 * abs(sin(15 * t + i))), g=12)
    aro_(me, X0, Y0, 300, 1.52)
    hueco_titulo(me)
    bloque(g, en, abre, PAGAN)


def imprime(g, abre, LG):
    """Gancho, 3: a un claudito enorme le metes lo que cuesta por una ranura de la cabeza, y por ahí mismo sale una fuente de billetes que no para."""
    me, sin = Mesa(g), math.sin
    X0, AN, PIE, YA = 540, 900, 1900, .492
    U = AN / 24
    TOPE = PIE - 21 * U
    en, q = entra(g, me, abre, X0, TOPE + 12.2 * U, 168)
    inunda(me, YA, VERDE, X0, TOPE)
    bot_ = lambda t: giro(.02 * sin(31 * t) * (t > YA) + .012 * sin(12 * t), 1 + .06 * math.exp(-max(0, t - YA) / .08) * (t > YA) + .012 * sin(26 * t), quieto_no(t, YA), 0, ky=1 - .05 * sin(24 * t) * (t > YA) - .07 * llega(t, .22, .24) * (t < YA) + .015 * sin(15 * t))
    # los billetes: salen de la ranura, suben y caen por los lados, siempre por detrás de él
    for i in range(74):
        t0 = YA - .02 + .022 * i
        vx, vy = (-1) ** i * (90 + 760 * ((i * .618) % 1)), -(1250 + 900 * ((i * .381) % 1))
        nom, c = (("billete", (120, 210, 120)), ("moneda", AMBAR))[i % 3 == 2]
        cosa(me, nom, X0, TOPE + 60, 190, c, lambda t, t0=t0, vx=vx, vy=vy, i=i: (lambda e: giro((-1) ** i * (.3 + 4 * e), min(1.25, .45 + 2.2 * e), vx * e, vy * e + 2500 * e * e))(max(0, t - t0)), a=t0, b=t0 + 1.25, dura=.001)
    # lo que cuesta, entrando por la ranura
    ficha(me, [caja_(3.6, 1.8, .2)], X0, TOPE - 180, 145, ROJO_R, lambda t: giro(.04 * sin(20 * t), 1, 0, 400 * llega(t, .1, .34) ** 1.5 + 10 * sin(18 * t)), extra=palabra("600 €", .86), g=20, b=YA)
    clau(me, X0, PIE, AN, NARANJA, bot_, g=24, late=lambda t: 1 + .3 * bota(t, YA, .2) * (t > YA))
    me.pon([D.L((-2.5, 0), (2.5, 0))], X0, PIE, 100, g=34, color=CA.NEGRO, mov=lambda t: bot_(t) @ M.afin(1, 0, -20.1 * U))
    me.logo(LG / "logo-claude.png", X0 + 7.2 * U, TOPE + 11.9 * U, 200, eje=(X0, PIE), mov=bot_)
    aro_(me, X0, TOPE + 12.2 * U, 168, abre - .14)
    hueco_titulo(me)
    bloque(g, en, abre, PAGAN)


MENTIRA = ("LA MENTIRA", "DE LOS", "AGENTES")


def ojos_(me, X0, Y0, base, s_, dy, r=1.0, mira=(0, 0), a=-9.0, b=9e9, medio=False):
    """Los ojos de un agente grande; `mira` (dx, dy) o t → (dx, dy)."""
    f = mira if callable(mira) else (lambda t: mira)
    for s in (-1, 1):
        ficha(me, [D.arco(0, 0, r)], X0, Y0, 100, CA.BLANCO, lambda t, s=s: base(t) @ giro(0, 1, s * s_, dy), g=11, a=a, b=b, dura=.001)
        ficha(me, [D.arco(0, 0, .46 * r)], X0, Y0, 100, CA.NEGRO, lambda t, s=s: base(t) @ giro(0, 1, s * s_ + f(t)[0], dy + f(t)[1]), g=4, color=CA.NEGRO, a=a, b=b, dura=.001)


def pinocho(g, abre, LG):
    """Gancho, 1: a un claudito enorme le crece la nariz con cada mentira, hasta salirse de la pantalla."""
    me, sin = Mesa(g), math.sin
    X0, AN = 410, 760
    TOPE = 1900 - 21 * AN / 24
    Y0 = TOPE + 10.8 * AN / 24 - 70  # la nariz sale de aquí
    en, q = entra(g, me, abre, X0 - 10, TOPE - 205, 160)
    ts = (.12, .4, .7, 1.0, 1.3)
    inunda(me, ts[3], ROSA, X0, Y0)
    largo = lambda t: 130 + sum(k * bota(t, a, .2) * (t > a) for a, k in zip(ts, (120, 170, 230, 330, 420)))
    cab = lambda t: giro(.03 * sin(13 * t) - .05 * sum(math.exp(-(t - a) / .08) for a in ts if t > a), 1 + .015 * sin(20 * t), 5 * sin(40 * t) - 26 * sum(math.exp(-(t - a) / .07) for a in ts if t > a), -10 * abs(sin(11 * t)))
    ya_ = lambda t: 1 + .3 * sum(math.exp(-(t - a) / .1) for a in ts if t > a)
    clau(me, X0, Y0, AN, NARANJA, cab, pie=1900 - Y0, g=24, late=ya_)
    # el gorro, con su pluma y el logo
    ficha(me, [T.une(D.C((0, 0), (.9, -.5), (1.7, -1.6), (1.5, -3.0)), D.C((1.5, -3.0), (.6, -2.6), (-.1, -1.2), (0, 0)))], X0, Y0, 100, ROJO_R, lambda t: cab(t) @ giro(.3 + .12 * sin(15 * t), 1, 195, TOPE - Y0 - 120), g=16, extra=[D.L((.1, -.3), (1.2, -2.4))])
    ficha(me, [np.array([(-2.9, 0), (-2.2, -3.9), (1.9, -3.9), (2.6, 0), (-2.9, 0)], float)], X0, Y0, 100, VERDE, lambda t: cab(t) @ M.afin(1, 0, TOPE - Y0 + 10), g=22)
    ficha(me, [caja_(7.6, .8, .3)], X0, Y0, 100, VERDE, lambda t: cab(t) @ M.afin(1, 0, TOPE - Y0), g=20)
    me.logo(LG / "logo-claude.png", X0 - 10, TOPE - 205, 225, eje=(X0, Y0), b=abre - .04, mov=cab)

    def nariz(t):
        L_, o = largo(t), cab(t)
        z = np.array([(0, -62), (L_ - 50, -44)] + [(L_ - 50 + 50 * math.cos(a), 46 * sin(a)) for a in np.linspace(-1.3, 1.3, 9)] + [(L_ - 50, 44), (0, 62), (0, -62)], float) + [0, 70]
        p = M.aplica(M.afin(1, X0, Y0) @ o @ giro(-.04 + .02 * sin(17 * t)), z)
        p[:, 0] = [me.x(x) for x in p[:, 0]]
        r = [("r", p, AMBAR, 20)]
        for i in range(1, 8):
            x = 150 * i
            if x < L_ - 90:
                w = M.aplica(M.afin(1, X0, Y0) @ o @ giro(-.04 + .02 * sin(17 * t)), np.array([(x, 34), (x + 26, 70), (x, 106)], float))
                r.append(("l", [(me.x(a), b) for a, b in w], CA.NEGRO, 9))
        return r
    me.lam.vivo(nariz, amp=0)
    for i, (d, h, t0) in enumerate(((350, 130, ts[2]), (500, 190, ts[3]), (640, 150, ts[4]))):  # le salen ramas y hojas
        for s in (-1, 1):
            ho = [T.une(D.C((0, 0), (.35, -.3), (.35, -.8), (0, -1.1)), D.C((0, -1.1), (-.35, -.8), (-.35, -.3), (0, 0)))]
            ficha(me, ho, X0, Y0, h, VERDE, lambda t, d=d, t0=t0, s=s: cab(t) @ giro(-.04) @ giro(s * .55 + .12 * sin(12 * t), bota(t, t0 + .06, .2) + .01, d, 18), a=t0 + .06, dura=.001, g=11, extra=[D.L((0, 0), (0, -.8))])
    for i, a in enumerate(ts):  # cada estirón
        for k in range(7):
            me.pon([D.L((1.0, 0), (2.2, 0))], X0, Y0, 100, a=a, b=a + .17, dura=.001, g=16, color=CA.BLANCO, mov=lambda t, a=a, k=k: M.afin(1, min(largo(t), 660), 0) @ giro(-1.5 + .5 * k, .7 + 1.1 * llega(t, a, .17)))
    aro_(me, X0 - 10, TOPE - 205, 160, abre - .14)
    hueco_titulo(me)
    bloque(g, en, abre, MENTIRA)


def careta(g, abre, LG):
    """Gancho, 2: la cara feliz de un claudito es una careta; salta, y detrás hay un lío de cables que echa chispas."""
    me, sin = Mesa(g), math.sin
    X0, Y0, ZAS, AN = 540, 1430, .492, 1000
    PIE = 10.5 * AN / 24
    en, q = entra(g, me, abre, X0, Y0 + 112, 165)
    inunda(me, ZAS, ROJO_R, X0, Y0)
    tie = lambda t: giro(.03 * sin(33 * t) * (t > ZAS) + .02 * sin(14 * t), 1 + .06 * math.exp(-max(0, t - ZAS) / .08) * (t > ZAS), quieto_no(t, ZAS) + 7 * sin(51 * t) * (t > ZAS), -14 * abs(sin(12 * t)))
    clau(me, X0, Y0, AN, CA.NEGRO, tie, None, pie=PIE, g=26)

    def cables(t):
        r = []
        for i, c in enumerate((AZUL, AMBAR, VERDE, ROSA, MORADO, NARANJA, AZUL, AMBAR, VERDE)):
            y0, y1 = -350 + 60 * i, 150 - 60 * ((i * 4) % 9)
            u = np.linspace(0, 1, 26)
            x = -440 + 880 * u
            y = y0 + (y1 - y0) * u + 70 * np.sin(6.3 * u * (1 + i % 3) + 9 * t + i) * np.sin(math.pi * u)
            p = M.aplica(M.afin(1, X0, Y0) @ tie(t), np.stack([x, y], 1))
            r.append(("t", [(me.x(a), b) for a, b in p], c, 26))
        return r
    me.lam.vivo(cables, amp=0, a=ZAS - .05)
    for i in range(12):  # las chispas
        ficha(me, [estrella_(5, .22, .8)], X0, Y0, 100, AMBAR, lambda t, i=i: (lambda u: giro(5 * u, 1.5 * (1 - u) + .05, 640 * math.cos(2.4 * i) * (.35 + .65 * u), 660 * sin(2.4 * i) * (.35 + .65 * u)))((3.3 * t + .37 * i) % 1), a=ZAS, dura=.001, g=8)
    for s in (-1, 1):  # los ojos, colgando de un muelle
        def ojo(t, s=s):
            return tie(t) @ giro(0, 1, s * (262 + 26 * sin(13 * t + s)), -190 + 45 * sin(11 * t + 2 * s))
        ficha(me, [caja_(1.8, 2.3, .2)], X0, Y0, 100, CA.BLANCO, ojo, g=14, a=ZAS - .05, dura=.001)
        me.pon([D.L((-.5, -.5), (.5, .5)), D.L((.5, -.5), (-.5, .5))], X0, Y0, 100, g=26, color=ROJO_R, a=ZAS - .05, dura=.001, mov=lambda t, ojo=ojo: ojo(t) @ giro(6 * t))
    me.logo(LG / "logo-claude.png", X0 + 300, Y0 + 60, 210, eje=(X0, Y0), a=ZAS - .05, mov=lambda t: tie(t) @ M.afin(1, 300, 60) @ giro(.16 * sin(17 * t)) @ M.afin(1, -300, -60))

    def car(t):  # la careta: tiembla, se despega y sale volando hacia ti
        if t < ZAS:
            u = llega(t, .16, ZAS - .16)
            return tie(t) @ giro(.1 * u + .03 * sin(40 * t) * u, 1 + .06 * u, 24 * u, -40 * u)
        e = t - ZAS
        return giro(.1 + 4.2 * e, 1.06 + 1.5 * e, 24 + 2300 * e, -40 - 2100 * e + 1300 * e * e)
    clau(me, X0, Y0, AN, NARANJA, car, "feliz", pie=PIE, g=26)
    me.logo(LG / "logo-claude.png", X0 + 300, Y0 + 60, 210, eje=(X0, Y0), mov=car)
    aro_(me, X0, Y0 + 112, 165, abre - .14)
    hueco_titulo(me)
    bloque(g, en, abre, MENTIRA)


def globazo(g, abre, LG):
    """Gancho, 3: un claudito cada vez más hinchado; le pinchan, y era un globo con uno pequeñito dentro."""
    me, sin = Mesa(g), math.sin
    X0, Y0, PUM, AN = 540, 1425, 1.02, 880
    en, q = entra(g, me, abre, X0, Y0, 300, desde=1.52)
    inunda(me, PUM, AMBAR, X0, Y0)
    kk = lambda t: (.72 + .36 * llega(t, -.1, PUM + .1) ** 1.2) * (1 + .035 * sin(26 * t))
    cu = lambda t: giro(.05 * sin(12 * t), kk(t), 6 * sin(45 * t) * llega(t, .5, .5), 0)
    hin = lambda t: llega(t, .0, PUM) ** 1.4

    def goma(t):  # el claudito, que se va poniendo redondo
        if t >= PUM:
            return []
        z = np.vstack([np.linspace(p, q, 6, endpoint=False) for p, q in zip(CLAU_[:-1], CLAU_[1:])] + [CLAU_[:1]]) + [0, 1.05]
        an = np.arctan2(z[:, 1] / 1.12, z[:, 0] / 1.32)
        z = z + (np.stack([1.32 * np.cos(an), 1.12 * np.sin(an)], 1) - z) * .72 * hin(t)
        p = M.aplica(M.afin(1, X0, Y0) @ cu(t), z * AN / 2.4)
        p[:, 0] = [me.x(x) for x in p[:, 0]]
        return [("r", p, NARANJA, 24)]
    me.lam.vivo(goma, amp=0)
    clau_ojos(me, X0, Y0, AN, cu, pie=1.05 * AN / 2.4, late=lambda t: 1 + .35 * hin(t), b=PUM)
    cosa(me, "corona", X0, Y0, 180, AMBAR, lambda t: cu(t) @ giro(.08 * sin(16 * t), 1, 0, -1.05 * AN / 2.4 - 6 * hin(t) + 72), b=PUM, g=15)
    me.logo(LG / "logo-claude.png", X0 + 262, Y0 + 55, 185, eje=(X0, Y0), mov=cu, b=PUM)
    # el alfiler
    al = [np.array([(0, 0), (3.6, -.16), (3.6, .16), (0, 0)], float)]
    alf = lambda t: (lambda f, e: giro(1.12 + .05 * sin(30 * t), 1.05, 300 + 130 * f + 500 * e, 90 + 270 * f + 1100 * e))(1 - llega(t, .1, PUM - .1) ** 1.6, max(0, t - PUM))
    ficha(me, al, X0, Y0, 100, CA.BLANCO, alf, g=12)
    ficha(me, [D.arco(4.1, 0, .7)], X0, Y0, 100, ROJO_R, alf, g=16)
    # revienta: los trozos de goma
    for k, c in ((1.0, ROJO_R), (.62, CA.BLANCO)):
        ficha(me, [estrella_(12, 3.6, 6.4)], X0, Y0, 100, c, lambda t, k=k: giro(1.2 * (t - PUM), max(.01, k * (1.3 * llega(t, PUM, .07) - 1.4 * llega(t, PUM + .1, .16)))), a=PUM, b=PUM + .27, dura=.001, g=18)
    az = np.random.default_rng(3)
    for i in range(26):
        d, v, w = 2.399 * i, az.uniform(700, 1500), az.uniform(5, 11) * (-1) ** i
        z = np.array([(math.cos(a) * r, sin(a) * r) for a, r in zip(np.linspace(0, 2 * math.pi, 8), [*az.uniform(.5, 1.3, 7), 0])])
        z[-1] = z[0]
        ficha(me, [z], X0, Y0, 100, NARANJA, lambda t, d=d, v=v, w=w: (lambda e: giro(w * e, 1.2, v * math.cos(d) * e, v * sin(d) * e + 700 * e * e))(max(0, t - PUM)), a=PUM, dura=.001, g=11)
    # y era esto
    clau(me, X0, Y0 + 150, 330, (150, 142, 136), lambda t: giro(.12 * sin(16 * t), .4 + .6 * bota(t, PUM + .05, .2), 12 * sin(38 * t), -34 * abs(sin(12 * t))), "plano", a=PUM + .03, dura=.001, g=14)
    aro_(me, X0, Y0, 300, 1.54)
    hueco_titulo(me)
    bloque(g, en, abre, MENTIRA)


def gancho(g, GA, abre, f0, LG, bot):
    """Los ganchos nuevos: el título en un bloque centrado y UNA escena. Se piensan como se ven: lo que va sobre el negro sale del derecho también con espejo (`de`, `izq`)."""
    if GA[0] in "35":
        return {"51": balanza, "52": hucha, "53": imprime, "31": pinocho, "32": careta, "33": globazo}[GA](g, abre, LG)
    if GA[0] == "4":
        return {"41": iman, "42": oficina, "43": avalancha}[GA](g, abre, LG)
    de = lambda tz: T.recto(tz, W / 2)
    izq = lambda x, w: W - x - w if RE.ESPEJO else x
    linea = lambda *q, s=3, amp=2: T.tiembla(T.remuestrea(D.L(*q), 14), amp, 90, s)
    curva = lambda *q, s=3: T.tiembla(T.curva(list(q)), 2, 90, s)
    caja = lambda x, y, w, h, r=40, s=4: T.tiembla(T.remuestrea(G.cierra(M.redondeado(x, y, w, h, r)), 14), 2.2, 90, s)
    lam = g.esc["negro"] = G.Lamina()
    logo = lambda x, y, w, n="claude", **k: lam.logo(LG / f"logo-{n}.png", izq(x, w), y, w, **k)
    fin = f0
    pon = lambda tz, en, q, gr=14, a=-1, dur=.001, **k: g.pinta(de(tz), a, dur, en, q, gr, crece=.4, **k)

    def asoma(x, y, s, en, q, t0, gr=13, salto=34, **k):
        """Un agente que se asoma: la cabeza con su cara, y un brinco en `t0`."""
        mov = lambda t: M.afin(1, 0, -salto * math.sin(math.pi * min(1, max(0, (t - t0) / .34))))
        x = W - x if RE.ESPEJO else x
        cara_ = lambda t: T.gestos(np.array([x, y], float), 112 * s, 0, 0, parpadea(t + x / 91))
        g.pinta([bot(x, y, s), *[lambda t, i=i: cara_(t)[i] for i in range(3)]], -1, .001, en, q, gr, crece=.4, mov=mov, **k)

    def mochila(x, y, k, en, q, g_=20, linea_=False):
        """La mochila, con la boca arriba en (x, y) y 1 = 632 de ancho. Devuelve la forma de su bolsillo."""
        f = lambda *z: [(x + k * u, y + k * v) for u, v in z]
        c_ = lambda *z, s=3: T.tiembla(T.curva(f(*z)), 2, 90, s)
        bols = G.cierra(M.redondeado(x - 210 * k, y + 278 * k, 420 * k, 214 * k, 44 * k))
        cuerpo = T.une(T.curva(f((-304, 28), (-140, 6), (0, 0), (140, 6), (304, 28))), T.curva(f((304, 28), (328, 208), (328, 408), (302, 508), (250, 538))), D.L(*f((250, 538), (-250, 538))), T.curva(f((-250, 538), (-302, 508), (-328, 408), (-328, 208), (-304, 28))))
        pon([T.tiembla(T.remuestrea(cuerpo, 14), 2.2, 90, 5)], en, (abre + .2, .08) if linea_ else q, g_, tapa=de([cuerpo])[0])
        izda, dcha = c_((-318, 108), (-390, 168), (-412, 308), (-380, 438), (-322, 468)), c_((318, 108), (390, 168), (412, 308), (380, 438), (322, 468), s=7)
        pon([izda] if linea_ else [izda, dcha], en, q, g_)
        if linea_:
            g.raya(de([dcha])[0], .04, .5, en, con=.02, nuevo=True, g=g_)
        pon([T.tiembla(T.remuestrea(bols, 14), 2, 90, 6)], en, (abre + .06, .12) if linea_ else q, g_ * .8)
        pon([linea(*f((-180, 334), (180, 334)), s=8), linea(*f((20, 334), (20, 376)), s=9)], en, (abre - .12, .06) if linea_ else q, g_ * .8)  # la cremallera, fuera antes de que asome su cara
        logo(x - 78 * k, y + 72 * k, 156 * k)
        return bols

    def persona(x, y, h, t0, en, q):
        """Un empleado de los de siempre, que aparece en `t0` y da un brinco."""
        x = W - x if RE.ESPEJO else x
        m = T.muneco(x, y, h, (x - .13 * h, y - .36 * h), (x + .13 * h, y - .36 * h))
        cb = np.array([x, y - .85 * h], float)
        g.pinta([T.tiembla(m.trazo, 1.6, 90, int(x)), *[lambda t, i=i: T.gestos(cb, .15 * h, 0, 0, parpadea(t + x / 91))[i] for i in range(3)]], t0, .12 if t0 > 0 else .001, en, q, 12, crece=.4, mov=lambda t: M.afin(1, 0, -26 * math.sin(math.pi * min(1, max(0, (t - t0) / .3)))))

    if GA == "11":  # un Claude de 600 euros igual a tres empleados; la cámara se va de lado hasta él
        en, q = G.cae(g, abre, hacia=(-1, 0))
        logo(96, 400, 260)
        pon(T.escribe("600 €", 232, 726, 92, semilla=5)[0], en, q, 17)
        pon([linea((412, 566), (500, 566), s=4), linea((412, 622), (500, 622), s=5)], en, q, 20)
        for i, x in enumerate((632, 776, 920)):
            persona(x, 860, 430, (-1, .2, .5)[i], en, q)
        g.titular_centro(("600 € Y", "TRABAJA", "COMO TRES"), abre, caja=(966, 1440), esp=en, quita=.1)
        g.sin_sub = abre + .4
        return None

    if GA == "12":  # Claude con seis brazos y una tarea en cada mano; él debajo desde el primer fotograma
        en, q = G.recuadro(g, abre, abre + .7, cierra=f0)
        g.L[-1].borra = (abre + .72, .2)
        q = (abre + .22, .01)
        cx, cy = 540, 550
        for i, (d, x, y, h) in enumerate((("portatil", 196, 410, 100), ("sobre", 150, 600, 110), ("calendario", 214, 776, 130), ("movil", 884, 424, 130), ("megafono", 930, 600, 110), ("claqueta", 866, 776, 120))):
            k = -1 if i < 3 else 1
            m = (x - k * (40 if d == "movil" else 74), y - h / 2)
            giro = lambda t, i=i: (lambda a: M.afin(1, cx, cy) @ np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1.0]]) @ M.afin(1, -cx, -cy))(.05 * math.sin(9 * t + 2.1 * i))
            pon([T.tiembla(T.curva([(cx + k * 92, cy - 40 + 40 * (i % 3)), (cx + k * 170, cy + (-120, 40, 150)[i % 3] * .6), m]), 1.8, 90, 4 + i)], en, q, 15, mov=giro)
            pon(D.pon(d, x, y, h, semilla=3 + i), en, q, 10, mov=giro)
        logo(cx - 104, cy - 104, 208)
        g.titular_centro(("600 € Y", "TRABAJA", "COMO TRES"), abre, caja=(820, 1180), esp=en)
        g.sin_sub = abre + .4
        return None

    if GA == "21":  # la mochila de la que asoman los agentes: la cámara se mete por el bolsillo, y dentro está él
        en, q = G.asoma(g, abre, T.recto([G.cierra(M.redondeado(330, 770, 420, 214, 44))], W / 2)[0], (330, 640, 420), desde=abre - .1)
        for x, y, t0 in ((364, 446, .1), (716, 446, .56), (540, 420, 1.0)):
            asoma(x, y, .66, en, q, t0)
        mochila(540, 492, 1, en, q, linea_=True)
        g.titular_centro(("MIS EMPLEADOS", "CABEN EN UNA", "MOCHILA"), abre, caja=(1072, 1450), esp=en, quita=.1)
        g.sin_sub = abre + .4
        return g.por[-1]

    if GA == "22":  # tres empleados con corbata trabajando en su mesa, y su cabeza es una IA; él debajo desde el primer fotograma (el título lo eligió el autor el 27-12)
        en, q = G.zambulle(g, abre, abre + .52)
        for i, (x, n) in enumerate(((226, "claude"), (540, "chatgpt"), (854, "claude"))):
            teclea = lambda t, i=i: M.afin(1, 0, -13 * abs(math.sin(10 * t + 1.1 * i)))
            pon([curva((x - 122, 734), (x - 118, 610), (x - 84, 540), (x - 28, 514), (x, 512), (x + 28, 514), (x + 84, 540), (x + 118, 610), (x + 122, 734), s=4 + i)], en, q, 16)
            pon([linea((x - 26, 514), (x, 548), (x + 26, 514), s=5 + i), linea((x, 548), (x - 19, 606), (x, 630), (x + 19, 606), (x, 548), s=6 + i, amp=1)], en, q, 11)
            logo(x - 86, 324, 172, n, mov=teclea)
            pon(D.pon("portatil", x, 736, 92, semilla=3 + i), en, q, 12, tapa=de([G.cierra(M.redondeado(x - 72, 646, 144, 90, 8))])[0])
        pon([linea((84, 740), (996, 740), s=8)], en, q, 18)
        g.titular_centro(("MIS EMPLEADOS", "SON IAS"), abre, caja=(826, 1190), alto=230, esp=en)
        g.sin_sub = abre + .4
        return g.por[-1]


    rect = lambda x, y, w, h, r=24: G.cierra(M.redondeado(x, y, w, h, r))
    letra = lambda s, x, y, h, k=4: T.escribe(s, x, y, h, semilla=k)[0]
    ve = lambda z: np.asarray(z, float) * [-1, 1] + [W, 0] if RE.ESPEJO else np.asarray(z, float)  # una forma (un hueco, una tapa), donde se ve
    traza = lambda z, s=5, amp=2.2: T.tiembla(T.remuestrea(np.asarray(z, float), 14), amp, 90, s)

    def cae_billetes(en, q, x, y0, y1, n, h, cada=.34):
        """Billetes que caen girando hasta `y1`, uno detrás de otro."""
        for i in range(n):
            t0 = -.3 + cada * i

            def mov(t, t0=t0, i=i):
                u = (t - t0) / .62
                if not 0 <= u < 1:
                    return M.afin(1, 0, -3000)
                a = (-.5, .4, -.25, .55)[i % 4] * (1 - u) * (-1 if RE.ESPEJO else 1)
                dx = (-110, 90, -40, 130)[i % 4] * (1 - u) * (-1 if RE.ESPEJO else 1)
                X_ = W - x if RE.ESPEJO else x
                return M.afin(1, X_ + dx, y0 + (y1 - y0) * u ** 1.5) @ np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1.0]]) @ M.afin(1, -W / 2, 0)
            pon(D.pon("billete", W / 2, h / 2, h, semilla=3 + i), en, q, 11, mov=mov)

def monta():
    g = Guia("de-pie-200-euros", arregla, "jarvis")
    en, toma, hk = g.en, g.toma, g.hk
    LG = g.B / "pantallas"

    # ── los tiempos ──
    OP = G.opcion(g, 1, 2, 3, 4, 5)  # los hooks con el gancho nuevo: 1, la escena en grande sola; 2, su cara con la imagen
    GA = f"{g.hook}{OP}" if OP else ""
    abre = {"11": 1.6, "12": 1.64, "21": 1.46, "22": 1.5, "31": 1.85, "32": 1.85, "41": 2.0, "42": 2.0, "51": 1.85, "52": 1.85, "33": 1.85, "43": 1.95, "53": 1.85}.get(GA, .5)
    f0 = toma(1) - .004
    sal_jar, ent_jar = toma(6) - .06, toma(7) - .34
    ent_dia = toma(10) - .36
    sal_mon, va_rol, ent_rol = en("lo", 2) - .1, toma(12) - .1, toma(13) - .36
    baja = en("pasa") - .16
    va_hum = en("a", 2) - .1
    ent_hum = toma(16) - .34
    sal_del, ent_del = en("necesita") - .1, toma(17) - .3
    cierra = g.dura - .52

    # ── él ──
    K = dict(fondo=lambda t: .5)
    zs = {0: 1.08, 1: 1.2, 2: 1.04, 3: 1.18, 4: 1.26, 5: 1.1, 6: 1.0, 7: 1.2, 8: 1.06, 9: 1.18}
    prota = g.persona([zs.get(i, 1.08) for i in range(22)], **K)
    prota.solo = g.tomas(range(10))

    def aparta(per, i, q, sube=0.0):
        """La cara de la toma `i` a la fracción `q` del ancho (lo que deje el zoom)."""
        e = per.enc[i]
        per.enc[i] = [(k, z, cx + (.5 - q) / z, cy - sube, p) for k, z, cx, cy, p in e] if isinstance(e, list) else (e[0], e[1] + (.5 - q) / e[0], e[2] - sube, *e[3:])
    for i in (1, 2, 3, 4, 5, 7, 8, 9):
        aparta(prota, i, .27)
    cerca = g.plano("cerca", [(-1, 1.2, .01), (toma(11), 1.04, .01), (toma(13), 1.2, .01), (toma(14), 1.06, .01), (toma(15), 1.22, .01)], solo=range(10, 16))
    for i in (10, 13, 14, 15):
        aparta(cerca, i, .27)
    fin = g.plano("fin", [(-1, 1.08, .008), (en("cosas") - .05, 1.24, .01), (toma(17), 1.1, .01)], solo=(16, 17))
    for i in (16, 17):
        aparta(fin, i, .27)

    esc = {"cl": M.Interfaz([[(0, LG / "logo-claude.png")]], lambda t: 0.0), "gp": M.Interfaz([[(0, LG / "logo-chatgpt.png")]], lambda t: 0.0)}

    def quieto(por):
        por.mueve, por.p = [], lambda t: 0.0
        return por

    def icono(n, cual, donde, x, y, w, a, b, entra=.001):
        quieto(g.portal(n, donde, cual, (x, y, w, w * 16 / 9), [("entrar", 900, .5)], lambda p: M.redondeado(x, y, w, w, w * .2), abre=(a, a + entra), cierra=(b, b + .004), viaja=donde != "negro"))
        return T.tiembla(T.marco(x - 9, y - 9, w + 18, w + 18, w * .22, 1, 5, "izquierda" if x < 400 else "derecha", int(y), 2.0), 1.2, 80, 3)

    P1, C1, F1 = "en:prota", "en:cerca", "en:fin"

    def dib(d, x, y, h, a, b, quita, esp=P1, nuevo=False, g_=10, con=.12, resto=None, **k):
        """Un dibujo del banco: el contorno lo traza la línea, y el resto sale con él."""
        o = D.pon(d, x, y, h, **k)
        g.raya(o[0], a, b, esp, con=.02 if nuevo else con, nuevo=nuevo, g=g_, queda=quita)
        if len(o) > 1:
            g.pinta(o[1:], b - .1 if resto is None else resto, .2, esp, quita, g_ - 2)

    def gestos(x, y, r, animo=1, mira=-.3, habla=0.0):
        def f(t):
            o = T.gestos(np.array([x, y], float), r, f_(habla)(t), mira, parpadea(t + x / 97))
            if f_(animo)(t) < 0:
                o[2] = np.column_stack([o[2][:, 0], 2 * (y + .42 * r) - o[2][:, 1]])
            return o
        return [lambda t, i=i: f(t)[i] for i in range(3)]

    def cara(esp, x, y, r, a, quita, lleva=None, animo=1, g_=9, linea=False, dur=.18, mira=-.3, habla=0.0, **k):
        """Una cara, con lo que lleve puesto. `linea`: la traza la línea."""
        aro = T.tiembla(D.arco(x, y, r, a=-90, b=270), 1.6, 80, int(x + y))
        if linea:
            g.raya(aro, a, a + dur, esp, g=g_ + 1, queda=quita, **{"con": .14, **k})
        lleva = (lleva,) if isinstance(lleva, str) else lleva or ()
        junto = [q for d in lleva if d not in D.TAPA for q in D.pon(d, x, y, r, amp=1.2)]
        g.pinta(([] if linea else [aro]) + gestos(x, y, r, animo, mira, habla) + junto, a + dur * .7, .2, esp, quita, g_, vivo=.35)
        for d in lleva:
            if d in D.TAPA:
                g.pinta(D.pon(d, x, y, r, amp=1.2), a + dur * .8, .16, esp, quita, g_, tapa=D.tapa(d, x, y, r))

    redondos = g.alt("agentes")

    def bot(x, y, s, semilla=4):
        if redondos:  # de cabeza redonda, con la antena de muelle y dos auriculares
            elip = lambda a, b: [(s * 118 * math.sin(q) + x, y - s * 92 * math.cos(q)) for q in np.radians(np.linspace(a, b, 24))]
            muelle = [(x + s * u, y + s * v) for u, v in ((0, -131), (20, -124), (-20, -116), (20, -108), (-20, -100), (0, -92))]
            oreja = lambda k: D.arco(x + k * 118 * s, y, 26 * s, 36 * s, a=-90 if k > 0 else 90, b=90 if k > 0 else 270)
            return T.tiembla(T.une(D.arco(x, y - 146 * s, 15 * s, a=90, b=450), muelle, elip(0, 66), oreja(1), elip(114, 246), oreja(-1), elip(294, 360)), 1.2, 90, semilla)
        """La cabeza del agente de un trazo: la bola, la antena y la caja con sus orejas."""
        q = [(0, -90), (85, -90), (115, -62), (115, -28), (140, -28), (140, 28), (115, 28), (115, 62), (85, 90), (-85, 90), (-115, 62), (-115, 28), (-140, 28), (-140, -28), (-115, -28), (-115, -62), (-85, -90), (0, -90)]
        return T.tiembla(T.une(D.arco(x, y - 146 * s, 15 * s, a=90, b=450), [(x + s * u, y + s * v) for u, v in q]), 1.4, 90, semilla)

    def agente(esp, x, y, s, a, b, quita, linea=True, g_=10, mira=-.3, **k):
        """Un agente: la línea le hace la cabeza y él pone la cara."""
        if linea:
            g.raya(bot(x, y, s), a, b, esp, g=g_, queda=quita, **{"con": .12, **k})
        else:
            g.pinta([bot(x, y, s)], a, b - a, esp, quita, g_)
        f = lambda t: T.gestos(np.array([x, y], float), 100 * s, 0, mira, parpadea(t + x / 91))
        g.pinta([lambda t, i=i: f(t)[i] for i in range(3)], b - .06, .12, esp, quita, g_, vivo=.35)

    def tacha(d, x, y, h, a, b, quita, esp=P1, g_=17):
        eq = D.pon("equis", x, y, h)
        m = (a + b) / 2
        g.raya(eq[0], a, m - .02, esp, con=.08, g=g_, queda=quita)
        g.pinta([eq[1]], m + .03, b - m - .03, esp, quita, g_)

    # 1 · el arranque del reel, con los dos logos y el título desde el primer fotograma
    LW = 176
    (cx_, cy_), (px_, py_) = {1: ((712, 540), (712, 770)), 2: ((96, 540), (96, 770)), 3: ((96, 540), (712, 540))}[g.aspecto]
    c = gancho(g, GA, abre, f0, LG, bot) if GA else g.arranque_reel(abre, caja=(480, 860), aire=100, vuelta=.62, luego={1: lambda: hk("IA") - .1, 2: lambda: hk("equipo") - .06, 3: lambda: hk("agentes") - .06, 4: lambda: hk("agentes") - .06, 5: lambda: hk("agentes") + .3}[g.hook]())
    if not GA:
        c.cierra = (f0, f0 + .002)
    for esc_, a, b in () if GA else (("negro", -2, abre + .46), ("prota", abre + .46, f0)):
        aro_c = icono("cl-" + esc_, "cl", esc_, cx_, cy_, LW, a, b)
        aro_g = icono("gp-" + esc_, "gp", esc_, px_, py_, LW, a, b)
    lineas = {1: [("LE PAGO 600 €", 266, 68), ("A CLAUDE", 362, 76), ("Y TRABAJA COMO", 1378, 66), ("TRES PERSONAS", 1466, 78)],
              2: [("MIS EMPLEADOS", 266, 68), ("SON IAS", 362, 76), ("Y CABEN EN", 1378, 66), ("UNA MOCHILA", 1466, 78)],
              3: [("NINGUNO DE", 266, 68), ("MIS EMPLEADOS", 362, 76), ("DE IA ME PIDE", 1378, 66), ("VACACIONES", 1466, 78)],
              4: [("EN CASA", 266, 68), ("CREEN QUE TIRO", 362, 76), ("EL DINERO", 1378, 66), ("EN IA", 1466, 78)],
              5: [("GASTO MÁS EN CENAS", 268, 66), ("QUE EN LA IA", 362, 76), ("QUE TRABAJA", 1378, 66), ("POR MÍ", 1466, 78)]}[g.hook]
    if not GA:
        g.titular(lineas, -1, dur=.001, quita=(f0, .001))
    q1 = (f0, .004)
    dud = lambda x, y, s: T.curva([(x - 46 * s, y - 60 * s), (x - 30 * s, y - 114 * s), (x + 18 * s, y - 128 * s), (x + 58 * s, y - 90 * s), (x + 46 * s, y - 44 * s), (x + 12 * s, y - 14 * s), (x + 8 * s, y + 30 * s)])
    viejo = 0 if GA else g.hook
    if viejo == 1:
        g.raya(aro_c, hk("IA") - .1, hk("IA") + .16, P1, con=.02, nuevo=True, g=10)
        dib("calendario", 184, 760, 190, hk("suscripción") - .1, hk("suscripción") + .24, q1, nuevo=True)
        tacha(None, 184, 752, 170, hk("suscripción") + .32, hk("suscripción") + .66, q1)
    if viejo == 1 or GA[:1] == "1":  # el reloj de las horas que ahorra
        rx, ry = 184, 960
        g.raya(T.une(T.anillo(rx, ry, 96, 96, 1.02, -1.57, 41, 2, 0), [(rx, ry - 96), (rx, ry - 58), (rx, ry), (rx + 46, ry + 22)]), hk("cuántas") - .06, hk("horas") + .14, P1, con=.12, nuevo=bool(GA), g=11, queda=q1)
        g.pinta(D.rayos(rx, ry, 116, 148, 10), hk("ahorre") - .06, .16, P1, q1, 9)
    if viejo == 2:
        for i, (x, y) in enumerate(((800, 640), (740, 860), (850, 1010))):
            a = hk("equipo") - .06 + .26 * i if i < 2 else hk("agentes") + .02
            agente(P1, x, y, .5, a, a + .22, q1, nuevo=i == 0, **({"con": .02} if i == 0 else {}))
        dib("portatil", 190, 1130, 130, hk("trabajando") - .02, hk("en") + .1, q1, nuevo=True)
        g.raya(aro_c, hk("Mac") - .08, hk("Mac") + .16, P1, con=.12, g=10)
    if viejo == 3:
        agente(P1, 800, 870, .66, hk("agentes") - .06, hk("agentes") + .3, q1, nuevo=True, con=.02)
        g.raya(T.muneco(184, 1130, 330, (110, 980), (270, 950)).trazo, hk("quitar") - .1, hk("trabajos") + .04, P1, con=.02, nuevo=True, g=10, queda=q1)
        g.pinta(D.pon("corbata", 184, 912, 74), hk("trabajos"), .14, P1, q1, 8)
        tacha(None, 184, 1110, 260, hk("trabajos") + .16, hk("trabajos") + .5, (hk("mentira") - .04, .08))
        g.raya(aro_c, hk("mentira") - .06, hk("mentira") + .2, P1, con=.12, g=10)
        g.raya(D.pon("tic", 190, 760 + 60, 110)[0], hk("atrás") - .1, hk("atrás") + .12, P1, con=.12, g=15, queda=q1)
    if viejo == 4:
        for i, (x, y) in enumerate(((184, 620), (184, 800), (184, 980))):
            a = hk("agentes") - .06 + .24 * i
            agente(P1, x, y, .46, a, a + .2, q1, nuevo=i == 0, **({"con": .02} if i == 0 else {}))
        g.raya(aro_c, hk("600") - .06, hk("600") + .2, P1, con=.02, nuevo=True, g=10)
        g.pinta(D.pon("billete", 802, 1090, 100), hk("euros") - .04, .24, P1, q1, 9)
        g.raya(aro_g, hk("mes") - .06, hk("mes") + .2, P1, con=.12, g=10)
    if viejo == 5:
        agente(P1, 800, 660, .64, hk("agentes") + .28, hk("pagan") + .06, q1, nuevo=True, con=.02)
        g.pinta([l for k, x in enumerate((710, 800, 890)) for l in D.pon("moneda", x, 880, 84, semilla=k)], hk("pagan") + .1, .4, P1, (hk("sabes") - .04, .08), 9)
        dib("hoja", 800, 1090, 270, hk("sabes") - .06, hk("cómo") + .16, q1)
        g.pinta([D.L((774, y), (860, y)) for y in (900, 960, 1020)], hk("mandarles"), .2, P1, q1, 9)
        g.pinta([T.recto(T.curva([(734, y), (744, y + 12), (762, y - 14)])) for y in (900, 960, 1020)], hk("tareas") - .06, .24, P1, q1, 10)

    # 2 · 600 de Claude y 100 de ChatGPT
    q2 = (toma(2) - .004, .004)
    a_c, a_g = en("600") - .1, en("100") - .1
    aro = icono("cl-1", "cl", "prota", 552, 400, 150, toma(1) + .02, q2[0], .12)
    g.raya(aro, toma(1) + .03, a_c + .2, P1, con=.02, nuevo=True, g=10, queda=q2)
    g.titular([("600 €", 438, 74, en("600") - .06, .2)], 0, quita=q2, esp=P1, x=888)
    mon6 = g.alt("pagos")  # seis monedas y una
    g.pinta([p for k in range(6) for p in D.pon("moneda", 622 + 72 * k, 706, 66, semilla=k)] if mon6 else [p for k in range(4) for p in D.pon("billete", 800, 700 - 22 * k, 84, semilla=k)[:1]] + D.pon("billete", 800, 612, 84)[1:], en("600") + .1, .3, P1, q2, 8)
    aro = icono("gp-1", "gp", "prota", 552, 740, 150, a_g - .06, q2[0], .12)
    g.raya(aro, a_g - .02, a_g + .26, P1, con=.12, g=10, queda=q2)
    g.titular([("100 €", 778, 74, en("100"), .2)], 0, quita=q2, esp=P1, x=888)
    g.pinta(D.pon("moneda", 622, 1040, 66) if mon6 else D.pon("billete", 800, 1040, 84), en("100") + .14, .2, P1, q2, 8)

    # 3 · 700 euros al mes: el calendario
    q3 = (toma(3) - .004, .004)
    g.titular([("700 €", 262, 118, toma(2) + .02, .26)], 0, quita=q3, esp=P1, x=788)
    if not g.alt("mes"):
        dib("calendario", 800, 1010, 340, toma(2) + .06, en("euros") + .16, q3, con=.08, g_=11, resto=en("al") - .06)
    else:
        # el recibo del mes
        re1 = T.une([(664, 560), (936, 560), (936, 980)], [(936 - 34 * k, 980 + (26 if k % 2 else 0)) for k in range(1, 9)], [(664, 980), (664, 560)])
        g.raya(T.tiembla(re1, 1.6, 90, 6), toma(2) + .06, en("euros") + .16, P1, con=.08, g=11, queda=q3)
        g.pinta(D.letras(700, 620, 200, 5, 56, .7, 4) + [D.L((700, 900), (900, 900)), D.L((700, 930), (820, 930))], en("al") - .06, .3, P1, q3, 9)

    # 4 · no es software, ni plataformas: son sueldos
    q4 = (toma(4) - .004, .004)
    if not g.alt("software"):
        dib("codigo", 834, 850, 264, toma(3) + .04, en("apunto") + .1, q4, con=.08, g_=11, resto=en("como") - .1)
    else:
        dib("navegador", 834, 850, 250, toma(3) + .04, en("apunto") + .1, q4, con=.08, g_=11, resto=en("como") - .1)
    tacha(None, 834, 868, 300, en("software") - .04, en("software") + .34, q4)
    q5a = (en("es", 3) - .06, .08)
    if not g.alt("plataformas"):
        dib("play", 834, 700, 226, toma(4) + .03, en("gasto") + .04, q5a, con=.08, g_=11)
    else:
        dib("movil", 834, 716, 290, toma(4) + .03, en("gasto") + .04, q5a, con=.08, g_=11)
        g.pinta(T.recto([D.L((812, 540), (812, 610), (866, 575), (812, 540))], 834), en("gasto"), .16, P1, q5a, 9)
    tacha(None, 834, 716, 260, en("plataformas") - .02, en("plataformas") + .36, q5a)
    q5 = (toma(5) - .004, .004)
    if not g.alt("sueldos"):
        dib("nomina", 838, 930, 460, en("es", 3) - .04, en("sueldos") + .04, q5, con=.1, g_=11, resto=en("gasto", 2) + .06)
    else:
        # el sobre de la paga, con los billetes asomando
        dib("sobre", 834, 960, 250, en("es", 3) - .04, en("sueldos") + .04, q5, con=.1, g_=11, resto=en("gasto", 2) + .06)
        g.pinta([p for k in range(3) for p in D.pon("billete", 834, 690 - 86 * k, 78, semilla=k)], en("sueldos") - .06, .4, P1, q5, 9)

    # 5 · un equipo entero trabajando desde el Mac
    q6 = (sal_jar + .02, .06)
    EQ = ((740, 440), (916, 440), (740, 700), (916, 700))
    g.raya(T.une(bot(*EQ[0], .54, 0), bot(*EQ[1], .54, 1)), en("equipo") - .1, en("equipo") + .34, P1, con=.08, g=9, queda=q6)
    g.pinta([bot(*EQ[2], .54, 2), bot(*EQ[3], .54, 3)] + [q for x, y in EQ for q in gestos(x, y, 54)], en("equipo") + .14, .6, P1, q6, 9, vivo=.35)
    g.pinta([q for i, (x, y) in enumerate(EQ) for q in (T.marco(x - 70, y + 60, 140, 86, 12, 1, 0, "izquierda", i, 1.4), D.L((x - 82, y + 146), (x + 82, y + 146)))], en("trabajando") - .06, .4, P1, q6, 8)
    dib("portatil", 796, 1160, 220, en("desde") - .06, en("Mac") + .1, q6, g_=11)
    icono("cl-mac", "cl", "prota", 756, 978, 82, en("Mac") - .04, sal_jar + .02, .1)

    # 6 · Jarvis: él se encoge a una ventana, le tira la tarea y él la reparte
    J = "jarvis"
    qj = (ent_jar + .58, .004)
    Re = (92, 262, 232, 232 * 16 / 9)
    ven = g.portal("jarvis", "hondo", "prota", Re, [("salir", sal_jar, .6), ("entrar", ent_jar, .62)], radio=26, pega=g.mundo.e[J])
    g.raya(enmarca(ven, 1, 9, 2.6, 13, 5, 16, 26, "derecha"), sal_jar + .04, sal_jar + .46, "fuera:jarvis", con=.02, nuevo=True, queda=qj, g=9)
    jx, jy = 690, 480
    agente(J, jx, jy, 1.12, en("Jarvis") - .1, en("Jarvis") + .3, qj, g_=11)
    g.pinta([T.curva([(jx - 128, jy - 34), (jx - 118, jy - 130), (jx - 40, jy - 172), (jx + 40, jy - 172), (jx + 118, jy - 130), (jx + 128, jy - 34)]), T.curva([(jx - 150, jy + 34), (jx - 130, jy + 110), (jx - 60, jy + 128)]), D.arco(jx - 48, jy + 128, 12)], en("jefe") - .06, .3, J, qj, 10)
    g.titular([("JARVIS", 664, 84, en("Jarvis") + .16, .3)], 0, quita=qj, esp=J, x=jx)
    AG = [(170, 1010), (414, 1070), (660, 1070), (900, 1010)]
    ti, re_ = en("tiro") + .02, en("reparto") - .1
    caja_ = lambda s: T.tiembla(T.une(T.marco(-s / 2, -s / 2, s, s, s * .1, 1, 0, "izquierda", 12, 1.4), [(-s / 2, -s * .16), (s / 2, -s * .16)]), 1.0, 60, 4)
    if g.alt("tarea"):  # una nota, y del jefe sale un camino a cada uno
        caja_ = lambda s: T.tiembla(T.une([(s * .3, -s * .56), (-s * .44, -s * .56), (-s * .44, s * .56), (s * .44, s * .56), (s * .44, -s * .4), (s * .3, -s * .56), (s * .3, -s * .4), (s * .44, -s * .4)], [(s * .3, -s * .1), (-s * .3, -s * .1), (-s * .3, s * .14), (s * .26, s * .14)]), .8, 60, 4)
    vue = lambda t: (lambda u: np.array([250 + (436 - 250) * u, 620 + (jy + 40 - 620) * u - 240 * u * (1 - u) * 1.6]))(suave((t - ti) / .5))
    g.raya(lambda t: caja_(96) + vue(t), ti - .26, ti + .02, J, con=.12, g=10, queda=(re_, .1))
    ho_ = T.une(*[T.une(T.curva([(jx, 780), (jx + (x - jx) * .3, 850), (x - (x - jx) * .1, 850 + (y - 1010) * .5), (x, y - 118)]), T.curva([(jx, 780), (jx + (x - jx) * .3, 850), (x - (x - jx) * .1, 850 + (y - 1010) * .5), (x, y - 118)])[::-1]) for x, y in AG]) if g.alts["tarea"] else T.une(*[[(jx, 780), (jx, 836), (x, 836 + .0 * y), (x, y - 118), (x, 836), (jx, 836)] for x, y in AG])
    g.raya(T.tiembla(ho_, 1.4, 90, 5), re_, en("agentes") + .1, J, con=.12, g=9, queda=qj)
    g.pinta([q for i, (x, y) in enumerate(AG) for q in [bot(x, y, .52, i)] + gestos(x, y, 52)], en("entre") - .2, .6, J, qj, 8.6, vivo=.35)
    baj = lambda x, y, i: vuela((jx, 760), (x, y + 104), en("agentes") - .1 + .05 * i, .3, 0)
    g.pinta([caja_(58) + [170, 1114]], en("agentes") - .1, .06, J, qj, 8, mov=baj(170, 1010, 0))
    for i, (x, y) in enumerate(AG[1:]):
        g.pinta([caja_(58) + [x, y + 104]], en("agentes") - .05 + .05 * i, .06, J, qj, 8, mov=baj(x, y, i + 1))

    # 7 · cada mañana, las noticias
    q7 = (toma(8) - .004, .004)
    a7 = ent_jar + .6
    SX, SY = 800, 360
    if not g.alt("manana"):
        g.raya(T.une([(590, 420), (690, 420)], D.arco(SX, 420, 96, a=180, b=360), [(1006, 420)]), a7, en("mañana") + .1, P1, con=.02, nuevo=True, g=11, queda=q7)
        g.pinta(D.rayos(SX, 420, 118, 160, 7, 190, 350), en("mañana"), .2, P1, q7, 10)
    else:
        # el despertador
        g.raya(T.une(T.anillo(SX, 404, 92, 92, 1.02, -1.57, 5, 2, 0), [(SX, 312), (SX, 346), (SX, 404), (SX + 40, 424)]), a7, en("mañana") + .1, P1, con=.02, nuevo=True, g=11, queda=q7)
        g.pinta([D.arco(SX + k * 74, 318, 34, a=-150 if k < 0 else -120, b=-10 + 70 * (k > 0) - 50 * (k < 0)) for k in (-1, 1)] + [D.L((SX + k * 62, 474), (SX + k * 88, 506)) for k in (-1, 1)] + [D.arco(SX + k * 74, 318, 62, a=-130 if k < 0 else -80, b=-100 if k < 0 else -50) for k in (-1, 1)], en("mañana"), .2, P1, q7, 9)
    agente(P1, 800, 640, .8, en("agente") - .1, en("agente") + .26, q7)
    if not g.alt("noticias"):
        dib("periodico", 838, 1150, 310, en("noticias") - .16, en("noticias") + .24, q7, g_=11, resto=en("noticias") + .1)
    else:
        dib("megafono", 820, 1130, 250, en("noticias") - .16, en("noticias") + .24, q7, g_=11, resto=en("noticias") + .1)
    g.pinta(D.pon("estrella", 960, 850, 120), en("importantes") - .02, .26, P1, q7, 11)

    # 8 · decenas de vídeos
    q8 = (toma(9) - .004, .004)
    if not g.alt("videos"):
        dib("claqueta", 834, 700, 290, toma(8) + .03, en("editado") + .1, q8, nuevo=True, g_=11)
    else:
        dib("camara", 834, 700, 240, toma(8) + .03, en("editado") + .1, q8, nuevo=True, g_=11)
    g.pinta([q for k in range(6) for q in D.pon("play", 690 + 140 * (k % 3), 880 + 160 * (k // 3), 82, semilla=k)], en("decenas") - .06, .54, P1, q8, 8)
    g.raya(T.marco(604, 772, 424, 300, 20, 1, 0, "derecha", 9, 3), en("vídeos") - .1, en("vídeos") + .24, P1, con=.14, g=9)

    # 9 · las presentaciones: en la pizarra está él, y por ella se entra
    portatil = g.alt("pizarra")
    dx, dy, dw, dh = (604, 420, 392, 400) if not portatil else (604, 420, 330, 380)
    qd = (ent_dia + .56, .004)
    Rd = (dx, dy - 40, dw, dw * 16 / 9)
    g.portal("diapo", "prota", "cerca", Rd, [("entrar", ent_dia, .62)], lambda p: M.redondeado(dx, dy + (Rd[1] - dy) * p, dw, dh + (Rd[3] - dh) * p, 8), abre=(en("presentaciones") - .1, en("presentaciones") + .06), cierra=(ent_dia + .64, ent_dia + .641))
    if not portatil:
        g.raya(T.tiembla(T.une([(dx - 40, dy - 14), (dx + dw + 24, dy - 14), (dx + dw + 10, dy - 14), (dx + dw + 10, dy + dh + 12), (dx - 12, dy + dh + 12), (dx - 12, dy - 14)]), 1.4, 90, 6), toma(9) + .03, en("presentaciones") - .02, "fuera:diapo", con=.1, g=11, queda=qd)
        g.pinta([D.L((800, dy + dh + 12), (800, dy + dh + 70)), D.L((720, dy + dh + 130), (800, dy + dh + 70), (880, dy + dh + 130))], en("presentaciones") + .02, .16, "fuera:diapo", qd, 10)
    else:
        # un portátil
        g.raya(T.tiembla(T.une([(dx - 44, dy + dh + 70), (dx - 14, dy + dh + 14)], [(dx - 14, dy - 12), (dx + dw + 6, dy - 12), (dx + dw + 6, dy + dh + 14), (dx - 14, dy + dh + 14), (dx + dw + 6, dy + dh + 14)], [(dx + dw + 12, dy + dh + 70), (dx - 44, dy + dh + 70)]), 1.4, 90, 6), toma(9) + .03, en("presentaciones") - .02, "fuera:diapo", con=.1, g=11, queda=qd)
        g.pinta([D.L((dx - 10 + 40 * k, dy + dh + 32), (dx + 16 + 40 * k, dy + dh + 32)) for k in range(10)] + [D.L((dx + 130, dy + dh + 52), (dx + 260, dy + dh + 52))], en("presentaciones") + .02, .16, "fuera:diapo", qd, 7)
    for i, x in enumerate((670, 800, 930)):
        cara("fuera:diapo", x, 1090, 50, en("clientes") - .22 + .1 * i, qd, ("gafas", None, "gorra")[i], g_=8.6, dur=.14)

    # 10 · informes, WhatsApp, correo
    q10 = (sal_mon + .02, .06)
    if not g.alt("informes"):
        dib("informe", 800, 520, 250, ent_dia + .62, en("informes") + .1, q10, C1, nuevo=True, g_=11)
    else:
        # la gráfica del informe
        g.raya(T.tiembla(T.une([(668, 280), (668, 520), (940, 520)]), 1.4, 60, 5), ent_dia + .62, en("informes") - .06, C1, con=.02, nuevo=True, g=11, queda=q10)
        g.pinta([T.marco(696 + 58 * k, 520 - h, 40, h, 5, 1, 0, "izquierda", k, 1.2) for k, h in enumerate((70, 110, 150, 200))], en("informes") - .1, .3, C1, q10, 9)
    if not g.alt("whatsapp"):
        me = D.dialogo(640, 580, 320, 180, 1, 46)
        g.raya(me, en("responde") - .06, en("WhatsApp") + .04, C1, con=.14, g=11, queda=q10)
        g.pinta(T.recto([T.curva([(740 + 70 * k, 672), (762 + 70 * k, 698), (812 + 70 * k, 634)]) for k in (0, 1)]), en("WhatsApp"), .16, C1, q10, 12)
    else:
        # la conversación: le escriben y contesta
        g.raya(D.dialogo(620, 574, 230, 84, -1, 30), en("responde") - .06, en("WhatsApp") - .1, C1, con=.14, g=10, queda=q10)
        g.pinta(D.letras(652, 616, 160, 1, 30, 1, 5), en("responde") + .1, .14, C1, q10, 8)
        g.raya(D.dialogo(730, 696, 250, 84, 1, 30), en("WhatsApp") - .08, en("WhatsApp") + .2, C1, con=.06, g=10, queda=q10)
        g.pinta(T.recto([T.curva([(800 + 44 * k, 740), (814 + 44 * k, 758), (846 + 44 * k, 718)]) for k in (0, 1)]), en("WhatsApp") + .1, .16, C1, q10, 10)
    dib("sobre", 800, 1050, 200, en("correo") - .16, en("correo") + .18, q10, C1, g_=11)
    g.pinta([D.arco(720 + 80 * i, 1130, 12) for i in range(3)], en("así") - .08, .24, C1, q10, 12)

    # 11 · todo lo de un ordenador: él, en el monitor, y los agentes alrededor
    MO, RO = "monitor", "roles"
    g.mundo.lado(MO, J, 0, 2)
    g.mundo.lado(RO, MO, 1, 0)
    g.mundo.salta(ent_jar + .9, MO)
    q11 = (va_rol + .6, .004)
    wx, wy, ww, wh = 330, 420, 420, 470
    Rm = (wx, wy - 100, ww, ww * 16 / 9)
    mon = g.portal("monitor", "hondo", "cerca", Rm, [("salir", sal_mon, .6)], lambda p: M.redondeado(wx, wy + (Rm[1] - wy) * p, ww, wh + (Rm[3] - wh) * p, 18), pega=g.mundo.e[MO], cierra=(va_rol + .6, va_rol + .601))
    g.raya(T.une(T.marco(wx - 16, wy - 16, ww + 32, wh + 32, 26, 1, 0, "izquierda", 8, 2), [(wx - 16, wy + wh + 16), (500, wy + wh + 16), (486, wy + wh + 96), (400, wy + wh + 100), (680, wy + wh + 100), (594, wy + wh + 96), (580, wy + wh + 16)]), sal_mon + .16, en("ordenador") + .06, "fuera:monitor", con=.02, nuevo=True, g=11, queda=q11)
    CU4 = ((190, 400), (190, 720), (890, 720), (890, 400))
    g.raya(bot(*CU4[0], .6), en("ordenador") + .1, en("ordenador") + .4, MO, con=.05, g=9.6, queda=q11)
    g.pinta([q for x, y in CU4[1:] for q in [bot(x, y, .6)]], en("ordenador") + .3, .5, MO, q11, 9.6)
    g.pinta([q for x, y in CU4 for q in gestos(x, y, 60)], en("ordenador") + .4, .5, MO, q11, 9, vivo=.35)
    g.pinta([D.L((190 if l < 0 else 890, y + 60), (190 if l < 0 else 890, y + 96), (wx - 20 if l < 0 else wx + ww + 20, y + 96)) for l in (-1, 1) for y in (400, 720)], en("agentes", 2) - .3, .3, MO, q11, 8)

    # 12 · ¿cuánto te costaría una persona en cada rol?
    g.mundo.va(va_rol, RO, .6)
    qr = (ent_rol + .56, .004)
    SU = 1190
    a12, b12 = va_rol + .12, en("persona") + .1
    otros = g.alt("costes")
    OF = ("gorra", "pelo-loco", "gafas", "auriculares") if otros else ("auriculares", "gafas", "gorra", "pelo-loco")
    XS = (176, 420, 664, 908)
    fs = [T.muneco(x, SU, 330, (x - 84, SU - 130), (x + 84, SU - 130)) for x in XS]
    g.raya(T.une([(60, SU + 6)], *[f.trazo for f in fs], [(1016, SU + 6), (60, SU + 6)]), a12, b12, RO, con=.1, g=9.4, queda=qr)
    for i, f in enumerate(fs):
        d, (cx, cy) = OF[i], f.cara
        suyo = D.pon(d, cx, cy, f.r, amp=1.2)
        g.pinta(gestos(cx, cy, f.r, 1, .1) + ([] if d in D.TAPA else suyo), a12 + (b12 - a12) * (i + .9) / 4.6, .2, RO, qr, 8, vivo=.35)
        if d in D.TAPA:
            g.pinta(suyo, a12 + (b12 - a12) * (i + 1.1) / 4.6, .14, RO, qr, 8, tapa=D.tapa(d, cx, cy, f.r))
    g.pinta([q for i, x in enumerate(XS) for q in ([D.dialogo(x - 62, 690, 124, 104, -1, 26)] if otros else D.pon("etiqueta", x, 800, 96)) + list(T.escribe("?", x + (0 if otros else 14), 716 if otros else 728, 50, semilla=i)[0])], en("cada", 2) - .06, .6, RO, qr, 8.4)
    bx, by, br = 540, 450, 168
    glo = T.tiembla(D.arco(bx, by, br, a=90, b=450, n=60), 2.2, 90, 63)
    g.raya(glo, en("esos") - .1, en("roles") + .06, RO, con=.14, g=11, queda=qr)
    g.titular([("€", by - 100, 190, en("roles") - .06, .16)], 0, quita=(ent_rol - .06, .08), esp=RO, x=bx)
    g.en_forma("duda", glo, (bx, by), br, 460, [("entrar", ent_rol, .64)], ent_rol + .3, dentro="cerca", abre=(ent_rol - .06, ent_rol + .06), pega=g.mundo.e[RO], tarda=1.5)

    # 13 · con 700 euros no pagas una nómina
    q13 = (toma(14) - .004, .004)
    if not g.alt("setecientos"):
        dib("billete", 796, 470, 190, ent_rol + .66, en("700", 2) + .16, q13, C1, nuevo=True, g_=11)
    else:
        dib("moneda", 796, 470, 190, ent_rol + .66, en("700", 2) + .16, q13, C1, nuevo=True, g_=11)
        g.pinta(D.pon("moneda", 660, 480, 100, semilla=1) + D.pon("moneda", 932, 480, 100, semilla=2), en("euros", 2) - .1, .24, C1, q13, 9)
    g.titular([("700 €", 530, 96, en("700", 2) - .04, .26)], 0, quita=q13, esp=C1, x=796)
    dib("sobre" if g.alt("nopagas") else "nomina", 796, 1100 if g.alts["nopagas"] else 1160, 270 if g.alts["nopagas"] else 470, en("no", 4) - .06, en("una", 3) + .12, q13, C1, g_=11, resto=en("pagas", 2))
    if g.alts["nopagas"]:  # el sobre de la paga
        g.titular([("NÓMINA", 740, 52, en("una", 3) - .1, .2)], 0, quita=q13, esp=C1, x=796)
    tacha(None, 796, 1110, 300 if g.alts["nopagas"] else 380, en("nómina") - .02, en("nómina") + .36, q13, C1)

    # 14 · contratar gente: la persona y su contrato firmado
    q14 = (toma(15) - .004, .004)
    if not g.alt("contratar"):
        f14 = T.muneco(728, 1190, 500, (650, 940), (816, 930))
        g.raya(f14.trazo, toma(14) + .04, en("significa") + .2, C1, con=.1, g=11, queda=q14)
        g.pinta(gestos(*f14.cara, f14.r), en("significa") + .1, .14, C1, q14, 9, vivo=.35)
        dib("hoja", 910, 960, 270, en("necesites") - .06, en("necesites") + .3, q14, C1, g_=10)
        fi = np.array([[842 + 126 * u, 900 - 26 * math.sin(u * 19) * (1 - .5 * u)] for u in np.linspace(0, 1, 70)])
        g.pinta([fi, D.pon("tic", 910, 640, 120)[0]], en("contratar") + .1, max(.5, en("gente") + .16 - en("contratar") - .1), C1, q14, 13)
    else:
        # se dan la mano
        for i, (x, l) in enumerate(((664, 1), (924, -1))):
            ma, li = (794, 946), (x - l * 70, 1000)
            f14 = T.muneco(x, 1190, 440, li if l > 0 else ma, ma if l > 0 else li)
            a = toma(14) + .04 if i == 0 else en("necesites") - .1
            g.raya(f14.trazo, a, a + .5, C1, con=.1, g=11, queda=q14)
            g.pinta(gestos(*f14.cara, f14.r, 1, .4 * l) + D.pon(("gafas", "pelo-loco")[i], *f14.cara, f14.r, amp=1.2), a + .4, .16, C1, q14, 9, vivo=.35)
        g.pinta(D.rayos(794, 930, 34, 62, 5, 200, 340), en("contratar") + .1, .16, C1, q14, 10)
        g.raya(D.pon("tic", 794, 660, 130)[0], en("contratar") + .16, en("gente") + .1, C1, con=.12, g=15, queda=q14)

    # 15 · tu equipo humano: de las tareas repetitivas a las humanas
    q15 = (baja + .6, .004)
    if not g.alt("humano"):
        for i, (x, y) in enumerate(((690, 520), (910, 520), (800, 760))):
            a = toma(15) + .04 + .24 * i
            cara(C1, x, y, 86, a, q15, ("gafas", "gorra", "pelo-loco")[i], linea=i == 0, dur=.2, g_=9.6, con=.1)
    else:
        # los tres, de pie
        for i, (x, y, h) in enumerate(((684, 1130, 420), (930, 1130, 390), (806, 760, 360))):
            a = toma(15) + .04 + .24 * i
            f15 = T.muneco(x, y, h, (x - .26 * h, y - .36 * h), (x + .26 * h, y - .36 * h) if i < 2 else (x + .3 * h, y - .8 * h))
            if i == 0:
                g.raya(f15.trazo, a, a + .24, C1, con=.1, g=10, queda=q15)
            else:
                g.pinta([f15.trazo], a, .22, C1, q15, 9.6)
            g.pinta(gestos(*f15.cara, f15.r) + D.pon(("gafas", "pelo-loco", "auriculares")[i], *f15.cara, f15.r, amp=1.2), a + .16, .18, C1, q15, 8.4, vivo=.35)
    RE, HU = "repite", "humanas"
    g.mundo.lado(RE, RO, 0, 2)
    g.mundo.lado(HU, RE, 1, 0)
    g.mundo.salta(ent_rol + .9, RE)
    g.pasos.append(Paso("baja", "cerca", "hondo", baja, .56, fino=3))
    kx, ky, kr = 540, 640, 300
    cae = T.tiembla(T.curva([(900, 860 - H), (1000, 1300 - H), (1004, 1700 - H), (980, -100), (930, 200), (kx + kr * math.cos(-.9), ky + kr * math.sin(-.9))]), 3, 120, 31)
    g.raya(cae, baja - .04, baja + .44, RE, con=.02, nuevo=True, ritmo=ritmo_y(cae), recoge=.3)
    qh = (va_hum + .6, .004)
    g.raya(D.arco(kx, ky, kr, a=-52, b=262), baja + .45, baja + .85, RE, con=.01, g=12, queda=qh)
    pu = np.array([kx + kr * math.cos(math.radians(262)), ky + kr * math.sin(math.radians(262))])
    g.pinta([D.L((pu[0] - 60, pu[1] - 50), tuple(pu), (pu[0] - 56, pu[1] + 52))], baja + .8, .1, RE, qh, 12)
    cara(RE, kx, ky, 96, baja + .5, qh, "gafas", animo=-1, g_=9.6, dur=.2)
    papel = "sobre" if g.alt("repite") else "hoja"
    def hoja_(i, k):
        q = np.asarray(D.pon(papel, 0, 44, 88 if papel == "hoja" else 62, semilla=i)[k], float)
        return lambda t: q + [kx + (kr - 88) * math.cos(math.radians(60 * i + 70 * (t - g.dt))), ky + (kr - 88) * math.sin(math.radians(60 * i + 70 * (t - g.dt)))]
    g.pinta([hoja_(i, k) for i in range(6) for k in range(len(D.pon(papel, 0, 44, 88 if papel == "hoja" else 62, semilla=i)))], en("tareas") - .3, .5, RE, qh, 8)
    g.raya(T.tiembla(T.espiral(kx, ky, kr + 60, kr + 60, kr + 96, kr + 96, 1.1, -1.2, 5, 3), 2, 90, 4), en("repetitivas") - .06, en("repetitivas") + .5, RE, con=.12, g=9)
    g.mundo.va(va_hum, HU, .6)
    qhu = (ent_hum + .56, .004)
    SV = 1190
    g.alt("humanas")
    for i, (x, l) in enumerate(((290, 1), (790, -1))):
        a = va_hum + .24 + .3 * i
        mano = (540, SV - 250)
        f = T.muneco(x, SV, 560, mano if l < 0 else (x - 130, SV - 210), mano if l > 0 else (x + 130, SV - 210))
        g.raya(f.trazo, a, a + .28, HU, con=.08, g=11, queda=qhu)
        d = (("auriculares", "gafas") if g.alts["humanas"] else ("gafas", "pelo-loco"))[i]
        if g.alts["humanas"]:
            g.pinta([D.dialogo(150 if l > 0 else 720, 330, 210, 130, l, 34)] + (D.pon("taza", 255, 432, 74) if l > 0 else D.letras(752, 376, 146, 2, 40, .6, 7)), a + .3, .26, HU, qhu, 8.4)
        g.pinta(gestos(*f.cara, f.r, 1, .5 * l) + D.pon(d, *f.cara, f.r, amp=1.2), a + .2, .18, HU, qhu, 9, vivo=.35)
    cor = D.pon("corazon", 540, 700, 330)[0]
    g.raya(cor, en("humanas") - .14, en("humanas") + .2, HU, con=.12, g=13, queda=qhu)
    g.en_forma("corazon", cor, (540, 520), 120, 460, [("entrar", ent_hum, .64)], ent_hum + .3, dentro="fin", abre=(ent_hum - .1, ent_hum + .02), pega=g.mundo.e[HU], tarda=1.5)

    # 16 · conectar, vender, atender; y lo que importa
    qa = (en("cosas") - .06, .1)
    a16 = ent_hum + .62
    if not g.alt("gente"):
        for i, x in enumerate((652, 890)):
            cara(F1, x, 400, 68, a16 + .22 * i, qa, ("gafas", "gorra")[i], linea=i == 0, dur=.18, g_=9.6, mira=(.5, -.5)[i], **({"con": .02, "nuevo": True} if i == 0 else {}))
        g.pinta([T.tiembla(T.curva([(724, 420), (748, 470), (770, 400), (790, 350), (818, 410)]), 1, 60, 3)], en("gente", 2) - .04, .24, F1, qa, 11)
    else:
        # tres, unidos entre sí
        TRI = ((650, 462), (780, 330), (912, 462))
        for i, (x, y) in enumerate(TRI):
            cara(F1, x, y, 56, a16 + .16 * i, qa, ("gorra", "gafas", None)[i], linea=i == 0, dur=.16, g_=9, **({"con": .02, "nuevo": True} if i == 0 else {}))
        g.pinta([D.L((692, 420), (740, 372)), D.L((820, 372), (870, 420)), D.L((710, 474), (852, 474))], en("gente", 2) - .04, .24, F1, qa, 11)
    if not g.alt("vender"):
        dib("bolsa", 738, 780, 205, en("vender") - .12, en("vender") + .24, qa, F1, g_=11)
    else:
        dib("tienda", 712, 780, 164, en("vender") - .12, en("vender") + .24, qa, F1, g_=10)
    g.pinta(D.pon("moneda", 930, 770, 130), en("vender") + .14, .16, F1, qa, 9)
    if not g.alt("atiende"):
        cara(F1, 800, 990, 92, en("atención") - .08, qa, "auriculares", linea=True, dur=.26, g_=10, habla=lambda t: .5 * abs(math.sin(9 * (t - g.dt))))
    else:
        # el móvil que suena, y el mensaje contestado
        dib("movil", 700, 1110, 230, en("atención") - .1, en("atención") + .16, qa, F1, g_=10)
        g.pinta([D.dialogo(780, 900, 210, 120, -1, 34)] + D.pon("corazon", 885, 994, 66), en("atención") + .1, .3, F1, qa, 9)
    qb = (sal_del + .02, .06)
    if not g.alt("importa"):
        dib("estrella", 800, 780, 420, en("cosas") - .02, en("cosas") + .4, qb, F1, con=.1, g_=13)
    else:
        # un diamante
        g.raya(T.tiembla(T.une([(800, 800), (610, 560), (690, 440), (910, 440), (990, 560), (800, 800)]), 1.6, 90, 6), en("cosas") - .02, en("cosas") + .34, F1, con=.1, g=13, queda=qb)
        g.pinta([D.L((610, 560), (990, 560)), D.L((690, 440), (736, 560), (800, 800)), D.L((910, 440), (864, 560), (800, 800)), D.L((736, 560), (800, 440), (864, 560))], en("cosas") + .24, .2, F1, qb, 10)
    g.pinta(D.rayos(800, 590, 236, 290, 10), en("importa") - .1, .24, F1, qb, 11)

    DE = "delante"
    g.mundo.lado(DE, HU, 0, 2)
    g.mundo.salta(ent_hum + .9, DE)
    qe = (ent_del + .58, .004)
    Rc = (84, 380, 400, 400 * 16 / 9)
    vc = g.portal("delante", "hondo", "fin", Rc, [("salir", sal_del, .6), ("entrar", ent_del, .6)], radio=30, pega=g.mundo.e[DE])
    g.raya(enmarca(vc, 1, 9, 2.6, 13, 5, 16, 30, "derecha"), sal_del + .04, sal_del + .46, "fuera:delante", con=.02, nuevo=True, queda=qe, g=10)
    fp = Figura(g, DE, 780, 1190, 680, (600, 860), (900, 780)) if g.alt("delante") else Figura(g, DE, 780, 1190, 680, (590, 900), (930, 940))
    g.raya(fp.trazo, en("persona", 2) - .06, en("persona", 2) + .34, DE, con=.08, g=11, queda=qe)
    k0 = fp(0)
    g.pinta([lambda t, i=i: g.gesto(fp, t, .4 * abs(math.sin(8 * (t - g.dt))), -.5)[i] for i in range(3)] + D.pon("gafas" if g.alts["delante"] else "pelo-loco", *k0.cara, k0.r, amp=1.2) + (D.pon("taza", 590, 860, 90) if g.alts["delante"] else []), en("persona", 2) + .24, .2, DE, qe, 10, vivo=.35)
    g.pinta([D.dialogo(520, 280, 230, 150, 1, 40)] + (D.letras(556, 330, 160, 2, 46, .6, 7) if g.alts["delante"] else D.pon("corazon", 635, 402, 84)), en("delante") - .04, .34, DE, qe, 10)

    # 17 · aprender más: el birrete sobre su pelo; de forma humana, sencilla y segura
    def en_pelo(t):
        q = fin.cara(t)
        q = q if q is not None else fin.cara(toma(17) + .8)
        return np.array([q[::2].mean(), q[1::2].mean(), (q[2] - q[0]) / 2])
    g.fijo(toma(17) + .3)  # el birrete va en su pelo
    qf = (en("forma") - .1, .12)
    bir = lambda i: (lambda t: (lambda k: np.asarray(D.BANCO["birrete"][i], float) * k[2] * .98 + [k[0], k[1] - .74 * k[2]])(en_pelo(t)))
    g.raya(lambda t: T.une(bir(1)(t), bir(0)(t)), en("quieres") + .06, en("aprender") + .22, F1, con=.02, nuevo=True, g=11, queda=qf)
    g.pinta([bir(i) for i in (2, 3)], en("aprender") + .16, .14, F1, qf, 10)
    aro = icono("cl-fin", "cl", "fin", 710, 500, 210, en("más", 2) - .04, en("forma") - .1, .12)
    g.raya(aro, en("más", 2) - .02, en("IA", 3) + .16, F1, con=.2, g=11)
    qz = (99, .1)
    g.raya(D.pon("corazon", 820, 560, 200)[0], en("forma") + .02, en("humana") + .16, F1, con=.12, g=13, queda=qz)
    g.raya(D.pon("tic", 820, 800, 170)[0], en("sencilla") - .02, en("sencilla") + .26, F1, con=.12, g=17, queda=qz)
    if not g.alt("segura"):
        can = D.pon("candado", 820, 1080, 200)
        g.raya(T.une(*can[:2]), en("segura") - .06, en("segura") + .24, F1, con=.12, g=12, queda=qz)
        g.pinta(can[2:], en("segura") + .16, .1, F1, qz, 10)
    else:
        # el escudo
        es = T.une(T.curva([(840, 752), (890, 784), (926, 790)]), T.curva([(926, 790), (924, 870), (896, 920), (840, 952), (784, 920), (756, 870), (754, 790)]), T.curva([(754, 790), (790, 784), (840, 752)]))
        g.raya(T.tiembla(np.asarray(es) + [-20, 128], 1.4, 80, 6), en("segura") - .06, en("segura") + .24, F1, con=.12, g=12, queda=qz)
        g.pinta([D.L((820, 888), (820, 1072)), D.L((740, 974), (900, 974))], en("segura") + .16, .1, F1, qz, 9)

    # 18 · se cierra como empezó
    corte = cuadro_reel(420, 1026)
    pose = lambda p: M.afin(.965 + .035 * p, W / 2 * .035 * (1 - p), 100 * (1 - p))
    g.esc["cierre"] = M.Lisa()  # con el gancho nuevo, «negro» es su lámina: el cierre vuelve a un negro limpio, y en su sitio de siempre
    final = g.portal("final", "cierre" if GA else "negro", "fin", (0, 0, W, H), [("salir", cierra, .5, M.al_reves(curva_recorte))], corte, radio=44, pose=pose, borroso=True)
    g.raya(enmarca(final, 2, 1, 3.4, 17, 6, 17, 44, "derecha", MARCO_REEL), cierra - .06, cierra + .34, "fuera:final", con=.04, nuevo=True, hasta=g.dura + 1, recoge=.2)

    for t in ([] if GA and GA[0] != "1" else [f0]) + [toma(i) - .004 for i in (2, 3, 4, 5, 8, 9, 14, 15)]:  # lo último que dibuja la línea en cada toma se va con el corte
        max((q for q in g.L if q.b <= t), key=lambda q: q.b).borra = (t, .004)

    v = g.video("negro", escenas=esc, sitios={"prota": (0, 0), "cerca": (0, 0), "fin": (0, 0), "hondo": (0, 1)}, sub_y=.67)
    v.t = dict(GA=GA, abre=abre, sal_jar=sal_jar, ent_jar=ent_jar, ent_dia=ent_dia, sal_mon=sal_mon, va_rol=va_rol, ent_rol=ent_rol, baja=baja, va_hum=va_hum, ent_hum=ent_hum, sal_del=sal_del, ent_del=ent_del, cierra=cierra, tiro=ti, reparte=re_)
    return v


def sonido(v):
    """Uno distinto en cada transición y silencio en lo demás. De los cuatro sonidos que faltan en este Mac no se usa ninguno."""
    g, q = v.g, v.t
    en, toma, hk = g.en, g.toma, g.hk

    def mio(nombre, nivel, t0, t1, *ss):
        import guia
        guia.PASOS[nombre] = lambda d: (nivel, list(ss))
        return paso(v, nombre, t0, t1)
    tach = lambda p, n=1: [raya(en(p, n), 6, .14, -18), raya(en(p, n) + .22, 6, .14, -18)]
    L = [
        suelto("click-mechanical-click-3", q["abre"] - .1, -21, 0, .3, ancla="inicio"), paso(v, *{"51": ("dentro", q["abre"], q["abre"] + .52), "52": ("dentro", q["abre"], q["abre"] + .52), "53": ("dentro", q["abre"], q["abre"] + .52), "31": ("dentro", q["abre"], q["abre"] + .52), "32": ("dentro", q["abre"], q["abre"] + .52), "33": ("dentro", q["abre"], q["abre"] + .52), "11": ("fino", q["abre"], q["abre"] + .52), "21": ("dentro", q["abre"], q["abre"] + .52), "41": ("baja", q["abre"], q["abre"] + .52), "42": ("baja", q["abre"], q["abre"] + .52), "43": ("baja", q["abre"], q["abre"] + .52), "22": ("dentro", q["abre"], q["abre"] + .5)}.get(q["GA"], ("abre", q["abre"], q["abre"] + .46))),
        *({"51": lambda: [pop(0.1, 1, -19), suelto("click-mechanical-click-2", 0.8, -12, 0, .34, .6), suelto("foley-correct-correct-1", 1.25, -18, 0, .4, ancla="inicio")], "52": lambda: [pop(0.1, 1, -19), pop(0.55, 3, -19), suelto("click-mechanical-click-2", 1.12, -12, 0, .34, .6), suelto("foley-correct-correct-1", 1.57, -18, 0, .4, ancla="inicio")], "53": lambda: [suelto("foley-paper-paper-3", .1, -18, 0, .4), suelto("click-mechanical-click-2", 0.52, -12, 0, .34, .6), pop(0.98, 1, -19), pop(1.42, 3, -19)], "31": lambda: [suelto("click-mechanical-click-2", 0.12, -15, 0, .34, .6), suelto("click-mechanical-click-2", 0.7, -14, 0, .34, .6), suelto("click-mechanical-click-2", 1.3, -13, 0, .34, .6)], "32": lambda: [suelto("click-mechanical-click-2", 0.5, -12, 0, .34, .6), pop(0.95, 1, -19), pop(1.4, 3, -19)], "33": lambda: [pop(0.1, 1, -19), pop(0.55, 3, -19), suelto("click-mechanical-click-2", 1.02, -12, 0, .34, .6), pop(1.5, 1, -19)], "11": lambda: [*[pop(.2 + .3 * i, 1 + 2 * i, -19) for i in range(3)], suelto("foley-clock-wooden-clock-3", hk("horas") - .1, -20, 0, .7, ancla="inicio")], "12": lambda: [pop(.16, 6, -20), suelto("foley-clock-wooden-clock-3", hk("horas") - .1, -20, 0, .7, ancla="inicio")],
           "21": lambda: [pop(.16, 1, -19), pop(.62, 3, -19), pop(1.06, 5, -19)], "41": lambda: [tic(.1 + .3 * i, -16, .85 + .07 * i) for i in range(5)], "42": lambda: [*[pop(.32 + .34 * i, 1 + 2 * i, -18, 1 - .1 * i) for i in range(3)], suelto("click-mechanical-click-2", 1.4, -12, 0, .34, .6)],
           "43": lambda: [suelto("click-mechanical-click-2", .4, -11, 0, .34, .55), *[pop(.9 + .3 * i, 1 + 2 * i, -19) for i in range(3)]], 
           "22": lambda: [pop(.34, 1, -19), pop(.82, 3, -19), pop(1.2, 5, -19)]}.get(q["GA"], list)() if q["GA"] else {1: lambda: [raya(hk("IA") - .06, 6, .22), raya(hk("suscripción"), 8, .26), raya(hk("suscripción") + .5, 6, .14, -18), suelto("foley-clock-wooden-clock-3", hk("horas") - .1, -20, 0, .7, ancla="inicio")],
           2: lambda: [pop(hk("equipo") + .1, 1, -21), pop(hk("agentes") + .1, 3, -21), suelto("foley-computer-phone-keyboard-3", hk("trabajando") + .1, -21, .1, .3), raya(hk("Mac"), 6, .22)],
           3: lambda: [pop(hk("agentes") + .1, 1, -21), raya(hk("quitar"), 9, .3), raya(hk("trabajos") + .3, 6, .14, -18), suelto("click-mechanical-click-2", hk("mentira"), -18, 0, .3)],
           4: lambda: [*[pop(hk("agentes") + .24 * i, 1 + i, -22, .9 + .1 * i) for i in range(3)], suelto("foley-correct-correct-5", hk("600") + .1, -22, 0, .24, ancla="inicio"), raya(hk("mes"), 6, .22)],
           5: lambda: [raya(hk("agentes") + .34, 9, .3), suelto("foley-correct-correct-5", hk("pagan") + .2, -22, 0, .24, ancla="inicio"), *[tic(hk("tareas") + .1 * i, -20, .9 + .1 * i) for i in range(3)]]}[g.hook]()),
        pop(toma(1) + .1, 2, -21), suelto("foley-correct-correct-5", en("600") + .06, -22, 0, .24, ancla="inicio"), suelto("foley-correct-correct-5", en("100") + .06, -22, 0, .24, 1.2, ancla="inicio"),
        raya(toma(2) + .1, 9, .3), raya(en("mes"), 7, .2), *tach("software"), *tach("plataformas"), suelto("foley-paper-paper-3", en("sueldos") - .1, -20, 0, .4),
        *[pop(en("equipo") + .2 * i, 1, -22, .85 + .08 * i) for i in range(4)], suelto("foley-computer-phone-keyboard-3", en("trabajando") + .1, -21, .1, .5),
        paso(v, "mecanismo", q["sal_jar"], q["sal_jar"] + .6), suelto("foley-menu-videogame-ui-sound-3", en("Jarvis") + .2, -22, 0, .4),
        S("vuela", q["tiro"] + .25, tono(.4, 420, 860, lambda u: math.sin(math.pi * u), brillo=.12), -21, "cima"), *[pop(en("agentes") + .1 * i, 3, -22, .85 + .1 * i) for i in range(4)],
        paso(v, "dentro", q["ent_jar"], q["ent_jar"] + .62),
        Cambio("amanece", -15, S("", en("mañana") - .1, bib("foley-birds-birds-3", .47, .9, sube=.05, baja=.5, corte=(900, None)), 0), S("", en("mañana") - .1, tono(.5, 260, 620, aire=.15, brillo=.12), -3)),
        pop(en("agente") + .1, 1, -21), suelto("foley-paper-paper-2", en("noticias"), -20, 0, .5), suelto("click-mechanical-click-6", en("editado"), -19, 0, .3), *[pop(en("decenas") + .08 * i, 4, -23, .85 + .06 * i) for i in range(5)],
        raya(toma(9) + .1, 9, .3), paso(v, "camara", q["ent_dia"], q["ent_dia"] + .62), raya(en("informes") - .1, 8, .26), pop(en("WhatsApp"), 8, -20), raya(en("correo"), 7, .24),
        mio("aleja-suave", -10, q["sal_mon"], q["sal_mon"] + .6, S("", .3, bib("whoosh-soft-slide-02-short-02", 0, 1.0, baja=.3, corte=(90, 6000)), 0, "cima"), S("", .36, golpe(.4, 88, 40, .1), 1, graves=True)),
        *[pop(en("ordenador") + .2 + .16 * i, 1, -22, .85 + .08 * i) for i in range(4)], paso(v, "lado", q["va_rol"], q["va_rol"] + .6),
        *[raya(en("cuánto") + .3 * i, 6, .2, -22) for i in range(4)], *[tic(en("cada", 2) + .12 * i, -21, .9 + .08 * i) for i in range(4)], paso(v, "remolino", q["ent_rol"], q["ent_rol"] + .64),
        raya(en("700", 2) - .1, 9, .26), *tach("nómina"), raya(toma(14) + .1, 10, .36), suelto("foley-paper-paper-3", en("necesites") + .1, -20, 0, .4), raya(en("contratar") + .14, 9, .28), suelto("foley-correct-correct-1", en("gente") + .04, -21, 0, .4, ancla="inicio"),
        *[pop(toma(15) + .1 + .24 * i, 2, -22, .9 + .1 * i) for i in range(3)], paso(v, "baja", q["baja"], q["baja"] + .56), *[tic(en("repetitivas") + .16 * i, -20, .9) for i in range(4)],
        mio("al-lado", -10, q["va_hum"], q["va_hum"] + .6, S("", .2, bib("whoosh-swoosh-3", 0, .8, baja=.3, corte=(110, None)), 0, "cima", (.85, -.85))),
        suelto("foley-brillo-fairy-magic-sparkle-mixkit-871", en("humanas"), -23, 0, .7), paso(v, "recoge", q["ent_hum"], q["ent_hum"] + .64),
        pop(en("gente", 2), 2, -21), suelto("foley-correct-correct-5", en("vender") + .1, -22, 0, .24, ancla="inicio"), pop(en("atención"), 1, -21), pop(en("cliente") + .1, 8, -21), raya(en("cosas"), 10, .36), suelto("click-mechanical-click-2", en("importa"), -18, 0, .3),
        paso(v, "fino", q["sal_del"], q["sal_del"] + .6), raya(en("persona", 2), 9, .34), pop(en("delante") + .1, 8, -20), paso(v, "sube", q["ent_del"], q["ent_del"] + .6),
        raya(en("aprender") - .1, 9, .3), raya(en("humana") - .1, 8, .26), tic(en("sencilla") + .16, -20, 1.1), suelto("foley-computer-phone-iphone-lock", en("segura") + .2, -19, 0, .4), paso(v, "cierra", q["cierra"], q["cierra"] + .5),
    ]
    menor = lambda x: x.tipo in ("rotulador", "pop", "tic") or x.tipo.startswith(("foley-correct-correct-5", "foley-computer-phone-keyboard"))
    deja = [x for x in L if not menor(x)]
    for x in sorted((x for x in L if menor(x)), key=lambda x: (x.tipo == "rotulador", x.t)):
        if all(abs(x.t - y.t) >= .44 for y in deja):
            deja.append(x)
    return suena(v, sorted(deja, key=lambda x: x.t), q["abre"] + .3)
