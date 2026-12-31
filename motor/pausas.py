"""Las pausas de cada versión: el mismo cuerpo, dicho igual, pero ninguna pausa dura lo mismo en dos versiones. Va con la variación (`varia.py`).

  ./boli pausas VIDEO          mide, saca lo que haga falta del bruto, reparte y enseña la tabla (`./boli exporta VIDEO --numero N` lo hace solo la primera vez)
  python pausas.py GUION.py    lo mismo

Se mide el silencio en la voz: el de cada empalme entre dos tomas del cuerpo (la cola de una y el principio de la siguiente) y el de cada hueco de 150 ms o más dentro de una toma.
A cada versión le toca un número de fotogramas distinto, de −4 a +2 (33 ms cada uno). Las palabras no se tocan: a cada lado se deja un margen, y la pausa no baja de 60 ms.
  empalme, de menos   se quitan los últimos fotogramas de la cola y, si no llega, los primeros de la toma siguiente
  empalme, de más     se devuelven del bruto, imagen y voz (como las asas), si ahí también hay silencio. Sin bruto, no se alarga
  dentro de una toma  solo se quita: la voz, del centro del hueco y con un fundido; la imagen, un fotograma de cada pocos a lo largo del hueco, para que no dé un salto
Imagen, voz, palabras, subtítulos, línea y sonidos salen del mismo reparto: `g.toma`, `g.en` y `g.c` ya dan el segundo de cada versión. Un guion que lea la voz por su cuenta la tiene en `g.audio`.

El hook no se toca (ya es distinto en cada versión). Sin `BOLI_VARIA`, nada de esto se usa. Con `BOLI_PAUSAS=0` se queda la variación sin las pausas.
"""
import json
import math
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

LETRAS = "ABCDE"
LETRA = os.environ.get("BOLI_VARIA") or ""
ACTIVA = bool(LETRA) and os.environ.get("BOLI_PAUSAS", "1") != "0"
SR, F = 48000, 1600  # muestras por fotograma
MINIMA, MARGEN, PRINCIPIO, HUECO = .060, .030, .015, .150  # segundos
MENOS, MAS, LARGA = 4, 2, .260  # fotogramas; una pausa ya larga no se alarga


def lee(f, desde=None, dura=None):
    o = ["ffmpeg", "-v", "error"] + (["-ss", f"{desde:.6f}", "-t", f"{dura:.6f}"] if dura else [])
    x = np.frombuffer(subprocess.run(o + ["-i", str(f), "-map", "0:a:0", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout, np.float32)
    if dura:
        n = round(dura * SR)
        x = np.r_[x[:n], np.zeros(max(0, n - len(x)), np.float32)]
    return x


def nivel(x, paso=240):
    x = x[:len(x) // paso * paso].reshape(-1, paso).astype(float)
    return 20 * np.log10(np.sqrt((x ** 2).mean(1)) + 1e-7)


def habla(x, tope):
    """Por cada 5 ms, si suena algo: una palabra o la respiración. Un chasquido suelto de 5 ms no cuenta."""
    v = nivel(x) > tope
    return v & (np.r_[False, v[:-1]] | np.r_[v[1:], False])


def cuerpo(A):
    """Las tomas del cuerpo, de la carpeta del hook 1."""
    tr = json.loads((A / "tramos.json").read_text())
    for h in (2, 3, 4, 5):
        q = A.with_name(f"{A.name}-h{h}") / "hook.json"
        if q.exists():
            e = json.loads(q.read_text())["cuerpo"]
            break
    else:
        e = tr[1]["t"] if len(tr) > 1 else 0
    return tr, [i for i, q in enumerate(tr) if q["n"] and q["t"] >= e]


def bruto(A):
    try:
        f = Path(json.loads((A / "origen.json").read_text())["bruto"])
        return f if f.exists() else None
    except (OSError, KeyError, TypeError, ValueError):
        return None


def mide(A):
    """Los huecos: [{tipo, tomas, segundo, pausa, menos, mas, …}]. `menos` y `mas`: los fotogramas que se le pueden quitar y devolver."""
    tr, C = cuerpo(A)
    x, B, o = lee(A / "audio/corte.wav"), bruto(A), []
    tope = np.percentile(nivel(x[tr[C[0]]["t"] * F:]), 90) - 26
    suya = lambda i: x[tr[i]["t"] * F:(tr[i]["t"] + tr[i]["n"]) * F]
    voz = {i: habla(suya(i), tope) for i in C}

    def de_mas(i, lado):
        """Los fotogramas del bruto, justo después (z) o antes (a) de la toma, que siguen en silencio."""
        if not B:
            return 0
        q, d = tr[i], (MAS + 1) / 30
        if lado == "a" and q["ini"] < .8:
            return 0
        v = habla(lee(B, q["fin"] if lado == "z" else q["ini"] - d, d), tope)
        v = v if lado == "z" else v[::-1]
        libre = (int(np.argmax(v)) if v.any() else len(v)) * .005
        return max(0, min(MAS, int((libre - .010) * 30)))
    for i, j in zip(C, C[1:]):
        a, b = voz[i], voz[j]
        if not a.any() or not b.any() or tr[j]["t"] != tr[i]["t"] + tr[i]["n"]:
            continue
        cola, cabeza = float(np.argmax(a[::-1])) * .005, float(np.argmax(b)) * .005
        p = cola + cabeza
        z, k = max(0, int((cola - MARGEN) * 30 + 1e-6)), max(0, int((cabeza - PRINCIPIO) * 30 + 1e-6))
        menos = max(0, min(MENOS, z + k, int((p - MINIMA) * 30 + 1e-6)))
        mz, ma = (de_mas(i, "z"), de_mas(j, "a")) if p < LARGA else (0, 0)
        o.append(dict(tipo="empalme", tomas=[i, j], segundo=round(tr[j]["t"] / 30, 2), calla=[round(tr[j]["t"] / 30 - cola, 3), round(tr[j]["t"] / 30 + cabeza, 3)], pausa=round(p * 1000), menos=menos, mas=min(MAS, mz + ma), cola=z, mz=mz))
    for i in C:
        v, k = voz[i], 0
        while k < len(v):
            if v[k]:
                k += 1
                continue
            m = k
            while m < len(v) and not v[m]:
                m += 1
            L = (m - k) * .005
            if k and m < len(v) and L >= HUECO:
                o.append(dict(tipo="dentro", tomas=[i], segundo=round(tr[i]["t"] / 30 + (k + m) * .0025, 2), calla=[round(tr[i]["t"] / 30 + k * .005, 3), round(tr[i]["t"] / 30 + m * .005, 3)], pausa=round(L * 1000), menos=min(MENOS, int((L - MINIMA) * 30 + 1e-6)), mas=0,
                              va=[round((k * .005 + MARGEN) * 30, 3), round((m * .005 - MARGEN) * 30, 3)]))
            k = m
    return sorted(o, key=lambda q: q["segundo"])


def reparte(A, H):
    """Cuántos fotogramas le tocan a cada versión en cada hueco: cinco números seguidos, uno para cada una, lo más cerca de 0 que se pueda."""
    r = np.random.default_rng(sum(ord(c) * (k + 1) for k, c in enumerate(A.name)))
    for q in H:
        lo, hi = -q["menos"], q["mas"]
        ds = list(range(lo, hi + 1))
        if len(ds) > 5:
            a = min(range(lo, hi - 3), key=lambda a: abs(a + 2))
            ds = list(range(a, a + 5))
        orden = [int(ds[k % len(ds)]) for k in r.permutation(5)]
        q["cambia"] = dict(zip(LETRAS, orden))
        q["distintas"] = len(set(orden))
    return H


def plan(A):
    f = A / "pausas/plan.json"
    return json.loads(f.read_text()) if f.exists() else None


def carpetas(A):
    return [A] + [B for h in (2, 3, 4, 5) if (B := A.with_name(f"{A.name}-h{h}")).exists() and (B / "hook.json").exists()]


def al_dia(A):
    """Si está hecho para todos los hooks y con el corte de ahora."""
    f = A / "pausas/plan.json"
    return f.exists() and all((B / f"pausas/{L}.wav").exists() and all((B / x).stat().st_mtime <= (B / f"pausas/{L}.wav").stat().st_mtime for x in ("audio/corte.wav", "tramos.json")) for B in carpetas(A) for L in LETRAS)


def tomas(A, L, H):
    """Por toma del cuerpo: `de` y `a`, los fotogramas suyos con los que empieza y acaba (negativo o pasado del final: del bruto), y `quita`: [(desde, cuántos)] en la voz y `sin`: los que no se ven."""
    tr, C = cuerpo(A)
    o = {i: dict(de=0, a=tr[i]["n"], quita=[], sin=[]) for i in C}
    for q in H:
        d = q["cambia"][L]
        if q["tipo"] == "dentro":
            if d:
                k, (x, y) = -d, q["va"]
                t = o[q["tomas"][0]]
                t["quita"].append(((x + y) / 2 - k / 2, k))
                f0, f1 = math.ceil(x), max(math.ceil(x) + k, math.floor(y))
                t["sin"] += sorted({int(f0 + (s + .5) * (f1 - f0) / k) for s in range(k)})
            continue
        i, j = q["tomas"]
        if d < 0:
            z = min(-d, q["cola"])
            o[i]["a"] -= z
            o[j]["de"] += -d - z
        else:
            z = min(d, q["mz"])
            o[i]["a"] += z
            o[j]["de"] -= d - z
    for i, t in o.items():
        t["mapa"] = [k for k in range(t["de"], t["a"]) if k not in t["sin"]]
        assert len(t["mapa"]) == t["a"] - t["de"] - sum(k for _, k in t["quita"]), (i, t)
    return o


class Reloj:
    """El segundo de cada versión que corresponde a un segundo del vídeo del hook 1."""

    def __init__(self, A, L, H):
        self.tr, self.C = cuerpo(A)
        self.q, self.t = tomas(A, L, H), {}
        n = self.tr[self.C[0]]["t"]
        for i in self.C:
            self.t[i] = n
            n += len(self.q[i]["mapa"])
        self.fin, self.calla = n, [q["calla"] for q in H]

    def __call__(self, t):
        f = t * 30
        if f < self.tr[self.C[0]]["t"]:
            return t
        i = max(k for k in self.C if self.tr[k]["t"] <= f + 1e-6)
        q, r = self.q[i], f - self.tr[i]["t"]
        r2 = r - q["de"] - sum(min(max(r - x, 0), k) for x, k in q["quita"])
        return (self.t[i] + (min(max(r2, 0), len(q["mapa"])) if r <= self.tr[i]["n"] else r2)) / 30


    def palabra(self, w):
        """La palabra en su sitio. Si quien escucha le puso el principio (o el final) dentro de un silencio, se cuenta desde donde de verdad empieza (o deja) de sonar, y sale tan antes o tan después como salía."""
        t, f = self(w["t"]), self(w["f"])
        for a, b in self.calla:
            if a < w["t"] < b < w["f"]:
                t = self(b) - (b - w["t"])
            if w["t"] < a < w["f"] < b:
                f = self(a) + w["f"] - a
        return dict(w, t=t, f=max(f, t + .02))


def funde(x, y, n):
    """Dos trozos seguidos que comparten `n` muestras."""
    if not n:
        return np.r_[x, y]
    k = np.linspace(0, 1, n, dtype=np.float32)
    return np.r_[x[:-n], x[-n:] * (1 - k) + y[:n] * k, y[n:]]


def suena(A, L, H):
    """La voz del cuerpo con las pausas de esa versión."""
    tr, C = cuerpo(A)
    x, B, R, o = lee(A / "audio/corte.wav"), bruto(A), Reloj(A, L, H), []
    for i in C:
        q, a = R.q[i], tr[i]["t"] * F
        y = x[a:a + tr[i]["n"] * F]
        if len(y) < tr[i]["n"] * F:
            y = np.r_[y, np.zeros(tr[i]["n"] * F - len(y), np.float32)]
        k = 192  # 4 ms
        if q["de"] < 0:
            e = lee(B, tr[i]["ini"] + q["de"] / 30, -q["de"] / 30 + k / SR)
            y = funde(e, y, k)
        else:
            y = y[q["de"] * F:]
        if q["a"] > tr[i]["n"]:
            e = lee(B, tr[i]["fin"] - k / SR, (q["a"] - tr[i]["n"]) / 30 + k / SR)
            y = funde(y, e, k)
        elif q["a"] < tr[i]["n"]:
            y = y[:len(y) - (tr[i]["n"] - q["a"]) * F]
        for d, k in sorted(q["quita"], reverse=True):  # de atrás adelante: lo de delante no se mueve
            p, m, h = round((d - q["de"]) * F), k * F, 240  # fundido de 10 ms, dentro del silencio
            y = funde(y[:p + h], y[p + m - h:], 2 * h)
        assert len(y) == len(q["mapa"]) * F, (i, len(y) / F, len(q["mapa"]))
        y = y.copy()
        for s in ((0, 144), (len(y), -144)) if q["de"] or q["a"] != tr[i]["n"] else ():  # 3 ms, en silencio
            u = np.linspace(0, 1, 144, dtype=np.float32)
            if s[1] > 0 and q["de"]:
                y[:144] *= u
            if s[1] < 0 and q["a"] != tr[i]["n"]:
                y[-144:] *= u[::-1]
        o.append(y)
    return np.concatenate(o)


def guarda(x, f):
    import scipy.io.wavfile as wav
    t = f.with_name(f".{f.stem}-{os.getpid()}.wav")
    wav.write(t, SR, (np.clip(x, -1, 1) * 32767).round().astype(np.int16))
    t.replace(f)


def prepara(A, di=print):
    """Lo mide y lo deja todo en `pausas/` de la carpeta de cada hook: el reparto, la voz de cada versión y los fotogramas devueltos."""
    import sys
    sys.path.append(str(__import__("ajustes").AQUI / "corte"))
    import prepara as PR
    H, D = reparte(A, mide(A)), A / "pausas"
    D.mkdir(exist_ok=True)
    tr, C = cuerpo(A)
    hacen = sorted({f"{i:02d}{'a' if q['de'] < 0 else 'z'}" for L in LETRAS for i, q in tomas(A, L, H).items() for _ in (0,) if q["de"] < 0} | {f"{i:02d}z" for L in LETRAS for i, q in tomas(A, L, H).items() if q["a"] > tr[i]["n"]})
    for n in hacen:
        if (D / f"{n}.mp4").exists() and (D / f"{n}.gray").exists():
            continue
        q = tr[int(n[:-1])]
        with tempfile.TemporaryDirectory(dir=D) as t:
            t = Path(t)
            (t / "planos").mkdir(), (t / "mate").mkdir()
            PR.plano(bruto(A), q["ini"] - PR.ASA / 30 if n[-1] == "a" else q["fin"], PR.ASA, t, n)
            for f in (t / f"planos/{n}.mp4", t / f"mate/{n}.gray", t / f"mate/{n}.txt"):
                f.replace(D / f.name)
    voces = {L: suena(A, L, H) for L in LETRAS}
    for B in carpetas(A):
        E = B / "pausas"
        E.mkdir(exist_ok=True)
        n = tr[C[0]]["t"] if B == A else json.loads((B / "hook.json").read_text())["empieza"]
        h = lee(B / "audio/corte.wav")[:n * F]
        for L in LETRAS:
            guarda(np.r_[h, voces[L]], E / f"{L}.wav")
        if B != A:
            for f in D.glob("??[az].*"):
                q = E / f.name
                q.unlink(missing_ok=True)
                q.symlink_to(f.resolve())
    t = D / ".plan.json"
    t.write_text(json.dumps(H, ensure_ascii=False, indent=1))
    t.replace(D / "plan.json")
    di(tabla(A, H))
    return H


def tabla(A, H, vel=None):
    """Lo que dura cada pausa en cada versión, en milisegundos (sin contar la velocidad de su receta; con `vel`, ya con ella)."""
    vel = vel or dict.fromkeys(LETRAS, 1)
    o = ["  segundo  dónde        " + "".join(f"{L:>6}" for L in LETRAS)]
    for q in H:
        o.append(f"  {q['segundo']:7.2f}  {q['tipo']:<8} {'-'.join(map(str, q['tomas'])):<5}" + "".join(f"{(q['pausa'] + q['cambia'][L] * 1000 / 30) / vel[L]:6.0f}" for L in LETRAS) + ("" if q["distintas"] == 5 else f"   solo {q['distintas']} distintas"))
    listas = {L: tuple(q["cambia"][L] for q in H) for L in LETRAS}
    iguales = {f"{a}{b}": sum(x == y for x, y in zip(listas[a], listas[b])) for k, a in enumerate(LETRAS) for b in LETRAS[k + 1:]}
    o.append(f"  {len(H)} pausas · distintas en las cinco: {sum(q['distintas'] == 5 for q in H)} · sin silencio para cambiar: {sum(q['distintas'] == 1 for q in H)} · pausas iguales por pareja: {iguales}")
    o.append("  cambio de duración (s): " + ", ".join(f"{L} {sum(listas[L]) / 30:+.2f}" for L in LETRAS))
    if len(set(listas.values())) < 5 and H:
        o.append("  el vídeo tiene pocas pausas para que las cinco versiones salgan todas distintas: en lo demás sí cambian")
    return "\n".join(o)


def comprueba(A, di=print):
    """Lo que se desvían la voz, la imagen y los subtítulos en cada palabra del cuerpo, versión a versión, contra el vídeo sin pausas. Devuelve si está todo en su sitio.
    Voz: se busca cada palabra del original en la voz de la versión, alrededor de donde tiene que estar. Imagen: el fotograma del plano que se ve cuando suena cada muestra de la palabra."""
    H, (tr, C), bien = plan(A), cuerpo(A), True
    nace = lambda w: next((b for a, b in (q["calla"] for q in H) if a <= w["t"] < b < w["f"]), w["t"])  # donde empieza a sonar
    acaba = lambda w: next((a for a, _ in (q["calla"] for q in H) if nace(w) < a < w["f"]), w["f"])
    x = lee(A / "audio/corte.wav")
    ws = [w for w in json.loads((A / "palabras.json").read_text()) if w["t"] * 30 >= tr[C[0]]["t"]]
    ok = habla(x, np.percentile(nivel(x[tr[C[0]]["t"] * F:]), 90) - 26)
    for L in LETRAS:
        R, y, voz, img, sub = Reloj(A, L, H), lee(A / f"pausas/{L}.wav"), [], [], []
        for w in ws:
            a, b = round(nace(w) * SR), round(max(acaba(w), nace(w) + .06) * SR)
            p = x[a:b]
            if not ok[a // 240:b // 240].any():
                continue
            m = nace(w) if not any(q["calla"][0] == w["t"] for q in H) else w["t"]  # si el silencio empieza justo donde el subtítulo, el subtítulo sale donde acaba la palabra de antes
            sub.append((abs((R(m) - R.palabra(w)["t"]) - (m - w["t"])) * 1000, w["p"], w["t"]))
            c, m = round(R(nace(w) + .02) * SR) - round(.02 * SR), 1440  # se busca 30 ms a cada lado
            q = y[max(0, c - m):c + len(p) + m]
            if c < m or len(q) < len(p) + 2 * m:
                continue
            n = 1 << (len(q) + len(p)).bit_length()
            r = np.fft.irfft(np.fft.rfft(q, n) * np.conj(np.fft.rfft(p, n)), n)[:2 * m + 1]
            e = np.r_[0, np.cumsum(q.astype(float) ** 2)]
            r = r / np.sqrt(e[len(p):len(p) + 2 * m + 1] - e[:2 * m + 1] + 1e-9)  # sin esto gana lo que suena más fuerte, no lo que más se parece
            voz.append((0.0 if r[m] >= .97 * r.max() else abs(int(np.argmax(r)) - m) / 48, w["p"], w["t"]))  # una vocal corta se parece a sí misma un periodo después
        for i in C:  # donde se habla: qué fotograma del plano se ve y cuál suena
            M_, t0 = R.q[i]["mapa"], tr[i]["t"]
            for k, f in enumerate(M_):
                if 0 <= f < tr[i]["n"] and ok[int((t0 + f) * 20 / 3):int((t0 + f + 1) * 20 / 3)].all():
                    img.append((abs(R((t0 + f + .5) / 30) * 30 - R.t[i] - k - .5) * 1000 / 30, f"toma {i}", (t0 + f) / 30))
        v, g, u = max(voz), max(img), max(sub)
        mal = v[0] > 5 or g[0] > 34 or u[0] > 34
        bien &= not mal
        di(f"  {L}: {len(voz)} palabras · voz: mediana {np.median([q[0] for q in voz]):.1f} ms, la peor {v[0]:.1f} («{v[1]}», {v[2]:.2f} s) · labios: mediana {np.median([q[0] for q in img]):.1f} ms, el peor {g[0]:.1f} ({g[1]}, {g[2]:.2f} s) · subtítulos: mediana {np.median([q[0] for q in sub]):.1f} ms, el peor {u[0]:.1f} («{u[1]}»){'  A MIRAR' if mal else ''}")
    return bien


def aplica(g, A):
    """En una guía recién leída, las tomas del cuerpo como las de esta versión. Devuelve el reloj."""
    H = plan(A)
    if H is None:
        raise SystemExit(f"Faltan las pausas de cada versión: ./boli pausas {A.name}")
    R = Reloj(A, LETRA, H)
    d = 0 if g.hook == 1 else json.loads((g.B / "hook.json").read_text())["empieza"] - R.tr[R.C[0]]["t"]
    for i in R.C:
        g.tr[i] = dict(g.tr[i], n=len(R.q[i]["mapa"]), t=R.t[i] + d, n0=R.tr[i]["n"], mapa=R.q[i]["mapa"])
    g.audio = g.B / f"pausas/{LETRA}.wav"
    return R


if __name__ == "__main__":
    import ajustes
    n = Path(sys.argv[1]).stem
    A = Path(sys.argv[1]).resolve() if Path(sys.argv[1]).is_dir() else ajustes.VIDEOS / n
    prepara(A)
    print("sincronía con el vídeo sin pausas:")
    ok = comprueba(A)
    print("BIEN" if ok else "A MIRAR")
    raise SystemExit(not ok)
