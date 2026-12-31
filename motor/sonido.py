"""El sonido de la edición boli blanco: SUCESOS sueltos sobre silencio, uno distinto por transición.

Es lo que hace el reel de referencia (medido suceso a suceso): el rotulador NO suena mientras la línea se mueve. Son ráfagas
de 0,1 a 0,2 s solo en los trazos que importan, y la mayoría de los trazos van en silencio. Lo que lleva el vídeo son las
transiciones, cada una con el suyo: un soplido que sube cuando el recorte se abre hacia arriba, un tono que cae cuando la
cámara baja, un clic en el salto de la ruleta… El guion visual declara la lista en `sonido(v)`; aquí están los instrumentos.

  python sonido.py guion.py voz.wav mezcla.wav --capas carpeta
"""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
from scipy.signal import butter, istft, sosfilt, sosfiltfilt, stft

sys.path.insert(0, str(Path(__file__).parent))
import ajustes  # noqa: E402
import foley  # noqa: E402
import recetas as RE  # noqa: E402

SR = 48000
db = lambda d: 10 ** (d / 20)
rms = lambda x: np.sqrt((x**2).mean() + 1e-12)
pico = lambda x: x / (np.abs(x).max() + 1e-9)
VOZ = -16.4  # a cuánto se pone la voz antes de mezclar


def lee(f):
    p = subprocess.run(["ffmpeg", "-v", "error", "-i", str(f), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True)
    return np.frombuffer(p.stdout, np.float32).astype(float)


def guarda(x, sal):
    x = np.atleast_2d(x.T).T
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", str(x.shape[1]), "-i", "-", "-c:a", "pcm_s24le", str(sal)], stdin=subprocess.PIPE)
    p.communicate(x.astype(np.float32).tobytes())


def filtra(x, lo, hi, orden=2, fase=False):
    k = [lo, hi] if lo and hi else (lo or hi)
    s = butter(orden, k, "band" if lo and hi else ("high" if lo else "low"), fs=SR, output="sos")
    return (sosfiltfilt if fase else sosfilt)(s, x)


# ── instrumentos: cada uno devuelve una onda con el pico en 1 ──
def loma(*olas):
    """La fuerza de un soplido a lo largo de su vida: una o varias olas (dónde, cuánto, ancho), con 0 al empezar y al acabar."""
    def f(u):
        y = sum(g * np.exp(-.5 * ((u - c) / a) ** 2) for c, g, a in olas)
        return y * np.clip(u / .06, 0, 1) * np.clip((1 - u) / .1, 0, 1)
    return f


def soplo(dura, desde, hasta, fuerza=loma((.55, 1, .2)), curva=lambda u: u, ancho=.75, grave=0.0, semilla=3):
    """Aire que se mueve: ruido con el centro viajando de `desde` a `hasta` (Hz). `ancho` en octavas. `grave`: cuánto cuerpo de 60 a 200 Hz."""
    n = int(dura * SR)
    r = np.random.default_rng(semilla)
    f, t, Z = stft(r.normal(size=n + 4096), SR, nperseg=2048, noverlap=1536)
    c = np.array([curva(min(1, u)) for u in t * SR / n])
    c = desde * (hasta / desde) ** c
    lf = np.log2(np.maximum(f, 20))[:, None] - np.log2(c)[None]
    # hacia los graves cae más despacio que hacia los agudos, como el aire de verdad
    x = istft(Z * np.exp(-.5 * (lf / np.where(lf < 0, ancho * 1.25, ancho)) ** 2) / np.sqrt(np.maximum(f, 60))[:, None], SR, nperseg=2048, noverlap=1536)[1][:n]
    u = np.arange(n) / n
    x = pico(x) * fuerza(u)
    if grave:
        g = filtra(r.normal(size=n + SR), 55, 190)[SR:] * fuerza(np.clip(u * 1.05, 0, 1))
        x = pico(x) + pico(g) * grave
    return pico(x)


def tono(dura, desde, hasta, curva=lambda u: u, salto=0, fuerza=None, brillo=.25, aire=0.0):
    """Un silbido que sube o baja. `salto`: a cuántos escalones por segundo, para que caiga a saltitos como en la gráfica del reel."""
    n = int(dura * SR)
    u = np.arange(n) / n
    k = np.floor(u * dura * salto) / (dura * salto) if salto else u
    c = np.interp(k, np.linspace(0, 1, 200), [curva(q) for q in np.linspace(0, 1, 200)])
    f = filtra(np.r_[np.full(SR // 10, desde), desde * (hasta / desde) ** c], None, 90, 1)[SR // 10:]
    a = 2 * np.pi * np.cumsum(f) / SR
    y = np.sin(a) + brillo * np.sin(2 * a) + brillo * .4 * np.sin(3 * a)
    if aire:
        y += aire * pico(soplo(dura, desde * 1.5, hasta * 1.5, lambda q: np.ones_like(q), curva))
    e = fuerza(u) if fuerza else np.clip(u / .08, 0, 1) * np.clip((1 - u) / .25, 0, 1)
    return pico(y * e)


def rafaga(dura=.14, semilla=5, tono=1.0):
    """El rotulador: un raspón corto con el color medido en el reel (0,6 a 2,4 kHz y cayendo) y el grano de la punta."""
    n = int(dura * SR)
    r = np.random.default_rng(semilla)
    w = lambda lo, hi: filtra(r.normal(size=n + 4800), lo * tono, hi * tono)[4800:]
    x = w(700, 2300) + w(260, 700) * .7 + w(2300, 6500) * .35 + w(6500, 12000) * .08
    g = filtra(r.normal(size=n + 4800), None, 110)[4800:]
    u = np.arange(n) / n
    return pico(x * (1 + .5 * np.clip(g / rms(g), -1.6, 1.6)).clip(.1) * np.sin(np.pi * u ** .7) ** .8)


def golpe(dura=.5, desde=110, hasta=42, chasquido=.25):
    """Un golpe grave: la nota se cae en unos milisegundos."""
    t = np.arange(int(dura * SR)) / SR
    f = hasta + (desde - hasta) * np.exp(-t * 26)
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 4.2 / dura)
    c = filtra(np.random.default_rng(8).normal(size=len(t)), 900, 5000) * np.exp(-t * 160)
    return pico(pico(y) + chasquido * pico(c))


def bib(nombre, a=0.0, dura=None, velo=1.0, sube=.004, baja=.04, corte=None):
    """Un efecto por su nombre (`foley.py`), más agudo y corto con `velo` > 1, y con `corte` = (grave, agudo) para afinarle el color. `a` y `dura`: el trozo que se usa, si el
    sonido es tuyo (`sonidos/`); los fabricados empiezan siempre en su golpe y duran `dura` como mucho."""
    if f := ajustes.busca_sonido(nombre):
        x = lee(f)
        x = x[int(a * SR):int((a + dura) * SR) if dura else None]
    else:
        x = foley.hecho(nombre, dura)
    if velo != 1:
        x = np.interp(np.arange(0, len(x) - 1, velo), np.arange(len(x)), x)
    if corte:
        x = filtra(x, *corte)
    t = np.arange(len(x)) / SR
    return pico(x * np.clip(t / sube, 0, 1) * np.clip((t[-1] - t) / baja, 0, 1))


def fuerte(x):
    """Lo que miden sus 50 ms más fuertes."""
    c = np.cumsum(np.r_[0, np.pad(x, (0, 2400)) ** 2])
    return np.sqrt((c[2400:] - c[:-2400]).max() / 2400 + 1e-12)


def cima(x):
    """El segundo en que un sonido pega más fuerte."""
    return float(np.argmax(filtra(np.abs(x), None, 14, 1, True))) / SR


class S:
    """Un suceso: el sonido `x` en `t`, a `nivel` dB respecto a la VOZ (sus 50 ms más fuertes contra lo que mide la voz al hablar).

    Medido así en el reel: tensión y fogonazo −4,5, tono que cae −15, rotulador −21, detalles −21 a −23. Más fuerte cansa.
    Los graves no cuentan en la medida (en el móvil no se oyen) salvo con `graves=True`.
    `ancla`: "inicio" lo pone empezando en `t`; "cima" pone ahí su punto más fuerte. `lado`: de −1 (izquierda) a 1, o (de, a) si se mueve.
    `tipo`: la familia, para comprobar que dos transiciones seguidas no suenan igual y cuánto tiempo ocupa el rotulador.
    """

    def __init__(self, tipo, t, x, nivel, ancla="inicio", lado=0.0, graves=False):
        x = x / fuerte(x if graves else filtra(x, 200, None))
        self.tipo, self.x, self.nivel, self.lado = tipo, x, nivel + VOZ, lado
        self.t = t - (cima(x) if ancla == "cima" else 0)
        self.dura = len(x) / SR

    def onda(self):
        x = self.x * db(self.nivel)
        a, b = self.lado if isinstance(self.lado, tuple) else (self.lado, self.lado)
        p = (np.linspace(a, b, len(x)) + 1) * np.pi / 4
        return np.stack([x * np.cos(p), x * np.sin(p)], 1) * np.sqrt(2)

    def pinta(self, y, desde=0.0):
        i = int(round((self.t - desde) * SR))
        z = self.onda()
        z, i = z[max(0, -i):], max(0, i)
        m = min(len(z), len(y) - i)
        if m > 0:
            y[i:i + m] += z[:m]


class Cambio:
    """El sonido de una transición: varios sucesos que se calibran JUNTOS, con sus niveles solo de reparto entre ellos.

    `nivel`: lo que mide el conjunto respecto a la voz, sin graves (en el reel, −9 a −13; solo el fogonazo sube a −4,5).
    Los graves quedan como mucho 4 dB por encima de eso.
    """

    def __init__(self, tipo, nivel, *sucesos):
        self.tipo, self.nivel, self.t = tipo, nivel, min(s.t for s in sucesos)
        self.dura = max(s.t + s.dura for s in sucesos) - self.t
        y = np.zeros((int(self.dura * SR) + 2400, 2))
        for s in sucesos:
            s.pinta(y, self.t)
        hi = np.stack([filtra(c, 200, None, fase=True) for c in y.T], 1)
        lo = y - hi
        g = db(nivel + VOZ) / fuerte(hi.mean(1))
        hi, lo, k = hi * g, lo * g, 1.0
        while fuerte((hi + lo * k).mean(1)) > db(nivel + VOZ + 4) and k > .05:
            k *= .93
        self.y = hi + lo * k

    def pinta(self, y, desde=0.0):
        i = int(round((self.t - desde) * SR))
        z, i = self.y[max(0, -i):], max(0, i)
        m = min(len(z), len(y) - i)
        y[i:i + m] += z[:m]


def base(n, entra, fin, bpm=74.5, hondo=(), nivel=-29.0, semilla=9):
    """Ritmo de fondo sintetizado (sin derechos): bombo, palma, platillo con balanceo y un colchón grave. Entra de golpe en `entra`.

    `hondo`: [(desde, hasta)] tramos en los que se oye como desde debajo del agua.
    """
    r = np.random.default_rng(semilla)
    P = 60 / bpm
    y, col = np.zeros(n), np.zeros(n)

    def pon(y, x, t, g=1.0):
        i = int(t * SR)
        m = min(len(x), len(y) - i)
        if m > 0:
            y[i:i + m] += x[:m] * g
    t = np.arange(int(.42 * SR)) / SR
    bombo = np.tanh(1.6 * np.sin(2 * np.pi * np.cumsum(44 + 70 * np.exp(-t * 38)) / SR) * np.exp(-t * 8.5))
    t = np.arange(int(.24 * SR)) / SR
    ruido = filtra(r.normal(size=len(t)), 1000, 5400)
    palma = ruido * (np.exp(-t * 30) + .6 * np.exp(-((t - .012) * 190) ** 2)) * .42 + np.sin(2 * np.pi * 182 * t) * np.exp(-t * 34) * .3
    t = np.arange(int(.06 * SR)) / SR
    plat = filtra(r.normal(size=len(t)), 7500, 14000) * np.exp(-t * 80) * .32
    k = 0
    while entra + k * P / 4 < fin:
        q = k % 16
        s = entra + k * P / 4 + (.03 if q % 4 == 2 else 0) + (.02 if q % 2 else 0)
        if q in (0, 7, 10):
            pon(y, bombo, s, {0: 1.0, 7: .5, 10: .75}[q])
        if q in (4, 12):
            pon(y, palma, s, .6)
        if q % 2 == 0:
            pon(y, plat, s, .34 if q % 4 else .2)
        k += 1
    D, i = P * 4, 0
    while entra + i * D < fin:
        t = np.arange(int((D + .4) * SR)) / SR
        ac = ((41.2, 82.41, 123.47, 196.0), (41.2, 82.41, 130.81, 196.0), (43.65, 87.31, 130.81, 220.0), (36.71, 73.42, 110.0, 174.61))[i % 4]
        a = sum(np.sin(2 * np.pi * f * d * t + r.uniform(0, 6)) / (1 + j * .5) for j, f in enumerate(ac) for d in (.997, 1.003))
        pon(col, a * np.minimum(1, t / .05) * np.minimum(1, (t[-1] - t) / .4), entra + i * D)
        i += 1
    y = y / rms(y) + filtra(col, 38, 700) / rms(col) * .8
    t = np.arange(n) / SR
    y *= db(nivel) * np.clip((t - entra + .002) / .004, 0, 1) * np.clip((fin - t) / .06, 0, 1)
    if hondo:
        k = np.zeros(n)
        for a, b in hondo:
            k = np.maximum(k, np.clip((t - a) / .25, 0, 1) * np.clip((b - t) / .25, 0, 1))
        y = y * (1 - k) + filtra(y, None, 210, 2) * 1.15 * k
    return y


def nivel_lufs(f):
    e = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(f), "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
    return float(e.rsplit("I:", 1)[1].split("LUFS")[0])


def pico_publicado(f):
    """El pico real, en dBTP, de `f` ya comprimido como se publica: el AAC a veces se pasa del que tenía el sonido sin comprimir."""
    aac = f.with_name("." + f.stem + "-pico.m4a")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(f), "-c:a", "aac", "-b:a", "320k", "-ar", "48000", str(aac)], check=True)
    e = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(aac), "-af", "ebur128=peak=true:framelog=quiet", "-f", "null", "-"], capture_output=True, text=True).stderr
    aac.unlink()
    return float(e.rsplit("Peak:", 1)[1].split("dBFS")[0])


def cierra(x, sal, lufs=-14.0, limite=.80):
    """Al volumen de publicar; el limitador se come algo, así que se vuelve a medir hasta clavarlo. Si al comprimirlo el pico pasa de −1 dBTP, se limita un poco antes."""
    crudo = sal.with_name("." + sal.stem + "-crudo.wav")
    guarda(x, crudo)
    g0 = lufs - nivel_lufs(crudo)
    for tope in (limite, limite * .95, limite * .9, limite * .82):
        g = g0
        for _ in range(3):
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(crudo), "-af", f"volume={g:.2f}dB,alimiter=limit={tope:.3f}:level=false:attack=3:release=60", "-ac", "2", "-c:a", "pcm_s24le", str(sal)], check=True)
            g += lufs - nivel_lufs(sal)
        if pico_publicado(sal) <= -1:
            break
    crudo.unlink()


def sube_arranque(voz, g):
    """Los hooks que no son el 1 son otra toma, a veces dicha más bajo: si su voz se queda corta respecto a la del cuerpo, se sube hasta igualarla (5 dB como mucho). Si va más
    fuerte, se deja: que el arranque tenga más fuerza que el resto es bueno."""
    if g is None or getattr(g, "hook", 1) == 1:
        return 1.0
    c = int((g.cuerpo + g.dt) * SR)
    fuerza = lambda x: np.percentile([rms(x[i:i + 2400]) for i in range(0, len(x) - 2400, 2400)], 70)
    falta = 20 * np.log10(fuerza(voz[c:]) / fuerza(voz[:c]))
    if falta < 1.5:
        return 1.0
    print(f"arranque: su voz va {falta:.1f} dB por debajo de la del cuerpo; se sube {min(falta, 5):.1f}")
    return db(np.clip((c - np.arange(len(voz))) / (.02 * SR), 0, 1) * min(falta, 5))


def huella(x):
    """Cómo es un sonido, sin su volumen: energía por banda y por momento, en 24 bandas y 16 momentos."""
    f, _, Z = stft(np.pad(x, 2048), SR, nperseg=2048, noverlap=1536)
    b = np.geomspace(90, 14000, 25)
    e = np.array([(np.abs(Z[(f >= a) & (f < c)]) ** 2).sum(0) if ((f >= a) & (f < c)).any() else 0 * Z[0].real for a, c in zip(b, b[1:])])
    e = np.array([np.interp(np.linspace(0, 1, 16), np.linspace(0, 1, e.shape[1]), q) for q in e])
    d = 10 * np.log10(e / e.max() + 1e-4)
    return (d - d.mean()) / d.std()


def repasa(sucesos, efe, capas, dura):
    """Lo que se mide en el reel, medido en la mezcla de efectos ya hecha: cuánto suena el rotulador, a cuánto queda cada transición
    respecto a la voz y si dos seguidas se parecen de oído (1 = la misma)."""
    r = sum(s.dura for s in sucesos if s.tipo == "rotulador")
    for x in capas:
        e = np.sqrt(np.convolve(x ** 2, np.ones(2400) / 2400, "same"))[::480]
        r += float((e > db(VOZ - 30)).sum()) / 100
    print(f"rotulador (contando entera la capa que se conserva): {r:.1f} s de {dura:.1f}, {100 * r / dura:.0f} %")
    tr, ant = sorted((s for s in sucesos if type(s).__name__ == "Cambio"), key=lambda s: s.t), None
    for s in tr:
        x = efe[max(0, int(s.t * SR)):int((s.t + s.dura) * SR)].mean(1)
        a, b = (20 * np.log10(fuerte(q)) - VOZ for q in (x, filtra(x, 200, None)))
        h = huella(s.y.mean(1))
        par = f"{(h * ant).mean():.2f}" if ant is not None else "  · "
        print(f"  {s.t:6.2f} s  {s.tipo:24s} {a:+6.1f} dB en total · {b:+6.1f} sin graves · parecido a la anterior {par}" + ("   <-- FUERTE" if b > -7 and s.nivel < -7 or a > -3.5 and s.nivel < -7 else ""))
        ant = h


if __name__ == "__main__":
    import montar
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("guion")
    ap.add_argument("voz")
    ap.add_argument("salida")
    ap.add_argument("--lufs", type=float, default=-14.0)
    ap.add_argument("--capas", help="carpeta donde dejar además cada capa por separado")
    a = ap.parse_args()
    vid, q = montar.con_sonido(a.guion)
    n = int(vid.dura * SR)
    voz = lee(getattr(getattr(vid, "g", None), "audio", a.voz) if os.environ.get("BOLI_VARIA") else a.voz)[:n]  # con las pausas de cada versión, la suya
    voz = np.r_[voz, np.zeros(n - len(voz))]
    voz = voz / np.percentile([rms(voz[i:i + 2400]) for i in range(0, n - 2400, 2400)], 70) * db(VOZ)
    voz *= sube_arranque(voz, getattr(vid, "g", None))
    efe = np.zeros((n, 2))
    for s in q["sucesos"]:
        s.pinta(efe)
    efe = np.stack([filtra(c, 170, None, 4) for c in efe.T], 1)  # los golpes, sin los graves: en un móvil no se oyen como golpe, se oyen como un zumbido
    if RE.ESPEJO:  # lo que cruza la pantalla, al revés
        efe = efe[:, ::-1]
    repasa(q["sucesos"], efe, q.get("capas", ()), vid.dura)
    for x in q.get("capas", ()):  # sonido ya hecho que se conserva tal cual
        efe += x[:n, None]
    mus = base(n, fin=vid.dura, **q["base"]) if q.get("base") else np.zeros(n)
    sal = Path(a.salida)

    def remata(x, sal):
        cierra(x, sal, a.lufs)
        print(sal, "LUFS", nivel_lufs(sal))
    remata(voz[:, None] + efe + mus[:, None], sal)
    if a.capas:
        c = Path(a.capas)
        c.mkdir(parents=True, exist_ok=True)
        for k, x in (("efectos", efe), ("base", mus), ("voz", voz)):
            guarda(x, c / f"{k}.wav")
        (c / "hondo.json").write_text(json.dumps((q.get("base") or {}).get("hondo", [])))  # para la canción: ./boli musica
        remata(voz[:, None] + efe, c / "sin-musica.wav")
