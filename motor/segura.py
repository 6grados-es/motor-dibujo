"""¿Se ve todo dentro de Instagram? Lo mira en el guion, sin montar nada: letras a mano, ventanas y la propia línea.

  ./boli segura VIDEO

El motor ya lo coloca dentro él solo (`encaja.py`, al montarse el vídeo). Esto dice qué ha movido y comprueba cómo ha quedado; si algo no cabe, `./boli saca` y `./boli exporta` no montan.

La zona sale de la interfaz real (`edicion/zona-segura/README.md`), en píxeles del vídeo de 1080×1920. Lo que hay que leer va entre
y 250 y 1670, con x de 60 a 1020 hasta y 880 y de 60 a 900 desde ahí (los botones). Reels solo enseña x de 52 a 1028, y el feed y de 112 a 1808.
Lo escrito dentro de una app lo mira `./boli pantallas` al pintarla. Lo de dentro de una foto o de un clip, `edicion/zona-segura/zona.py mide` sobre el vídeo montado: `./boli saca` lo pasa solo.
"""
import math
import sys

import cv2
import numpy as np

import motor as M
import recetas as RE
import trazo as T

ARRIBA, ABAJO, IZQ, DER, BOTONES, DER_B = 250, 1670, 60, 1020, 880, 900
VE_X, VE_Y = (52, 1028), (112, 1808)
MARCO = M.MARCO
ARRIBA_ANCHO, ABAJO_ANCHO, ABAJO_X = 870, 770, 487  # los titulares, por dentro de ese marco; el de abajo, centrado en lo que dejan libre los botones
LETRA = 28  # lo que mide de alto lo más pequeño que hay que leer: las mayúsculas del subtítulo son de 35
VA = 6  # píxeles por fotograma: con la cámara más deprisa no se lee, va de paso
ESQUINAS = np.array([[0.0, 0], [M.W, 0], [M.W, M.H], [0, M.H]])


def quieta(v, t):
    """La escena que se ve en `t` con la cámara parada, o None: hay un portal en marcha, un paso o el lienzo va de viaje. Un vaivén lento no es un viaje."""
    cur, act = v.vista(t)
    if act or v.paso(t):
        return None
    E = v.esc[cur]
    if isinstance(E, M.Lienzo):
        a = M.aplica(E.cam(t + 1 / M.FPS) @ np.linalg.inv(E.cam(t)), ESQUINAS)
        if np.abs(a - ESQUINAS).max() > VA:
            return None
    return cur


def falla(x0, y0, x1, y1, tol=8):
    """Por dónde se sale una caja que hay que leer."""
    o = []
    if y0 < ARRIBA - tol:
        o.append(f"arriba (y {y0:.0f}, mínimo {ARRIBA})")
    if y1 > ABAJO + tol:
        o.append(f"abajo (y {y1:.0f}, máximo {ABAJO})")
    if x0 < IZQ - tol:
        o.append(f"por la izquierda (x {x0:.0f}, mínimo {IZQ})")
    tope = DER_B if y1 > BOTONES and y1 > y0 else DER
    if x1 > tope + tol:
        o.append(f"{'bajo los botones' if tope == DER_B else 'por la derecha'} (x {x1:.0f}, máximo {tope})")
    return o


def llena(x0, y0, x1, y1):
    """¿Una ventana que es la pantalla entera? Una franja de lado a lado (un aviso, un cartel), no."""
    return x1 - x0 > 1040 and y1 - y0 > 700


def asoma(x0, y0, x1, y1):
    """¿Una ventana que asoma por un lado de la pantalla? Así la quería el guion."""
    return max(-x0, x1 - M.W) > .12 * (x1 - x0)


def en_perspectiva(p):
    """¿Es el contorno `p` el de algo que se ve de lado (la tapa de un portátil, un móvil en una mesa)? Cuatro esquinas y tres o más que no son rectas: está calcado de su plano. Un bocadillo con su pico tiene dos rectas."""
    p = np.asarray(p, np.float32).reshape(-1, 1, 2)
    q = cv2.approxPolyDP(p, .03 * cv2.arcLength(p, True), True)[:, 0].astype(float)
    if len(q) != 4 or cv2.contourArea(p) > .9 * np.prod(cv2.minAreaRect(p)[1]):  # un globo bajito de esquinas redondas, simplificado, también parece torcido, pero llena su caja
        return False
    d = np.roll(q, -1, 0) - q
    d /= np.maximum(1e-6, np.hypot(*d.T))[:, None]
    return int((np.abs((d * np.roll(d, 1, 0)).sum(1)) > math.sin(math.radians(12))).sum()) > 2


def tapa(v, n, t, b, detras=False):
    """Lo que tapa un texto que está en la caja `b` del vídeo, sobre la persona de la escena `n`: «del subtítulo», «de la cara» o nada. Por detrás de ella no tapa."""
    P = v.esc[n]
    if detras or not isinstance(P, M.Persona):
        return ""
    corte = lambda q: max(0, min(b[2], q[2]) - max(b[0], q[0])) * max(0, min(b[3], q[3]) - max(b[1], q[1]))
    area = lambda q: max(1, (q[2] - q[0]) * (q[3] - q[1]))
    y = (v.sub_y(t) if callable(v.sub_y) else v.sub_y) * M.H
    p = next((p["p"] for p in v.pal if p["t"] <= t < p["f"]), "") if v.pal else ""
    s = (M.W / 2 - 11 * len(p), y - 22, M.W / 2 + 11 * len(p), y + 22)
    if p and corte(s) > .25 * area(s):
        return "del subtítulo"
    c = P.cara(t)
    if c is None:
        return ""
    c = (M.W - c[2], c[1], M.W - c[0], c[3]) if RE.ESPEJO else c
    return "de la cara" if corte(c) > .2 * min(area(b), area(c)) else ""


def tapado(ps):
    """Qué parte de un dibujo queda debajo de la cabecera de Instagram o del nombre de la cuenta. Bajo los botones no cuenta: entre uno y otro se ve."""
    y = np.vstack([T.remuestrea(q, 12) if len(q) > 1 else q for q in ps])[:, 1]
    return float(max((y < ARRIBA).mean(), (y > ABAJO).mean()))


LEJOS = 500  # a más de esto de lo que se ve, un trazo que está fuera de la pantalla no es de ello


def a_la_vista(ps):
    """Los trazos que se ven y los que están con ellos. Si uno está lejos de todos y fuera de la pantalla, el guion lo tiene escondido hasta que sale (las letras que aún no han caído): no cuenta."""
    if len(ps) < 2:
        return ps
    b = np.array([(*p.min(0), *p.max(0)) for p in ps])
    ve = (b[:, 0] < M.W) & (b[:, 1] < M.H) & (b[:, 2] > 0) & (b[:, 3] > 0)
    while ve.any() and not ve.all():
        (x0, y0), (x1, y1) = b[ve, :2].min(0) - LEJOS, b[ve, 2:].max(0) + LEJOS
        q = ve | (b[:, 0] < x1) & (b[:, 1] < y1) & (b[:, 2] > x0) & (b[:, 3] > y0)
        if (q == ve).all():
            return [p for p, k in zip(ps, ve) if k]
        ve = q
    return ps


def mira(v, paso=3):
    """{(tipo, nombre, motivo, cuándo se escribe, caja, cómo): [segundos]} de lo que se sale. `cómo`: «» si cuenta, «de paso» si la cámara está de viaje y «a propósito» si el guion lo ha dejado `quieto`."""
    o = {}

    def apunta(t, *k):
        o.setdefault(k, []).append(t)
    for f in range(0, round(v.dura * M.FPS), paso):
        t = f / M.FPS
        cur, act = v.vista(t)
        if act or v.paso(t):  # a mitad de un viaje no se lee nada
            continue
        como = lambda q, va=quieta(v, t) is None: "a propósito" if getattr(q, "quieto", False) else "de paso" if va else ""
        for i, s in enumerate(v.sue):
            if getattr(s, "sangra", False):
                continue
            if not any(s.lee):  # un dibujo no se lee, pero si está casi entero debajo de algo no se ve
                u0, u1 = s.tramo(t)
                if u1 < .95 or u0 > .05 or s.recorte or s.detras or isinstance(v.esc[cur], M.Persona):  # sobre la persona, la matrícula de un coche es parte de él: lo suyo lo mira `encaja`
                    continue
                q = [M.espejo(M.aplica(v.tr(s.esp, t, s) @ s.mov(t) if s.mov else v.tr(s.esp, t, s), p)) for p in s.puntos(t) if len(p)]
                if not q:
                    continue
                (x0, y0), (x1, y1) = np.vstack(q).min(0), np.vstack(q).max(0)
                if 120 < max(x1 - x0, y1 - y0) < 700 and x0 > 0 and y0 > 0 and x1 < M.W and y1 < M.H and tapado(q) > .7:
                    apunta(t, "dibujo", i, "casi entero bajo la cabecera o el nombre de la cuenta", f"{s.a:.2f}", (round(x0), round(y0), round(x1), round(y1)), como(s))
                continue
            u0, u1 = s.tramo(t)
            if u1 < .95 or u0 > .05:
                continue
            m = v.tr(s.esp, t, s)
            q = a_la_vista([M.aplica(m @ s.mov(t) if s.mov else m, p) for p, k in zip(s.puntos(t), s.lee) if k and len(p)])
            t1 = t + 1 / M.FPS
            m = v.tr(s.esp, t1, s)
            z = a_la_vista([M.aplica(m @ s.mov(t1) if s.mov else m, p) for p, k in zip(s.puntos(t1), s.lee) if k and len(p)])
            if not q or not z:  # en este fotograma aún no pone nada
                continue
            q, z = M.espejo(np.vstack(q)), M.espejo(np.vstack(z))
            if max(np.abs(z.min(0) - q.min(0)).max(), np.abs(z.max(0) - q.max(0)).max()) > VA:  # va de paso (algo que cae en un embudo, un cartel que se va): cuenta cuando se para
                continue
            (x0, y0), (x1, y1) = q.min(0), q.max(0)
            ve = max(0, min(x1, M.W) - max(x0, 0)) * max(0, min(y1, M.H) - max(y0, 0)) / max(1, (x1 - x0) * (y1 - y0))
            if ve < (.15 if isinstance(v.esc[cur], M.Persona) else .75) or y1 - y0 < LETRA:  # fuera de cuadro (de un cartel que la cámara ya ha dejado atrás asoma un trozo), o decorado
                continue
            for r in falla(x0, y0, x1, y1):
                apunta(t, "letras", i, r.split(" (")[0], f"{s.a:.2f}", (round(x0), round(y0), round(x1), round(y1)), como(s))
            if (q := tapa(v, cur, t, (x0, y0, x1, y1), s.detras)):
                apunta(t, "letras", i, f"encima {q}", f"{s.a:.2f}", (round(x0), round(y0), round(x1), round(y1)), como(s))
        for p in v.por:
            if p.fuera != cur or not p.se_ve(t) or p.p(t) > .02 or p.escala(t) < .98:
                continue
            q = M.espejo(M.aplica(v.pegado(p, t), v.hueco(p, t)))
            if not len(q):
                continue
            (x0, y0), (x1, y1) = q.min(0), q.max(0)
            z = M.espejo(M.aplica(v.pegado(p, t + 1 / M.FPS), v.hueco(p, t + 1 / M.FPS)))
            if max(np.abs(z.min(0) - (x0, y0)).max(), np.abs(z.max(0) - (x1, y1)).max()) > VA:  # se está yendo sola (un globo que se escapa): cuenta cuando se para
                continue
            per = isinstance(v.esc[p.dentro], M.Persona)
            if llena(x0, y0, x1, y1):
                continue
            mia = "a propósito" if asoma(x0, y0, x1, y1) or en_perspectiva(q) else como(p)  # asoma por un lado porque ahí la quería el guion, o va calcada de algo del plano: se dice, pero no para
            c = tuple(round(k) for k in (x0, y0, x1, y1))
            cuerpo = q[q[:, 0] >= x1 - .4 * (x1 - x0), 1].max()  # hasta dónde baja por la derecha: el pico de un globo, a la izquierda, no se mete bajo los botones
            for si, motivo in ((x0 < VE_X[0] - 6 or x1 > VE_X[1] + 6, "cortada por el lado en Reels"), (not per and y0 < ARRIBA - 40, "arriba, bajo la cabecera"),
                               (not per and cuerpo > BOTONES + 40 and x1 > 911, "bajo los botones"), (not per and y1 > 1690, "bajo el nombre de la cuenta")):
                if si:
                    apunta(t, "ventana", p.n, motivo, "", c, mia)
        z = [p for p, *_ in v.lin.trozos(t) if len(p) > 1]
        if z:
            z = M.espejo(np.vstack(z))
            den = lambda k, r: ((z[:, k] >= r[0]) & (z[:, k] <= r[1])).mean()
            cua = ((z >= 0) & (z <= [M.W, M.H])).all(1).mean()
            sale = como(None) or ("de paso" if (z.min(0) < -8).any() or (z.max(0) > [M.W + 8, M.H + 8]).any() else "")  # se está yendo de la pantalla: va por el borde porque sale por él
            if cua > .5:
                if den(0, VE_X) < .5:
                    apunta(t, "línea", "", "va por fuera de lo que enseña Reels (x 52 a 1028)", "", None, sale)
                elif den(1, VE_Y) < .5:
                    apunta(t, "línea", "", "va por fuera de lo que enseña el feed (y 112 a 1808)", "", None, sale)
    return o


def suya(v, esp):
    """La escena en la que se ve algo dibujado en el espacio `esp`; None si va fijo en la pantalla."""
    lado, _, n = esp.partition(":")
    return v.pp[n].fuera if lado == "fuera" else v.pp[n].dentro if lado == "dentro" else n or None


def tramos(v, minimo=.35, paso=3, todo=False):
    """[(empieza, acaba, tipo, nombre, motivo, cuándo se escribe, caja)] de lo que se sale. Lo que dura menos de `minimo` no cuenta; una letra ya escrita, desde 0,2 s: un remate corto también se lee.
    `todo`: también lo que no cuenta (de paso, con la cámara de viaje, y a propósito), con el porqué al final."""
    r = {}
    for (tipo, n, motivo, a, caja, como), ts in mira(v, paso).items():
        r.setdefault((tipo, n, motivo, a, como), []).extend((t, caja) for t in ts)
    o = []
    for (tipo, n, motivo, a, como), q in r.items():
        if como and not todo:
            continue
        q.sort(key=lambda k: k[0])
        ini = 0
        for i in range(1, len(q) + 1):
            if i == len(q) or q[i][0] - q[i - 1][0] > .25:
                fin = q[i - 1][0]
                if tipo == "letras" and not como and q[ini][0] < v.sue[n].a + v.sue[n].dur + .1 and suya(v, v.sue[n].esp) == v.vista(fin)[0]:  # mal puesta desde que aparece: si la cámara arranca enseguida, se sigue leyendo mientras tanto
                    while fin - q[ini][0] < .19 and (u := v.sue[n].tramo(fin + paso / M.FPS))[0] <= .05 and u[1] >= .95 and quieta(v, fin + paso / M.FPS) is None:
                        fin += paso / M.FPS
                if fin - q[ini][0] >= (min(minimo, .19) if tipo == "letras" else minimo):
                    o.append((q[ini][0], fin, tipo, n, motivo, a, q[(ini + i - 1) // 2][1], *([como] if todo else [])))
                ini = i
    return sorted(o, key=lambda k: k[:2])


def dice(q):
    a, b, tipo, n, motivo, desde, c = q[:7]
    return f"  {a:5.1f} a {b:5.1f} s  {tipo} {n}{f' (se escribe en {desde})' if desde else ''}: {motivo}{f' · caja x {c[0]} a {c[2]}, y {c[1]} a {c[3]}' if c else ''}"


def exige(v, que=""):
    """Lo que se sale, dicho; y si hay algo, se para. Para no montar un vídeo que habría que repetir."""
    if (r := tramos(v)):
        raise SystemExit(f"{que}no cabe en la zona segura de Instagram sin tapar nada, ni moviéndolo ni encogiéndolo:\n" + "\n".join(map(dice, r)) +
                         "\n  Menos palabras, otro sitio o una ventana más pequeña. Si va ahí a propósito, `quieto = True` en esa ventana o en ese trazo.")


if __name__ == "__main__":
    import montar
    v = montar.carga(sys.argv[1])
    if v.encajado:
        print("El motor ha metido en la zona:")
    for a, b, q, s, dx, dy, per, sale, choca in v.encajado:
        como = [f"encoge a {s:.0%}"] * (s < .995) + [f"{abs(dx)} px a la {'derecha' if dx > 0 else 'izquierda'}"] * bool(dx) + [f"{'baja' if dy > 0 else 'sube'} {abs(dy)}"] * bool(dy) + ["la persona se aparta"] * (tuple(per) != (1, 0, 0))
        print(f"  {a:5.1f} a {b:5.1f} s  {', '.join(como)}{f' · y pisa algo: míralo' if choca > .05 else ''}  [{q[:90]}]")
    r = tramos(v, todo=True)
    mal = [q for q in r if not q[7]]
    for q in mal:
        print(dice(q))
    for como in ("a propósito", "de paso"):
        if any(q[7] == como for q in r):
            print(f"No cuentan, {como}{', con la cámara en marcha o la línea saliendo de la pantalla' if como == 'de paso' else ''}:", *(dice(q) for q in r if q[7] == como), sep="\n")
    print("ZONA SEGURA: BIEN" if not mal else f"ZONA SEGURA: {len(mal)} cosas a mirar")
    sys.exit(bool(mal))
