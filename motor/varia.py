"""La variación de cada versión: el mismo cuerpo, contado igual, pero dibujado de otra manera. La A es la aprobada; B, C, D y E cambian. Va además de la receta (`recetas.py`).

Sin `BOLI_VARIA` no cambia nada: ni un píxel ni una muestra. La A conserva sus dibujos, su línea y sus transiciones, y lleva sus pausas y su zoom. La pone `./boli ORDEN VIDEO --varia B`, y `./boli exporta VIDEO --numero N`, que le da a cada letra la suya.

Lo hace solo, en el cuerpo (el hook ya es distinto en cada versión):
  trazo          otra semilla en todo lo que tiembla, otro grosor y, en B y D, las figuras cerradas y los trazos sueltos dibujados al revés
  sitio y tamaño lo que se dibuja sobre la persona en cada toma, con sus ventanas, se mueve, gira y cambia de tamaño a la vez, lo más que deja la zona segura sin acercarse a la cara ni al subtítulo
  tiempo         las entradas se adelantan o se retrasan de 1 a 3 fotogramas; los cortes y los viajes de cámara no se tocan
  transiciones   otra en más de la mitad: la cámara entra girando, el golpe rápido o el fogonazo
  persona        el zoom, distinto en las cinco en cada toma: entra despacio, sale despacio, un golpe hacia dentro, uno hacia fuera o dos, siempre entre 1,2 y 1,6. Los golpes caen al
                 empezar una palabra y lejos de los viajes de cámara. Si con el suyo algún dibujo se acerca más a la cara, uno más suave; y si no, otro
  pausas         lo que dura cada silencio (`pausas.py`)
Y lo que declara el guion:
  k = g.alt("precios", 2)      0 es el dibujo aprobado; 1 y 2, otros dos que cuentan lo mismo. Mínimo siete momentos distintos por versión, y que ninguno sea igual en las cinco: `python varia.py GUION` los cuenta
  g.fijo(t)                    en la toma de ese segundo los dibujos no se mueven: van pegados a algo de la persona (un birrete en el pelo) o a otra cosa que no se mueve
"""
import json
import math
import os

import numpy as np
import recetas as RE

LETRAS = "ABCDE"
LETRA = os.environ.get("BOLI_VARIA") or ""
N = LETRAS.index(LETRA) if LETRA else 0
FUERZA = dict(q.split(":") for q in os.environ.get("BOLI_ALT", "").split(",") if q)  # para mirar una alternativa suelta: BOLI_ALT=precios:2
GROSOR = (1.0, 1.12, .9, 1.06, .95)[N]
ATRAS = N in (1, 3)


def papel(letra, receta):
    """Qué reparto de alternativas le toca a la letra: el de B, C, D o E, o "todas". Las dos versiones que van sin espejo son las que más se parecen, así que donde
    una lleva un dibujo la otra lleva el otro. `receta`: la de esta letra; con ella se sabe la de las demás. Sin receta, cada una el suyo."""
    if not letra or letra == "A" or not receta:
        return letra
    i = LETRAS.index(letra)
    der = [x for j, x in enumerate(LETRAS) if (receta - 1 - i + j) % 5 + 1 in (1, 3)]  # sin espejo van la 1 y la 3
    if "A" in der:  # la A lleva siempre los aprobados: su pareja, todos los otros
        return "todas" if letra in der else dict(zip((x for x in LETRAS if x not in der), "BCD"))[letra]
    return dict(zip(der + [x for x in LETRAS[1:] if x not in der], "BCDE"))[letra]


def alt(g, nombre, otras=1, solo=None):
    """Cuál de los dibujos de un momento le toca a esta versión: 0, el aprobado; de 1 a `otras`, los demás.
    `solo`: las letras que lo cambian ("C", o "BD"), sin mover el reparto de las otras alternativas."""
    m = len(g.alts) - g.sueltas
    p = papel(LETRA, RE.R["num"]) if g.por_parejas else LETRA
    assert nombre not in g.alts, ("ya hay una alternativa con ese nombre", nombre)
    if solo:
        g.sueltas += 1
    if nombre in FUERZA:
        k = int(FUERZA[nombre])
    elif not N:
        k = 0
    elif solo:
        k = (solo.index(LETRA) % otras + 1) if LETRA in solo else 0
    elif p == "todas":
        k = m % otras + 1
    elif otras == 1:  # B y C, D y E: lo que no cambia una lo cambia la otra
        k = int((m % 2 == 0, m % 2 == 1, m % 4 in (0, 1), m % 4 in (2, 3))["BCDE".index(p)])
    else:
        k = (m + LETRAS.index(p)) % (otras + 1)
    g.alts[nombre] = k
    return k


def empieza(g):
    """El segundo en que empieza el cuerpo."""
    if g.hook > 1:
        return g.cuerpo + g.dt
    for h in (2, 3, 4, 5):
        f = g.B.with_name(f"{g.B.name}-h{h}") / "hook.json"
        if f.exists():
            return json.loads(f.read_text())["cuerpo"] / 30
    return g.tr[1]["t"] / 30 if len(g.tr) > 1 else 0.0


def tomas(g):
    """Las tomas del cuerpo: (número, empieza, acaba)."""
    e = empieza(g)
    return [(i, q["t"] / 30, (q["t"] + q["n"]) / 30) for i, q in enumerate(g.tr) if q["n"] and q["t"] / 30 >= e - .02]


# ── antes de montar el vídeo ────────────────────────────────────────────────────────────────────────────────────────

def viajes(g):
    """[(empieza, acaba, portal o paso, qué movimiento)] de todo el vídeo."""
    o = [(a, b, p, j) for p in g.por for j, (_, a, b) in enumerate(p.mueve)] + [(p.t0, p.t1, p, None) for p in g.pasos]
    return sorted(o, key=lambda q: q[0])


def acaba(g, b, b1):
    """Un viaje que acababa en `b` acaba ahora antes, en `b1`: lo que se iba con él se va con él. Si no, el panel que la cámara ya ha dejado se queda pintado encima de la persona."""
    w = lambda t: b1 + max(0.0, t - b) if t is not None and b1 < t <= b + .1 else t
    for s in g.S:
        if s.quita and s.a < b1:
            s.quita = w(s.quita[0]), s.quita[1]
    for F in g.L:
        if F.a < b1:
            F.hasta, F.borra = w(F.hasta), F.borra and (w(F.borra[0]), F.borra[1])


def transiciones(g, M):
    """Cambia el viaje de la cámara, siempre centrado en el mismo instante: el sonido que lleva sigue en su sitio."""
    e, g.cambios, fog = empieza(g), [], [f.t for f in g.fog]
    v = [q for q in viajes(g) if q[0] > e + .3 and q[1] < g.dura - .3 and (q[3] is None or q[2].fuera != "negro")]
    CICLO = ("giro", "fogonazo", "golpe", "igual", "giro-")
    for k, (a, b, p, j) in enumerate(v):
        q, m = CICLO[(k + 2 * N) % 5], M.entre((a + b) / 2)
        if q == "fogonazo" and any(abs(m - x) < 1.6 for x in fog):
            q = "golpe"
        if j is None and q != "igual":  # un barrido lleva su línea por delante: solo se cambia por un fogonazo
            q = "fogonazo" if all(abs(m - x) >= 1.6 for x in fog) else "igual"
        if q == "fogonazo":
            a1, b1 = m, m + .002
            g.fog.append(M.Fogonazo(m + .6 / M.FPS, .2))
            fog.append(m)
        elif q == "golpe":
            d = max(.36, .62 * (b - a))
            a1, b1 = (a + b) / 2 - d / 2, (a + b) / 2 + d / 2
        else:
            a1, b1 = a, b
        if j is None:
            p.t0, p.t1 = a1, b1
        elif (a1, b1) != (a, b):
            tipo = p.mueve[j][0]
            if abs(p.abre[1] - a) < 1e-6:  # se abría al empezar el viaje
                p.abre = (a1 - 1e-6, a1)
            p.curvas.pop(a, None)
            if q == "golpe":
                p.curvas[a1] = M.curva_recorte if tipo == "entrar" else M.al_reves(M.curva_recorte)
            p.mueve[j] = (tipo, a1, b1)
        elif q != "igual":
            p.giro[a] = math.radians(9 if q == "giro" else -9)
        if b1 < b:
            acaba(g, b, b1)
        g.cambios.append((round(a, 2), q))


def reloj(g):
    """Las entradas, unos fotogramas antes o después. Quieto en los cortes, los viajes y los fogonazos."""
    e = empieza(g)
    ts = tomas(g)
    fijos = sorted({x for _, a, b in ts for x in (a, b)} | {x for a, b, *_ in viajes(g) if a > e for x in (a, b)} | {f.t for f in g.fog if f.t > e} | {e, g.dura})

    def w(t):
        if t is None or not e < t < g.dura:
            return t
        k = np.searchsorted(fijos, t)
        c0, c1 = fijos[k - 1], fijos[k]
        i = max((i for i, a, _ in ts if a <= t), default=0)
        d = (-3, 2, -2, 1)[(i + N) % 4] / 30
        return t + d * max(0.0, min(1.0, (t - c0) / .4, (c1 - t) / .4))
    dos = lambda q: q and (w(q[0]), max(q[1], .001))
    for F in g.L:
        F.a, F.b, F.hasta, F.borra = w(F.a), w(F.b), w(F.hasta), dos(F.borra)
    for s in g.S:
        s.a, s.dur, s.quita = w(s.a), max(.001, w(s.a + s.dur) - w(s.a)), dos(s.quita)
    for p in g.por:
        p.abre, p.cierra = tuple(map(w, p.abre)), tuple(map(w, p.cierra))


def trazos(g, T):
    """El grosor y el sentido en que se dibuja."""
    e = empieza(g)

    def gordo(q):
        return (lambda t: q(t) * GROSOR) if callable(q) else q * GROSOR
    for F in g.L:
        if F.a < e:
            continue
        F.g = gordo(F.g)
        p = F.p
        if ATRAS and isinstance(p, np.ndarray) and not isinstance(p, T.Recto) and F.ritmo.__name__ == "mano" and np.hypot(*(p[0] - p[-1])) < 30:
            F.p = p[::-1]  # cerrada: empieza y acaba donde antes
    for s in g.S:
        if s.a < e:
            continue
        s.g = gordo(s.g)
        if ATRAS and not s.masa and not isinstance(s.tz, T.Letras):
            s.tz = [q[::-1] if isinstance(q, np.ndarray) and not isinstance(q, T.Recto) else q for q in s.tz]


def suya(g, P):
    """¿Es la persona del corte? Otra con sus propias tomas (una entrevista) no tiene ni sus cortes ni sus caras."""
    return [(q["t"], q["n"]) for q in P.tr] == [(q["t"], q["n"]) for q in g.tr]


def zooms(g, esc, M):
    """Un cambio de tamaño dentro de cada toma, en otro momento en cada versión y lejos de los viajes."""
    v = [(a, b) for a, b, *_ in viajes(g)]
    for P in {id(q): q for q in esc.values() if isinstance(q, M.Persona)}.values():
        for i, t0, t1 in tomas(g) if suya(g, P) else ():  # otra persona, con sus propias tomas, se queda como la puso el guion
            if i not in P.solo:
                continue
            n, q = round((t1 - t0) * 30), P.enc[i]
            if n < 40 or isinstance(q, list) and len(q) > 1:
                continue
            z, cx, cy, emp = q[0][1:] if isinstance(q, list) else q
            orden_ = [(.38, .62, .5, .72, .28)[(k + N + i) % 5] for k in range(5)]
            k = next((round(n * u) for u in orden_ if 14 <= n * u <= n - 14 and all(not a - .25 < t0 + n * u / 30 < b + .25 for a, b in v)), None)
            if k is None:
                continue
            x, y = g.caras[i]
            z1 = z * 1.07 if z < 1.36 else z / 1.07
            otro = lambda f, zz: (f, zz, x + (cx - x) * z / zz, y + (cy - y) * z / zz, emp)
            P.enc[i] = [otro(0, z), otro(k, z1)] if (i + N) % 2 else [otro(0, z1), otro(k, z)]


def prepara(g, esc, M, T):
    for P in esc.values():
        if isinstance(P, M.Persona):
            P.enc = P.enc if isinstance(P.enc, dict) else dict(enumerate(P.enc))
            P.enc0 = dict(P.enc)  # el del guion, para el zoom de cada versión
    if N:
        transiciones(g, M)
        zooms(g, esc, M)
        reloj(g)
        trazos(g, T)


# ── con el vídeo montado: sitio, giro y tamaño ──────────────────────────────────────────────────────────────────────

def matriz(q, k=1.0):
    """Gira, cambia de tamaño y mueve alrededor de un punto. `k`: cuánto de ello."""
    (cx, cy), gi, s, dx, dy = q
    s, gi = s ** k, gi * k
    c, n = s * math.cos(gi), s * math.sin(gi)
    return np.array([[c, -n, cx + dx * k - c * cx + n * cy], [n, c, cy + dy * k - n * cx - c * cy], [0, 0, 1.0]])


def puntos(v, n, a, b, M):
    """[(lo dibujado sobre la escena `n`, la cabeza, qué puntos son de letras)] en varios instantes de una toma. También lo que sigue ahí desde la toma de antes: se mueve igual."""
    o, suya = [], lambda e: e in (f"en:{n}", f"lienzo:{n}") or e.startswith("fuera:") and v.pp[e[6:]].fuera == n
    for t in np.arange(a + .12, b - .04, .2):
        cur, act = v.vista(t)
        if cur != n or act or v.paso(t):
            continue
        q, le = [], []
        for s in v.sue:
            u0, u1 = s.tramo(t)
            if suya(s.esp) and u1 > .5 and u0 < .5:
                m = v.tr(s.esp, t) @ (s.mov(t) if s.mov else M.I3)
                q += [M.aplica(m, p) for p in s.puntos(t)]
                le += s.lee
        q += [v.lin.fig(k, t) for k, F in enumerate(v.lin.f) if suya(F.esp) and a - .12 <= F.a < t < F.b + .5]
        q += [M.aplica(v.pegado(p, t), v.hueco(p, t)) for p in v.por if p.fuera == n and p.se_ve(t) and p.p(t) < .02 and p.escala(t) > .9]
        le += [False] * (len(q) - len(le))
        if q:
            le = np.repeat(le, [len(p) for p in q])[::3]
            q = np.vstack(q)[::3]
            ve = ((q > -40) & (q < [M.W + 40, M.H + 40])).all(1)
            if ve.any():
                o.append((q[ve], v.esc[n].cabeza(t) if isinstance(v.esc[n], M.Persona) else None, le[ve]))  # con su pelo de verdad: lo escrito por detrás no puede quedar tapado
    return o


def debajo(q, le, h, m, M):
    """Cuántos puntos de letras quedan dentro de la caja de la cabeza con los dibujos movidos por `m`."""
    p = M.aplica(m, q[le]) if h is not None and le.any() else np.zeros((0, 2))
    return int(((p > h[:2]) & (p < h[2:])).all(1).sum()) if len(p) else 0


def coste(q, c, m, M, sub, pelo=False):
    """(lo que se sale, puntos en la cara, puntos en el subtítulo) con los dibujos movidos por `m`. `pelo`: `c` ya es la cabeza entera."""
    import segura as Z
    p = M.aplica(m, q)
    e = M.espejo(p)
    tope = np.where(e[:, 1] > Z.BOTONES, Z.DER_B, Z.DER)
    sale = np.maximum(0, [(Z.IZQ - e[:, 0]).max(), (e[:, 0] - tope).max(), (Z.ARRIBA - e[:, 1]).max(), (e[:, 1] - Z.ABAJO).max()])
    x0, y0, x1, y1 = c if c is not None else (9e9, 0, -9e9, 0)
    if not pelo:
        x0, x1, y0 = x0 - .16 * (x1 - x0), x1 + .16 * (x1 - x0), y0 - .22 * (y1 - y0)  # con el pelo y las orejas
    cara = ((p > [x0, y0]) & (p < [x1, y1])).all(1).mean()
    return sale, cara, ((e[:, 1] > sub - 50) & (e[:, 1] < sub + 50) & (e[:, 0] > 90) & (e[:, 0] < 990)).mean()


def renglon(v, a, b, M):
    """La altura del subtítulo en una toma, en píxeles: el guion puede bajarlo en alguna."""
    return (v.sub_y((a + b) / 2) if callable(v.sub_y) else v.sub_y) * M.H


def tramos(v, n, M):
    """Los tramos en los que lo dibujado sobre la escena `n` puede tener su propio sitio: cada toma si se ve a la persona y, en el negro, cada vez que la cámara está allí."""
    g, e = v.g, empieza(v.g)
    if isinstance(v.esc[n], M.Persona):
        return [(i, a, b) for i, a, b in tomas(g)]
    v_, o = [(0.0, 0.0, None, None)] + v.mov + [(v.dura, v.dura, None, None)], []
    for k, ((a, b, *_), (c, *_)) in enumerate(zip(v_, v_[1:])):
        if a > e and c - b > .3 and v.vista((b + c) / 2)[0] == n:
            o.append((50 + k, a, c))
    return o


MINIMO = 7  # dibujos distintos de los aprobados que lleva cada versión que no es la A


def faltan(letra, alts):
    """El aviso, si a esta versión le faltan dibujos suyos. Todo lo demás cambia igual."""
    n = sum(map(bool, alts.values()))
    if letra in ("", "A") or n >= MINIMO:
        return ""
    return f"{letra}: {f'solo {n} dibujos distintos' if n else 'ningún dibujo distinto'} de los aprobados, y lo suyo son {MINIMO} o más. Cambian el trazo, el sitio, las transiciones, el zoom y las pausas, pero dibuja lo mismo: faltan `g.alt` en el guion (GUIA.md, «Cada versión, dibujada de otra manera»)"


PASOS = (1.2, 1.3, 1.4, 1.5, 1.6)
# el zoom de una toma: [(en qué parte de ella, con qué tamaño, hasta cuál llega)…]. A cada versión le toca uno distinto en cada toma
JUGADAS = {"entra": ((0, 1.2, 1.5),), "golpe fuera": ((0, 1.54, 1.6), (.5, 1.2, 1.24)), "golpe dentro": ((0, 1.24, 1.2), (.42, 1.54, 1.6)), "sale": ((0, 1.6, 1.26),),
           "dos golpes": ((0, 1.36, 1.38), (.32, 1.6, 1.58), (.68, 1.2, 1.26))}
OTRAS = ((1, 4, 2, 3), (4, 2, 3, 1), (2, 3, 1, 4), (3, 1, 4, 2), (1, 3, 2, 4))  # si el suyo no cabe, en qué orden prueba los demás…
FUERZAS = ((1, .6), (.85, .45), (.7, .35), (.55, .95), (.4, .8))  # …y con cuánta fuerza, para que dos versiones no acaben en el mismo
CORTAS = {"entra": 1.2, "golpe fuera": 1.5, "golpe dentro": 1.3, "sale": 1.6, "dos golpes": 1.4}  # en una toma de menos de segundo y medio, un tamaño


def golpe(g, v, t0, n, u):
    """El fotograma de la toma en que empieza la palabra más cercana a su parte `u`, lejos de los bordes y de los viajes de la cámara."""
    k = [round((w["t"] - t0) * 30) for w in g.pal if t0 < w["t"] < t0 + n / 30]
    k = [q for q in k if 12 <= q <= n - 12 and all(not a - .25 < t0 + q / 30 < b + .25 for a, b in v)]
    return min(k, key=lambda q: abs(q - u * n), default=None)


def encuadra(v, M):
    """El zoom de cada toma del cuerpo en esta versión. Vale si ningún dibujo se acerca más a la cara que en la aprobada y la cara sigue entera y por encima del subtítulo; al crecer se aparta de los dibujos."""
    g, v.encuadres = v.g, {}
    if not LETRA or LETRA not in g.encuadra:
        return
    via = [(a, b) for a, b, *_ in viajes(g)]
    for n, P in sorted({id(q): (n, q) for n, q in v.esc.items() if isinstance(q, M.Persona)}.values(), key=lambda q: q[0]):
        for i, a, b in tomas(g) if suya(g, P) else ():
            if i not in P.solo or i in P.clavadas or any(a <= t < b for t in g.fijos):
                continue
            antes, ini, largo, sub = P.enc[i], P.enc0[i], round((b - a) * 30), renglon(v, a, b, M)
            z0 = ini[0][1] if isinstance(ini, list) else ini[0]
            (x, y), ve = g.caras[i], {}
            pasos = ini if isinstance(ini, list) else [(0, *ini)]

            def pon(tr, u=0.0):
                """`tr`: [(fotograma, tamaño, hasta)…]. `u`: cuánto se aparta la cara de los dibujos al crecer."""
                o = []
                for (f, z, w), (fin, *_) in zip(tr, tr[1:] + [(largo, 0, 0)]):
                    if i in getattr(P, "vuelve", ()):  # el título se va a media toma y el guion lo devuelve a su sitio: el zoom lo sigue fotograma a fotograma, o se quedaría arriba y fuera de su ventana
                        for k in range(f, fin):
                            zk, (_, zi, xi, yi, *_) = z + (w - z) * (k - f) / max(1, fin - f), [q for q in pasos if q[0] <= k][-1]
                            o.append((k, zk, x + (xi - x) * zi / zk - hacia * (zk / zi - 1) * u / (M.W * zk), y + (yi - y) * zi / zk, 0))
                        continue
                    _, zi, xi, yi, *_ = [q for q in pasos if q[0] <= f + 12 or q is pasos[0]][-1]  # donde el guion tenía la cara en ese momento: si la bajaba para escribir encima, sigue abajo
                    lado = hacia * ((z + w) / 2 / zi - 1) * u
                    o.append((f, z, x + (xi - x) * zi / z - lado / (M.W * z), y + (yi - y) * zi / z, (w / z - 1) * 60 / max(1, fin - f)))
                P.enc[i] = o

            def mide():
                P.f = None
                o = []
                for t in np.arange(a + .1, b - .04, .2):
                    if t not in ve:
                        ve[t] = visto(v, n, t, M) if v.vista(t)[0] == n and not v.vista(t)[1] and not v.paso(t) else None
                    c = P.cara(t) if ve[t] is not None else None
                    if c is not None:
                        (q, le), h = ve[t], P.cabeza(t)  # el pelo, donde está de verdad: lo escrito encima de la cabeza no puede quedar detrás
                        o.append((max(coste(q, c, M.I3, M, sub)[1] * len(q), ((q > h[:2]) & (q < h[2:])).all(1).sum()) if len(q) else 0, c, q[:, 0].mean() if len(q) else None, debajo(q, le, h, M.I3, M)))
                return o
            hacia, P.enc[i] = 0, ini
            base = mide()
            if not base:
                P.enc[i] = antes
                continue
            medios = [q[2] - (q[1][0] + q[1][2]) / 2 for q in base if q[2] is not None]
            hacia = (-1 if np.mean(medios) > 0 else 1) * np.mean([(q[1][2] - q[1][0]) / 2 for q in base]) * 1.2 if medios else 0

            def vale():
                o = mide()
                hueco = min(np.median([c[0] for _, c, *_ in o]), M.W - np.median([c[2] for _, c, *_ in o])) if o else 0
                return len(o) == len(base) and hueco > 70 and all(h <= h0 + 8 and l <= l0 + 1 and c[3] < sub - 40 and c[1] > 150 and c[0] > 8 and c[2] < M.W - 8 for (h, c, _, l), (h0, *_, l0) in zip(o, base))
            nombres = list(JUGADAS)
            mia, zm = (2 * i + N) % 5, min(1.6, max(1.2, z0))
            prueba = [(mia, s) for s in (1, .75, .5)] + [((mia + d) % 5, s) for s in FUERZAS[N] for d in OTRAS[N]] + [(mia, .3)]
            bien = False
            for k, s in prueba:
                if largo < 45:
                    tr = [(0, CORTAS[nombres[k]], CORTAS[nombres[k]] * 1.02)]
                else:
                    tr = [(0 if not u else golpe(g, via, a, largo, u), z, w) for u, z, w in JUGADAS[nombres[k]]]
                    fs = [q[0] for q in tr]
                    if None in fs or any(d - c < 12 for c, d in zip(fs, fs[1:])):
                        continue
                tr = [(f, *(min(1.6, zm + (q - zm) * s) for q in (z, w))) for f, z, w in tr]
                bien = next((True for u in ((0, .5, 1, 1.5) if hacia else (0,)) if pon(tr, u) or vale()), False)
                if bien:
                    v.encuadres[(n, i)] = (nombres[k] if largo >= 45 else "corta", round(z0, 2), [(round(a + f / 30, 2), round(z, 2), round(w, 2)) for f, z, w in tr])
                    break
            if not bien:
                P.enc[i] = antes
        P.f = None
    for p in v.por:  # la cara, otra vez en el centro de la forma dibujada en la que está
        if getattr(p, "centra", None):
            n, t, x, y = p.centra
            c = v.esc[n].cara(t)
            if c is not None:
                p.R0 = (x - c[::2].mean() * p.R0[2] / M.W, y - c[1::2].mean() * p.R0[2] / M.W, *p.R0[2:])


def visto(v, n, t, M):
    """Todos los puntos de lo dibujado y de las ventanas que se ven sobre la escena `n` en `t`, y cuáles son de letras."""
    from encaja import hogar
    suya = lambda e: hogar(v, e, n, t) == n  # también lo que va dentro de una ventana que aún no se ha abierto o cerrado: si no, al acercarse la cara lo tapa
    q, le = [], []
    for s in v.sue:
        u0, u1 = s.tramo(t)
        if suya(s.esp) and u1 > .5 and u0 < .5:
            m = v.tr(s.esp, t) @ (s.mov(t) if s.mov else M.I3)
            q += [M.aplica(m, p) for p in s.puntos(t)]
            le += s.lee
    q += [v.lin.fig(k, t) for k, F in enumerate(v.lin.f) if suya(F.esp) and F.a < t < F.b + .5]
    q += [M.aplica(v.pegado(p, t), v.hueco(p, t)) for p in v.por if p.fuera == n and p.se_ve(t) and p.p(t) < .02 and p.escala(t) > .9]
    le += [False] * (len(q) - len(le))
    q = [np.asarray(p).reshape(-1, 2) for p in q]
    return (np.vstack(q)[::3], np.repeat(le, [len(p) for p in q])[::3].astype(bool)) if q else (np.zeros((0, 2)), np.zeros(0, bool))


def coloca(v, M):
    """Por toma y escena, el movimiento más grande de los que no empeoran nada."""
    g, v.leves = v.g, {}
    for P in v.esc.values():
        if isinstance(P, M.Persona):
            P.escribiendo = False
    encuadra(v, M)
    if not N:  # los dibujos de la A, en su sitio
        return
    for n, P in v.esc.items():
        if not isinstance(P, (M.Persona, M.Lienzo)):
            continue
        L, per = [], isinstance(P, M.Persona)
        for i, a, b in tramos(v, n, M):
            q = [] if any(a <= t < b for t in g.fijos) or per and (i not in P.solo or i in P.clavadas) else puntos(v, n, a, b, M)
            mejor, sub = None, renglon(v, a, b, M)
            if q:
                todo = np.vstack([p for p, *_ in q])
                cen = tuple((todo.min(0) + todo.max(0)) / 2)
                base = [(*coste(p, c, M.I3, M, sub, True), debajo(p, le, c, M.I3, M)) for p, c, le in q]
                r, sx, sy = np.random.default_rng(1000 * N + i), (1, 1, -1, -1)[(N + i) % 4], (1, -1, 1, -1)[(N + i) % 4]
                sg = 1 if (N + i // 2) % 2 else -1
                val = 0
                for k in range(140):
                    f = 1 if k < 80 else .5
                    if k >= 80 and mejor and k % 2:
                        continue
                    libre = k >= 40
                    x = (cen, math.radians(r.uniform(1.2, 4.2)) * f * sg, r.uniform(.91, 1.1) if f == 1 else r.uniform(.93, 1.04),
                         r.uniform(8, 60) * f * (r.choice((-1, 1)) if libre else sx), r.uniform(8, 80) * f * (r.choice((-1, 1)) if libre else sy))
                    m = matriz(x)
                    d = np.hypot(*(M.aplica(m, todo) - todo).T).mean() * (1 if not libre else .8)
                    if d > val and all((s <= s0 + 3).all() and h <= h0 + .002 and u <= u0 + .004 and l <= l0 for (s, h, u, l), (s0, h0, u0, l0) in (((*coste(p, c, m, M, sub, True), debajo(p, le, c, m, M)), z) for (p, c, le), z in zip(q, base))):
                        mejor, val = x, d
            for x, y, que, *_ in v.mov if per else ():  # un corte a mitad de un viaje no mueve lo que se va. Si la cámara vuelve a él desde una ventana, sí: crece con el viaje, y al llegar no salta
                if que != "salir" and x < a < y:
                    a = y if (v.vista(a)[1] or v.paso(a)) and v.vista(x)[0] == n else a
            L.append((a, mejor))
        v.leves[n] = L
    v.lin.liga(v)
    asegura(v)


def asegura(v):
    """Lo que al moverse ha dejado un rótulo, una ventana o la línea fuera de la zona segura de Instagram se mueve la mitad, y si sigue fuera, nada."""
    import segura
    for f in (.5, .5, 0):
        toca = set()
        for t0, t1, tipo, n, *_ in segura.tramos(v):
            if tipo == "dibujo":  # a ese lo recoge después el encuadre de su pantalla
                continue
            # la línea no tiene nombre: es de la escena en la que está. Puede venir de la toma de antes, y `puntos` no la cuenta
            esp = v.sue[n].esp if tipo == "letras" else f"fuera:{n}" if tipo == "ventana" else f"en:{v.vista((t0 + t1) / 2)[0]}"
            lado, _, n = esp.partition(":")
            n = v.pp[n].fuera if lado == "fuera" else n
            k = max((k for k, (a, _) in enumerate(v.leves.get(n, ())) if a <= t0 + .1), default=None)
            if k is not None and v.leves[n][k][1]:
                toca.add((n, k))
        if not toca:
            return
        for n, k in toca:
            a, (c, giro, z, x, y) = v.leves[n][k]
            v.leves[n][k] = (a, (c, giro * f, 1 + (z - 1) * f, x * f, y * f) if f else None)
        v.lin.liga(v)


if __name__ == "__main__":
    import sys
    import montar
    v = montar.carga(sys.argv[1])
    g = v.g
    print("versión", LETRA or "sin variación", "· alternativas:", g.alts, "· distintas de la A:", sum(map(bool, g.alts.values())))
    if LETRA:
        print("zoom (toma: tamaño del guion, [(segundo, de, a)…]):")
        for q, e in v.encuadres.items():
            print("  ", *q, *e)
    if N:
        print("transiciones:", g.cambios, "· cambian", sum(q != "igual" for _, q in g.cambios), "de", len(g.cambios))
        for n, L in v.leves.items():
            print(n, [(round(a, 1), None if not q else (round(math.degrees(q[1]), 1), round(q[2], 2), round(q[3]), round(q[4]))) for a, q in L])
