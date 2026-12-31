"""La canción de cada versión. Va después de `exporta`: la A, la B y, si las hay, la D y la E llevan cada una la suya; la C se queda sin canción.

  ./boli musica VIDEO                               las elige de `canciones/`: con ritmo, distintas en cada versión, y primero las que menos has usado
  ./boli musica VIDEO --a mi-cancion --b otra       o las que digas, por su nombre o por su fichero (--d y --e, las de los hooks 4 y 5)
      [--desde-a 28.9]        que entre en ese segundo de la canción, elegido de oído
      [--menos-a 2]           esos dB más baja, si tapa alguna palabra

 1. Entra en su golpe, no en el segundo 0 si ahí está floja, y no se hunde en medio del vídeo.
 2. Suena 22 dB por debajo de la voz, medido en lo que se oye en un móvil. Está para notarse, no para competir.
 3. Suena «debajo del agua» en los tramos `hondo` del guion y se apaga en los dos últimos segundos. El fondo sintetizado se quita: son dos músicas a la vez.
 4. La voz y los efectos salen de las capas que dejó `exporta`, no del fichero: se puede repetir las veces que haga falta. La imagen se copia tal cual, sin volver a comprimirla.
 5. El fichero de antes solo se cambia si el nuevo está bien, y todo queda apuntado en `entrega.json`.
"""
import argparse
import functools
import json
import os
import random
import re
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

import numpy as np
from scipy.signal import butter, sosfilt, stft

import ajustes
import exporta as EX
import sonido as X
from exporta import orden, para

M = ajustes.receta()
SR = X.SR
RITMO = .44  # la mediana del pulso: de ahí para arriba se mueve la cabeza
HUNDE = -7  # dB: lo que puede caer 1,5 s de canción respecto a su media dentro del vídeo
FLOJA = -5  # dB: su primer medio segundo. En las 24 aprobadas, de −4,1 para arriba; las que hubo que mover empezaban a −6,2 o menos
# dB por debajo de la voz: de 300 Hz para arriba, que es lo que se oye en un móvil, y el tope con los graves
VOLUMEN = (22, 16)  # se tiene que notar, no competir. Con 12 ya tapaba palabras
OJO = {}  # valen si se piden, pero la orden no las elige
MISMA = {}  # dos títulos y una sola melodía
CACHE = ajustes.CASA / "musica.json"

dB = lambda p: 10 * np.log10(p + 1e-12)
clave = lambda c: M.titulo_base(c["nombre"].split(" - ")[0])  # la misma canción, sea la grabación que sea
melodia = lambda k: MISMA.get(k, k)
estilo = lambda c: c["genero"] if c["familia"] == "otros" else c["familia"]
lee_json = lambda f: json.loads(f.read_text()) if f.exists() else {}


def escribe(f, d):
    t = f.with_name(f".{f.name}")
    t.write_text(json.dumps(d, ensure_ascii=False, indent=1))
    t.replace(f)


# ── cuál ───────────────────────────────────────────────────────────────────────

def idea(nom):
    """La idea de un vídeo por su nombre, sin el formato: `podcast-huchas` y `vertical-huchas` son la misma."""
    return re.sub(r"^(podcast|vertical|horizontal|partida)-|--ia$", "", nom)


def busca(q, L):
    """La canción que se pide, por su fichero o por parte de su nombre."""
    n = M.norm(re.sub(r"\.(mp3|m4a|wav|aac)$", "", Path(q).name))
    s = [c for c in L if M.norm(c["id"]) == n] or [c for c in L if n and n in M.norm(f"{c['id']} {c['nombre']}")]
    para(s, f"«{q}» no está en canciones/. Hay: {', '.join(c['id'] for c in L) or 'ninguna'}")
    para(len(s) == 1, f"«{q}» puede ser varias: {', '.join(c['id'] for c in s)}")
    return s[0]


def onda(f, sr):
    r = orden("ffmpeg", "-v", "error", "-i", f, "-vn", "-ac", "1", "-ar", sr, "-f", "f32le", "-", capture_output=True).stdout
    return np.frombuffer(r, np.float32)


def pulso(c):
    """Cuánto ritmo tiene, de 0 a 1: lo que se parece a sí misma un compás después, en lo que suena en un móvil. En ventanas de 8 s, y de todas, la mediana."""
    k, t = f"{c['id']} {Path(c['mp3']).stat().st_size}", lee_json(CACHE)
    if k not in t:
        sr, h = 22050, 512
        fr = sr / h
        f, _, Z = stft(onda(c["mp3"], sr), sr, nperseg=2048, noverlap=2048 - h)
        S, b = np.abs(Z) ** 2, np.geomspace(300, 9000, 31)
        e = np.array([S[(f >= p) & (f < q)].sum(0) for p, q in zip(b, b[1:])])
        o = np.r_[0, np.maximum(0, np.diff(10 * np.log10(e + 1e-9 * e.max()), axis=1)).mean(0)]  # los golpes: cuánto sube cada banda de un instante al siguiente
        W, r, vuelta = int(8 * fr), [], np.arange(int(fr * 60 / 185), int(fr * 60 / 70))  # de 70 a 185 golpes por minuto
        for i in range(0, len(o) - W, int(fr)):
            w = o[i:i + W] - o[i:i + W].mean()
            a = np.correlate(w, w, "full")[W - 1:]
            r.append((a / (a[0] + 1e-9))[vuelta].max())
        t = {**lee_json(CACHE), k: round(float(np.median(r)), 3) if r else 0.0}
        escribe(CACHE, t)
    return t[k]


# ── desde dónde ────────────────────────────────────────────────────────────────

@functools.lru_cache(None)
def fuerza(mp3):
    """La potencia de la canción cada 0,1 s, de 300 Hz para arriba."""
    y = sosfilt(butter(4, 300, "high", fs=16000, output="sos"), onda(mp3, 16000).astype(float))
    return (y[:len(y) // 1600 * 1600].reshape(-1, 1600) ** 2).mean(1)


def aguanta(p, de, dura, hondo):
    """Respecto a su media dentro del vídeo: su peor segundo y medio (sin contar los tramos `hondo` ni los dos últimos segundos, que se bajan a propósito) y dónde, su primer
    medio segundo y sus tres primeros segundos."""
    q = p[round(de * 10):][:round(dura * 10)]
    v = np.convolve(q[:-20], np.ones(15) / 15, "valid")
    v[[any(i / 10 < b and i / 10 + 1.5 > a for a, b in hondo) for i in range(len(v))]] = np.inf
    m = dB(q.mean())
    return dB(v.min()) - m, v.argmin() / 10, dB(q[:5].mean()) - m, dB(q[:30].mean()) - m


def entrada(c, dura, hondo):
    """El segundo de la canción en que empieza el vídeo, o None y por qué no. Por orden: el que se eligió de oído (`edicion/musica/entradas.json`), donde empieza a sonar fuerte y,
    si ninguno aguanta, el golpe más grande de los que sí."""
    ultimo = c["dur"] - dura - .3
    if ultimo < 0:
        return None, "dura menos que el vídeo"
    if x := M.favorita(c):  # elegido de oído y probado publicando: sus bajones son respiraciones de la música
        return next((e for e in x["entradas"] if e <= ultimo), max(0.0, ultimo)), ""
    p = fuerza(c["mp3"])
    oido = (ajustes.ficha().get(c["id"], {}).get("entra") or [None])[0]
    if oido is not None:  # lo ha elegido la persona: manda
        return max(0.0, min(float(oido), ultimo)), ""
    for de in ([oido] if oido is not None and oido <= ultimo else []) + [max(0.0, min(M.desde_fuerte(c), ultimo))]:
        hunde, donde, floja, _ = aguanta(p, de, dura, hondo)
        if hunde >= HUNDE and floja >= FLOJA:
            return de, ""
    golpes = []
    for i in range(5, int(ultimo * 10)):
        salto = dB(p[i:i + 5].mean()) - dB(p[i - 5:i].mean())
        if salto > 2.5:
            h, _, f, tres = aguanta(p, i / 10, dura, hondo)
            if h >= HUNDE and f >= FLOJA and tres > -2:
                golpes.append((salto, i / 10 - .05))  # un pelo antes, o se come el ataque
    return (max(golpes)[1], "") if golpes else (None, f"no tiene {dura:.0f} s seguidos que aguanten: donde empieza se queda {-hunde:.1f} dB por debajo de su media en {donde:.1f} s")


# ── ponerla ────────────────────────────────────────────────────────────────────

def lee(f, a=0.0, d=None):
    """En estéreo y al volumen que tiene. Lo mono se duplica aquí: `-ac 2` le quita 3 dB, y la voz (mono) quedaba 3 dB por debajo de los efectos (estéreo)."""
    k = int(orden("ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=channels", "-of", "csv=p=0", f, capture_output=True, text=True).stdout.strip().strip(","))
    para(k in (1, 2), f"{f} tiene {k} canales")
    r = orden("ffmpeg", "-v", "error", "-ss", a, *(["-t", d] if d else []), "-i", f, "-vn", "-ar", SR, "-f", "f32le", "-", capture_output=True).stdout
    x = np.frombuffer(r, np.float32).astype(float).reshape(-1, k)
    return np.repeat(x, 2, 1) if k == 1 else x


def lufs(f, a, d, agudo=False):
    """Lo que suena un trozo. `agudo`: solo de 300 Hz para arriba."""
    e = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-ss", str(a), "-t", str(d), "-i", str(f), "-vn", "-af", ("highpass=f=300:p=2," * 2 if agudo else "") + "ebur128=framelog=quiet", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    return float(re.findall(r"I:\s+(-?[\d.]+) LUFS", e)[-1])


def huella(f):
    return orden("ffmpeg", "-v", "error", "-i", f, "-map", "0:v", "-c", "copy", "-f", "md5", "-", capture_output=True, text=True).stdout.strip()


def pon(f, capas, c, de, volumen, menos, hondo):
    """Cambia el sonido de `f` por su voz, sus efectos y la canción. Si algo no sale bien, `f` se queda como estaba."""
    v0, _, m0 = EX.ficha(f)
    dura, fecha = float(v0["duration"]), m0["tags"]["creation_time"]
    n = round(dura * SR)
    s = np.arange(n) / SR
    with tempfile.TemporaryDirectory(dir=f.parent, prefix=".musica-") as t:
        t = Path(t)
        voz = sum(np.vstack([x, np.zeros((max(0, n - len(x)), 2))])[:n] for x in (lee(capas / "voz.wav"), lee(capas / "efectos.wav")))
        X.guarda(voz, t / "voz.wav")
        bajo, tope = volumen
        g = round(min(lufs(t / "voz.wav", 0, dura, True) - bajo - lufs(c["mp3"], de, dura, True), lufs(t / "voz.wav", 0, dura) - tope - lufs(c["mp3"], de, dura)), 2) - menos
        mus = np.zeros((n, 2))
        x = lee(c["mp3"], de, dura + .1)[:n] * X.db(g)
        mus[:len(x)] = x
        mus *= (np.clip(s / .03, 0, 1) * np.clip((dura - s) / 2, 0, 1))[:, None]
        k = np.zeros(n)
        for a, b in hondo:
            k = np.maximum(k, np.clip((s - a) / .25, 0, 1) * np.clip((b - s) / .25, 0, 1))
        if k.any():
            mus = mus * (1 - k)[:, None] + np.stack([X.filtra(q, None, 420, 2) for q in mus.T], 1) * 1.3 * k[:, None]
        X.guarda(mus, t / "musica.wav")
        sal = t / f.name
        fechas = [q for p in ("-metadata", "-metadata:s:v:0", "-metadata:s:a:0") for q in (p, f"creation_time={fecha}")]
        for limite in (.80, .76, .72):  # el AAC a veces se pasa del pico: entonces se limita un poco antes
            X.cierra(voz + mus, t / "mezcla.wav", limite=limite)
            orden("ffmpeg", "-y", "-v", "error", "-i", f, "-i", t / "mezcla.wav", "-map", "0:v", "-map", "1:a", "-map_metadata", "-1", "-c:v", "copy", "-c:a", "aac", "-b:a", "320k", "-ar", SR, *fechas, "-movflags", "+faststart", sal)
            lu, pk = EX.suena(sal)
            if pk <= -1:
                break
        v, au, m = EX.ficha(sal)
        mal = [q for bien, q in ((huella(sal) == huella(f), "la imagen ha cambiado"), (abs(lu + 14) <= .5, f"{lu} LUFS"), (pk <= -1, f"pico {pk} dBTP"), (m["tags"].get("creation_time") == fecha, "otra fecha"),
                                 (abs(float(au["duration"]) - float(v["duration"])) < .05, "el sonido no acaba con la imagen")) if not bien]
        para(not mal, f"{f.name} NO SE HA TOCADO, el nuevo no está bien: {', '.join(mal)}")
        q = f.stat()
        os.utime(sal, (q.st_mtime, q.st_mtime))
        bajo_la_voz = round(lufs(t / "voz.wav", 0, dura, True) - lufs(t / "musica.wav", 0, dura, True), 1)
        sal.replace(f)
    return {"cancion": c["nombre"], "cancion_fichero": Path(c["mp3"]).name, "cancion_desde": round(de, 2), "bajo_la_voz": bajo_la_voz, "lufs": lu, "pico": pk, "mb": round(int(m["size"]) / 1e6), "mbps": round(int(m["bit_rate"]) / 1e6, 1)}


def main():
    ap = argparse.ArgumentParser(prog="./boli musica", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video")
    ap.add_argument("carpeta", type=Path, help=argparse.SUPPRESS)  # la pone `boli`
    for x in "".join(ajustes.CON_CANCION).lower():
        ap.add_argument(f"--{x}", metavar="CANCION")
        ap.add_argument(f"--desde-{x}", type=float, metavar="S")
        ap.add_argument(f"--menos-{x}", type=float, metavar="DB")
    a = ap.parse_args()
    nom, C, F = a.video, a.carpeta.resolve(), a.carpeta.resolve() / "entrega.json"
    reg = lee_json(F)
    van = {x: reg[f"{nom}-{x}"] for x in ajustes.CON_CANCION if f"{nom}-{x}" in reg and (C / f"{nom}-{x}.mp4").exists()}
    para(van, f"{nom} no está exportado en {C}: ./boli exporta {nom}")
    for x in van:
        para(van[x].get("bien"), f"{nom}-{x} quedó en A MIRAR al exportarlo. Primero eso: ./boli espera {nom} exporta dice qué le pasa")
        para(not van[x].get("mezcla"), f"{nom}-{x} se exportó con una mezcla hecha a mano (--audio): no hay voz ni efectos sueltos a los que ponerles canción")
        para(all((C / f"piezas/{nom}/sonido-{x}/{q}").exists() for q in ("voz.wav", "efectos.wav", "hondo.json")), f"Falta el sonido por capas de {nom}-{x} (piezas/{nom}/sonido-{x}): ./boli exporta {nom} lo vuelve a sacar")
    L = ajustes.canciones()[0]
    if not L:
        raise SystemExit("canciones/ está vacía: el vídeo sale solo con la voz y los efectos. Para ponerle una, deja ahí el .mp3 que tengas permiso de usar (canciones/LEEME.md)")
    pide = {x: {k: q for k in ("desde", "menos") if (q := getattr(a, f"{k}_{x.lower()}")) is not None} for x in van}
    antes = {x: q if q.get("cancion_fichero") else q.get("llevaba") or {} for x, q in van.items()}
    toca = [x for x in van if getattr(a, x.lower()) or pide[x] or not van[x].get("cancion_fichero")]
    pon_ = {x: busca(q, L) for x in van if (q := getattr(a, x.lower()) or antes[x].get("cancion_fichero"))}
    for x, c in pon_.items():  # la misma canción que ya llevaba conserva lo que se le pidió
        if Path(c["mp3"]).name == antes[x].get("cancion_fichero"):
            pide[x] = {**antes[x].get("cancion_pide", {}), **pide[x]}
    for x in ajustes.CON_CANCION:
        para(x in van or not (getattr(a, x.lower()) or getattr(a, f"desde_{x.lower()}") or getattr(a, f"menos_{x.lower()}")), f"{nom}-{x} no está exportada")
    # las que ya llevan tus otros vídeos
    puestas = {melodia(clave({"nombre": q["cancion"]})): k for k, q in reg.items() if q.get("cancion") and k[:-2] != nom and (C / f"{k}.mp4").exists()}
    con_favorita = [k for k, q in reg.items() if k[:-2] != nom and (C / f"{k}.mp4").exists() and M.favorita({"id": Path(q.get("cancion_fichero") or "").stem})]
    dura = {x: float(EX.ficha(C / f"{nom}-{x}.mp4")[0]["duration"]) for x in toca}
    agua = {x: json.loads((C / f"piezas/{nom}/sonido-{x}/hondo.json").read_text()) for x in toca}

    def pega(x, c):
        """Por qué esa canción no vale para esa versión, o nada. Y desde dónde."""
        gusta = M.favorita(c)
        if gusta and (q := next((k for k in con_favorita if idea(k[:-2]) == idea(nom)), None)):
            return f"es de las favoritas y ya la lleva {q}, de la misma idea", 0
        if melodia(clave(c)) in puestas and not gusta:
            return f"ya la lleva {puestas[melodia(clave(c))]}, otro de tus vídeos", 0
        otras = {y: o for y, o in pon_.items() if y != x}  # las demás de este vídeo
        for y, o in otras.items():
            if melodia(clave(o)) == melodia(clave(c)):
                return f"es la misma que lleva la {y}", 0
        for y, o in otras.items():
            if estilo(o) == estilo(c):
                return f"es del mismo estilo que la de la {y} ({estilo(c)}: {o['nombre']})", 0
        if pulso(c) < RITMO and not gusta:
            return f"tiene poco ritmo ({pulso(c):.2f}, y hace falta {RITMO})", 0
        if "desde" in pide[x]:
            de = pide[x]["desde"]
            if not 0 <= de <= c["dur"] - dura[x] - .3:
                return f"desde el segundo {de} no llega al final del vídeo", 0
            h, donde, _, _ = aguanta(fuerza(c["mp3"]), de, dura[x], agua[x])
            if h < HUNDE:
                print(f"OJO, {nom}-{x}: desde ahí la canción se queda {-h:.1f} dB por debajo de su media en {donde:.1f} s. Se pone porque lo has pedido: óyelo")
            return "", de
        de, por = entrada(c, dura[x], agua[x])
        return por, de

    desde = {}
    for x in toca:
        if x in pon_:
            por, desde[x] = pega(x, pon_[x])
            para(not por, f"{pon_[x]['nombre']}, para la {x}: {por}")
            if clave(pon_[x]) in OJO:
                print(f"OJO: «{pon_[x]['nombre']}» {OJO[clave(pon_[x])]}. Se pone porque lo has pedido")
    if any(x not in pon_ for x in toca):
        U = Counter(clave({"nombre": q["cancion"]}) for q in reg.values() if q.get("cancion"))  # antes, las que menos han salido
        libres = [x for x in toca if x not in pon_]
        gustan = [c for c in L if M.favorita(c)]
        if gustan and not any(M.favorita(c) for c in pon_.values()):  # «que esa canción se utilice más». Cada idea, en una letra distinta
            i = sum(map(ord, idea(nom)))
            x, c = libres[i % len(libres)], gustan[i % len(gustan)]
            por, de = pega(x, c)
            if not por:
                pon_[x], E = c, [e for e in M.favorita(c)["entradas"] if e <= c["dur"] - dura[x] - .3] or [de]
                desde[x] = pide[x].get("desde", E[i % len(E)])
        for x in toca:
            if x in pon_:
                continue
            r = random.Random(f"{nom}-{x}")
            c, desde[x] = next(((c, q[1]) for c in sorted(L, key=lambda c: (U[clave(c)], r.random())) if clave(c) not in OJO and not (q := pega(x, c))[0]), (None, 0))
            if not c:
                por = {c["nombre"]: pega(x, c)[0] for c in L}
                rep = [c for c in sorted(L, key=lambda c: U[clave(c)]) if por[c["nombre"]].endswith("otro de tus vídeos")]
                if rep and x == "A":  # con pocas canciones, mejor repetir la que menos ha salido que quedarse sin música
                    c = rep[0]
                    puestas.pop(melodia(clave(c)), None)
                    por_, desde[x] = pega(x, c)
                    c = None if por_ else c
                    if c:
                        print(f"OJO, {nom}-{x}: «{c['nombre']}» ya sale en otro de tus vídeos. Se repite porque no hay más: deja alguna más en canciones/")
            if not c:
                print(f"{nom}-{x}: se queda sin canción. " + (" · ".join(f"«{a}» {b}" for a, b in list(por.items())[:6]) or "canciones/ está vacía"))
                continue
            pon_[x] = c
    toca = [x for x in toca if x in pon_]
    for x in toca:
        d = pon(C / f"{nom}-{x}.mp4", C / f"piezas/{nom}/sonido-{x}", pon_[x], desde[x], VOLUMEN, pide[x].get("menos", 0), agua[x])
        reg = lee_json(F)  # otro vídeo puede haber apuntado lo suyo mientras tanto
        reg[f"{nom}-{x}"] = {**{k: q for k, q in reg[f"{nom}-{x}"].items() if k not in ("llevaba", "cancion_pide")}, **d, **({"cancion_pide": pide[x]} if pide[x] else {})}
        if f"{nom}-C" in reg:
            reg[f"{nom}-C"]["cancion"] = None
        escribe(F, reg)
    for x in van:
        q = reg[f"{nom}-{x}"]
        if not q.get("cancion"):
            continue
        print(f"{nom}-{x}  {q['cancion']} · desde {q['cancion_desde']:.2f} s · {q['bajo_la_voz']} dB bajo la voz · {q['lufs']} LUFS · pico {q['pico']} dBTP" + ("" if x in toca else "   (ya estaba)"))
    faltan = [x for h, x in ajustes.LETRA.items() if x in ajustes.CON_CANCION and x not in van and h in (1, *ajustes.preparados(nom))]
    mudas = [x for x in van if x in ajustes.CON_CANCION and not reg[f"{nom}-{x}"].get("cancion")]
    print("LISTO PARA PUBLICAR" + (f", pero sin canción {ajustes.junta(f'la {x}' for x in mudas)}" if mudas else "") if not faltan else f"OJO: falta exportar {ajustes.junta(f'la {x}' for x in faltan)}", C)


if __name__ == "__main__":
    main()
