"""La prueba de que el motor coloca solo dentro de la zona segura, sin tapar.      ./boli prueba (la pasa también)

Un guion inventado que lo hace todo mal a propósito, con una persona de mentira (una cabeza y unos hombros): no hace falta ningún vídeo y tarda segundos.
Sin el colocador (`coloca=False`) tiene que salirse todo; con él, nada: ni fuera de la zona, ni encima de la cara, ni detrás de la cabeza, ni en el subtítulo. Y lo que ya estaba bien no se mueve ni un píxel.
"""
import json
import sys
import tempfile
from pathlib import Path

import numpy as np

import encaja
import guia
import motor as M
import pantalla as PA
import recetas as RE
import segura as Z
import trazo as T

N = 90  # fotogramas por toma
CASOS = ("titular arriba", "ventana por la derecha", "rótulo bajo los botones", "chat a pantalla llena", "titular bien puesto")
mal = []


def di(bien, que):
    print(f"  {'bien ' if bien else 'MAL  '} {que}")
    if not bien:
        mal.append(que)


def inventa(A):
    for d in ("mate", "planos", "audio"):
        (A / d).mkdir(parents=True)
    y, x = np.mgrid[:960, :540]
    cx, cy = 270, 300
    a = (((x - cx) / 92) ** 2 + ((y - cy) / 128) ** 2 < 1) | (((x - cx) / 230) ** 2 + ((y - 760) / 300) ** 2 < 1)
    cara = [(cx - 72) / 540, (cy - 58) / 960, (cx + 72) / 540, (cy + 118) / 960]
    for i in range(len(CASOS)):
        (np.uint8(a) * 255).tofile(A / f"mate/{i:02d}.gray")
        (A / f"mate/{i:02d}.txt").write_text(" ".join(f"{k:.4f}" for k in cara))
    (A / "tramos.json").write_text(json.dumps([dict(ini=5.0 * i, fin=5.0 * i + N / 30, n=N, t=N * i) for i in range(len(CASOS))]))
    (A / "palabras.json").write_text(json.dumps([dict(t=round(.1 + .5 * i, 2), f=round(.55 + .5 * i, 2), p="palabra") for i in range(N * len(CASOS) // 15)]))


def monta(A, coloca=True):
    g = guia.Guia(str(A), dura=N * len(CASOS) / M.FPS)
    g.persona([(1.12, .012)] * len(CASOS))
    s = lambda i, d: g.toma(i) + d
    g.titular([("EL TITULAR", 40, 120), ("DEL VIDEO", 184, 120)], s(0, .4), quita=(s(1, 0), .004), esp="en:prota", detras=True)
    v = g.portal("app", "prota", "negro", (740, 300, 330, 587), [("entrar", s(2, 9), .5)], abre=(s(1, .4), s(1, .6)), cierra=(s(2, -.1), s(2, -.01)))
    g.raya(M.redondeado(740, 300, 330, 587, 26), s(1, .3), s(1, .7), "fuera:app", hasta=s(2, -.02))
    g.rotulo("PRECIO", (640, 1560, 380, 200), s(2, .4), quita=(s(3, 0), .004), esp="en:prota")
    g.portal("chat", "prota", "negro", (190, 60, 860, 1529), [("entrar", s(4, 9), .5)], abre=(s(3, .4), s(3, .6)), cierra=(s(4, -.1), s(4, -.01)))
    g.titular([("BIEN PUESTO", 1440, 110)], s(4, .4), esp="en:prota")
    return g.video("prota", sitios={"prota": (0, 0), "hondo": (0, 1)}, sub_y=.67, coloca=coloca), v


def monta_otro(A, coloca=True):
    """Los fallos que dio el primer colocador en vídeos de verdad."""
    g = guia.Guia(str(A), dura=N * len(CASOS) / M.FPS)
    P = g.persona([(1.12, .012)] * len(CASOS))
    s, fin = lambda i, d: g.toma(i) + d, lambda i: (g.toma(i), .004)
    # lo que lleva puesto en la cabeza, con un titular que se sale por arriba: si él baja, va con él
    x0, y0, x1, y1 = P.cabeza(1.5)
    w, x = x1 - x0, (x0 + x1) / 2
    gorro = np.array([(x - .62 * w, y0 + 40), (x, y0 - 120), (x + .62 * w, y0 + 40), (x, y0 + 110), (x - .62 * w, y0 + 40)])
    g.titular([("SONNET", 100, 160)], s(0, .4), quita=fin(1), esp="en:prota")
    g.pinta([gorro], s(0, .4), .2, "en:prota", quita=fin(1))
    # una foto con su marco, y un titular justo al lado: el marco no le pisa una letra
    g.titular([("OPUS", 64, 128)], s(1, .3), quita=fin(2), esp="en:prota", detras=True)
    v = g.portal("foto", "prota", "negro", (2, 200, 300, 533), [("entrar", s(2, 9), .5)], abre=(s(1, .4), s(1, .6)), cierra=(s(2, -.1), s(2, -.01)), detras=True)
    g.raya(M.redondeado(2, 200, 300, 533, 14), s(1, .3), s(1, .7), "fuera:foto", hasta=s(2, -.02), recoge=.02)
    # tres renglones por encima de él, dos fuera: por mucho que baje, la barbilla no llega al subtítulo
    g.titular([(q, 20 + 190 * i, 170) for i, q in enumerate(("LA PRIMERA", "LA SEGUNDA", "LA TERCERA"))], s(2, .4), quita=fin(3), esp="en:prota")
    # dibujado en la pantalla de debajo, una pantalla más arriba para que se vea en la suya: también se coloca
    g.titular([("RECIBO", 90 - M.H, 110)], s(3, .4), quita=fin(4), esp="en:hondo")
    # una ventana que se pasa unos píxeles del borde no asoma a propósito
    g.portal("lap", "prota", "negro", (-6, 1000, 400, 711), [("entrar", s(4, 9), .5)], abre=(s(4, .4), s(4, .6)))
    return g.video("prota", sitios={"prota": (0, 0), "hondo": (0, 1)}, sub_y=.67, coloca=coloca), v


def monta_raro(A, coloca=True):
    """Lo que encontró la revisión del colocador: cada cosa, un guion que alguien puede escribir."""
    g = guia.Guia(str(A), dura=N * len(CASOS) / M.FPS)
    s, fin = lambda i, d: g.toma(i) + d, lambda i: (g.toma(i), .004)
    andando = [(k / M.FPS, 1.4 * (1 + .0006 * k), 0) for k in range(N)]  # un travelling, fotograma a fotograma
    P = g.persona([andando, (1.6, -.14), (1.12, .012), (1.12, .012), (1.12, .012)])
    g.plano("cerca", 1.3)
    # él se aparta para hacer sitio al titular; las gafas preguntan en cada fotograma dónde está su cara
    g.titular([("SONNET", 100, 160)], s(0, .4), quita=fin(1), esp="en:prota")

    def gafas(t):
        x0, y0, x1, y1 = P.cara(t)
        return M.redondeado(x0, y0 + .2 * (y1 - y0), x1 - x0, .3 * (y1 - y0), 20)
    g.pinta([gafas], s(0, .4), .2, "en:prota", quita=fin(1))
    # el plano se aleja: al final de la toma le queda menos imagen por arriba que al principio
    g.titular([("OPUS", 60, 150), ("GRANDE", 240, 150)], s(1, .4), quita=fin(2), esp="en:prota")
    # caben en la zona, pero uno está encima del subtítulo y otro encima de su cara
    g.pinta(T.escribe("200 $", 540, 1255, 205)[0], s(2, .4), .2, "en:prota", quita=fin(3))
    x0, y0, x1, y1 = P.cara(s(3, 1))
    g.pinta(T.escribe("HOLA", (x0 + x1) / 2, (y0 + y1) / 2 - 50, 100)[0], s(3, .4), .2, "en:prota", quita=fin(4))
    # dos textos bajo los botones: uno que crece letra a letra y otro pequeño; y una ventana en forma de estrella con un dibujo suelto que se sale
    g.pinta([(lambda t, q=q: q * min(1, .5 + (t - s(4, .4)) / .4) + [850, 1380]) for q in T.escribe("TAREA", 0, -26, 74)[0]], s(4, .4), .2, "en:prota")
    g.rotulo("CUENTA", (800, 1540, 200, 130), s(4, .4), esp="en:prota")
    a = np.linspace(0, 2 * np.pi, 11)
    r = np.where(np.arange(11) % 2, 60, 150)
    g.en_forma("estrella", np.column_stack([200 + r * np.sin(a), 520 - r * np.cos(a)]), (200, 520), 60, 420, [("entrar", s(4, 9), .5)], s(4, 1), fuera="prota", dentro="cerca", abre=(s(4, .3), s(4, .5)))
    g.pinta([M.redondeado(300, 1730, 130, 130, 60)], s(4, .4), .2, "en:prota")
    return g.video("prota", sitios={"prota": (0, 0), "hondo": (0, 1)}, sub_y=.67, coloca=coloca)


def monta_precios(A, coloca=True):
    """Una pantalla sin la persona, con dos precios que miden lo mismo, uno bajo los botones; y la cámara que se va de ella."""
    g = guia.Guia(str(A), dura=N * len(CASOS) / M.FPS)
    g.persona([(1.12, .012)] * len(CASOS))
    g.rotulo("29 €", (120, 1000, 240, 140), .4, esp="en:hondo")
    g.rotulo("39 €", (800, 1000, 240, 140), .4, esp="en:hondo")
    g.pasos.append(M.Paso("sube", "hondo", "prota", 3.0, .6))
    return g.video("hondo", sitios={"prota": (0, -1), "hondo": (0, 0)}, sub_y=.67, coloca=coloca)


def monta_franja(A, coloca=True):
    """Dos ventanas: un aviso de lado a lado, abajo del todo, y otra que el guion quiere asomando por un lado."""
    g = guia.Guia(str(A), dura=N * len(CASOS) / M.FPS)
    g.persona([(1.12, .012)] * len(CASOS))
    g.plano("cerca", 1.3)
    s = lambda i, d: g.toma(i) + d
    g.portal("franja", "prota", "hondo", (-12, 1590, 1104, 260), [("entrar", s(4, .9), .3), ("salir", s(4, 1.2), .1)], lambda p: M.redondeado(-12, 1590, 1104, 260, 20), abre=(s(0, .3), s(0, .5)))
    g.portal("asoma", "prota", "hondo", (-160, 60, 420, 747), [("entrar", s(4, 1.4), .3)], lambda p: M.redondeado(-160, 60, 420, 747, 20), abre=(s(2, .3), s(2, .5)))
    return g.video("prota", sitios={"prota": (0, 0), "hondo": (0, 1)}, sub_y=.67, coloca=coloca)


def monta_dibujos(A, coloca=True):
    """Lo que dieron tres guiones escritos sin pensar en la zona: los dibujos, las líneas y los recuadros que se abren y se cierran."""
    g = guia.Guia(str(A), dura=N * len(CASOS) / M.FPS)
    g.persona([(1.12, .012)] * len(CASOS))
    s, fin = lambda i, d: g.toma(i) + d, lambda i: (g.toma(i), .004)
    d = {}
    # el recuadro del principio se abre y lo escrito dentro baja con él: que al pasar no tape el subtítulo
    c = g.arranque_reel(.5, caja=(376, 1000), aire=84)
    c.cierra = (s(1, -.02), s(1, -.01))
    g.titular([("LO HACES", 1474, 108), ("FATAL", 1604, 170)], s(0, .4), quita=fin(1), esp="en:prota", recorte="cuadro", mov=lambda t: M.afin(1, 0, -120 * (1 - c.p(t))))
    # un corazón encima de una foto, y de la foto cuelga un bocadillo que llega a los botones: sube todo, pero el corazón no se mete debajo de la cabecera
    g.portal("foto", "prota", "negro", (760, 600, 266, 473), [("entrar", s(4, 9), .5)], abre=(s(1, .3), s(1, .5)), cierra=(s(2, -.03), s(2, -.02)))
    g.raya(M.redondeado(760, 600, 266, 473, 28), s(1, .3), s(1, .7), "fuera:foto", hasta=s(2, -.03), recoge=.02)
    d["corazon"] = len(g.S)
    g.pinta([T.curva([(893, 580), (780, 420), (800, 310), (893, 360), (986, 310), (1006, 420), (893, 580)])], s(1, .4), .2, "en:prota", quita=fin(2), g=11)
    d["rayo"] = len(g.S)
    g.pinta([np.array([(893, 300), (893, 256)], float)], s(1, .5), .2, "en:prota", quita=fin(2), g=11)
    d["globo"] = len(g.S)
    g.pinta([np.vstack([T.curva([(960, 580), (1040, 660), (1046, 1000), (1050, 1400), (1000, 1620)]), M.redondeado(60, 1622, 950, 220, 60)])], s(1, .4), .2, "en:prota", quita=fin(2), g=10)
    g.rotulo("PAGO", (120, 1630, 560, 220), s(1, .5), esp="en:prota", quita=fin(2))
    # un vaso que cabe en el vídeo pero no en lo que enseña Reels; y una línea por el borde, con sus cuatro mensajes al lado
    d["vaso"] = len(g.S)
    g.pinta([M.redondeado(892, 420, 180, 300, 30)], s(2, .4), .2, "en:prota", quita=fin(3))
    d["linea"] = g.raya(T.curva([(58, 406), (30, 620), (58, 840), (34, 1060)]), s(2, .1), s(2, 1.2), "en:prota", nuevo=True, hasta=s(3, -.02), recoge=.01)
    for i in range(4):
        g.portal(f"mensaje{i}", "prota", "negro", (88, 440 + 160 * i, 230, 110), [("entrar", s(4, 9), .5)], lambda p, y=440 + 160 * i: M.redondeado(88, y, 230, 110, 24), abre=(s(2, .3 + .3 * i), s(2, .5 + .3 * i)), cierra=(s(3, -.03), s(3, -.02)))
    # una palabra con su dibujo, casi entero debajo del nombre de la cuenta; y una orilla de lado a lado, que no es de nadie
    d["orilla"] = len(g.S)
    sube, agua = M.claves((s(3, .5), 0), (s(3, 1.9), -700)), np.column_stack([np.linspace(-20, M.W + 20, 60), 1880 + 13 * np.sin(np.linspace(0, 20, 60))])
    g.pinta([lambda t: agua + [0, sube(t)]], s(3, .1), .2, "en:prota", quita=fin(4), g=11)
    g.titular([("EXCAVADORA", 1392, 104)], s(3, .4), quita=fin(4), esp="en:prota")
    d["excavadora"] = len(g.S)
    g.pinta([M.redondeado(182, 1640, 440, 150, 20), M.redondeado(200, 1800, 420, 80, 40), np.array([(622, 1700), (780, 1549), (895, 1700), (850, 1790)], float)], s(3, .5), .2, "en:prota", quita=fin(4))
    # el recuadro se cierra entre dos titulares, uno en la cabecera y otro en los botones: vienen a la zona y el marco no los cruza
    z = s(4, 2.2)
    f = g.portal("final", "negro", "prota", (0, 0, M.W, M.H), [("salir", z, .5, M.al_reves(M.curva_recorte))], guia.cuadro_reel(330, 1022), radio=44)
    g.titular([("AHORRAS", 92, 150)], s(4, .4), esp="fuera:final", detras=True)
    g.titular([("MUCHO", 1420, 130), ("DINERO", 1610, 130)], s(4, .4), esp="fuera:final")
    return g.video("negro", sitios={"prota": (0, 0), "hondo": (0, 1)}, sub_y=.67, coloca=coloca), {k: g.S[i] if isinstance(i, int) else i for k, i in d.items()}, c, f


def prueba_dibujos(A, como):
    (w, e, *_), (v, d, c, f) = monta_dibujos(A, False), monta_dibujos(A)
    r = Z.tramos(v)
    di(not r and Z.tramos(w), f"{como}: los guiones escritos sin pensar en la zona, dentro y sin tapar" + "".join("\n" + Z.dice(q) for q in r))
    b, b0 = ({k: caja(x, s, (N * i + 60) / M.FPS) for k, i in (("corazon", 1), ("rayo", 1), ("globo", 1), ("vaso", 2), ("linea", 2), ("orilla", 3), ("excavadora", 3)) for s in [q[k]]} for x, q in ((v, d), (w, e)))
    tapa = lambda x: max((pisa((500, .67 * M.H - 20, 580, .67 * M.H + 20), caja(x, s, t)) for t in np.arange(.5, 1, 1 / M.FPS) for s in x.sue if letras(s) and s.recorte and 0 < c.p(t) < .97), default=0)
    di(tapa(w) < .1 and tapa(v) < .1, f"{como}: mientras se abre el recuadro, lo de dentro no pasa por el subtítulo (de {tapa(w):.0%} a {tapa(v):.0%})")
    di(b["corazon"][1] > 230 and b["globo"][3] < Z.ABAJO + 35, f"{como}: un dibujo que estaba bien no se mete debajo de la cabecera porque suba lo que lleva debajo (y {b['corazon'][1]:.0f})")
    di(0 <= b["corazon"][1] - b["rayo"][3] < 16 and b["rayo"][1] > 230, f"{como}: el rayo de un corazón se va con él (a {b['corazon'][1] - b['rayo'][3]:.0f} px)")
    corta = lambda q: max(Z.VE_X[0] - q[0], q[2] - Z.VE_X[1])
    di(corta(b0["vaso"]) > 40 and corta(b["vaso"]) < 2, f"{como}: un dibujo que Reels cortaba por el lado, entero (de {corta(b0['vaso']):.0f} a {corta(b['vaso']):.0f} px)")
    t = (2 * N + 60) / M.FPS
    al_lado = [(*q.min(0), *q.max(0)) for p in v.por if p.n.startswith("mensaje") for q in [M.espejo(M.aplica(v.pegado(p, t), v.hueco(p, t)))]]
    di(corta(b["linea"]) < 2 and max(pisa(b["linea"], q) for q in al_lado) == 0, f"{como}: una línea por el borde se ve, y no pisa lo que lleva al lado (de {corta(b0['linea']):.0f} a {corta(b['linea']):.0f} px)")
    di(b0["excavadora"][3] > 1850 and b["excavadora"][3] < 1725, f"{como}: un dibujo debajo del nombre de la cuenta sube con su palabra (de {b0['excavadora'][3]:.0f} a {b['excavadora'][3]:.0f})")
    di(np.allclose(b["orilla"], b0["orilla"], atol=1), f"{como}: una orilla de lado a lado no se mueve")
    t = v.dura - .02
    q = M.espejo(M.aplica(v.pegado(f, t), v.hueco(f, t)))
    y0, y1 = q[:, 1].min(), q[:, 1].max()
    fuera = [caja(v, s, t) for s in v.sue if letras(s) and s.esp == "fuera:final"]
    di(f.p(t) < .02 and min(max(y0 - x[3], x[1] - y1) for x in fuera) > 6 and y1 - y0 > 700, f"{como}: el marco del final se cierra entre los titulares, sin cruzarlos (deja {min(max(y0 - x[3], x[1] - y1) for x in fuera):.0f} px)")


def dentro(a, b):
    """La caja `a`, vista desde la caja `b`: de 0 a 1."""
    a, b = np.array(a, float).reshape(2, 2), np.array(b, float).reshape(2, 2)
    return ((a - b[0]) / (b[1] - b[0])).ravel()


def monta_quietos(A, coloca=True):
    """Lo que se sale un poco y está bien así: que por meter un dibujo no se estropee lo que ya funcionaba."""
    g = guia.Guia(str(A), dura=N * len(CASOS) / M.FPS)
    g.persona([(1.12, .012)] * len(CASOS))
    s, fin = lambda i, d: g.toma(i) + d, lambda i: (g.toma(i), .004)
    d = {}
    # una pila de cajas que se sale del vídeo a propósito: a las de en medio las corta Reels, pero son de la pila
    for k, (x, y) in enumerate(((724, 1060), (713, 885), (737, 710), (719, 535))):
        d[f"caja{k}"] = len(g.S)
        g.pinta([M.redondeado(x, y, 360, 180, 14)], s(0, .4), .2, "en:prota", quita=fin(1), g=10)
    # el marco que sigue a una foto que pasa: solo está cortado un momento
    va = M.claves((s(1, .4), 712), (s(1, .8), 712), (s(1, 1.2), 600), (s(1, 2.9), 560))
    d["marco"] = g.raya(lambda t: M.redondeado(va(t), 440, 366, 560, 26), s(1, .1), s(1, .4), "en:prota", detras=True, g=10, hasta=s(2, -.03), recoge=.02)
    # una ventana bajo los botones, con su marco pintado y la línea que llega a él desde arriba: van juntos
    g.portal("precio", "prota", "negro", (181, 1372, 832, 278), [("entrar", s(4, 9), .5)], abre=(s(2, .3), s(2, .5)), cierra=(s(3, -.03), s(3, -.02)))
    borde = M.redondeado(175, 1363, 846, 295, 28)
    d["linea"] = g.raya(T.une([(1021, 360)], [(1021, 1300)], borde), s(2, .2), s(2, .6), "en:prota", nuevo=True, queda=(s(2, .9), .004), g=9)
    g.pinta([M.redondeado(498, 640, 520, 460, 200)], s(2, .6), .2, "en:prota", quita=fin(3), g=9)  # un lazo de la línea
    d["borde"] = len(g.S)
    g.pinta([borde], s(2, .7), .004, "en:prota", fin(3), 9)
    # una línea que baja un momento a la descripción, justo debajo de un titular, y una ventana que hay que mover: no lo cruza
    g.titular([("Y MI BOT", 1392, 108), ("NO LE DEJO", 1526, 130)], s(3, .3), quita=fin(4), esp="en:prota")
    d["ventana"] = g.portal("menu", "prota", "negro", (698, 440, 352, 577), [("entrar", s(4, 9), .5)], abre=(s(3, .3), s(3, .5)), cierra=(s(4, -.03), s(4, -.02)))
    d["corta"] = g.raya(T.une([(1074, 480)], [(1074, 1500)], T.curva([(1074, 1500), (1040, 1690), (600, 1692), (120, 1690)]), T.curva([(120, 1690), (90, 1716), (400, 1746), (760, 1742)])), s(3, 2.1), s(3, 2.5), "en:prota", nuevo=True, hasta=s(3, 2.8), recoge=.02, g=9)
    # un puesto dibujado alrededor de él, con su letrero, que se apoya en una ventana que hay que mover: la ventana se va con su marco y el puesto no se entera
    d["postes"], d["toldo"] = len(g.S), len(g.S) + 1
    g.pinta([T.une([(100, 1384)], [(100, 280)], [(14, 280)], [(1066, 280)], [(980, 280)], [(980, 1384)], [(100, 1384)])], s(4, .2), .2, "en:prota", g=10)
    g.pinta([M.redondeado(80, 286, 920, 180, 10)], s(4, .2), .2, "en:prota", g=10)
    d["letrero"] = len(g.S)
    g.pinta(T.escribe("JAMON", 540, 324, 104)[0], s(4, .3), .2, "en:prota")
    d["opina"] = len(g.S)
    g.portal("opina", "prota", "negro", (54, 1392, 972, 392), [("entrar", s(4, 9), .5)], abre=(s(4, .3), s(4, .5)))
    g.pinta([M.redondeado(46, 1383, 988, 410, 28)], s(4, .5), .2, "en:prota", g=9)
    return g.video("prota", sitios={"prota": (0, 0), "hondo": (0, 1)}, sub_y=.67, coloca=coloca), {k: g.S[i] if isinstance(i, int) else i for k, i in d.items()}


def prueba_quietos(A, como):
    (w, e), (v, d) = monta_quietos(A, False), monta_quietos(A)
    r = Z.tramos(v)
    t = lambda i, x: i * N / M.FPS + x
    igual = lambda k, x: np.allclose(caja(v, d[k], x), caja(w, e[k], x), atol=1.5)
    di(not r and all(igual(f"caja{k}", t(0, 2)) for k in range(4)), f"{como}: una pila que se sale del vídeo a propósito se queda entera como estaba")
    di(all(igual("marco", t(1, x)) for x in (.6, 1.5, 2.5)), f"{como}: el marco que sigue a una foto no se despega de ella porque pase por el borde")
    x = t(2, 2)
    p = next(p for p in v.por if p.n == "precio")
    q, b = M.espejo(M.aplica(v.pegado(p, x), v.hueco(p, x))), caja(v, d["borde"], x)
    di(np.abs(np.subtract(b, (*q.min(0), *q.max(0)))).max() < 16 and (RE.ESPEJO or not igual("borde", x)), f"{como}: una ventana se mueve con su marco y con la línea que llega a él")
    letra = [s for s in v.sue if letras(s) and s.tramo(t(3, 2.6))[1] > .5 and s.tramo(t(3, 2.6))[0] < .5]
    z = [M.espejo(v.lin.fig(v.lin.f.index(d["corta"]), t(3, x))) for x in (2.55, 2.65, 2.75)]
    pasa = max(float(((k[:, 0] > b[0]) & (k[:, 0] < b[2]) & (k[:, 1] > b[1] + 6) & (k[:, 1] < b[3] - 6)).mean()) for k in z for l in letra for b in [caja(v, l, t(3, 2.6))])
    b, q = caja(w, e["corta"], t(3, 2.65)), caja(v, d["corta"], t(3, 2.65))
    k = next(c for c in encaja.cosas(w) if c.q is e["corta"])
    di(encaja.malas(k) and not encaja.perdido(k), f"{como}: y como se ve menos de medio segundo, no se mueve lo demás por ella")
    di(letra and pasa < .02 and (q[3] - q[1]) / (b[3] - b[1]) > .9, f"{como}: una línea que baja un momento a la descripción ni cruza el titular ({pasa:.0%}) ni se encoge (×{(q[3] - q[1]) / (b[3] - b[1]):.2f})")
    cs = [c for c in encaja.cosas(w) if c.suyo]
    G, n = encaja.enlaza(w, cs), {k: next(i for i, c in enumerate(cs) if c.q is e[k]) for k in ("toldo", "letrero", "opina", "linea", "borde")}
    di(G.r(n["letrero"]) == G.r(n["toldo"]) != G.r(n["opina"]), f"{como}: un letrero es del dibujo en el que está escrito, y el puesto no es de la ventana en la que se apoya")
    di(G.r(n["linea"]) == G.r(n["borde"]) == G.r(next(i for i, c in enumerate(cs) if c.tipo == "por" and c.q.n == "precio")), f"{como}: la línea que llega a una ventana es de ella, aunque lleve un lazo")
    x = t(4, 2)
    p = next(p for p in v.por if p.n == "opina")
    q, b = M.espejo(M.aplica(v.pegado(p, x), v.hueco(p, x))), caja(v, d["opina"], x)
    lejos = max(np.abs(dentro(caja(v, d[k], x), caja(v, d["postes"], x)) - dentro(caja(w, e[k], x), caja(w, e["postes"], x))).max() for k in ("toldo", "letrero"))
    di(lejos < .01, f"{como}: un puesto que se apoya en una ventana no se descompone: si hay que moverlo, entero y con su letrero ({lejos:.0%})")
    di(np.abs(np.subtract(b, (*q.min(0), *q.max(0)))).max() < 16 and not igual("opina", x), f"{como}: y la ventana se va a la zona con su marco")


def monta_juntos(A, coloca=True):
    """Lo que va junto y no se toca del todo: una fila de fotos rodeadas de una sola línea, la ventana con su marco cuando él se aparta, y unos cascos al lado de un móvil."""
    g = guia.Guia(str(A), dura=N * len(CASOS) / M.FPS)
    P = g.persona([(1.12, .012)] * len(CASOS))
    s, fin = lambda i, d: g.toma(i) + d, lambda i: (g.toma(i), .004)
    d = {}
    # tres fotos en fila, la última bajo los botones, y la línea que las rodea de una vez
    for k, x in enumerate((100, 480, 860)):
        g.portal(f"fila{k}", "prota", "negro", (x, 1400, 180, 180), [("entrar", s(4, 9), .5)], abre=(s(0, .3), s(0, .5)), cierra=(s(1, -.03), s(1, -.02)))
    d["corro"] = len(g.S)
    g.pinta([T.une(*(M.redondeado(x - 8, 1392, 196, 196, 60) for x in (100, 480, 860)))], s(0, .5), .2, "en:prota", quita=fin(1), g=9)
    # un titular que le hace bajar, y al lado una ventana que está bien, con la línea de su marco pasándole por delante: ni la una ni la otra se van con él
    g.titular([("LA PRIMERA", 70, 150), ("SEGUNDA", 236, 150)], s(1, .3), quita=fin(2), esp="en:prota")
    g.portal("web", "prota", "negro", (60, 760, 250, 200), [("entrar", s(4, 9), .5)], abre=(s(1, .3), s(1, .5)), cierra=(s(2, -.03), s(2, -.02)))
    d["marco"] = len(g.S)
    g.pinta([T.une([(760, 690)], [(760, 1010)], [(310, 1010)], M.redondeado(52, 752, 266, 216, 20))], s(1, .5), .2, "en:prota", quita=fin(2), g=9)
    # unos cascos con su micro, y el móvil al que le habla, bajo los botones: el móvil se arrima y los cascos se quedan en su cabeza
    x0, y0, x1, y1 = P.cabeza(s(2, 1.5))
    d["cascos"] = len(g.S)
    g.pinta([T.une(M.redondeado(x0 - 70, y0 + 170, 70, 150, 20), T.curva([(x0 - 36, y0 + 170), (x0 + 20, y0), ((x0 + x1) / 2, y0 - 50), (x1 - 20, y0), (x1 + 36, y0 + 170)]), M.redondeado(x1, y0 + 170, 70, 150, 20))], s(2, .3), .2, "en:prota", quita=fin(3), g=10)
    d["micro"] = len(g.S)
    g.pinta([T.curva([(x1 + 36, y0 + 330), (x1 + 52, y0 + 400), (x1 + 40, y0 + 470)])], s(2, .4), .2, "en:prota", quita=fin(3), g=10)
    d["movil"] = len(g.S)
    g.pinta([M.redondeado(x1 + 62, 400, 1060 - x1 - 62, 720, 40)], s(2, .4), .2, "en:prota", quita=fin(3), g=10)
    g.portal("llama", "prota", "negro", (x1 + 78, 430, 1044 - x1 - 78, 660), [("entrar", s(4, 9), .5)], abre=(s(2, .3), s(2, .5)), cierra=(s(3, -.03), s(3, -.02)))
    g.titular([("LA PRIMERA", 70, 150), ("SEGUNDA", 236, 150)], s(2, .3), quita=fin(3), esp="en:prota")  # y él, a la vez, baja
    # un diploma que Reels corta, con su medalla dentro: si se arrima, con ella
    d["diploma"] = len(g.S)
    g.pinta([M.redondeado(800, 420, 274, 200, 12)], s(3, .3), .2, "en:prota", quita=fin(4), g=10)
    d["medalla"] = len(g.S)
    g.pinta([M.redondeado(900, 540, 44, 44, 20)], s(3, .4), .2, "en:prota", quita=fin(4), g=8)
    # un aro delante de él con sus marcas, que se sigue viendo en la toma siguiente, cuando él ya ha bajado por un titular: el aro no se va de sus marcas
    d["aro"] = len(g.S)
    g.pinta([M.redondeado(330, 750, 420, 390, 190)], s(3, .3), .2, "en:prota", g=10)
    d["marcas"] = len(g.S)
    g.pinta([M.redondeado(350, 770, 380, 350, 170)], s(3, .4), .2, "en:prota", quita=(s(3, 2.7), .05), g=5)
    g.titular([("LA PRIMERA", 70, 150), ("SEGUNDA", 236, 150)], s(4, .3), esp="en:prota")
    return g.video("prota", sitios={"prota": (0, 0), "hondo": (0, 1)}, sub_y=.67, coloca=coloca), {k: g.S[i] for k, i in d.items()}


def prueba_juntos(A, como):
    (w, e), (v, d) = monta_juntos(A, False), monta_juntos(A)
    t = lambda i, x: i * N / M.FPS + x
    r = Z.tramos(v)
    di(not r, f"{como}: lo que va junto, dentro de la zona" + "".join("\n" + Z.dice(q) for q in r))

    def ventana(x, n, u):
        p = next(p for p in x.por if p.n == n)
        q = M.espejo(M.aplica(x.pegado(p, u), x.hueco(p, u)))
        return np.array([*q.min(0), *q.max(0)])
    u = t(0, 2)
    lejos = max(np.abs(dentro(ventana(v, f"fila{k}", u), caja(v, d["corro"], u)) - dentro(ventana(w, f"fila{k}", u), caja(w, e["corro"], u))).max() for k in range(3))
    di(lejos < .02 and (RE.ESPEJO or not np.allclose(caja(v, d["corro"], u), caja(w, e["corro"], u), atol=1.5)), f"{como}: una fila de fotos rodeadas de una sola línea se mueve entera ({lejos:.0%})")
    u = t(1, 2)
    baja = v.esc["prota"].cabeza(u)[1] - w.esc["prota"].cabeza(u)[1]
    lejos = np.abs(dentro(ventana(v, "web", u), caja(v, d["marco"], u)) - dentro(ventana(w, "web", u), caja(w, e["marco"], u))).max()
    di(baja > 20 and lejos < .02, f"{como}: si él baja ({baja:.0f} px), el marco de una ventana no se va con él y la deja ({lejos:.0%})")
    u = t(2, 2)
    h, h0 = volteada(v.esc["prota"].cabeza(u)), volteada(w.esc["prota"].cabeza(u))
    lejos = max(np.abs(dentro(caja(v, d[k], u), h) - dentro(caja(w, e[k], u), h0)).max() for k in ("cascos", "micro"))
    pegado = np.abs(dentro(ventana(v, "llama", u), caja(v, d["movil"], u)) - dentro(ventana(w, "llama", u), caja(w, e["movil"], u))).max()
    baja = h[1] - h0[1]
    di((RE.ESPEJO or baja > 20) and lejos < .04 and pegado < .03 and (RE.ESPEJO or not np.allclose(caja(v, d["movil"], u), caja(w, e["movil"], u), atol=1.5)), f"{como}: unos cascos se quedan en su cabeza ({lejos:.0%}) aunque él baje ({baja:.0f} px) y se mueva el móvil que tienen al lado")
    u = t(3, 2)
    lejos = np.abs(dentro(caja(v, d["medalla"], u), caja(v, d["diploma"], u)) - dentro(caja(w, e["medalla"], u), caja(w, e["diploma"], u))).max()
    di(lejos < .02 and (RE.ESPEJO or not np.allclose(caja(v, d["diploma"], u), caja(w, e["diploma"], u), atol=1.5)), f"{como}: un diploma se arrima con su medalla ({lejos:.0%})")
    lejos = np.abs(dentro(caja(v, d["marcas"], u), caja(v, d["aro"], u)) - dentro(caja(w, e["marcas"], u), caja(w, e["aro"], u))).max()
    baja = v.esc["prota"].cabeza(t(4, 2))[1] - w.esc["prota"].cabeza(t(4, 2))[1]
    di(baja > 20 and lejos < .02, f"{como}: un aro no se va de sus marcas porque él baje en la toma siguiente ({baja:.0f} px, {lejos:.0%})")


def monta_encima(A, coloca=True):
    """Lo que al arrimarse a la zona podría acabar encima de otra cosa, o dejarse algo suyo atrás."""
    g = guia.Guia(str(A), dura=N * len(CASOS) / M.FPS)
    P = g.persona([(1.12, .012)] * len(CASOS))
    s, fin = lambda i, d: g.toma(i) + d, lambda i: (g.toma(i), .004)
    d = {}
    # un titular bajo la cabecera, con su raya, y justo debajo un chat que también hay que mover: la raya no le tacha el nombre
    g.titular([("SEGUIMIENTO", 70, 150)], s(0, .3), quita=fin(1), esp="en:prota")
    d["raya"] = len(g.S)
    g.pinta([[(100, 252), (560, 256), (1000, 254), (1060, 300)]], s(0, .4), .2, "en:prota", quita=fin(1), g=11)
    g.portal("chat", "prota", "negro", (700, 372, 370, 700), [("entrar", s(4, 9), .5)], abre=(s(0, .3), s(0, .5)), cierra=(s(1, -.03), s(1, -.02)))
    # un aro dibujado sobre su cara, que se borra justo en el corte: si él baja por un titular, se va con él
    x0, y0, x1, y1 = P.cabeza(s(1, 1.5))
    d["aro"] = len(g.S)
    g.pinta([M.redondeado(x0 + 60, y0 + 200, x1 - x0 - 120, 190, 90)], s(1, .3), .2, "en:prota", quita=fin(2), g=10)
    g.titular([("LA PRIMERA", 70, 150), ("SEGUNDA", 236, 150)], s(1, .3), quita=fin(2), esp="en:prota")
    # una máquina que Reels corta por la derecha, con su palanca al lado: se arriman las dos
    d["maquina"] = len(g.S)
    g.pinta([M.redondeado(800, 420, 276, 330, 24)], s(2, .3), .2, "en:prota", quita=fin(3), g=10)
    d["palanca"] = len(g.S)
    g.pinta([T.une([(794, 640), (758, 640), (758, 560)], M.redondeado(742, 520, 36, 36, 17))], s(2, .4), .2, "en:prota", quita=fin(3), g=10)
    # una tabla que está bien, y en ella un dibujo que queda debajo de la cabecera: no se corre él solo por dentro de la tabla
    d["tabla"] = len(g.S)
    g.pinta([M.redondeado(120, 128, 840, 400, 14), [(120, 330), (960, 330)]], s(3, .3), .2, "en:prota", quita=fin(4), g=10)
    d["celda"] = len(g.S)
    g.pinta([M.redondeado(160, 150, 260, 160, 30)], s(3, .4), .2, "en:prota", quita=fin(4), g=10)
    # dos diplomas, uno al lado del otro, y Reels corta el de la derecha: al arrimarse no se pone encima del otro
    d["bien"] = len(g.S)
    g.pinta([M.redondeado(500, 1420, 264, 180, 12)], s(4, .3), .2, "en:prota", g=10)
    d["corta"] = len(g.S)
    g.pinta([M.redondeado(790, 1410, 284, 190, 12)], s(4, .3), .2, "en:prota", g=10)
    return g.video("prota", sitios={"prota": (0, 0), "hondo": (0, 1)}, sub_y=.67, coloca=coloca), {k: g.S[i] for k, i in d.items()}


def monta_raya(A, y):
    """Un titular con su raya, del todo recta, que tiene que bajar, y una ventana que ya estaba bien justo debajo."""
    g = guia.Guia(str(A), dura=N * len(CASOS) / M.FPS)
    g.persona([(1.12, .012)] * len(CASOS))
    s, fin = lambda i, d: g.toma(i) + d, lambda i: (g.toma(i), .004)
    g.titular([("SEGUIMIENTO", 70, 150)], s(0, .3), quita=fin(1), esp="en:prota")
    raya = len(g.S)
    g.pinta([[(100, 252), (1000, 252)]], s(0, .4), .2, "en:prota", quita=fin(1), g=11)
    g.portal("chat", "prota", "negro", (610, y, 380, 470), [("entrar", s(4, 9), .5)], abre=(s(0, .3), s(0, .5)), cierra=(s(1, -.03), s(1, -.02)))
    return g.video("prota", sitios={"prota": (0, 0), "hondo": (0, 1)}, sub_y=.67), g.S[raya]


def tacha(v, raya, n, u):
    """Qué parte de una raya pasa por dentro de la ventana `n`."""
    p = next(p for p in v.por if p.n == n)
    q, m = M.espejo(M.aplica(v.pegado(p, u), v.hueco(p, u))), M.espejo(M.aplica(v.tr("en:prota", u, raya), raya.puntos(u)[0]))
    x = np.linspace(0, len(m) - 1, 400)
    m = np.stack([np.interp(x, range(len(m)), k) for k in m.T], 1)
    return float(((m > q.min(0) + 14) & (m < q.max(0) - 14)).all(1).mean())


def prueba_encima(A, como):
    (w, e), (v, d) = monta_encima(A, False), monta_encima(A)
    t = lambda i, x: i * N / M.FPS + x
    b = lambda k, u: (caja(w, e[k], u), caja(v, d[k], u))
    r = Z.tramos(v)
    di(not r, f"{como}: lo que se arrima, dentro de la zona" + "".join("\n" + Z.dice(q) for q in r))
    dentro_ = tacha(v, d["raya"], "chat", t(0, 2))
    di(dentro_ < .02, f"{como}: la raya de un titular no tacha lo que se lee en la ventana de debajo ({dentro_:.0%})")
    dentro_ = [tacha(*monta_raya(A, y), "chat", t(0, 2)) for y in (345, 375)]
    di(max(dentro_) < .02, f"{como}: ni si es del todo recta y la ventana ya estaba bien ({', '.join(f'{x:.0%}' for x in dentro_)})")
    u = t(1, 2)
    h0, h = volteada(w.esc["prota"].cabeza(u)), volteada(v.esc["prota"].cabeza(u))
    lejos = np.abs(dentro(b("aro", u)[1], h) - dentro(b("aro", u)[0], h0)).max()
    di(h[1] - h0[1] > 20 and lejos < .04, f"{como}: lo dibujado sobre su cara se va con él aunque se borre justo en el corte (baja {h[1] - h0[1]:.0f} px, {lejos:.0%})")
    u = t(2, 2)
    (m0, m), (p0, p) = b("maquina", u), b("palanca", u)
    lejos = np.abs(dentro(p, m) - dentro(p0, m0)).max()
    di(lejos < .02 and (RE.ESPEJO or m[2] < m0[2] - 20), f"{como}: una máquina se arrima con su palanca ({lejos:.0%})")
    u = t(3, 2)
    lejos = np.abs(dentro(b("celda", u)[1], b("tabla", u)[1]) - dentro(b("celda", u)[0], b("tabla", u)[0])).max()
    di(lejos < .02 and b("celda", u)[1][1] > b("celda", u)[0][1] + 8, f"{como}: lo que va dentro de una tabla no se corre sin ella ({lejos:.0%})")
    u = t(4, 2)
    (a0, a), (c0, c) = b("bien", u), b("corta", u)
    di(not pisa(a0, c0) and pisa(a, c) < .02 and (RE.ESPEJO or not np.allclose(c, c0, atol=1.5)), f"{como}: un diploma no se arrima poniéndose encima de otro ({pisa(a, c):.0%})")


def monta_grupos(A, coloca=True):
    """Lo que el guion ha compuesto junto, y al moverse no se puede descomponer: un cartel, una pila, una fila, una moneda con su monigote."""
    g = guia.Guia(str(A), dura=N * len(CASOS) / M.FPS)
    g.persona([(1.12, .012)] * len(CASOS))
    s, fin = lambda i, d: g.toma(i) + d, lambda i: (g.toma(i), .004)
    d = {}
    # un cartel pintado de una vez, su caja y lo que pone, debajo de la cabecera
    d["cartel"] = len(g.S)
    g.pinta([M.redondeado(246, 26, 540, 160, 24), *T.escribe("FABLE", 516, 50, 112)[0]], s(0, .3), .2, "en:prota", quita=fin(1), g=10)
    # una tienda con su rótulo, bajo los botones, y la línea que la dibuja se va cuando ya entra la pila de al lado: la pila no es de la tienda
    g.titular([("EMPRESA", 1119, 48)], s(1, .3), quita=(s(1, 1.1), .004), esp="en:prota", x=876)
    d["tienda"] = len(g.S)
    g.raya(M.redondeado(782, 940, 226, 150, 16), s(1, .3), s(1, .5), "en:prota", queda=(s(1, 1.1), .004), borra=(s(1, 1.35), .1))
    for k in range(4):
        d[f"pila{k}"] = len(g.S)
        g.pinta([M.redondeado(846, 1034 - 116 * k, 164, 108, 16), *T.escribe(str(k + 1), 880, 1061 - 116 * k, 54)[0]], s(1, 1.2 + .03 * k), .05, "en:prota", quita=fin(2), g=9)
    # una factura, y la línea que sale de ella para dibujar una moneda; de la moneda cae una flecha a su monigote, con el rótulo bajo los botones
    g.portal("factura", "prota", "negro", (90, 1376, 900, 286), [("entrar", s(4, 9), .5)], abre=(s(2, .1), s(2, .3)), cierra=(s(3, -.03), s(3, -.02)))
    anillo = T.anillo(906, 496, 78, 78, 1.1, 0, 93, 1.6, .02)
    g.raya(T.une(T.curva([(118, 1680), (900, 1684), (1016, 1600), (1034, 1300), (1026, 900), (1014, 640), (982, 500)]), anillo), s(2, .3), s(2, .6), "en:prota", borra=(s(2, .8), .1))
    d["moneda"] = len(g.S)
    g.pinta([anillo, *T.escribe("€", 906, 460, 72)[0]], s(2, .6), .01, "en:prota", quita=fin(3), g=9)
    d["monigote"] = len(g.S)
    g.pinta([T.une(T.flecha((906, 590), (906, 660), .1, 28, 94), T.monigote(906, 1010, 316, .55, 95))], s(2, .8), .2, "en:prota", quita=fin(3), g=9)
    g.titular([("EDITOR", 1046, 46)], s(2, .8), quita=fin(3), esp="en:prota", x=906)
    # una fila de tres, y Reels corta la última: se arriman las tres
    for k in range(3):
        d[f"fila{k}"] = len(g.S)
        g.pinta([M.redondeado(388 + 226 * k, 1420, 210, 170, 14)], s(3, .3 + .05 * k), .2, "en:prota", quita=fin(4), g=9)
    # un móvil alrededor de él, con el titular dentro, y sus iconos, que se acaban de pintar al final: no se quedan debajo del nombre de la cuenta
    g.raya(T.marco(56, 22, 968, 1876, 96, 1, 0, "abajo-izq", 24, 2.6), s(4, .1), s(4, .4), "en:prota", queda=(s(4, 9), .004), borra=(s(4, 2.7), .1), g=13)
    g.titular([("APLICACION", 150, 150)], s(4, .3), esp="en:prota", detras=True)
    d["movil"], d["iconos"] = len(g.S) - 2, len(g.S)
    g.pinta([M.redondeado(430, 50, 220, 44, 22), *(M.redondeado(88 + 236 * k, 1626, 196, 196, 46) for k in range(4))], s(4, 2.3), .2, "en:prota", g=8)
    return g.video("prota", sitios={"prota": (0, 0), "hondo": (0, 1)}, sub_y=.67, coloca=coloca), {k: g.S[i] for k, i in d.items()}


def prueba_grupos(A, como):
    (w, e), (v, d) = monta_grupos(A, False), monta_grupos(A)
    t = lambda i, x: i * N / M.FPS + x
    r = Z.tramos(v)
    di(not r, f"{como}: lo compuesto junto, dentro de la zona" + "".join("\n" + Z.dice(q) for q in r))
    di(any(q[2] == "letras" and q[0] < t(1, 0) for q in Z.tramos(w)), f"{como}: lo que pone un cartel se lee, aunque esté pintado de una vez con su caja")

    def une(k, u):
        """Cuánto se descoloca un grupo por dentro, y su caja, como lo puso el guion y como queda."""
        z, q = ([caja(x, y[n], u) for n in k] for x, y in ((w, e), (v, d)))
        a, b = ((*np.array(o)[:, :2].min(0), *np.array(o)[:, 2:].max(0)) for o in (z, q))
        return max(np.abs(dentro(x, a) - dentro(y, b)).max() for x, y in zip(z, q)), a, b
    a, b = (caja(x, y["cartel"], t(0, 2)) for x, y in ((w, e), (v, d)))
    di(b[1] > 200, f"{como}: un cartel sale entero de debajo de la cabecera (de y {a[1]:.0f} a {b[1]:.0f})")
    lejos, a, b = une([f"pila{k}" for k in range(4)], t(1, 2))
    di(lejos < .02, f"{como}: una pila de tarjetas sigue en su orden ({lejos:.0%})")
    sube = np.abs(np.subtract(caja(v, d["tienda"], t(1, .9)), caja(w, e["tienda"], t(1, .9)))).max()
    di(RE.ESPEJO or sube > 10 and np.abs(np.subtract(a, b)).max() < 2, f"{como}: y no se va detrás de lo que había antes en su sitio (se mueven {np.abs(np.subtract(a, b)).max():.0f} y {sube:.0f} px)")
    lejos, a, b = une(["moneda", "monigote"], t(2, 2))
    mide = (b[3] - b[1]) / (a[3] - a[1])
    di(lejos < .02 and (RE.ESPEJO or np.abs(np.subtract(a, b)).max() > 20 and mide > .98), f"{como}: una moneda no se separa del monigote al que le cae ({lejos:.0%}), ni encoge con la factura de la que venía la línea (×{mide:.2f})")
    lejos, a, b = une([f"fila{k}" for k in range(3)], t(3, 2))
    di(lejos < .02 and (RE.ESPEJO or b[2] < a[2] - 8), f"{como}: una fila se arrima entera, no solo la que se sale ({lejos:.0%})")
    lejos, a, b = une(["movil", "iconos"], t(4, 2.8))
    di(lejos < .02 and b[3] < a[3] - 80, f"{como}: un móvil encoge con sus iconos, aunque se pinten al final ({lejos:.0%}; por abajo, de y {a[3]:.0f} a {b[3]:.0f})")


def monta_coche(A, coloca=True):
    """Un dibujo grande alrededor de él, con sus piezas: aunque alguna caiga debajo de los botones, es del coche, y el coche está bien donde está."""
    g = guia.Guia(str(A), dura=N * len(CASOS) / M.FPS)
    g.persona([(1.12, .012)] * len(CASOS))
    s, fin = lambda i, d: g.toma(i) + d, lambda i: (g.toma(i), .004)
    d = {}
    coche = lambda i: g.pinta([T.marco(100, 562, 876, 1086, 150, 1, 0, "abajo-izq", 24, 2.6)], s(i, .2), .2, "en:prota", quita=fin(i + 1), g=10)
    d["coche"] = len(g.S)
    coche(0)
    # los retrovisores, de lado a lado, y la raya del capó justo debajo y centrada: ni son pareja ni se miran solos
    d["capo"], d["espejos"] = len(g.S), len(g.S) + 1
    g.pinta([T.recto([(144, 1188), (540, 1212), (934, 1190)])], s(0, .4), .2, "en:prota", quita=fin(1), g=9)
    g.pinta([M.redondeado(x, 1073, 106, 96, 26) for x in (14, 961)], s(0, .6), .2, "en:prota", quita=fin(1), g=9)
    # y dos faros iguales, uno encima del otro, debajo de los botones
    d["coche2"] = len(g.S)
    coche(2)
    for k in range(2):
        d[f"faro{k}"] = len(g.S)
        g.pinta([M.redondeado(918, 1280 + 74 * k, 60, 60, 20)], s(2, .4 + .1 * k), .2, "en:prota", quita=fin(3), g=9)
    return g.video("prota", sitios={"prota": (0, 0), "hondo": (0, 1)}, sub_y=.67, coloca=coloca), {k: g.S[i] for k, i in d.items()}


def prueba_coche(A, como):
    (w, e), (v, d) = monta_coche(A, False), monta_coche(A)
    t = lambda i, x: i * N / M.FPS + x
    igual = lambda i, *k: all(np.allclose(caja(v, d[q], t(i, 2)), caja(w, e[q], t(i, 2)), atol=1.5) for q in k)
    di(igual(0, "coche", "capo", "espejos"), f"{como}: un coche no se mueve por sus retrovisores, aunque lleven el capó justo debajo")
    cs = [c for c in encaja.cosas(w) if c.suyo]
    encaja.enlaza(w, cs)
    di(igual(2, "coche2", "faro0", "faro1") and all(c.parte for c in cs if c.q in (e["faro0"], e["faro1"])), f"{como}: ni por dos faros iguales, uno encima del otro, debajo de los botones: los dos son del coche")


def monta_panel(A, coloca=True):
    """La cámara se aleja de él a un panel con cuatro cosas en sus marcos, y vuelve. Lo del panel sigue pintado un cuarto de segundo cuando ya ha vuelto; y bajo los botones hay un número que se escribió justo antes de salir."""
    g = guia.Guia(str(A), dura=N * len(CASOS) / M.FPS)
    g.persona([(1.12, .012)] * len(CASOS))
    s = lambda i, d: g.toma(i) + d
    fin = (s(3, .85), .004)
    g.portal("cen", "hondo", "prota", (300, 480, 480, 480 * 16 / 9), [("salir", s(1, 0), .5), ("entrar", s(3, 0), .6)], cierra=(s(3, .6), s(3, .61)))
    d, F = {}, []
    for i, (x, y) in enumerate(((14, 30), (816, 30), (14, 1446), (816, 1446))):
        F.append(g.portal(f"e{i}", "hondo", "negro", (x, y, 250, 444), [("entrar", s(4, 9), .5)], abre=(s(1, .1), s(1, .2)), cierra=(fin[0], fin[0] + .01)))
        d[f"marco{i}"] = len(g.S)
        g.pinta([M.redondeado(x, y, 250, 444, 14)], s(1, .6), .2, "en:hondo", quita=fin)
    d["alto"] = len(g.S)
    g.titular([("A CADA UNO", 70, 66)], s(1, .6), .2, quita=fin, esp="pantalla")
    # una vuelta más, sin nada que encuadrar en el panel: el número se escribe encima de él justo antes de que se aleje la cámara, y allí sigue
    g.portal("lap", "hondo", "prota", (300, 480, 480, 480 * 16 / 9), [("salir", s(4, .6), .4), ("entrar", s(4, 2.4), .4)], cierra=(s(4, 2.8), s(4, 2.81)))
    d["uno"] = len(g.S)
    g.pinta(T.escribe("1", 985, 1590, 90)[0], s(4, .42), .04, "pantalla", quita=(s(4, 2.4), .004))
    return g.video("prota", sitios={"prota": (0, 0), "hondo": (0, 0)}, sub_y=.67, coloca=coloca), {k: g.S[i] for k, i in d.items()}, F


def prueba_panel(A, como):
    v, d, F = monta_panel(A)
    t, vuelve = 2 * N / M.FPS + 1, 3 * N / M.FPS + .6
    di(all(np.allclose(caja(v, d[f"marco{i}"], t), [*(q := M.espejo(M.aplica(v.pegado(p, t), v.hueco(p, t)))).min(0), *q.max(0)], atol=8) for i, p in enumerate(F)), f"{como}: lo de un panel que sigue un momento encima de él no se separa de sus fotos")
    r = Z.tramos(v)
    di(not r, f"{como}: ni se queda encima de él, ni lo escrito justo antes de salir acaba en el panel bajo los botones" + "".join("\n" + Z.dice(q) for q in r))
    di(all(d[k].tramo(vuelve - .05)[0] < .05 and d[k].tramo(vuelve + .04)[0] > .95 for k in ("alto", "marco0", "marco3")), f"{como}: se va todo a la vez, cuando la cámara llega")


def corona(P, g, a, q):
    x0, y0, x1, _ = P.cabeza(1.5)
    w, x = x1 - x0, (x0 + x1) / 2
    g.pinta([T.tiembla(np.array([(x + k * w, y0 + d) for k, d in ((-.5, 60), (-.55, -70), (-.2, 10), (0, -110), (.2, 10), (.55, -70), (.5, 60), (-.5, 60))]), 2.2, 100, 5)], a, .2, "en:prota", quita=q, g=10)
    return g.S[-1]


def monta_puesto(A, coloca=True):
    """Lo que lleva puesto en la cabeza, cuando a su lado hay que mover otra cosa; y lo que parece puesto y no lo es."""
    g = guia.Guia(str(A), dura=N * len(CASOS) / M.FPS)
    P = g.persona([(1.12, .012)] * len(CASOS))
    s, fin = lambda i, d: g.toma(i) + d, lambda i: (g.toma(i), .004)
    x0, y0, x1, y1 = P.cabeza(1.5)
    d = {}
    # su corona, y encima un titular que se sale por arriba: el titular no baja a tacharla
    g.titular([("SONNET", y0 - 260, 130)], s(0, .4), quita=fin(1), esp="en:prota")
    d["titular"], d["corona"] = g.S[-1], corona(P, g, s(0, .4), fin(1))
    # unos cascos, y un móvil bajo los botones: el móvil no se mete en los cascos
    g.pinta([T.une(M.redondeado(x0 - 70, y0 + 170, 70, 150, 20), T.curva([(x0 - 36, y0 + 170), (x0 + 20, y0), ((x0 + x1) / 2, y0 - 50), (x1 - 20, y0), (x1 + 36, y0 + 170)]), M.redondeado(x1, y0 + 170, 70, 150, 20))], s(1, .3), .2, "en:prota", quita=fin(2), g=10)
    d["cascos"] = g.S[-1]
    g.portal("llama", "prota", "negro", (x1 + 78, 430, 1064 - x1 - 78, 660), [("entrar", s(4, 9), .5)], abre=(s(1, .3), s(1, .5)), cierra=(s(2, -.03), s(2, -.02)))
    # la raya de un titular, que le cruza la frente: no la lleva puesta
    g.titular([("DINERO", y0 - 150, 150), ("CAMARA", y0 + 20, 100)], s(2, .4), quita=fin(3), esp="en:prota")
    d["dinero"], d["camara"] = g.S[-2:]
    g.pinta([T.tiembla(np.array([(200, y0 + 142), (880, y0 + 142.)]), 2.2, 100, 3)], s(2, .5), .2, "en:prota", quita=fin(3))
    d["raya"] = g.S[-1]
    # la corona se va en el corte, y en la toma siguiente él baja: no da un salto antes de irse
    g.titular([("SONNET", y0 - 250, 100)], s(3, .4), quita=fin(4), esp="en:prota")
    d["salta"] = corona(P, g, s(3, .4), fin(4))
    g.titular([("LA PRIMERA", 70, 150), ("SEGUNDA", 236, 150)], s(4, .3), esp="en:prota")
    return g.video("prota", sitios={"prota": (0, 0), "hondo": (0, 1)}, sub_y=.67, coloca=coloca), d


def linea(v, s, t, paso=6):
    """Los puntos de un dibujo, uno cada `paso` px, tal como se ve."""
    m = v.tr(s.esp, t, s) @ (s.mov(t) if s.mov else M.I3)
    o = [M.espejo(M.aplica(m, p)) for p in s.puntos(t) if len(p) > 1]
    return np.vstack([T.repasa(p, paso) if hasattr(T, "repasa") else np.vstack([np.linspace(a, b, max(2, int(np.hypot(*(b - a)) / paso))) for a, b in zip(p, p[1:])]) for p in o])


def cruza(v, s, b, t):
    """Cuántos píxeles de la línea `s` pasan por dentro de la caja `b`."""
    p = linea(v, s, t)
    return 6 * int(((p > b[:2]) & (p < b[2:])).all(1).sum())


def prueba_puesto(A, como):
    (w, e), (v, d) = monta_puesto(A, False), monta_puesto(A)
    t = lambda i, x: i * N / M.FPS + x
    r = Z.tramos(v)
    di(not r, f"{como}: con algo puesto en la cabeza, todo dentro de la zona" + "".join("\n" + Z.dice(q) for q in r))
    P, P0 = v.esc["prota"], w.esc["prota"]
    n = cruza(v, d["corona"], np.array(caja(v, d["titular"], t(0, 2))), t(0, 2)) - cruza(w, e["corona"], np.array(caja(w, e["titular"], t(0, 2))), t(0, 2))
    di(n < 60, f"{como}: un titular que baja no se pone encima de su corona ({n} px)")
    q = next(M.espejo(M.aplica(v.pegado(p, t(1, 2)), v.hueco(p, t(1, 2)))) for p in v.por if p.n == "llama")
    n = cruza(v, d["cascos"], np.array([*q.min(0), *q.max(0)]), t(1, 2))
    di(n < 30, f"{como}: ni un móvil encima de sus cascos ({n} px)")
    for k, i in (("corona", 0), ("cascos", 1), ("salta", 3)):
        lejos = max(np.abs(dentro(caja(v, d[k], u), volteada(P.cabeza(u))) - dentro(caja(w, e[k], u), volteada(P0.cabeza(u)))).max() for u in (t(i, 2), t(i + 1, -1.5 / M.FPS)))
        di(lejos < .04, f"{como}: {k}: sigue en su cabeza hasta el último fotograma ({lejos:.0%})")
    a, b, c_ = (caja(v, d[k], t(2, 2)) for k in ("dinero", "camara", "raya"))
    di(a[3] < b[1] + 6 and b[3] - .25 * (b[3] - b[1]) < (c_[1] + c_[3]) / 2, f"{como}: la raya de un titular se queda debajo de él, aunque le cruce la frente")


def monta_vacios(A, coloca=True):
    """Lo que a ratos no tiene nada que pintar, o lo tiene escondido lejos."""
    g = guia.Guia(str(A), dura=N * len(CASOS) / M.FPS)
    g.persona([(1.12, .012)] * len(CASOS))
    s, fin = lambda i, d: g.toma(i) + d, lambda i: (g.toma(i), .004)
    nada = np.zeros((0, 2))
    # un cartel arriba, con su palabra escrita letra a letra: mientras no toca, cada letra va vacía
    g.pinta([M.redondeado(246, 26, 540, 160, 24), *[(lambda t, q=q, i=i: q if t > s(0, 1 + .1 * i) else nada) for i, q in enumerate(letrero("FABLE", 516, 50, 112))]], s(0, .3), .2, "en:prota", quita=fin(1), g=10)
    # una palabra cuyas letras esperan muy a la derecha, y otra que espera muy abajo, hasta que les toca
    for i, x in ((1, (3000, 0)), (2, (0, 6000))):
        g.pinta([(lambda t, q=q, k=k, i=i, x=x: q + np.array(x, float) * (t < s(i, .8 + .1 * k))) for k, q in enumerate(letrero("FABLE", 516, 100, 112))], s(i, .3), .1, "en:prota", quita=fin(i + 1))
    # la línea que ella sola se recoge hasta quedarse en nada, bajo los botones
    hoja = M.redondeado(860, 420, 210, 330, 24)
    g.raya(lambda t: T.corta(hoja, 0, 1 - M.suave((t - s(3, 2)) / .4)), s(3, .4), s(3, .6), "en:prota", nuevo=True, hasta=s(4, 0), recoge=.05)
    # y un dibujo que empieza en nada
    g.pinta([lambda t: T.corta(hoja, 0, M.suave((t - s(4, .6)) / .4))], s(4, .3), .1, "en:prota", g=10, mov=lambda t: M.I3)
    return g.video("prota", sitios={"prota": (0, 0), "hondo": (0, 1)}, sub_y=.67, coloca=coloca)


def prueba_vacios(A, como):
    try:
        v = monta_vacios(A)
        for k in range(0, N * len(CASOS), 6):
            v.traza(np.zeros((M.H // 4, M.W // 4, 3), np.uint8), k / M.FPS, .25, M.I3, k / M.FPS)
        r = Z.tramos(v)
    except Exception as x:  # noqa: BLE001
        return di(False, f"{como}: un trazo que a ratos está vacío revienta el motor: {x!r}")
    di(not r, f"{como}: un cartel escrito letra a letra, unas letras que esperan lejos y una línea que se queda en nada: dentro de la zona" + "".join("\n" + Z.dice(q) for q in r))
    y = [[caja(v, s, i * N / M.FPS + 2.4) for s in v.sue if s.tramo(i * N / M.FPS + 2.4)[1] > .95][0] for i in range(3)]
    di(all(b[1] > 215 and b[3] < 1400 for b in y), f"{como}: y ninguno se va lejos ({', '.join(f'{b[1]:.0f}' for b in y)})")


def monta_planos(A, coloca=True):
    """Dos planos de la persona: lo que se empieza a escribir antes de que la cámara llegue al segundo se coloca con el segundo, que es donde se lee. Y un subtítulo que cambia de altura mientras el texto está puesto."""
    g = guia.Guia(str(A), dura=N * len(CASOS) / M.FPS)
    g.persona([(1.12, .012)] * len(CASOS))
    s, fin = lambda i, d: g.toma(i) + d, lambda i: (g.toma(i), .004)
    g.plano("cerca", 1.5)
    g.pasos += [M.Paso("p", "prota", "cerca", s(1, 0), .5), M.Paso("q", "cerca", "prota", s(2, 0), .3), M.Paso("r", "prota", "cerca", s(3, 0), .5)]
    g.pinta(letrero("LA MITAD", 200, 420, 110), s(1, -.8), .2, "en:cerca", quita=fin(2))  # asoma por el borde antes de tiempo
    g.pinta(letrero("LA MITAD", 540, 100, 110), s(3, -.2), .05, "pantalla", quita=fin(4))  # quieto en la pantalla
    g.pinta(letrero("200 $", 540, 1255, 205), s(4, .4), .2, "en:cerca")
    return g.video("prota", sitios={"prota": (0, 0), "cerca": (1, 0), "hondo": (0, 1)}, sub_y=lambda t: .67 if t < s(4, 1.6) else .8, coloca=coloca)


def prueba_planos(A, como):
    v = monta_planos(A)
    r = Z.tramos(v)
    di(not r, f"{como}: con dos planos suyos y un subtítulo a dos alturas, dentro de la zona" + "".join("\n" + Z.dice(q) for q in r))
    for i, x, y, que in ((1, 2, .67, "lo que se escribe antes de llegar al plano"), (3, 2, .67, "lo que sigue quieto en la pantalla"), (4, 1.3, .67, "con el subtítulo arriba"), (4, 2.4, .8, "con el subtítulo abajo")):
        t = i * N / M.FPS + x
        b = [caja(v, s, t) for s in v.sue if s.tramo(t)[1] > .95 and s.tramo(t)[0] < .05]
        n = max((pisa(q, (0, y * M.H - 40, M.W, y * M.H + 40)) for q in b), default=1)
        di(b and n < .05 and all(q[0] > 40 and q[2] < 1040 and q[1] > 215 for q in b), f"{como}: {que}: el texto, entero y fuera del subtítulo ({n:.0%})")


def monta_apoyos(A, coloca=True):
    """Dibujos que tocan una ventana o encierran un texto."""
    g = guia.Guia(str(A), dura=N * len(CASOS) / M.FPS)
    g.persona([(1.12, .012)] * len(CASOS))
    s, fin = lambda i, d: g.toma(i) + d, lambda i: (g.toma(i), .004)
    d = {}

    def foto(n, i, *R):
        g.portal(n, "prota", "negro", R, [("entrar", s(4, 9), .5)], abre=(s(i, .3), s(i, .5)), cierra=(s(i + 1, -.03), s(i + 1, -.02)))
    # un puesto hecho con rayas rectas, apoyado en una ventana que se sale por abajo: la ventana no lo cruza
    g.pinta([T.une([(100, 1384)], [(100, 280)], [(14, 280)], [(1066, 280)], [(980, 280)], [(980, 1384)], [(100, 1384)])], s(0, .2), .2, "en:prota", quita=fin(1), g=10)
    d["puesto"] = g.S[-1]
    foto("mesa", 0, 54, 1392, 972, 392)
    # un móvil que ocupa la pantalla, con su título dentro: no acaba montado en el borde
    g.pinta([T.tiembla(M.redondeado(45, 45, 900, 1770, 90), 2.2, 100, 3)], s(1, .2), .3, "en:prota", quita=fin(2), g=12)
    d["movil"] = g.S[-1]
    g.pinta(letrero("CORREO", 540, 140, 120), s(1, .4), .2, "en:prota", quita=fin(2))
    d["correo"] = g.S[-1]
    # una foto de la que cuelga un bocadillo que se mete en los botones: va todo junto
    foto("sale", 2, 760, 600, 266, 473)
    g.pinta([np.vstack([T.curva([(960, 580), (1040, 660), (1046, 1000), (1050, 1400), (1000, 1620)]), M.redondeado(60, 1622, 950, 220, 60)])], s(2, .4), .2, "en:prota", quita=fin(3), g=10)
    d["globo"] = g.S[-1]
    g.rotulo("PAGO", (120, 1630, 560, 220), s(2, .5), esp="en:prota", quita=fin(3))
    d["pago"] = g.S[-1]
    # un renglón subrayado por una línea que luego sube por el lado de una ventana bajo los botones: la línea no lo tacha
    foto("lado", 3, 690, 440, 350, 580)
    g.titular([("Y MI BOT", 1390, 120), ("NO LE DEJO", 1536, 120)], s(3, .3), quita=fin(4), esp="en:prota")
    d["dejo"] = g.S[-1]
    g.pinta([T.tiembla(T.curva([(200, 1690), (540, 1694), (1000, 1684), (1060, 1600), (1064, 1000), (1060, 480)]), 2.2, 100, 3)], s(3, .4), .2, "en:prota", quita=fin(4), g=10)
    d["sube"] = g.S[-1]
    return g.video("prota", sitios={"prota": (0, 0), "hondo": (0, 1)}, sub_y=.67, coloca=coloca), d


def prueba_apoyos(A, como):
    v, d = monta_apoyos(A)
    t = lambda i: i * N / M.FPS + 2
    r = Z.tramos(v)
    di(not r, f"{como}: dibujos que tocan una ventana o encierran un texto, dentro de la zona" + "".join("\n" + Z.dice(q) for q in r))

    def ventana(n, u):
        q = next(M.espejo(M.aplica(v.pegado(p, u), v.hueco(p, u))) for p in v.por if p.n == n)
        return np.array([*q.min(0), *q.max(0)])
    n = cruza(v, d["puesto"], ventana("mesa", t(0)) + (12, 12, -12, -12), t(0))
    di(n < 60, f"{como}: una ventana que sube no cruza el puesto que se apoya en ella ({n} px)")
    n = cruza(v, d["movil"], np.array(caja(v, d["correo"], t(1))), t(1))
    di(n == 0, f"{como}: el título de un móvil no acaba montado en su borde ({n} px)")
    b, q = caja(v, d["globo"], t(2)), ventana("sale", t(2))
    di(b[1] < q[3] and b[0] < q[2] + 40 and b[2] > q[0] - 40 and dentro(caja(v, d["pago"], t(2)), b)[1] > .5, f"{como}: un bocadillo que cuelga de una foto va con ella y con lo que dice")
    n = cruza(v, d["sube"], np.array(caja(v, d["dejo"], t(3))) + (0, 6, 0, -6), t(3))
    di(n < 60, f"{como}: la línea que subraya un renglón no lo tacha ({n} px)")


def monta_escala(A, coloca=True):
    """Pilas de fichas; las que aún no han caído, el guion las tiene escondidas muy abajo. Con un nombre a cada altura, siempre a la derecha en el vídeo: primero, bien puesta; después, tan a la derecha que Reels la corta. Una pequeña, con lo que suma escrito debajo, bajo la descripción. Y otra a la que solo le tapan los botones un lado."""
    g = guia.Guia(str(A), dura=N * len(CASOS) / M.FPS)
    g.persona([(1.12, .012)] * len(CASOS))
    s, d = lambda i, x: g.toma(i) + x, {}
    lado = lambda x0, x1: (M.W - x1, M.W - x0) if RE.ESPEJO else (x0, x1)

    def pila(i, x0, x1, ys, cae):
        """Cada ficha es su borde, dibujado de derecha a izquierda."""
        borde = lambda y: np.stack([np.linspace(*lado(x0, x1)[::1 if RE.ESPEJO else -1], 24), y + 22 * np.sin(np.linspace(0, np.pi, 24))], 1)
        d[f"pila{i}"] = len(g.S)
        g.pinta([(lambda t, y=y: borde(y) + [0, 6000 * (y < cae(t))]) for y in ys], s(i, .3), .1, "en:prota", quita=(s(i + 1, 0), .004))
    for i, x1 in enumerate((976, 1054)):
        pila(i, x1 - 232, x1, range(1150 - 48 * 9, 1150 + 48 * 7, 48), lambda t, i=i: 1150 - 48 * min(9, int((t - s(i, .3)) / .05)))
        for k, y in enumerate((1360, 1160, 960)):
            u, w = lado(x1 - 416, x1 - 256)
            d[f"n{i}{k}"] = len(g.S)
            g.rotulo(("UNO", "DOS", "TRES")[k], (u, y - 12, w - u, 76), s(i, .4), .1, "en:prota", quita=(s(i + 1, 0), .004), g=8)
    pila(2, 150, 356, range(1430, 1630, 40), lambda t: 1500)
    u, w = lado(103, 403)
    d["n20"] = len(g.S)
    g.rotulo("TOTAL", (u, 1640, w - u, 100), s(2, .4), .1, "en:prota", quita=(s(3, 0), .004), g=8)
    pila(3, 744, 976, range(1000, 1000 + 48 * 16, 48), lambda t: 0)
    return g.video("prota", sitios={"prota": (0, 0), "hondo": (0, 1)}, sub_y=.67, coloca=coloca), {k: g.S[i] for k, i in d.items()}


def prueba_escala(A, como):
    v, d = monta_escala(A)
    w, e = monta_escala(A, coloca=False)
    c = lambda v, q, t: np.array([*(x := np.vstack([M.espejo(M.aplica(v.tr(q.esp, t, q), p)) for p in q.puntos(t) if p[:, 1].min() < 4000])).min(0), *x.max(0)])
    for i, que in enumerate(("una pila que asoma bajo los botones se queda junto a sus nombres", "una pila que Reels corta entra con ellos", "una pila sube con lo que tiene escrito debajo, aunque el guion esconda fichas", "una pila a la que los botones le tapan un tercio, como estaba")):
        t = N * i / M.FPS + 2.5
        mueve = [c(v, d[k], t) - c(w, e[k], t) for k in d if k == f"pila{i}" or k.startswith(f"n{i}")]
        lejos = max(np.abs(q - mueve[0]).max() for q in mueve)
        di(lejos < 12 and (np.abs(mueve[0]).max() < 2) == (i in (0, 3)), f"{como}: {que} (se mueve {np.abs(mueve[0]).max():.0f} px; ellos, {lejos:.0f} más o menos)")
    r = Z.tramos(v)
    di(not r, f"{como}: y todo dentro de la zona" + "".join("\n" + Z.dice(q) for q in r))


def monta_grafica(A, coloca=True):
    """Cuatro columnas de lado a lado con su nombre debajo, y la línea que trepa por ellas hasta la más alta, con un titular al lado: de una vez, y después cada columna y cada nombre por su cuenta."""
    g = guia.Guia(str(A), dura=N * len(CASOS) / M.FPS)
    g.persona([(1.12, .012)] * len(CASOS))
    s, d = lambda i, x: g.toma(i) + x, {}
    for w in g.pal:
        w["p"] = ("responsabilidades" if RE.ESPEJO else "inteligencia") if s(1, 1.2) < w["t"] < s(1, 1.7) else "gasta"
    ficha = lambda x, y: np.stack([x + 98 * np.cos(np.linspace(0, 2 * np.pi, 24)), y + 25 * np.sin(np.linspace(0, 2 * np.pi, 24))], 1)
    pila = lambda i: [ficha(270 * i + 135, 1796 - 36 * j) for j in range((3, 6, 11, 48)[i])]
    nombre = lambda i: list(T.escribe(("UNO", "DOS", "TRES", "SEIS")[i], 270 * i + 135, 1852, 50, semilla=i)[0])
    for i in (0, 1):
        va = dict(esp="en:prota", quita=(s(i + 1, 0), .004))
        for n, que in enumerate(((0, 1, 2, 3),) if i == 0 else ((0,), (1,), (2,), (3,))):
            d[f"p{i}{n}"] = len(g.S)
            g.pinta([q for k in que for q in pila(k)], s(i, .3), .3, **va)
            d[f"n{i}{n}"] = len(g.S)
            g.pinta([q for k in que for q in nombre(k)], s(i, .4), .2, **va)
        d[f"trepa{i}"] = len(g.S)
        g.pinta([T.curva([(24, 1690), (270, 1570), (520, 1404), (740, 1376), (806, 1200), (810, 800), (806, 200)])], s(i, .3), .3, **va)
        d[f"titular{i}"] = len(g.S)
        g.titular([("MÁS ALTO", 44, 84)], s(i, .4), .2, va["quita"], "en:prota", x=370, detras=True)
        g.titular([("MÁS TOKENS", 170, 92)], s(i, .4), .2, va["quita"], "en:prota", x=392, detras=True)
        g.titular([("GASTA", 306, 178)], s(i, .4), .2, va["quita"], "en:prota", x=392, detras=True)
    return g.video("prota", sitios={"prota": (0, 0), "hondo": (0, 1)}, sub_y=.67, coloca=coloca), {k: g.S[i] for k, i in d.items()}


def prueba_grafica(A, como):
    v, d = monta_grafica(A)
    w, e = monta_grafica(A, coloca=False)
    c = lambda v, q, t: np.vstack([M.espejo(M.aplica(v.tr(q.esp, t, q), p)) for p in q.puntos(t)])
    for i, que in enumerate(("una gráfica pintada de una vez", "una gráfica pintada columna a columna")):
        t = N * i / M.FPS + 2
        k = {j: np.linalg.lstsq(np.c_[(p := c(w, e[j], t)).ravel(), np.tile([1, 0], len(p)), np.tile([0, 1], len(p))], c(v, d[j], t).ravel(), rcond=None)[0] for j in d if j[-1 if j[0] == "t" else 1] == str(i)}  # cuánto encoge y se mueve cada cosa
        lejos = {j: np.abs((x - k[f"n{i}0"]) @ [540, 0, 0]) + np.abs((x - k[f"n{i}0"])[1:]).max() for j, x in k.items()}
        di(max(x for j, x in lejos.items() if j[0] in "pn") < 6, f"{como}: {que} va con sus nombres debajo ({', '.join(f'{j} {x:.0f}' for j, x in lejos.items())} px)")
        di(i == 0 or k[f"titular{i}"][0] > k[f"n{i}0"][0] + .05, f"{como}: el titular que tiene al lado no es suyo: no encoge con ella (×{k[f'titular{i}'][0]:.2f} y ×{k[f'n{i}0'][0]:.2f})")
        di(i == 1 or k[f"n{i}0"][0] > .63, f"{como}: y no encoge más de la cuenta: del subtítulo solo guarda el sitio de lo que se dice (×{k[f'n{i}0'][0]:.2f})")
        dice = [(w["p"], (w["t"] + w["f"]) / 2) for w in v.pal if t - 1.2 < (w["t"] + w["f"]) / 2 < t + .7]
        di(i == 0 or any(len(p) > 11 for p, _ in dice), f"{como}: (la palabra larga se dice)")
        di(not any((np.abs(c(v, d[f"trepa{i}"], x) - [540, .67 * M.H]) < [len(p) * 15.5, 34]).all(1).any() for p, x in dice), f"{como}: y su línea no tacha el subtítulo, tampoco la palabra más larga ({max((p for p, _ in dice), key=len)})")
    r = Z.tramos(v)
    di(not r, f"{como}: y todo dentro de la zona" + "".join("\n" + Z.dice(q) for q in r))


class Red(M.Portal):
    """Una ventana con muchos huecos, que se abren uno detrás de otro."""

    def poligono(self, t):
        vuelta = np.linspace(0, 2 * np.pi, 40)
        o = [np.stack([x + r * k * np.cos(vuelta), y + r * k * np.sin(vuelta)], 1) for (x, y, r), a in self.nodos if (k := min(1, (t - a) / .1)) > .05]
        return np.vstack(o + [q[:1] for q in o[::-1]]) if o else np.zeros((3, 2)) - 99

    def medio(self, t):
        return super().medio(1e9)


def monta_red(A, coloca=True):
    """Siete caras alrededor de la suya, unidas por la línea, que se van llenando de una en una y se salen por arriba y por los lados."""
    g = guia.Guia(str(A), dura=N * len(CASOS) / M.FPS)
    g.persona([(1.12, .012)] * len(CASOS))
    s = lambda i, x: g.toma(i) + x
    nodos = [(108, 1016, 92), (140, 716, 104), (232, 398, 112), (540, 196, 108), (848, 398, 112), (940, 716, 104), (972, 1016, 92)]
    corro = [np.stack([x + (r + 5) * np.cos(np.linspace(0, 2 * np.pi, 40)), y + (r + 5) * np.sin(np.linspace(0, 2 * np.pi, 40))], 1) for x, y, r in nodos]
    g.raya(np.vstack(corro), s(1, .2), s(1, .6), "en:prota", con=.02, nuevo=True, detras=True, queda=(s(2, -.02), .004))
    for i, q in enumerate(((636, 52), (24, 176), (926, 176), (246, 800), (708, 800))):  # lo que opinan
        z = M.redondeado(*q, 130, 96, 28)
        g.pinta([z], s(1, 1.7 + .05 * i), .1, "en:prota", (s(2, -.02), .004), tapa=z)
    red = Red("red", "prota", "hondo", (0, 0, M.W, M.H), [("entrar", s(4, 9), .5)], abre=(s(1, .8), s(1, .9)), cierra=(s(2, -.02), s(2, -.01)), detras=True)
    red.nodos = [(q, s(1, .8 + .1 * i)) for i, q in enumerate(nodos)]
    g.por.append(red)
    return g.video("prota", sitios={"prota": (0, 0), "hondo": (0, 1)}, sub_y=.67, coloca=coloca), red


def prueba_red(A, como):
    v, p = monta_red(A)
    t = [N / M.FPS + x for x in (.95, 1.25, 2.4)]
    a = [v.pegado(p, x) for x in t]
    di(max(np.abs(M.aplica(q, np.array([[108, 1016], [848, 398]])) - M.aplica(a[-1], np.array([[108, 1016], [848, 398]]))).max() for q in a) < 3, f"{como}: una red que se llena de una en una: cada cara sale en su círculo desde el principio")
    x0, y0, x1, y1 = volteada(v.esc["prota"].cabeza(t[-1]))
    k, r = np.meshgrid(np.linspace(0, 2 * np.pi, 24), np.linspace(.1, 1, 8))
    tapa = []
    for (x, y, R), _ in p.nodos:
        q = M.espejo(M.aplica(a[-1], np.stack([x + R * r * np.cos(k), y + R * r * np.sin(k)], -1).reshape(-1, 2)))
        tapa.append((np.hypot((q[:, 0] - (x0 + x1) / 2) / (x1 - x0) * 2, (q[:, 1] - (y0 + y1) / 2) / (y1 - y0) * 2) < 1).mean())
    di(max(tapa) < .25, f"{como}: y ninguna se queda detrás de su cabeza ({', '.join(f'{x:.0%}' for x in tapa)})")
    r = Z.tramos(v)
    di(not r, f"{como}: y todas dentro de la zona" + "".join("\n" + Z.dice(q) for q in r))


def orden_barras(pon, foto):
    """Cuatro barras de una en una, con su cifra encima y su nombre debajo: la más alta, mucho más que su cifra."""
    for i, (h, c, n) in enumerate(((160, "12", "ENE"), (260, "25", "FEB"), (420, "48", "MAR"), (640, "90", "ABR"))):
        pon(M.redondeado(90 + 235 * i, 1690 - h, 170, h, 8)), pon(letrero(n, 175 + 235 * i, 1712, 50)), pon(letrero(c, 175 + 235 * i, 1606 - h, 64))


def orden_ejes(pon, foto):
    """Un eje con sus números desde el 0 y, dentro, tres barras de una vez con su nombre debajo y una cifra encima."""
    pon(np.array([(160, 1080), (160, 1690), (890, 1690)], float))
    for i in range(4):
        pon(letrero(str(10 * i), 105, 1665 - 180 * i, 50))
    pon([T.marco(200 + 230 * i, 1690 - h, 150, h, 10) for i, h in enumerate((100, 170, 260))])
    for i, (h, c, n) in enumerate(((100, "5", "LUN"), (170, "9", "MAR"), (260, "15", "MIE"))):
        pon(letrero(n, 275 + 230 * i, 1714, 54)), pon(letrero(c, 275 + 230 * i, 1610 - h, 60))


def orden_grafica(pon, foto):
    """La gráfica del banco de dibujos, que no tiene raya debajo de las barras, con sus nombres."""
    pon(T.grafica(110, 1390, 860, 300))
    for i, n in enumerate(("ENE", "FEB", "MAR", "ABR")):
        pon(letrero(n, 184 + 215 * i, 1712, 50))


def orden_tabla(pon, foto):
    """Antes y después: dos columnas con su cabecera y sus dos rayas."""
    pon(np.array([(540, 1320), (540, 1700)], float)), pon(np.array([(100, 1425), (980, 1425)], float))
    for x, t, L in ((270, "ANTES", ("SI", "NO", "SI")), (810, "AHORA", ("NO", "SI", "SI"))):
        pon(letrero(t, x, 1330, 80))
        for i, q in enumerate(L):
            pon(letrero(q, x, 1440 + 86 * i, 56))


def orden_lista(pon, foto):
    """Cuatro renglones separados, cada uno con su punto delante."""
    for j, q in enumerate(("PEDIR AQUI", "PAGAR", "RECIBIRLO", "OPINAR")):
        pon(M.redondeado(530, 1102 + 130 * j, 60, 60, 30)), pon(letrero(q, 640, 1100 + 130 * j, 64, "izq"))


def orden_casillas(pon, foto):
    """Cuatro renglones con su casilla lejos, en una columna a la derecha."""
    for j, q in enumerate(("VUELO", "HOTEL", "CENA", "COCHE")):
        pon(letrero(q, 420, 1200 + 120 * j, 80, "izq")), pon(M.redondeado(860, 1196 + 120 * j, 88, 88, 10))


def orden_tiempo(pon, foto):
    """Una línea de tiempo de lado a lado, con sus marcas y sus años."""
    pon(T.curva([(-20, 1640), (540, 1642), (1100, 1640)]))
    for i in range(4):
        pon(M.redondeado(130 + 255 * i, 1620, 40, 40, 20)), pon(letrero(str(2021 + i), 150 + 255 * i, 1690, 50))


def orden_fotos(pon, foto):
    """Tres fotos en fila, con aire entre ellas y su nombre algo separado."""
    for i, n in enumerate(("ANA", "LUIS", "MARTA")):
        foto(60 + 330 * i, 1330, 300, 240), pon(letrero(n, 210 + 330 * i, 1630, 54))


def orden_pareja(pon, foto):
    """Dos fotos iguales, una al lado de la otra: ya son una fila."""
    for x in (70, 560):
        foto(x, 1390, 450, 270)


def orden_columnas(pon, foto):
    """Antes y después sin ninguna raya, con la cabecera más grande que los renglones."""
    for x, t, L in ((280, "ANTES", ("3 HORAS", "A MANO")), (800, "AHORA", ("10 MINUTOS", "CON IA"))):
        pon(letrero(t, x, 1385, 84))
        for i, q in enumerate(L):
            pon(letrero(q, x, 1500 + 86 * i, 56))


def orden_linea(pon, foto):
    """Las barras que dibuja la propia línea y luego recoge, con su nombre debajo y su cifra encima."""
    b = [(170, 128), (340, 206), (510, 330), (680, 420)]
    pon(T.une([(110, 1700)], *[[(x, 1700), (x, 1700 - h), (x + 120, 1700 - h), (x + 120, 1700)] for x, h in b], [(860, 1700)]), "linea")
    for (x, h), n, k in zip(b, ("ENE", "FEB", "MAR", "ABR"), "2589"):
        pon(letrero(n, x + 60, 1722, 46)), pon(letrero(k, x + 60, 1624 - h, 56))


def orden_chat(pon, foto):
    """Cuatro globos de un chat, y a su lado la línea que baja con un punto en cada uno."""
    y = [980 + 130 * i for i in range(4)]
    for k in y:
        foto(560, k, 420, 96)
    pon(T.une(*[[(525 + 12 * a, k + 48 + 12 * b) for a, b in ((0, -1), (1, 0), (0, 1), (-1, 0), (0, -1))] for k in y]))


def orden_teclas(pon, foto):
    """Una ventana con su marco, y dos teclas justo debajo: no es una gráfica con dos nombres."""
    foto(690, 420, 330, 250)
    for i in (0, 1):
        pon(M.redondeado(720 + 160 * i, 700, 110, 100, 20)), pon(letrero(str(i + 1), 775 + 160 * i, 715, 70))
    pon(letrero("MARCA", 1000, 1000, 70))


def orden_lados(pon, foto):
    """Dos fotos iguales, una a cada lado de él, con su nombre debajo y una bombilla encima de la segunda."""
    for x, n in ((14, "OPUS"), (744, "FABLE")):
        foto(x, 316, 322, 572), pon(letrero(n, x + 161, 914, 84))
    pon([T.anillo(905, 160, 70, 70, 1, 0, 3), np.array([(875, 245), (935, 245)]), np.array([(885, 275), (925, 275)])])


ORDENES = (orden_barras, orden_ejes, orden_grafica, orden_tabla, orden_lista), (orden_casillas, orden_tiempo, orden_fotos, orden_teclas), (orden_pareja, orden_columnas, orden_linea, orden_chat, orden_lados)


def letrero(s, x, y, alto, al="centro"):
    return list(T.escribe(s, x, y, alto, al)[0])


def monta_orden(A, L, coloca=True):
    g = guia.Guia(str(A), dura=N * len(CASOS) / M.FPS)
    g.persona([(1.12, .012)] * len(CASOS))
    d = {}
    for i, f in enumerate(L):
        q, fin = d.setdefault(f, []), N * (i + 1) / M.FPS

        def pon(ps, esp="en:prota"):
            if esp == "linea":
                q.append(g.raya(ps, g.toma(i) + .2, g.toma(i) + .6, "en:prota", nuevo=True, hasta=fin - .1, recoge=.02))
                return
            g.pinta(ps if isinstance(ps, list) else [ps], g.toma(i) + .3 + .03 * len(q), .1, esp, (fin, .004))
            q.append(g.S[-1])

        def foto(x, y, w, h):
            n = f"foto{i}{len(q)}"
            q.append(g.portal(n, "prota", "negro", (x, y, w, h), [("entrar", fin + 99, .5)], abre=(g.toma(i) + .3, g.toma(i) + .4), cierra=(fin - .02, fin - .01)))
            pon(M.redondeado(x, y, w, h, 24), f"fuera:{n}")
        f(pon, foto)
    return g.video("prota", sitios={"prota": (0, 0), "hondo": (0, 1)}, sub_y=.67, coloca=coloca), d


def prueba_orden(A, como):
    """Lo que el guion pone en orden sigue en orden: se mueve y encoge todo a la vez, y cabe."""
    for L in ORDENES:
        (v, d), (w, e) = monta_orden(A, L), monta_orden(A, L, coloca=False)
        for i, f in enumerate(L):
            t, k = N * i / M.FPS + 2.4, []
            for a, b in zip(e[f], d[f]):
                if isinstance(a, M.Portal):
                    k.append(v.pegado(b, t) @ np.linalg.inv(w.pegado(a, t)))
                elif isinstance(a, M.Fig):
                    p, q = caja(w, a, t), caja(v, b, t)
                    if RE.ESPEJO:
                        p, q = volteada(p), volteada(q)
                    k.append(M.afin((q[2] - q[0]) / (p[2] - p[0]), q[0] - p[0] * (q[2] - q[0]) / (p[2] - p[0]), q[1] - p[1] * (q[2] - q[0]) / (p[2] - p[0])))
                else:
                    p, q = (np.vstack([M.aplica(u.tr(x.esp, t, x), y) for y in x.puntos(t)]) for u, x in ((w, a), (v, b)))
                    x = np.linalg.lstsq(np.c_[p.ravel(), np.tile([1, 0], len(p)), np.tile([0, 1], len(p))], q.ravel(), rcond=None)[0]
                    k.append(M.afin(*x))
            z = np.array([[60, 300, 1], [1020, 300, 1], [540, 1700, 1]]).T
            lejos = max(np.abs((x - k[0])[:2] @ z).max() for x in (k[:2] if f is orden_teclas else k))  # de las teclas, solo la ventana y su marco
            di(lejos < 6, f"{como}: {f.__doc__.split(':')[0].split('.')[0].lower()}: va todo a la vez (se separa {lejos:.0f} px)")
            m = [q for q in Z.tramos(v) if N * i / M.FPS <= q[0] < N * (i + 1) / M.FPS]
            di(not m, f"{como}: y dentro de la zona" + "".join("\n" + Z.dice(q) for q in m))


def monta_vecinos(A, coloca=True):
    """Una línea que va de una cosa a otra no las hace una sola."""
    g = guia.Guia(str(A), dura=N * len(CASOS) / M.FPS)
    g.persona([(1.12, .012), (1.5, .012), *[(1.12, .012)] * 3])
    s, fin, esp = lambda i, d: g.toma(i) + d, lambda i: (g.toma(i), .004), "en:prota"
    # una factura abajo. La línea sale de ella, sube por el borde y rodea la moneda de un monigote que está arriba, con su nombre
    d = {"factura": g.portal("factura", "prota", "negro", (90, 1376, 900, 286), [("entrar", s(4, 9), .5)], abre=(s(0, .2), s(0, .4)), cierra=(s(1, -.03), s(1, -.02)))}
    g.raya(T.marco(90, 1376, 900, 286, 28, 1, 5, "abajo-izq", 91, 2.2), s(0, .2), s(0, .5), esp, queda=fin(1), g=9)
    g.pinta(letrero("500 VIDEOS", 122, 1484, 50, "izq"), s(0, .5), .2, esp, fin(1))
    g.pinta(letrero("POR 10", 122, 1572, 60, "izq"), s(0, .8), .2, esp, fin(1))
    moneda = T.anillo(906, 496, 78, 78, 1.1, 0, 93, 1.6, .02)
    g.raya(T.une(T.curva([(118, 1684), (500, 1692), (900, 1688), (1020, 1600), (1038, 1300), (1030, 900), (1016, 640), (982, 500)]), moneda), s(0, .8), s(0, 1.3), esp)
    g.pinta([moneda], s(0, 1.3), .01, esp, fin(1), 9)
    g.pinta(letrero("10", 906, 471, 50), s(0, 1.2), .1, esp, fin(1))
    g.raya(T.une(T.flecha((906, 590), (906, 660), .1, 28, 94), T.monigote(906, 1010, 316, .55, 95)), s(0, 1.5), s(0, 1.9), esp, queda=fin(1), g=9)
    d["editor"] = len(g.S)
    g.pinta(letrero("EDITOR", 906, 1046, 46), s(0, 1.7), .1, esp, fin(1))
    # un titular enorme por detrás de la cabeza; la línea lo subraya y se va a dibujar una señal a su lado
    d["titular"] = len(g.S)
    g.titular([("FABLE", 46, 290)], s(1, .1), quita=fin(2), esp=esp, detras=True)
    g.raya(T.subrayado(110, 362, 860, True, 14), s(1, .3), s(1, .8), esp, detras=True, g=10)
    g.raya(T.une([(178, 380), (326, 706), (34, 706), (168, 382)]), s(1, 1.2), s(1, 1.6), esp, detras=True, g=12, queda=fin(2))
    g.titular([("SI OPUS", 1396, 160)], s(1, .9), quita=fin(2), esp=esp)
    g.titular([("DA ERRORES", 1596, 116)], s(1, 1.3), quita=fin(2), esp=esp)
    d["titular"] = g.S[d["titular"]]
    # cuatro mensajes al borde y la línea que los une: por fuera de lo que enseña Reels (no va con ellos ni da aviso) y, en la toma siguiente, a la vista (va con ellos)
    for i, x in ((2, 0), (3, 44)):
        d[f"hilo{i}"] = g.raya(T.curva([(x + 14, 346), (x - 14, 560), (x + 14, 780), (x - 10, 1000)]), s(i, .1), s(i, 1.2), esp, nuevo=True, hasta=fin(i + 1)[0] - .02, recoge=.01)
        for k in range(4):
            d[f"mensaje{i}{k}"] = g.portal(f"mensaje{i}{k}", "prota", "negro", (x + 44, 380 + 160 * k, 230, 110), [("entrar", s(4, 9), .5)], abre=(s(i, .3 + .2 * k), s(i, .5 + .2 * k)), cierra=(s(i + 1, -.03), s(i + 1, -.02)))
    return g.video("prota", sitios={"prota": (0, 0), "hondo": (0, 1)}, sub_y=.67, coloca=coloca), d


def prueba_vecinos(A, como):
    v, d = monta_vecinos(A)
    r = Z.tramos(v)
    di(not r, f"{como}: lo que une una línea que pasa, dentro" + "".join("\n" + Z.dice(q) for q in r))
    q = M.espejo(M.aplica(v.pegado(d["factura"], 2.5), v.hueco(d["factura"], 2.5)))
    b, F = (*q.min(0), *q.max(0)), volteada(v.esc["prota"].cara(2.5))
    di(b[2] - b[0] > 790 and pisa(b, F) + pisa(F, b) < .02 and not any({"por:factura", f"sue:{d['editor']}"} <= {*q[2].split()} for q in v.encajado), f"{como}: una factura no se va con el monigote al que llega su línea: ni encoge ({b[2] - b[0]:.0f} px) ni se le sube a la cara")
    w, e = monta_vecinos(A, coloca=False)
    p, q = caja(w, e["titular"], 5.4), caja(v, d["titular"], 5.4)
    di((q[2] - q[0]) / (p[2] - p[0]) > .8, f"{como}: un titular no encoge porque su raya pase por detrás de la cabeza (×{(q[2] - q[0]) / (p[2] - p[0]):.2f})")
    x = lambda v, d, i: (caja(v, d[f"hilo{i}"], i * N / M.FPS + 2)[0], M.espejo(M.aplica(v.pegado(d[f"mensaje{i}0"], i * N / M.FPS + 2), v.hueco(d[f"mensaje{i}0"], i * N / M.FPS + 2)))[:, 0].min())
    (a, b), (a0, b0) = x(v, d, 2), x(w, e, 2)
    di(abs(a - a0) < 1 and abs(b - b0) > 5, f"{como}: la línea que va por fuera de lo que enseña Reels no se va con lo que une ({a - a0:.0f} px; los mensajes, {b - b0:.0f})")
    (a, b), (a0, b0) = x(v, d, 3), x(w, e, 3)
    di(abs((a - a0) - (b - b0)) < 2, f"{como}: la que sí se ve, con ellos ({a - a0:.0f} y {b - b0:.0f} px)")


def prueba_franja(A, como):
    v, w = monta_franja(A), monta_franja(A, False)
    t = lambda i: (i * N + 45) / M.FPS
    b = lambda x, k, t: (*(q := M.aplica(x.pegado(x.por[k], t), x.hueco(x.por[k], t))).min(0), *q.max(0))
    f, f0, a, a0 = b(v, 0, t(0)), b(w, 0, t(0)), b(v, 1, t(2)), b(w, 1, t(2))
    di(f0[3] > Z.ABAJO + 100 and f[3] <= Z.ABAJO + 20 and f[2] - f[0] < 990, f"{como}: una franja de lado a lado no es la pantalla entera: sube a la zona (de {f0[3]:.0f} a {f[3]:.0f})")
    di(np.allclose(a, a0, atol=1) and not Z.tramos(v), f"{como}: una ventana que asoma por un lado se queda donde la puso el guion, y no para la exportación")


def prueba_perfil():
    """El perfil de una red: cabecera lisa con el nombre y, desde media pantalla, fotos de lado a lado. Se baja sin encogerla, y por donde se queda corta no salen ni rayas ni el nombre boca abajo."""
    im = np.full((M.H, M.W, 3), 16, np.uint8)
    im[100:160, 60:380] = 240  # el nombre
    im[740:] = np.random.default_rng(1).integers(0, 255, (M.H - 740, M.W, 3), np.uint8)
    e, o = M.con_orla(im), M.ORLA
    di((e[:o, o:-o] == 16).all() and (e[o:o + 640, :o] == 16).all(), "encima de una cabecera sigue su fondo, no ella del revés")
    di((e[o + 840:o + 1900, :o] == im[840:1900, 1:o + 1][:, ::-1]).all(), "al lado de una foto sigue la foto reflejada, no su última fila estirada")
    B = np.array([[60, 100, 380, 160], [500, 320, 860, 380], [790, 500, 950, 545.0]])
    L = np.array([[Z.ARRIBA, Z.ABAJO, Z.IZQ, Z.DER, Z.BOTONES, Z.DER_B]] * 3, float)
    s, dx, dy, sale = PA.mejor(B, L, B, (1244, 1328), 60)
    di(s == 1 and abs(dx) < 1 and 100 + dy >= Z.ARRIBA - 1 and sale < .5, f"con fotos de lado a lado se baja y no se encoge (×{s:.2f}, {dy:+.0f})")


def prueba_raro(A, como):
    v = monta_raro(A)
    r = Z.tramos(v)
    di(not r, f"{como}: lo de la revisión, dentro de la zona y sin tapar" + "".join("\n" + Z.dice(q) for q in r))
    w = monta_raro(A, False)
    n = len({(q[2], q[3]) for q in Z.tramos(w)})
    di(n >= (4 if RE.ESPEJO else 6), f"{como}: y sin colocar, {n} cosas mal")  # con espejo, lo que iba bajo los botones ya cae al otro lado
    P, Q = v.esc["prota"], w.esc["prota"]
    baja = np.array([P.lleva(0, n)[1, 2] - Q.lleva(0, n)[1, 2] for n in range(N)])
    di(baja[20] > 30 and np.abs(np.diff(baja)).max() < 2, f"{como}: en un travelling se aparta entero, sin temblar (baja {baja[20]:.0f}, salta {np.abs(np.diff(baja)).max():.0f} px)")
    g = next(s for s in v.sue if not s.letras())
    c, q = volteada(P.cara(2)), caja(v, g, 2)
    di(abs(q[1] - c[1] - .2 * (c[3] - c[1])) < 6, f"{como}: unas gafas que siguen a la cara no se mueven dos veces")
    D = P.aparte.get((1, 0), M.I3)
    falta = [(D @ Q.lleva(1, n))[1, 2] - P.lleva(1, n)[1, 2] for n in range(N)]
    di(D[1, 2] > 60 and max(falta) < 8, f"{como}: si el plano se aleja, al final sigue apartado (baja {D[1, 2]:.0f}, le faltan {max(falta):.0f} px)")
    v = monta_precios(A)
    r = Z.tramos(v)
    di(not r and "hondo" in v.enteras, f"{como}: dos precios distintos no son el mismo rótulo repetido" + "".join("\n" + Z.dice(q) for q in r))
    d = [np.abs(v.tr("en:hondo", t - .001) @ [200, 1000, 1] - v.tr("en:hondo", t + .001) @ [200, 1000, 1]).max() for t in (3.0, 3.6)]
    di(max(d) < 12, f"{como}: al irse la cámara de una pantalla encuadrada, nada salta ({max(d):.0f} px)")
    q = v.sangra(M.afin(.8), [(0, 900), (M.W, 900), (M.W, M.H), (0, M.H)])  # un velo que es una función da una lista
    di(q[:, 0].max() >= M.W and q[:, 1].max() >= M.H, f"{como}: un velo dado como una lista de puntos llega hasta el borde")


def monta_calcado(A, coloca=True):
    """Lo que va pegado a otra cosa: la pantalla de un portátil del plano, el perfil de la persona y la línea que sale de un globo."""
    g = guia.Guia(str(A), dura=N * len(CASOS) / M.FPS)
    P = g.persona([(1.12, .012), (1.25, .012), *[(1.12, .012)] * 3])
    s, d = lambda i, d: g.toma(i) + d, {}
    tapa = np.array([(772, 1358), (1070, 1259), (1070, 1680), (650, 1878), (772, 1358)], float)
    d["lap"] = g.portal("lap", "prota", "negro", (650, 1259, 420, 619), [("entrar", s(4, 9), .5)], lambda p: tapa[:-1], abre=(s(0, .3), s(0, .4)), cierra=(s(1, -.03), s(1, -.02)))
    d["borde"] = g.raya(tapa, s(0, .2), s(0, .4), "fuera:lap", nuevo=True, hasta=s(1, -.02), recoge=.01)
    perfil = T.contorno(np.asarray(P.mate(1, 20)), P.lleva(1, 20) @ np.diag([3.2, 3.2, 1]), 25, .66)
    perfil = perfil[perfil[:, 0] <= M.W]  # por un lado se sale del vídeo y por el otro acaba justo en el borde
    d["perfil"] = g.raya(perfil, s(1, .2), s(1, .6), "en:prota", nuevo=True, hasta=s(2, -.02), recoge=.01)
    g.titular([("OPUS", 60, 150), ("GRANDE", 240, 150)], s(2, .1), quita=(s(3, 0), .004), esp="en:prota")  # él baja para hacerle sitio
    d["globo"] = g.portal("globo", "prota", "negro", (190, 1384, 700, 240), [("entrar", s(4, 9), .5)], abre=(s(2, .2), s(2, .3)), cierra=(s(3, -.03), s(3, -.02)))
    d["marco"] = len(g.S)
    g.pinta([M.redondeado(190, 1384, 700, 240, 26)], s(2, .2), .1, "fuera:globo", (s(3, 0), .004))
    d["marco"] = g.S[d["marco"]]
    d["sale"] = g.raya(T.curva([(830, 1382), (760, 1382), (540, 1380), (96, 1360), (76, 1230), (74, 760), (74, 440)]), s(2, .5), s(2, 1), "en:prota", nuevo=True, hasta=s(3, -.02), recoge=.01)
    return g.video("prota", sitios={"prota": (0, 0), "hondo": (0, 1)}, sub_y=.67, coloca=coloca), d


def prueba_calcado(A, como):
    (v, d), (w, e) = monta_calcado(A), monta_calcado(A, False)
    t = lambda i: (N * i + 60) / M.FPS
    hueco = lambda v, p, t: M.aplica(v.pegado(p, t), v.hueco(p, t))
    linea = lambda v, F, t: v.lin.fig(v.lin.f.index(F), t)
    lejos = max(np.abs(hueco(v, d["lap"], t(0)) - hueco(w, e["lap"], t(0))).max(), np.abs(linea(v, d["borde"], t(0)) - linea(w, e["borde"], t(0))).max())
    di(lejos < 2, f"{como}: la pantalla de un portátil del plano se queda en el portátil, con su borde ({lejos:.0f} px)")
    di(not [q for q in Z.tramos(v) if q[3] == "lap"], f"{como}: y `segura` no avisa de ella: va con su plano")
    lejos = np.abs(linea(v, d["perfil"], t(1)) - linea(w, e["perfil"], t(1))).max()
    di(lejos < 2, f"{como}: el perfil de la persona sigue en su perfil ({lejos:.0f} px)")
    p, p0 = linea(v, d["sale"], t(2)), linea(w, e["sale"], t(2))
    q, q0 = (np.vstack([M.aplica(u.tr(x.esp, t(2), x), y) for y in x.puntos(t(2))]) for u, x in ((v, d["marco"]), (w, e["marco"])))
    junto = lambda p, q: np.hypot(*(p[:, None] - q[None]).transpose(2, 0, 1)).min(1)
    k, salto = junto(p0, q0) < 20, np.hypot(*np.diff(p, axis=0).T).max() / np.hypot(*np.diff(p0, axis=0).T).max()
    di(np.abs(p - p0).max() > 40 and junto(p[k], q).max() < 24, f"{como}: la línea que sale de un globo y rodea a la persona baja con ella ({np.abs(p - p0).max():.0f} px) y no se mete en él (a {junto(p[k], q).max():.0f} px de su borde)")
    di(salto < 3, f"{como}: y sigue siendo una línea seguida (×{salto:.1f})")


def monta_parada(A, caso, coloca=True):
    """Una pantalla sin la persona, y la cámara que se va de ella a los tres segundos."""
    g = guia.Guia(str(A), dura=N * len(CASOS) / M.FPS)
    g.persona([(1.12, .012)] * len(CASOS))
    if caso == "tarde":  # el rótulo se acaba de escribir y la cámara ya sale
        g.pinta(letrero("OTRO", 880, 1090, 90), 2.72, .1, "en:hondo", (3.5, .1))
    elif caso == "lado":
        g.pinta([M.redondeado(36, 700, 300, 533, 24)], .4, .2, "en:hondo", (3.5, .1))
    elif caso == "pasa":
        g.raya([(300, 600), (700, 560), (1062, 620), (900, 900), (600, 940)], .4, 1.4, "en:hondo", nuevo=True, hasta=1.44, recoge=.02)
    elif caso == "dentro":  # él en una ventana, con el subtítulo dentro, y un dibujo alto que obliga a encogerlo todo
        g.portal("mesa", "hondo", "prota", (270, 246, 540, 960), [("entrar", 9, .5)], abre=(.05, .1))
        g.raya([(37, 1400), (120, 1500), (900, 1500), (1001, 1300), (1001, 80), (840, 57)], .4, 1, "en:hondo", nuevo=True, hasta=3.5, recoge=.02)
    elif caso == "debajo":  # la misma, con texto arriba y abajo que obliga a encoger tanto que el subtítulo queda limpio por debajo de la ventana
        g.portal("cen", "hondo", "prota", (300, 480, 480, 853), [("entrar", 9, .5)], abre=(.05, .1))
        for y in (40, 1790):
            g.pinta(letrero("OTRO", 380, y, 90), .4, .2, "en:hondo", (3.5, .1))
    else:
        g.pinta([M.redondeado(350, 1716, 150, 120, 20)], .4, .2, "en:hondo", (3.5, .1))
    g.pasos.append(M.Paso("sube", "hondo", "prota", 3.0, .6))
    return g.video("hondo", sitios={"prota": (0, -1), "hondo": (0, 0)}, sub_y=.607 if caso == "dentro" else .67, coloca=coloca)


def prueba_parada(A, como):
    for caso, avisa, que in (("tarde", True, "un rótulo que se acaba de escribir bajo los botones cuando la cámara sale"), ("nombre", True, "un dibujo debajo del nombre de la cuenta"), ("lado", False, "un dibujo que Reels cortaría por el lado")):
        v, w = monta_parada(A, caso), monta_parada(A, caso, False)
        if avisa and not (caso == "tarde" and RE.ESPEJO):  # con espejo, los botones le quedan al otro lado
            di(Z.tramos(w), f"{como}: {que}: sin colocar, `segura` avisa")
        b = caja(v, v.sue[0], 2.9)
        cabe = b[0] >= Z.VE_X[0] - 6 and b[2] <= Z.VE_X[1] + 6 and b[3] <= (Z.ABAJO + 32) and (caso != "tarde" or not Z.falla(*b))
        di(cabe and not Z.tramos(v), f"{como}: {que}: colocado, se ve (x {b[0]:.0f} a {b[2]:.0f}, y {b[1]:.0f} a {b[3]:.0f})")
    v = monta_parada(A, "pasa")
    di(not v.enteras, f"{como}: por una raya que pasa por el borde camino de otra cosa no se mueve la pantalla entera")
    v = monta_parada(A, "dentro")
    y0, y1 = (q := M.aplica(v.pegado(v.por[0], 2), v.hueco(v.por[0], 2))[:, 1]).min(), q.max()
    di(v.enteras and y0 < .607 * M.H - 42 and y1 > .607 * M.H + 30, f"{como}: si la pantalla encoge, el subtítulo que va dentro de una ventana sigue dentro, sin su borde encima (acaba {y1 - .607 * M.H:.0f} px más abajo)")
    v = monta_parada(A, "debajo")
    y = [k - .67 * M.H for q in [M.aplica(v.pegado(v.por[0], 2), v.hueco(v.por[0], 2))[:, 1]] for k in (q.min(), q.max())]
    di(v.enteras and min(map(abs, y)) >= 34, f"{como}: si la pantalla encoge mucho, el borde de la ventana tampoco le cae encima al subtítulo (acaba a {y[1]:.0f} px)")
    for coloca in (False, True):
        g = guia.Guia(str(A), dura=N * len(CASOS) / M.FPS)
        g.persona([(1.12, .012)] * len(CASOS))
        g.pinta(letrero("OTRO", 880, 1090, 90), 2.72, .1, "en:prota", (3.5, .1))
        g.pasos.append(M.Paso("sube", "prota", "hondo", 3.0, .6))
        v = g.video("prota", sitios={"prota": (0, 0), "hondo": (0, -1)}, sub_y=.67, coloca=coloca)
        if coloca or not RE.ESPEJO:
            di(bool(Z.tramos(v)) != coloca, f"{como}: encima de él, un rótulo que se acaba de escribir bajo los botones cuando la cámara sale: " + ("colocado, se ve" if coloca else "sin colocar, `segura` avisa"))


def prueba_matricula(A, como):
    """Lo de abajo de un dibujo grande que lo rodea a él (la matrícula de su coche) puede caer debajo del nombre: `segura` no para la exportación por eso."""
    g = guia.Guia(str(A), dura=N * len(CASOS) / M.FPS)
    g.persona([(1.12, .012)] * len(CASOS))
    g.pinta([M.redondeado(60, 560, 960, 1110, 90)], .4, .3, "en:prota", (3.5, .1))
    g.pinta([M.redondeado(400, 1684, 280, 60, 12)], .8, .2, "en:prota", (3.5, .1))
    v = g.video("prota", sitios={"prota": (0, 0)}, sub_y=.67, coloca=False)
    di(not Z.tramos(v), f"{como}: la matrícula de un coche que lo rodea no es un aviso")


def letras(s):
    return s.letras()


def en_la_cabeza(v, t):
    """Dónde está, respecto a su cabeza, lo que lleva puesto."""
    s = next(s for s in v.sue if not letras(s) and s.tramo(t)[1] > .95)
    g, c = caja(v, s, t), volteada(v.esc["prota"].cabeza(t))
    return np.array([g[0] + g[2] - c[0] - c[2], g[1] + g[3] - 2 * c[1]]) / 2


def prueba_otro(A, como):
    v, _ = monta_otro(A)
    r = Z.tramos(v)
    di(not r, f"{como}: los fallos de antes, dentro de la zona" + "".join("\n" + Z.dice(q) for q in r))
    P = v.esc["prota"]
    t = 75 / M.FPS
    lejos = np.hypot(*(en_la_cabeza(v, t) - en_la_cabeza(monta_otro(A, False)[0], t)))
    di(lejos < 45, f"{como}: lo que lleva puesto en la cabeza va con ella ({lejos:.0f} px)")
    t = (N + 75) / M.FPS
    letra = next(M.espejo(np.vstack([M.aplica(v.tr(s.esp, t, s), p) for p in s.puntos(t)])) for s in v.sue if letras(s) and s.tramo(t)[1] > .95 and s.tramo(t)[0] < .05)
    q = M.espejo(M.aplica(v.pegado(v.por[0], t), v.hueco(v.por[0], t)))
    dentro = ((letra > q.min(0) - 10) & (letra < q.max(0) + 10)).all(1).mean()
    di(dentro == 0, f"{como}: el marco de una foto no pisa el titular de al lado ({dentro:.0%})")
    t = (2 * N + 75) / M.FPS
    baja = P.cara(t)[3] - (.67 * M.H - 52)
    di(-250 < baja < 20, f"{como}: él baja, y la barbilla no llega al subtítulo ({baja:+.0f} px)")


def caja(v, s, t):
    if isinstance(s, M.Fig):
        q = M.espejo(v.lin.fig(v.lin.f.index(s), t))
        return (*q.min(0), *q.max(0))
    m = v.tr(s.esp, t, s) @ (s.mov(t) if s.mov else M.I3)
    q = M.espejo(np.vstack([M.aplica(m, p) for p in s.puntos(t)]))
    return (*q.min(0), *q.max(0))


def pisa(a, b):
    """Qué parte de `a` cae dentro de `b`."""
    w, h = min(a[2], b[2]) - max(a[0], b[0]), min(a[3], b[3]) - max(a[1], b[1])
    return max(0, w) * max(0, h) / max(1, (a[2] - a[0]) * (a[3] - a[1]))


def volteada(b):
    return (M.W - b[2], b[1], M.W - b[0], b[3]) if RE.ESPEJO else tuple(b)


def prueba(A, como):
    v, _ = monta(A, coloca=False)
    sale = {int(q[0] * M.FPS // N) for q in Z.tramos(v)}
    di(sale == {0, 1, 2, 3}, f"{como}: sin colocar se sale todo menos lo que estaba bien ({', '.join(CASOS[i] for i in sorted(sale))})")
    v, _ = monta(A)
    r = Z.tramos(v)
    di(not r, f"{como}: colocado por el motor, nada fuera de la zona" + "".join("\n" + Z.dice(q) for q in r))
    P, sub = v.esc["prota"], (0, .67 * M.H - 40, M.W, .67 * M.H + 40)
    for i, nombre in enumerate(CASOS):
        t = (N * i + 60) / M.FPS
        cara, cabeza = volteada(P.cara(t)), volteada(P.cabeza(t))
        cosas = [(caja(v, s, t), s.detras) for s in v.sue if letras(s) and s.tramo(t)[1] > .95 and s.tramo(t)[0] < .05]
        cosas += [((*q.min(0), *q.max(0)), False) for p in v.por if p.se_ve(t) for q in [M.espejo(M.aplica(v.pegado(p, t), v.hueco(p, t)))]]
        if not cosas:
            di(False, f"{como}: {nombre}, no se ve nada")
            continue
        if nombre == "chat a pantalla llena":  # lo tapa todo porque así lo quiere el guion
            continue
        peor = max(max(pisa(b, cabeza if detras else cara), pisa(cara, b)) for b, detras in cosas)
        letra = max(pisa(b, sub) for b, _ in cosas)
        di(peor < .12 and letra < .05, f"{como}: {nombre}, sin tapar la cara ni el subtítulo ({peor:.0%} y {letra:.0%})")
    di(v.sue[-1].sitio_ is None, f"{como}: lo que estaba bien, sin mover")
    di(min([q[3] for q in v.encajado], default=1) >= .7, f"{como}: nada encogido a menos del 70 % (" + ", ".join(f"{q[3]:.2f}" for q in v.encajado) + ")")


if __name__ == "__main__":
    antes = RE.ESPEJO, T.ESPEJO, RE.ZOOM
    with tempfile.TemporaryDirectory() as d:
        A = Path(d) / "inventado"
        inventa(A)
        prueba_perfil()
        for como, e, z in (("normal", False, 1), ("en espejo", True, 1), ("con zoom", False, 1.06), ("espejo y zoom", True, 1.06)):
            RE.ESPEJO = T.ESPEJO = e
            RE.ZOOM = z
            prueba(A, como)
            prueba_otro(A, como)
            if e or z == 1:
                prueba_raro(A, como)
                prueba_franja(A, como)
                prueba_dibujos(A, como)
                prueba_quietos(A, como)
                prueba_juntos(A, como)
                prueba_encima(A, como)
                prueba_grupos(A, como)
                prueba_coche(A, como)
                prueba_panel(A, como)
                prueba_escala(A, como)
                prueba_grafica(A, como)
                prueba_red(A, como)
                prueba_orden(A, como)
                prueba_puesto(A, como)
                prueba_vacios(A, como)
                prueba_planos(A, como)
                prueba_apoyos(A, como)
                prueba_vecinos(A, como)
                prueba_calcado(A, como)
                prueba_parada(A, como)
                prueba_matricula(A, como)
    RE.ESPEJO, T.ESPEJO, RE.ZOOM = antes
    print("ZONA: BIEN" if not mal else f"ZONA: {len(mal)} A MIRAR")
    sys.exit(bool(mal))
