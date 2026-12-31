"""La prueba de multiplicar un dibujado.

  ./boli prueba            sin ningún vídeo: con una voz inventada, que las pausas de cada versión cumplen sus reglas (tarda segundos)
  ./boli prueba VIDEO --numero 95   además, ese vídeo como se va a exportar: cada versión con su hook y su receta, en su sitio, con su zoom, y cuántos dibujos cambia
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import cv2
import numpy as np

import pausas as P
import recetas as RE
import varia as VA

mal = []


def di(bien, que):
    print(f"  {'bien ' if bien else 'MAL  '} {que}")
    if not bien:
        mal.append(que)


def inventa(A):
    """Seis tomas de voz inventada (ruido con su envolvente) con silencios de todos los largos."""
    r, x, tr, ws = np.random.default_rng(7), [], [], []
    for i, huecos in enumerate(([.20], [.10, .30], [.08, .18, .45], [.12, .16], [.05, .25, .20], [.40])):
        t0, y = sum(map(len, x)) / P.SR, [np.zeros(int((.05 + .03 * i) * P.SR))]
        for k, h in enumerate([*huecos, .07 + .02 * i]):
            n = int(.4 * P.SR)
            a = t0 + sum(map(len, y)) / P.SR
            y += [r.normal(0, .12, n) * np.minimum(1, np.minimum(np.arange(n), np.arange(n)[::-1]) / 480), np.zeros(int(h * P.SR))]
            ws.append(dict(t=round(a, 3), f=round(a + .4, 3), p=f"p{i}{k}"))
        y = np.concatenate(y)
        n = -(-len(y) // P.F)
        tr.append(dict(ini=2.0 + 5 * i, fin=2.0 + 5 * i + n / 30, n=n, t=sum(q["n"] for q in tr)))
        x.append(np.r_[y, np.zeros(n * P.F - len(y))])
    (A / "audio").mkdir(parents=True)
    P.guarda(np.concatenate(x) + r.normal(0, .0002, sum(map(len, x))), A / "audio/corte.wav")
    (A / "tramos.json").write_text(json.dumps(tr))
    (A / "palabras.json").write_text(json.dumps(ws))


def reglas(A):
    H, (tr, C) = P.plan(A), P.cuerpo(A)
    di(all(-P.MENOS <= d <= P.MAS for q in H for d in q["cambia"].values()), f"{len(H)} pausas, y ninguna cambia más de lo permitido")
    di(all(q["pausa"] + d * 1000 / 30 >= P.MINIMA * 1000 - 1 for q in H for d in q["cambia"].values() if d), f"ninguna baja de {P.MINIMA * 1000:.0f} ms")
    di(len(H) < 6 or len({tuple(q["cambia"][L] for q in H) for L in P.LETRAS}) == 5, "ninguna pareja de versiones tiene la misma lista (si el vídeo tiene seis pausas o más)")
    for L in P.LETRAS:
        R = P.Reloj(A, L, H)
        n = len(P.lee(A / f"pausas/{L}.wav")) / P.F
        t = np.arange(0, R.fin / 30, .01)
        w = np.array([R(x) for x in t])
        if n != R.fin or (np.diff(w) < -1e-9).any():
            di(False, f"{L}: la voz dura {n:.2f} fotogramas y la imagen {R.fin}, o el tiempo va hacia atrás")
    di(P.comprueba(A, lambda x: None), "voz, labios y subtítulos juntos en las cinco versiones")


def parejas():
    """Las dos versiones sin espejo no comparten ningún dibujo con dos posibles, y con la A tampoco."""
    class G:
        por_parejas = True
    peor, pocas = 0, 99
    for a in range(1, 6):
        num = {L: (a - 1 + i) % 5 + 1 for i, L in enumerate("ABCDE")}
        k = {}
        for L in "ABCDE":
            VA.LETRA, VA.N, RE.R["num"] = L, "ABCDE".index(L), num[L]
            g = G()
            g.alts, g.sueltas = {}, 0
            k[L] = [VA.alt(g, str(i)) for i in range(15)]
        VA.LETRA, VA.N, RE.R["num"] = "", 0, 0
        x, y = (k[L] for L in "ABCDE" if num[L] in (1, 3))
        peor = max(peor, sum(p == q for p, q in zip(x, y)))
        pocas = min(pocas, *(sum(k[L]) for L in "BCDE"))
    di(peor == 0, "las dos versiones sin espejo, con todos los dibujos distintos")
    di(pocas >= VA.MINIMO, f"con 15 momentos, {pocas} dibujos distintos de los de la A como mínimo")


def muro():
    """Un muro de vídeos volteado (lo que hace falta para que con espejo se lea del derecho) y girado: todos sus huecos, y en su sitio."""
    import motor as M
    y, x = np.mgrid[:768, :432]
    im = np.dstack([x * 255 // 431, y * 255 // 767, 255 * (x > y / 2)]).astype(np.uint8)
    hu = {(c, f): 0 for c in (-1, 0, 1) for f in (-1, 0, 1)}
    r = M.Rejilla([None], hu, 0)
    r.im = {h: M.Mips(im) for h in hu}
    a, b, c = (np.zeros((M.H, M.W, 3), np.uint8) for _ in range(3))
    r.pinta(a, M.I3, 0)
    r.pinta(b, np.array([[-1, 0, M.W], [0, 1, 0], [0, 0, 1.0]]), 0)
    di(a.any() and np.abs(a.astype(int) - b[:, ::-1]).mean() < 2, "un muro de vídeos volteado para el espejo, con todos sus huecos")
    s = np.sin(.1)
    r.pinta(c, M.afin(1, M.W / 2, M.H / 2) @ np.array([[.99, -s, 0], [s, .99, 0], [0, 0, 1]]) @ M.afin(1, -M.W / 2, -M.H / 2), 0)
    di(abs((c.max(2) > 40).mean() - (a.max(2) > 40).mean()) < .08, "un muro de vídeos girado, entero")


def ventanas():
    """Con espejo, una ventana puesta sobre una pantalla que se endereza cae donde su marco de «fuera:», enseña el mismo trozo y, al meterse la cámara, llena la pantalla. Y las
    letras de un papel partido en dos no se quedan del revés."""
    import guia
    import motor as M
    import trazo as T
    antes = RE.ESPEJO, T.ESPEJO
    RE.ESPEJO = T.ESPEJO = True
    try:
        caja = (150, 400, 270, 480)
        p = M.Portal("p", "webs", "yo", caja, [("entrar", 1, .5)], abre=(0, .01))
        v = M.Video(3, {"webs": M.Tira.__new__(M.Tira), "yo": M.Lisa()}, [p], [M.Fig(np.array([[0, 0], [9, 9.0]]), 0, .1)], empieza="webs")
        marco = M.aplica(v.tr("fuera:p", .5), p.poligono(.5))
        caen = lambda q: (*q.min(0), *q.max(0))
        di(np.allclose(caen(marco), caen(v.hueco(p, .5))), "con espejo, una ventana sobre una captura, dentro de su marco")
        medio = lambda q: (q.min(0) + q.max(0)) / 2
        di(np.allclose(np.linalg.inv(v.dentro_m(p, .5)) @ [*medio(v.hueco(p, .5)), 1], np.linalg.inv(p.dentro_m(.5)) @ [*medio(p.poligono(.5)), 1]), "y enseña el mismo trozo que sin él")
        di(np.allclose(v.cam(p, 1.499999) @ v.dentro_m(p, 1.499999), M.I3, atol=.05), "y al meterse la cámara en ella llena la pantalla")
        s = T.escribe("SUELDO", 500, 300, 60)[0]
        x = [q[:, 0] for q in s]
        a, b = min(q.min() for q in x), max(q.max() for q in x)
        arriba = guia.parte(s, [(0, 0), (1080, 0), (1080, 335), (0, 325)])
        q = T.endereza(arriba)
        di(np.allclose(sorted(2 * (a + b) / 2 - r[0, 0] for r in arriba), sorted(r[0, 0] for r in q)), "un papel partido en dos, con sus letras del derecho")
        giradas = T.Letras([np.column_stack([900 + q[:, 1], 600 - q[:, 0]]) for q in s])  # un rótulo de pie, girado a mano en el guion
        ve = [M.espejo(np.asarray(q)) for q in T.endereza(giradas)]
        di(np.allclose(np.ptp(np.array([q[0, 0] - g[0, 0] for q, g in zip(ve, giradas)])), 0), "y un rótulo girado a mano, también")
    finally:
        RE.ESPEJO, T.ESPEJO = antes


def cortes():
    """Un viaje que esta versión cambia por un fogonazo o por un golpe acaba antes. Lo dibujado que se iba con él se va con él: ni se queda encima de lo que viene, ni se va antes."""
    from types import SimpleNamespace

    import motor as M
    antes, peor = VA.N, []
    try:
        for VA.N in range(1, 5):
            v = [(2 * i + 2, 2 * i + 2.6) for i in range(6)]
            p = M.Portal("p", "hondo", "prota", (300, 480, 480, 853), [(("salir", "entrar")[i % 2], a, b - a) for i, (a, b) in enumerate(v)], abre=(0, .01))
            S = [M.Suelto([np.array([[0, 0], [9, 9.0]])], a - 1, .2, quita=(b + .02, .004)) for a, b in v]
            L = [M.Fig(np.array([[0, 0], [9, 9.0]]), a - 1, a - .5, borra=(b, .1)) for a, b in v]
            g = SimpleNamespace(hook=2, cuerpo=0, dt=0, fog=[], por=[p], pasos=[], dura=20, S=S, L=L)
            VA.transiciones(g, M)
            peor += [max(abs(s.quita[0] - b1 - .02), abs(F.borra[0] - b1)) for (_, _, b1), s, F in zip(p.mueve, S, L)]
    finally:
        VA.N = antes
    di(max(peor) < .001, f"al cambiar un viaje por un corte, lo de la pantalla que se deja se va con él ({len(peor)} viajes)")


def capturas():
    """La cabecera de un chat, escrita dentro de la captura, baja con todo lo demás hasta la zona; la pantalla de al lado no asoma, y sin nada que bajar no se toca."""
    import motor as M
    import pantalla as PA
    import segura as Z
    lee, dice = PA.lee, {80: [(200, 60, 520, 120, "Laura", .3), (200, 600, 700, 680, "¿Tienes esta?", 1), (90, 1780, 300, 1840, "Mensaje", 1)], 90: [(200, 600, 700, 680, "¿Tienes esta?", 1), (90, 1780, 300, 1840, "Mensaje", 1)]}
    PA.lee = lambda im: dice[int(im[0, 0, 0])]
    try:
        with tempfile.TemporaryDirectory() as d:
            for k in dice:
                cv2.imwrite(f"{d}/{k}.png", np.full((M.H, M.W, 3), k, np.uint8))
            pag = lambda *q: M.Video(2, {"webs": M.Interfaz([[(0, f"{d}/{k}.png")] for k in q], lambda t: 0.0, luz=1.0)}, [], [], empieza="webs")
            v = pag(80, 90)
            (_, _, A), = v.enteras["webs"]
            x0, y0, x1, y1 = dice[80][0][:4]
            y = M.aplica(A, np.array([[x0, y0], [x1, y1]], float))[:, 1]
            di(y[0] >= Z.ARRIBA - 14 and A[0, 0] >= .75, f"la cabecera de un chat baja hasta la zona (y {y[0]:.0f})")
            E, o = v.esc["webs"], np.zeros((M.H, M.W, 3), np.uint8)
            E.pinta(o, M.afin(1, 0, -300), 1)
            di((o == 80).all(), "y la pantalla de al lado no asoma")
            di("webs" not in pag(90).enteras, "un chat que ya cabe no se toca")
            v = M.Video(2, {"webs": M.Interfaz([[(0, f"{d}/{k}.png")] for k in (90, 80)], M.claves((0.8, 0), (1.0, 1)), luz=1.0)}, [], [], empieza="webs")
            q = v.enteras["webs"]
            di(len(q) == 2 and np.allclose(q[0][2], M.I3) and q[1][2][1, 1] < 1, "si la app baja de una página a otra, solo se encuadra la que lo necesita")
            v = M.Video(2, {"webs": M.Interfaz([[(0, f"{d}/{k}.png")] for k in (80, 90)], lambda t: .3, luz=1.0)}, [], [], empieza="webs")
            di("webs" in v.enteras, "parada entre dos páginas, también")
            v = M.Video(.4, {"webs": M.Interfaz([[(0, f"{d}/{k}.png")] for k in (80, 90)], lambda t: .3, luz=1.0)}, [], [], empieza="webs")
            di("webs" not in v.enteras, "pero una lista que pasa y frena tres décimas se queda como está")

            class Pintada:  # una pantalla que pinta el guion: ni captura ni vídeo
                def prepara(self, t):
                    self.f = t

                def pinta(self, dst, m, t):
                    assert self.f is not None
                    dst[:] = 80
            di("webs" in M.Video(2, {"webs": Pintada()}, [], [], empieza="webs").enteras, "y una pantalla que pinta el propio guion")
    finally:
        PA.lee = lee


def personas():
    """En una versión, con otra persona en el vídeo (una entrevista con sus propias tomas), una toma en la que no se ve ninguna cara y un corte a mitad de un viaje de cámara."""
    import guia
    import motor as M
    import prueba_zona as Q
    antes = VA.LETRA, VA.N
    VA.LETRA, VA.N = "B", 1
    try:
        with tempfile.TemporaryDirectory() as d:
            A = Path(d) / "inventado"
            Q.inventa(A)
            (A / "mate/03.txt").write_text("0 0 0 0\n0 0 0 0")
            g = guia.Guia(str(A), dura=Q.N * len(Q.CASOS) / M.FPS)
            P = g.persona([(1.3, .012)] * len(Q.CASOS))
            di(np.isfinite([P.enc[i][:4] for i in range(len(Q.CASOS))]).all(), "una toma en la que no se ve ninguna cara va centrada")
            suyo = [(1.3, .5, .4, .01), (1.2, .5, .4, .01)]
            otra = M.Persona([dict(ini=5.0, fin=6.8, n=54, t=30), dict(ini=10.0, fin=11.5, n=45, t=84)], A / "planos", A / "mate", list(suyo))
            c = g.toma(2)  # la cámara vuelve a él desde una ventana, y a mitad del viaje él cambia de toma
            g.portal("sale", "prota", "hondo", (300, 700, 480, 853), [("salir", c - .3, .6)], lambda p: M.redondeado(300, 700, 480, 853, 30), abre=(0, .01))
            for i in (1, 2):
                g.pinta(guia.T.escribe("UNO", 300, 500, 90)[0], g.toma(i) + .1, .1, "en:prota", quita=(g.toma(i + 1), .004))
            v = g.video("prota", escenas={"otra": otra}, sitios={"prota": (0, 0), "hondo": (0, 1)}, coloca=False)
            di([otra.enc[i] for i in (0, 1)] == suyo, "otra persona, con sus propias tomas, conserva su encuadre")
            di(any(abs(t - c) < 1e-6 for t, _ in v.leves["prota"]), "si la cámara vuelve a él y a mitad del viaje cambia de toma, sus dibujos cambian con él")
            bien = []
            for VA.N in (1, 2, 3, 4):
                g = guia.Guia(str(A), dura=Q.N * len(Q.CASOS) / M.FPS)
                g.persona([(1.3, .012)] * len(Q.CASOS))
                for i in range(3):
                    g.pinta(guia.T.escribe("UNO", 300, 500, 90)[0], g.toma(i) + .1, .1, "en:prota", quita=(g.toma(i + 1), .004))
                g.pasos.append(M.Paso("baja", "prota", "hondo", c + .5, .6))
                v = g.video("prota", sitios={"prota": (0, 0), "hondo": (0, 1)}, coloca=False)
                t = (v.pasos[0].t0 + v.pasos[0].t1) / 2
                if v.paso(t) and np.abs(v.leve("prota", t) - M.I3).max() > .01:  # a esta versión le ha tocado conservar el paso
                    bien.append(all(np.allclose(m[:2, :2], np.eye(2)) for _, m in v.personas(t)))
            di(bien and all(bien), "al pasar de una escena a otra, su silueta va donde se pinta")
    finally:
        VA.LETRA, VA.N = antes


def video(guion, numero):
    import ajustes
    import recetas
    A = ajustes.VIDEOS / guion.stem
    if not P.al_dia(A):
        P.prepara(A, lambda x: None)
    reglas(A)
    o = """
import sys, json, montar, segura
v = montar.carga(sys.argv[1])
print("RES", json.dumps(dict(alts=v.g.alts, zoom={f"{n} {i}": e[0] for (n, i), e in v.encuadres.items()}, tomas=sum(len(p.solo) for p in {id(p): p for p in v.esc.values() if hasattr(p, "solo")}.values()), corta=[str(x) for x in segura.tramos(v)], cambios=[q for _, q in getattr(v.g, "cambios", [])])))
"""
    D = {}
    for L in P.LETRAS:
        h = P.LETRAS.index(L)
        suyo = guion if not h else guion.with_name(f"{guion.stem}-h{h + 1}.py")
        if h and h + 1 not in ajustes.preparados(guion.stem):
            continue
        r = subprocess.run([sys.executable, "-c", o, str(suyo)], env={**os.environ, "BOLI_VARIA": L, "BOLI_RECETA": json.dumps(recetas.de(ajustes.receta().receta_de(numero, h))), "PYTHONPATH": str(Path(__file__).parent)}, capture_output=True, text=True)
        q = next((json.loads(x[4:]) for x in r.stdout.splitlines() if x.startswith("RES ")), None)
        if q is None:
            di(False, f"{L}: el guion no se monta: {r.stderr[-300:]}")
            continue
        D[L] = q
        di(not q["corta"], f"{L}: zona segura" + (f": {q['corta'][:2]}" if q["corta"] else "") + f" · {len(q['zoom'])} tomas con zoom propio · {sum(x != 'igual' for x in q['cambios'])} transiciones cambiadas · {sum(map(bool, q['alts'].values()))} dibujos distintos")
    di(len({json.dumps(q["zoom"], sort_keys=True) for q in D.values()}) == len(D), "el zoom, distinto en las cinco")
    import varia
    for L, q in D.items():
        if x := varia.faltan(L, q["alts"]):
            print("  aviso", x)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as t:
        A = Path(t) / "inventado"
        inventa(A)
        P.prepara(A, lambda x: None)
        print("con una voz inventada:")
        reglas(A)
    parejas()
    ventanas()
    cortes()
    capturas()
    personas()
    muro()
    if len(sys.argv) > 1:
        if "--numero" not in sys.argv[2:-1]:
            raise SystemExit("con un vídeo hace falta su número, que es el que reparte las recetas: --numero 95")
        print(f"con {Path(sys.argv[1]).stem}:")
        video(Path(sys.argv[1]).resolve(), int(sys.argv[sys.argv.index("--numero") + 1]))
    print("BIEN" if not mal else f"A MIRAR: {len(mal)}")
    raise SystemExit(bool(mal))
