"""Las pantallas sin la persona detrás (un lienzo, un muro, una app a pantalla completa) se encuadran enteras, para que lo que se lee caiga en la zona segura.

En ellas todo va clavado a todo: la foto y su marco, la flecha y lo que señala, la raya que cruza de borde a borde. Por eso no se mueve cada cosa por su lado,
como sobre la persona (`encaja.py`), sino la cámara: un encuadre por parada, y entre paradas va de uno a otro con el viaje que ya hacía. Al entrar por una
ventana, el encuadre entra con ella; al salir, se deshace.

Cuenta lo dibujado y también lo escrito dentro de la captura (la cabecera de un chat, el nombre de una publicación): se lee la imagen, una vez, y se guarda en `CASA/leido/`.
"""
import hashlib
import importlib.util
import json
import os
import tempfile
from pathlib import Path

import cv2
import numpy as np

import motor as M
import recetas as RE

ESC = np.round(np.arange(1, .549, -.01), 2)
VER = "VER_PANTALLA" in os.environ
PEGA = .15  # segundos: dos momentos quietos más juntos que esto son la misma parada


def lee(im):
    """[(x0, y0, x1, y1, texto, lo seguro que está el lector)] de cada línea escrita en una captura."""
    import ajustes
    f = ajustes.CASA / "leido" / f"{hashlib.sha1(im.tobytes()).hexdigest()}.json"
    if not f.exists():
        z = ajustes.ZONA if ajustes.ZONA.exists() else None
        try:
            e = importlib.util.spec_from_file_location("zona", z)
            zona = importlib.util.module_from_spec(e)
            e.loader.exec_module(zona)
            with tempfile.TemporaryDirectory() as d:
                cv2.imwrite(f"{d}/q.png", im)
                L = zona.leer([f"{d}/q.png"])["q.png"]
        except (Exception, SystemExit) as e:
            print(f"AVISO: no se puede leer lo escrito en una captura ({e}): míralo con `zona.py mide`", flush=True)
            return []
        f.parent.mkdir(parents=True, exist_ok=True)
        t = f.with_suffix(f".{os.getpid()}")
        t.write_text(json.dumps([(x0, y0, x1, y1, s, k) for s, k, x0, y0, x1, y1 in L], ensure_ascii=False))
        t.replace(f)
    return json.loads(f.read_text())


def quietas(E, a, b):
    """[(desde qué segundo, imagen)] de cada cosa que enseña una pantalla de diapositivas entre `a` y `b` sin estar pasando de una a otra: se pinta y se mira, sea como sea por dentro."""
    def pinta(t):
        im = np.empty((M.H, M.W, 3), np.uint8)
        E.pinta(im, M.I3, t)
        return im
    o = []
    for f in range(round(a * M.FPS), round(b * M.FPS), 3):
        im = pinta(f / M.FPS)
        if (not o or not np.array_equal(im, o[-1][1])) and np.array_equal(im, pinta((f + 1) / M.FPS)):
            o.append((f / M.FPS, im))
    return o


def escrito(E, a, b):
    """Las cajas de lo que se lee en la captura parada entre los segundos `a` y `b`, en todos sus estados: [(caja, ¿es de las que hacen falta?)]. Lo de detrás de una ventana no se distingue.
    No cuenta el teclado ni lo que la app tiene más abajo de la zona (la barra de escribir), ni la letra pequeña que ya no se leía."""
    import segura as Z
    if isinstance(E, M.Diapos):
        p = quietas(E, a, b)
    elif not isinstance(E, (M.Tira, M.Lisa, M.Rejilla)):  # un vídeo, o una pantalla que pinta el guion: se lee como sale
        return pintado(E, a, b)
    elif not hasattr(E, "baja"):
        return []
    elif abs((k := E.baja((a + b) / 2)) - round(k)) > .01:  # parada entre dos páginas: se lee lo que se ve, si da tiempo. Una lista que pasa y frena tres décimas es fondo
        if b - a < .5:
            return []
        E.prepara((a + b) / 2)
        im = E.img.n[0][round(k * E.paso):round(k * E.paso) + M.H]
        return letreros(lee(im)) if len(im) == M.H else []
    else:
        i = round(k)
        if not 0 <= i < len(E.img.n[0]) // E.paso:
            return []
        p = E.pag[i] if hasattr(E, "pag") else [(0, E.img.n[0][i * E.paso:i * E.paso + M.H])]
    o = []
    for (t, im), sig in zip(p, [q[0] for q in p[1:]] + [1e9]):
        if (t > b or sig < a) and len(p) > 1:
            continue
        o += letreros(lee(im), 1e9 if isinstance(E, M.Diapos) else min(Z.ABAJO - 20, E.hasta))  # en ellas no hay barra de escribir: lo de más abajo de la zona es otra diapositiva, y se lee
    return o


def letreros(L, suelo=None):
    """De lo que ha leído el lector, lo que hace falta leer: [(caja, ¿se sale?)]. `suelo`: desde qué altura ya no se mira."""
    import segura as Z
    o, suelo = [], suelo or Z.ABAJO - 20
    for x0, y0, x1, y1, s, k in L:
        h = y1 - y0
        q = (x0 + 8, y0 + .14 * h, x1 - 8, y1 - .14 * h)  # la caja del lector trae aire
        if sum(x.isalnum() for x in s) < (2 if k >= .5 else 3) or max(map(len, s.split())) < 2 or q[1] > suelo or q[2] - q[0] < 8:
            continue
        sale = bool(Z.falla(*q, tol=14))
        if h >= 40 or not sale:
            o.append((q, sale))
    return o


def pintado(E, a, b):
    """Lo escrito en una escena que no es una captura: pintada sola, en varios momentos de su parada, lo que sigue igual de uno al siguiente."""
    L, u = [], .2 * (b - a)
    for t in np.linspace(a + u, b - u, min(8, 2 + int((b - a) / .6))):
        im = np.zeros((M.H, M.W, 3), np.uint8)
        E.prepara(t)
        E.pinta(im, M.I3, t)
        L.append(lee(im[:, ::-1].copy() if RE.ESPEJO and not isinstance(E, (M.Clips, M.Diapos)) else im))  # con espejo, como se verá en el vídeo; a esas dos las endereza el motor
    return letreros({tuple(p) for x, y in zip(L, L[1:]) for p in x if any(p[4] == q[4] and np.abs(np.subtract(p[:4], q[:4])).max() < 24 for q in y)})


def tablero(E):
    return not isinstance(E, M.Persona)


def paradas(v, quieta, paso=3):
    """[(escena, primer fotograma, último)] de cada vez que una pantalla sin persona se queda quieta. Si una app baja de una página a otra con la cámara parada, cada página es una."""
    o, pag = [], None
    for f in range(v.corrido % paso, round(v.dura * M.FPS), paso):
        n = quieta(v, f / M.FPS)
        if n is None or not tablero(v.esc[n]):
            continue
        baja = getattr(v.esc[n], "baja", None) if isinstance(v.esc[n], M.Tira) else None
        i = baja(f / M.FPS) if baja else 0
        if baja and abs(baja((f + 1) / M.FPS) - i) * v.esc[n].paso > 6:  # va bajando
            continue
        if o and o[-1][0] == n and f - o[-1][2] <= PEGA * M.FPS and abs(i - pag) < .05:
            o[-1][2] = f
        else:
            o.append([n, f, f])
        pag = i
    return [tuple(q) for q in o]


def mejor(B, L, sub, banda, encoger=7, dentro=()):
    """(escala, dx, dy, lo que se sale) del encuadre que menos cambia con todo dentro. `B`: cajas; `L`: sus límites (arriba, abajo, izquierda, derecha, desde qué altura mandan los
    botones, hasta dónde dejan); `encoger`: lo que cuesta hacerlo; `sub`: los dibujos y las letras, que no deben caer encima del subtítulo si no estaban ya, que va en la franja `banda`; `dentro`: las ventanas que lo llevan dentro: al encoger, su borde no le cae encima."""
    c = np.array([M.W / 2, M.H / 2])
    o = None
    for s in ESC:
        x0, x1 = (B[:, k] * s + c[0] * (1 - s) for k in (0, 2))
        y0, y1 = (B[:, k] * s + c[1] * (1 - s) for k in (1, 3))
        lo, hi = (L[:, 0] - y0).max(), (L[:, 1] - y1).min()
        fila = np.arange(-600, 601, 4.0)
        cortes = np.concatenate([L[:, 4] - y1, [lo, hi, 0]])  # donde algo deja de estar a la altura de los botones
        dy = np.unique(np.concatenate([fila, cortes[np.abs(cortes) < 600]]))
        sy = np.maximum(0, np.maximum(lo - dy, dy - hi))
        tope = np.where(y1[None] + dy[:, None] > L[:, 4] + .5, np.minimum(L[:, 5], L[:, 3]), L[:, 3])
        a, b = (L[:, 2] - x0).max(), (tope - x1).min(1)
        dx = np.where(a <= b, np.clip(0, a, np.maximum(a, b)), (a + b) / 2)
        sale = np.maximum(sy, np.maximum(0, (a - b) / 2))
        k = np.hypot(dx, dy) / 100 + (1 - s) * encoger + sale * .5
        if len(sub):
            h = (sub[:, 3] - sub[:, 1]) * s
            p0, p1 = (sub[:, k_] * s + c[1] * (1 - s) for k_ in (1, 3))
            pisa = np.maximum(0, np.minimum(p1 + dy[:, None], banda[1]) - np.maximum(p0 + dy[:, None], banda[0])) / np.maximum(1, h)
            antes = np.maximum(0, np.minimum(sub[:, 3], banda[1]) - np.maximum(sub[:, 1], banda[0])) / np.maximum(1, sub[:, 3] - sub[:, 1])
            k = k + 6 * np.maximum(0, pisa - antes - .02).max(1)
        if len(dentro):
            p0, p1 = (dentro[:, k_] * s + c[1] * (1 - s) + dy[:, None] for k_ in (1, 3))
            raya = lambda *y: np.maximum(0, 1 - np.min([np.abs(q - sum(banda) / 2) for q in y], 0) / 36)  # a 36 px del centro, por dentro o por fuera, las letras van limpias
            k = k + 6 * np.maximum(0, raya(p0, p1) - raya(dentro[:, 1], dentro[:, 3]) - .02).max(1)
        i = int(np.argmin(k))
        if o is None or k[i] < o[0]:
            o = (float(k[i]), float(s), float(dx[i]), float(dy[i]), float(sale[i]))
        if (1 - s) * encoger > o[0]:
            break
    return o[1:]


def repetidas(cs):
    """Marca con `sangra` los rótulos que el guion deja cortados por el borde o bajo los botones cuando el mismo está entero y a la vista al lado: son el decorado que sigue (un muro de «10 €»), no algo que leer."""
    import segura as Z  # aquí: `segura` necesita a `motor`, y `motor`, a esto
    forma = lambda c, b: (c.q.dice, len([p for p in c.q.puntos(c.q.a + c.q.dur) if len(p)]), round((b[2] - b[0]) / 12), round((b[3] - b[1]) / 12))
    L = [c for c in cs if c.tipo == "sue" and c.lee]
    corta = lambda b: bool(Z.falla(*b))
    for c in L:
        f = max(c.ve)
        if not corta(c.ve[f]):
            continue
        *n, w, h = forma(c, c.ve[f])
        n = tuple(n)
        c.q.sangra = any(f in d.ve and d.casa == c.casa and not corta(d.ve[f]) and (q := forma(d, d.ve[f]))[:2] == n and abs(q[2] - w) < 2 and abs(q[3] - h) < 2 for d in L)


def va(c, f, paso=3):
    """¿Se está moviendo en `f`? Lo que pasa con la página que se desplaza no se lee: cuenta cuando se para."""
    return any(k in c.ve and np.abs(np.subtract(c.ve[k], c.ve[f])).max() > 6 * paso for k in (f - paso, f + paso))


def asoma(c, q):
    """Un dibujo o una ventana que Reels corta por el lado, sin que el guion lo haya sacado de cuadro. Con el mismo margen con que avisa `segura.py`: a una foto, unos píxeles más ya se le nota el corte."""
    import segura as Z
    return q[0] > -2 and q[2] < M.W + 2 and (q[0] < Z.VE_X[0] - 6 or q[2] > Z.VE_X[1] + 6)


def encuadra(v, cs, *k):
    """Aquí lo escrito dentro de una foto del muro también cuenta como texto: no se mueve él, se mueve el muro."""
    foto = [c for c in cs if getattr(c, "foto", False)]
    for c in foto:
        c.lee = True
    try:
        return _encuadra(v, cs, *k)
    finally:
        for c in foto:
            c.lee = False


def _encuadra(v, cs, quieta, limite, fuera, paso=3):
    """Encuadra cada parada que lo necesite. Deja en `v.enteras` {escena: [(primer segundo quieto, último, movimiento)]}. Devuelve lo que ha hecho, para el parte."""
    import segura as Z  # aquí: `segura` necesita a `motor`, y `motor`, a esto
    repetidas(cs)
    pa, hecho, todas = paradas(v, quieta), [], {}
    for n, a, b in pa:
        B, L, S, V, mal = [], [], [], [], False
        poco = min(.3, (b - a) / M.FPS)
        for c in cs:
            if c.casa != n or getattr(c.q, "sangra", False):
                continue
            sale = ve = 0
            for f, q in c.ve.items():
                l = limite(c, q) if a <= f <= b and not va(c, f) else None
                if l is None:
                    continue
                ve += 1
                sale += bool(fuera(c, f, q) or asoma(c, q) and (c.tipo != "fig" or f >= c.q.b * M.FPS))  # una raya a medio dibujar que va de una cosa a otra puede pasar por el borde: no se mueve la pantalla entera por ella
                if c.tipo == "por" and not c.per:  # una foto no queda debajo de los botones; el pico de un globo, a la izquierda, no cuenta
                    l = (*l[:4], Z.BOTONES + 40 + q[3] - c.cuerpo[f][3], 906)
                if c.tipo == "por" and q[0] < M.W / 2 < q[2]:
                    V.append(q)
                B.append(q)
                L.append(l)
                if c.tipo != "por" and q[2] - q[0] < 900 and q[3] - q[1] < 900:
                    S.append(q)
            tarde = c.lee and c.tipo == "sue" and sale == ve  # un rótulo que se escribe cuando la cámara ya se va: está mal desde que aparece, y se sigue leyendo mientras ella se aleja
            mal = mal or sale > 0 and (sale * paso / M.FPS >= poco or tarde)  # lo que se sale un instante, al irse la cámara, no hace encoger la pantalla entera
        for q, sale in escrito(v.esc[n], a / M.FPS, b / M.FPS) if b - a >= .3 * M.FPS else ():
            mal = mal or sale
            B.append(q)
            L.append((Z.ARRIBA, Z.ABAJO, Z.IZQ, Z.DER, Z.BOTONES, Z.DER_B))
            S.append(q)
        A = M.I3
        if mal:
            sy = v.sub_y((a + b) / 2 / M.FPS) if callable(v.sub_y) else v.sub_y
            B, L = np.split(np.unique(np.hstack([np.round(np.array(B, float)), np.array(L, float)]), axis=0), [4], axis=1)  # una foto y su marco ocupan lo mismo, con límites distintos: cuentan los dos
            hay = any(x["t"] < b / M.FPS and x["f"] > a / M.FPS for x in v.pal)
            if VER:
                ver(n, a, b, cs, limite, fuera)
            banda, unas = (sy * M.H - 42, sy * M.H + 42), lambda q: np.unique(np.round(np.array(q, float).reshape(-1, 4)), axis=0) if hay else []
            s, dx, dy, sale = mejor(B, L, unas(S), banda, 7 if getattr(v.esc[n], "hasta", 1e9) == 1e9 else 60, unas([q for q in V if q[1] < banda[0] and q[3] > banda[1] - 12]))
            A = M.afin(s, M.W / 2 * (1 - s) + dx, M.H / 2 * (1 - s) + dy)
            if sale > .5 or np.abs(A - M.I3).max() > .5 or s < 1:
                hecho.append((a / M.FPS, b / M.FPS, f"pantalla {n}", s, round(dx), round(dy), (1.0, 0.0, 0.0), round(sale), 0.0))
        todas.setdefault(n, []).append((a / M.FPS, b / M.FPS, M.VUELTA @ A @ M.VUELTA if RE.ESPEJO else A))
    v.enteras = {n: q for n, q in todas.items() if any(np.abs(A - M.I3).max() > 1e-6 for *_, A in q)}
    return hecho


def ver(n, a, b, cs, limite, fuera):
    print(f"pantalla {n} {a / M.FPS:.1f} a {b / M.FPS:.1f}")
    for c in cs:
        q = [(f, k) for f, k in c.ve.items() if a <= f <= b and limite(c, k)] if c.casa == n else []
        if q:
            k = np.array([x for _, x in q])
            print("  ", "MAL" if any(fuera(c, *x) or asoma(c, x[1]) for x in q) else "   ", c.tipo, c.k, f"{q[0][0] / M.FPS:.1f} a {q[-1][0] / M.FPS:.1f}", np.round([*k[:, :2].min(0), *k[:, 2:].max(0)]).astype(int), limite(c, q[0][1])[:2])


def encuadre(q, t):
    """El de una pantalla en `t`: el de su parada o, entre dos, lo que toca del viaje de una a otra."""
    ant, sig = next((k for k in reversed(q) if k[0] <= t), None), next((k for k in q if k[0] > t), None)
    if ant is None or sig is None or t <= ant[1]:
        return (ant or sig)[2]
    e = M.suave((t - ant[1]) / (sig[0] - ant[1]))
    return ant[2] + (sig[2] - ant[2]) * e
