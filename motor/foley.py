"""Los efectos que suenan en el vídeo, fabricados aquí con cuentas. Ninguno es una grabación ni es de nadie: se pueden publicar.

  hecho("foley-paper-paper-3", 0.8)      la onda, en mono, a 48 kHz y con el pico en 1

El nombre dice qué es (papel, clic, soplido…) y el número del final, cuál de sus variantes: cada una suena un poco distinta. `dura` es lo más que puede durar; los que crecen o pasan
(soplidos, subidas, lo que va hacia atrás) se hacen justo de ese largo. Ninguno lleva graves de los que retumban en un móvil: todo se corta por debajo de 170 Hz.

¿Tienes los tuyos? Un fichero con ese mismo nombre en `sonidos/` (.wav o .mp3) manda sobre el de aquí.

  ../.venv/bin/python foley.py CARPETA      deja en esa carpeta un .wav de cada uno, para oírlos
"""
import functools
import re
import sys
import zlib

import numpy as np
from scipy.signal import butter, istft, sosfilt, sosfiltfilt, stft

SR = 48000
S = lambda d: np.arange(int(d * SR)) / SR
pico = lambda x: x / (np.abs(x).max() + 1e-9)


def pasa(x, lo=None, hi=None, orden=2):
    k = [lo, hi] if lo and hi else (lo or hi)
    return sosfilt(butter(orden, k, "band" if lo and hi else ("high" if lo else "low"), fs=SR, output="sos"), x)


def junta(dura, *q):
    """Varias ondas en su segundo: (segundo, onda, fuerza)."""
    y = np.zeros(int(dura * SR))
    for t, x, g in q:
        i = int(t * SR)
        x = x[:max(0, len(y) - i)]
        y[i:i + len(x)] += x * g
    return y


def golpecito(r, f=2600, cae=.004, dura=.05, ruido=.7, aire=9000):
    """Un clic: un chasquido de ruido y dos o tres resonancias que se apagan enseguida."""
    t = S(dura)
    y = sum(g * np.sin(2 * np.pi * f * k * r.uniform(.97, 1.03) * t + r.uniform(0, 6)) * np.exp(-t / (cae * q)) for k, g, q in ((1, 1, 1), (1.73, .6, .7), (2.9, .35, .5)))
    return pico(pico(y) + ruido * pico(pasa(r.normal(size=len(t)), aire * .3, aire * 1.7) * np.exp(-t / (cae * .5))))


def viento(r, dura, desde, hasta, cima=.45, ancho=.8, cola=.22):
    """Aire que pasa: ruido con el centro viajando de `desde` a `hasta` (Hz) y su punto fuerte en `cima` (de 0 a 1)."""
    n = int(dura * SR)
    f, t, Z = stft(r.normal(size=n + 4096), SR, nperseg=2048, noverlap=1536)
    c = np.log2(desde) + (np.log2(hasta) - np.log2(desde)) * np.clip(t * SR / n, 0, 1)
    lf = np.log2(np.maximum(f, 20))[:, None] - c[None]
    x = istft(Z * np.exp(-.5 * (lf / ancho) ** 2) / np.sqrt(np.maximum(f, 80))[:, None], SR, nperseg=2048, noverlap=1536)[1][:n]
    u = np.arange(n) / n
    e = np.where(u < cima, np.exp(-.5 * ((u - cima) / (cima * .42)) ** 2), np.exp(-.5 * ((u - cima) / cola) ** 2))
    return pico(x) * e * np.clip(u / .03, 0, 1) * np.clip((1 - u) / .08, 0, 1)


def granos(r, dura, por_segundo, env, lo=900, hi=9000):
    """Papel, hojas, fuego: cientos de chasquidos muy cortos. `env(u)`: cuántos y cómo de fuertes en cada momento."""
    n = int(dura * SR)
    y = np.zeros(n)
    for _ in range(int(por_segundo * dura)):
        u, m = r.uniform(), int(r.uniform(.0005, .005) * SR)
        i = int(u * (n - m))
        y[i:i + m] += r.normal(size=m) * np.exp(-np.arange(m) / (m / 4)) * (r.pareto(2.4) + .2) * env(u)
    u = np.arange(n) / n
    return pasa(y + .05 * r.normal(size=n) * np.array([env(q) for q in np.linspace(0, 1, 64)])[(u * 63).astype(int)], lo, hi)


def campana(f, dura, parciales=((1, 1, 1), (2.0, .5, .7), (3.01, .25, .5), (4.2, .12, .3)), cae=.35):
    t = S(dura)
    return pico(sum(g * np.sin(2 * np.pi * f * k * t) * np.exp(-t / (cae * q)) for k, g, q in parciales) * np.clip(t / .002, 0, 1))


def notas(lista, dura, cae=.18, parciales=((1, 1, 1), (2, .3, .6), (3, .12, .4))):
    return junta(dura, *((t, campana(f, max(.05, dura - t), parciales, cae), g) for t, f, g in lista))


# ── de qué va cada nombre: (cómo empieza el nombre, lo que dura si no se dice nada, cómo se hace). `r`: el azar de esa variante; `n`: su número; `d`: lo que dura ──
def mecanico(r, n, d):
    f = (1900, 2300, 1650, 2800, 2100, 1500, 2500, 3100)[n % 8]
    return junta(d, (.004, golpecito(r, f * 2.1, .004, .06, 1.6), 1), (.06 + .012 * (n % 4), golpecito(r, f * 2.9, .0025, .04, 1.6), .55), (.004, pasa(golpecito(r, 430, .012, .09, .1), 200, 900), .25))


def seco(r, n, d):
    return golpecito(r, (3400, 2500, 2900, 3900, 2200, 3100)[n % 6], .0035, min(d, .07))


def raton(r, n, d):
    return junta(d, (.004, golpecito(r, 3300, .002, .03, 1), 1), (.085, golpecito(r, 4100, .0017, .03, 1), .6))


def papel(r, n, d):
    a, b = (.3, .72) if n % 2 else (.22, .55)
    return granos(r, d, 520 + 60 * n, lambda u: np.exp(-.5 * ((u - a) / .11) ** 2) + .7 * np.exp(-.5 * ((u - b) / .13) ** 2) + .08, 420 + 40 * n, 6500)


def rasga(r, n, d):
    return granos(r, d, 1700, lambda u: (.25 + u) * (1 if u < .8 else (1 - u) * 5), 1100, 11000)


def burbuja(r, n, d):
    t, a = S(min(d, .11)), (430, 520, 610, 480, 700, 560, 380, 640, 820, 450)[n % 10]
    f = a * (1 + 1.1 * (1 - np.exp(-t / .018)))
    return pico(np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / .026) * np.clip(t / .002, 0, 1))


def pitido(r, n, d):
    t = S(min(d, .16))
    return pico((np.sin(2 * np.pi * n * t) + .2 * np.sin(4 * np.pi * n * t)) * np.clip(t / .004, 0, 1) * np.exp(-t / .045))


def acierto(r, n, d):
    a, b = ((1318, 1760), (1046, 1568), (1174, 1568), (1396, 2093), (1568, 2093), (988, 1318), (1318, 1975), (1174, 1760), (1046, 1396), (1480, 1975))[n % 10]
    return notas([(0, a, .75), (.09 + .01 * (n % 3), b, 1)], d)


def fallo(r, n, d):
    t = S(d)
    y = sum(np.where(((t >= a) & (t < a + .12)), np.sign(np.sin(2 * np.pi * f * t)) * .5 + np.sin(2 * np.pi * f * t), 0) for a, f in ((0, 330), (.15, 262)))
    return pasa(y, 190, 5200)


def llave(r, n, d):
    return junta(d, (.003, golpecito(r, 1500, .004, .05), 1), (.045, golpecito(r, 2700, .003, .04), .8), (.045, campana(2093, .2, cae=.03), .25))


def motor(r, n, d):
    t = S(d)
    f = (34 + 8 * (n % 3)) * (1 + .9 * np.clip(t / d, 0, 1) ** 1.4)
    a = 2 * np.pi * np.cumsum(f) / SR
    y = np.tanh(3 * np.sin(a) + 2 * np.sin(2 * a + .6) + 1.2 * np.sin(4.02 * a)) + .5 * pasa(r.normal(size=len(t)), 300, 2600) * (1 + np.sin(a)) / 2
    return pasa(y, 180, 2400) * np.clip(t / .05, 0, 1) * np.clip((d - t) / .15, 0, 1)


def reloj(r, n, d):
    q, paso, k = [], (.5, .42, .36, .55, .3)[n % 5], 0
    while k * paso < d:
        q += [(k * paso + .004, golpecito(r, (1250, 980)[k % 2], .006, .06, .5), 1), (k * paso + .022, golpecito(r, 2650, .0025, .03), .5)]
        k += 1
    return junta(d, *q)


def reloj_deprisa(r, n, d):
    return junta(d, *((k * .11 + .003, golpecito(r, 2100 + 300 * (k % 2), .003, .04), 1) for k in range(int(d / .11) + 1)))


def pasa_uno(a, b, cima=.42, ancho=.8):
    return lambda r, n, d: viento(r, d, a * (1 + .09 * (n % 4)), b * (1 - .05 * (n % 5)), cima, ancho)


def sube(r, n, d):
    t = S(d)
    u = t / d
    f = 260 * 5 ** (u ** 1.3)
    y = .8 * np.sin(2 * np.pi * np.cumsum(f) / SR) + .5 * np.sin(2 * np.pi * np.cumsum(f * 1.505) / SR)
    return (pico(y) * .7 + viento(r, d, 700, 7500, .93, .7, .05)) * u ** 1.8 * np.clip((1 - u) / .03, 0, 1)


def atras(r, n, d):
    t = S(d)[::-1]  # un golpe con su cola, del revés: crece y se corta
    y = pasa(r.normal(size=len(t)), 500 + 90 * n, 8500) * np.exp(-t / (d * .24)) + .35 * campana(620 + 30 * n, d, ((1, 1, 1), (1.51, .7, .9), (2.37, .6, .7), (3.6, .4, .5)), d * .2)[:len(t)][::-1]
    return pico(y) * np.clip(t / .004, 0, 1)


def choque(r, n, d):
    t = S(d)
    return pico(pasa(r.normal(size=len(t)), 240, 2400) * np.exp(-t / .06) + .8 * np.sin(2 * np.pi * np.cumsum(190 + 190 * np.exp(-t * 34)) / SR) * np.exp(-t / .09) + .5 * golpecito(r, 1400, .004, d)[:len(t)])


def teclado(r, n, d):
    q, t = [], .004
    while t < d - .03:
        q += [(t, golpecito(r, r.uniform(1500, 2600), .004, .05), r.uniform(.6, 1)), (t + r.uniform(.045, .07), golpecito(r, r.uniform(2400, 3600), .002, .03), .35)]
        t += r.uniform(.085, .17)
    return junta(d, *q)


def rueda(r, n, d):
    return junta(d, *((.003 + .031 * k, golpecito(r, 3000 + 200 * (k % 3), .0018, .025), 1 - .35 * k / max(1, d / .031)) for k in range(int(d / .031))))


def foto(r, n, d):
    x = lambda f: pico(pasa(r.normal(size=int(.03 * SR)), f, f * 3) * np.exp(-S(.03) / .006))
    return junta(d, (.004, x(1800), 1), (.05 + .012 * n, x(2400), .8), (.02, golpecito(r, 900, .008, .05, .3), .5))


def brillo(r, n, d):
    return junta(d, *((t, campana(r.uniform(2200, 6800), .35, ((1, 1, 1), (2.01, .2, .4)), .07), r.uniform(.3, 1) * (1 - t / d)) for t in np.sort(r.uniform(0, d * .75, int(26 * d) + 4))))


def puerta(r, n, d):
    t = S(d)
    cuerpo = pasa(r.normal(size=len(t)), 180, 700) * np.exp(-t / .05)
    return junta(d, (.03, pico(cuerpo), 1), (.004, golpecito(r, 1300, .005, .05), .5), (.09, golpecito(r, 1900, .004, .05), .4))


def hoja(r, n, d):
    return pico(campana(2350 + 80 * n, d, ((1, .7, 1), (1.47, 1, .9), (2.09, .8, .8), (2.76, .6, .6), (3.9, .4, .4)), .16) * .6 + viento(r, d, 3000, 9000, .16, .5, .1))


def menu(r, n, d):
    a = (880, 988, 784, 1046, 932, 830)[n % 6]
    return notas([(0, a, .8), (.055, a * 1.5, 1)], d, .06, ((1, 1, 1), (3, .15, .5)))


def pajaros(r, n, d):
    q, t = [], .01
    while t < d - .1:
        m = S(r.uniform(.05, .12))
        f = r.uniform(3000, 4800) + r.uniform(300, 900) * np.sin(2 * np.pi * r.uniform(14, 34) * m) + r.uniform(-9000, 6000) * m
        q.append((t, np.sin(2 * np.pi * np.cumsum(f) / SR) * np.clip(np.sin(np.pi * m / m[-1]), 0, 1) ** 1.3, r.uniform(.4, 1)))
        t += r.uniform(.08, .3)
    return junta(d, *q)


def grillos(r, n, d):
    t = S(d)
    return np.sin(2 * np.pi * 4300 * t) * (np.sin(2 * np.pi * 34 * t) > 0) * (np.sin(2 * np.pi * 2.6 * t) > -.2) * .6 + pajaros(r, n, d) * .5


def agua(r, n, d):
    q = [(0, viento(r, d, 1500, 300, .2, .9, .3), 1)]
    for t in np.sort(r.uniform(.08, d * .8, int(14 * d) + 3)):
        m = S(.06)
        q.append((t, np.sin(2 * np.pi * np.cumsum(r.uniform(350, 800) * (1 + 9 * m)) / SR) * np.exp(-m / .015), r.uniform(.1, .4)))
    return junta(d, *q)


def caja(r, n, d):
    return junta(d, (.004, golpecito(r, 1700, .007, .06), .7), (.07, golpecito(r, 2300, .005, .05), .6), (.13, campana(2637, max(.1, d - .13), ((1, 1, 1), (1.5, .8, .9), (2.98, .4, .5)), .16), 1),
                 *((.16 + .035 * k, golpecito(r, r.uniform(4000, 6500), .004, .04, .2), .25) for k in range(4)))


def pasos(r, n, d):
    return junta(d, *((k * .42 + .004, pico(pasa(r.normal(size=int(.12 * SR)), 200, 1500) * np.exp(-S(.12) / .022)), 1) for k in range(int(d / .42) + 1)))


def martillo(r, n, d):
    return junta(d, *((k * .36 + .004, golpecito(r, 1150, .02, .2, .5), 1) for k in range(int(d / .36) + 1)))


def fuego(r, n, d):
    return pico(viento(r, d, 400, 3000, .3, 1, .35)) + .5 * pico(granos(r, d, 160, lambda u: .3 + u * (1 - u) * 3, 900, 8000))


def lluvia(r, n, d):
    return granos(r, d, 2600, lambda u: 1, 1500, 11000)


def vibra(r, n, d):
    t = S(d)
    return pasa(np.sign(np.sin(2 * np.pi * 172 * t)) * ((t % .5) < .32), 180, 1500)


def pita(r, n, d):
    t = S(d)
    return np.sin(2 * np.pi * (1000 + 180 * (n % 3)) * t) * ((t % .22) < .11) * .8


def aparece(r, n, d):
    return pico(viento(r, d, 700, 5200, .35, .6)) + .3 * junta(d, (.3 * d, campana(1568, d * .7, cae=.08), 1))


def tac(r, n, d):
    return golpecito(r, 4900, .002, min(d, .05), 1.2)


HACE = [
    ("click-mechanical-click", .3, mecanico), ("click-tic", .12, tac), ("click-dry", .07, seco), ("click-click", .07, seco), ("foley-computer-phone-mouse", .22, raton), ("foley-computer-phone-iphone-lock", .3, llave),
    ("foley-computer-phone-keyboard", .9, teclado), ("foley-computer-phone-phone-vibration", .9, vibra), ("foley-paper-paper-breaking", .6, rasga), ("foley-paper", .6, papel), ("pop-pop", .11, burbuja),
    ("pop-adrian-blips-blip", .16, pitido), ("foley-correct", .55, acierto), ("foley-error", .35, fallo), ("foley-vehicle-engine", 1.2, motor), ("foley-vehicle-door", .5, puerta),
    ("foley-clock-fast", .9, reloj_deprisa), ("foley-clock", .9, reloj), ("whoosh-soft-slide", .5, pasa_uno(900, 3800, .5, .6)), ("whoosh-swoosh", .55, pasa_uno(500, 5200, .36)), ("whoosh-swhooshes", .7, pasa_uno(650, 3300, .4)),
    ("whoosh-outs", .6, pasa_uno(3600, 420, .34)), ("whoosh-whooshes", .8, pasa_uno(320, 2100, .42, 1.0)), ("foley-aparecer", .6, aparece), ("riser", 1.0, sube), ("reverse", .9, atras),
    ("impact-hits-impacts-bell", 1.1, lambda r, n, d: campana(740, d, ((1, 1, 1), (2.76, .6, .6), (5.4, .3, .35), (1.19, .4, .8)), .4)), ("impact", .5, choque), ("foley-camera-flash-camera-dial", .4, rueda),
    ("foley-camera", .3, foto), ("foley-brillo", 1.0, brillo), ("foley-metalic", .7, hoja), ("foley-menu", .3, menu), ("foley-birds-cricket", 1.4, grillos), ("foley-birds", 1.2, pajaros), ("foley-water", 1.1, agua),
    ("dinero", .7, caja), ("foley-steps", .9, pasos), ("foley-construction", .8, martillo), ("foley-fire", .8, fuego), ("foley-rain", 1.4, lluvia), ("foley-beep", .5, pita),
]
CRECEN = {"whoosh-soft-slide", "whoosh-swoosh", "whoosh-swhooshes", "whoosh-outs", "whoosh-whooshes", "riser", "reverse", "foley-aparecer"}  # se hacen del largo que se pide; el resto, del suyo


def cual(nombre):
    return next((q for q in HACE if nombre.startswith(q[0])), None)


@functools.lru_cache(256)
def hecho(nombre, dura=None):
    q = cual(nombre)
    if not q:
        raise SystemExit(f"No sé hacer el sonido «{nombre}». Los que hay empiezan por: {', '.join(x[0] for x in HACE)}. O deja el tuyo, con ese nombre, en sonidos/")
    k, suyo, f = q
    d = max(.05, suyo if not dura else dura if k in CRECEN else min(dura, suyo))
    n = [int(x) for x in re.findall(r"\d+", nombre)]
    x = f(np.random.default_rng(zlib.crc32(nombre.encode())), n[0] if n else 0, d)
    x = sosfiltfilt(butter(3, 170, "high", fs=SR, output="sos"), np.r_[np.zeros(480), x, np.zeros(480)])[480:-480]
    b = min(len(x) // 4, int(.004 * SR))
    x[-b:] *= np.linspace(1, 0, b)
    x = pico(x)
    x.setflags(write=False)
    return x


if __name__ == "__main__":
    import subprocess
    from pathlib import Path
    c = Path(sys.argv[1])
    c.mkdir(parents=True, exist_ok=True)
    for k, _, _ in HACE:
        for n in ("1", "2", "3"):
            x = hecho({"pop-adrian-blips-blip": f"{k}-{600 + 110 * int(n)}hz"}.get(k, f"{k}-{n}"))
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", str(c / f"{k}-{n}.wav")], input=x.astype(np.float32).tobytes(), check=True)
    print(c)
