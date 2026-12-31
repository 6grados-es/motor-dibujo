"""Los ficheros que se publican: las versiones de un vídeo aprobado, una por hook, con una orden. No es para revisar.

  ./boli exporta VIDEO --sin-multiplicar          hook 1, 2 y 3 → <casa>/entrega/VIDEO-A.mp4, -B.mp4 y -C.mp4; el 4 y el 5, -D.mp4 y -E.mp4. Sin decir más, los hooks que estén preparados
  ./boli exporta VIDEO --sin-multiplicar --hooks 1   solo uno
      [--como v3]             que la A sea la misma edición que se dio por buena
      [--audio 1=mezcla.wav]  una mezcla ya hecha, en vez de la del guion
      [--procesos 4]

Antes: vídeo aprobado, los demás hooks preparados (`./boli corta`) y `./boli hooks VIDEO` en BIEN, que es quien apunta dónde se empalma cada hook con el cuerpo.

Los pasos, siempre en este orden:
 0. Congelar: copia el código a CARPETA/codigo/VIDEO y pinta con esa copia. Lo que se toque mientras tanto no entra a medias, y queda guardado con qué se sacó.
    Y mirar que en el empalme de cada hook se vea lo mismo que en el hook 1; si no, para: falta volver a pasar `./boli hooks VIDEO`.
 1. Sonido de cada versión: el de `sonido(v)`, a −14 LUFS y con el pico bajo −1 dBTP.
 2. Pintar en 4K (2160×3840). La persona sale del plano del bruto a doble tamaño, nunca de una copia de 1080 (`motor.DENSO = 2`).
 3. Bajar cada fotograma a 1080×1920 según se pinta: lanczos y enfoque muy suave (unsharp 0,25). Se guarda sin pérdida; el 4K no se guarda.
    El cuerpo se pinta UNA vez, con el hook 1; de los demás hooks se pinta solo el arranque, hasta el empalme.
 4. Comprimir UNA sola vez, con todo junto: H.264 High, crf 15 con tope de 20 Mbps, audio AAC a 320 kbps.
 5. Fecha de grabación propia: ninguna versión lleva la misma.
 6. Comprobar cada fichero: tamaño, perfil, fotogramas, peso bajo 300 MB, volumen, pico, fecha, que la A sea la aprobada y que el cuerpo de las demás sea el de A.
 7. Apuntarlo en CARPETA/entrega.json: qué hook lleva cada una, cuánto dura, qué pesa y de qué día es.

Lo pintado sin pérdida se queda en CARPETA/piezas (1 GB por vídeo): si luego se toca algo, solo se repintan los trozos que cambian. Se borra al acabar.
Un solo fichero vale para Instagram, TikTok y Facebook. Ni 4K ni más megabits: Instagram los rechaza o los vuelve a comprimir.
Por qué no vale lo que saca `./boli saca`: son copias para mirar, a 12 Mbps y con el codificador rápido del Mac. Y nunca se pasa el fichero final por otro programa: cada compresión de más se
nota en la piel y en el pelo. Las versiones que se multiplicaban antes salían así: del corte a 9,4 Mbps (lo que da si no se le pide más) y otra vez comprimidas encima.
"""
import argparse
import hashlib
import json
import multiprocessing as mp
import os
import random
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np

import recetas as RE
from ajustes import CON_CANCION, HOOKS, LETRA, VIDEOS, junta, preparados

AQUI = Path(__file__).resolve().parent
TOPE_MB = 300  # lo que admite Instagram en un Reel (documentación de Meta, 22-12-2026)
LARGO = 90  # fotogramas de cada trozo
OJO = 15  # cada cuántos fotogramas se mira que el 4K sea la misma imagen que la copia de 1080


def orden(*q, **k):
    return subprocess.run([str(x) for x in q], check=True, **k)


def para(bien, que):
    if not bien:
        raise SystemExit(que)


def hora(*q):
    print(time.strftime("%H:%M:%S"), *q, flush=True)


# ── pintar ─────────────────────────────────────────────────────────────────────

def testigo(a):
    """La huella de cada fotograma del trozo, en pequeño: si sale igual que cuando se pintó, no hace falta pintarlo otra vez. Todos: un retoque puede durar uno solo."""
    guion, f0, f1 = a
    import cv2
    import montar
    import motor as M
    cv2.setNumThreads(1)
    M.LIGERO, M.DENSO = True, 1
    v = montar._V.get(guion) or montar.carga(guion)
    montar._V.clear()
    montar._V[guion] = v
    return np.array([hashlib.md5(v.fotograma(RE.fuente(f), .25).tobytes()).hexdigest() for f in range(f0, f1)])


def infiel(a):
    """Los fotogramas del trozo (uno de cada `OJO`) que, pintados en 4K, no salen como en la copia de 1080 que se miró. Pasa si algo que se dibuja en el plano de la persona no
    cuenta con que ahí mide el doble (`motor.DENSO`): el vídeo sale entero, sin ningún error, con la persona a otro tamaño.
    Y si una ventana enseña un trozo que nadie pinta: aquí sale magenta, y en el vídeo, negro (los círculos de partida-100-clientes-falsos en espejo, 27-12-2026)."""
    guion, f0, f1, f = a
    import cv2
    import montar
    import motor as M
    cv2.setNumThreads(1)
    M.LIGERO, M.DENSO, M.VACIO = False, 1, (255, 0, 255)
    v = montar._V.get(guion) or montar.carga(guion)
    montar._V.clear()
    montar._V[guion] = v
    r = orden("ffmpeg", "-v", "error", "-i", f, "-vf", "scale=108:192:flags=area:in_color_matrix=bt709", "-f", "rawvideo", "-pix_fmt", "bgr24", "-", capture_output=True).stdout
    p, o = np.frombuffer(r, np.uint8).reshape(-1, 192, 108, 3), []
    gris = lambda q: cv2.cvtColor(q, cv2.COLOR_BGR2GRAY).astype(np.int16)  # solo el brillo: un rojo muy vivo cambia más que eso al pasar por el vídeo
    def fuera(k, z):  # como un cuadrado de 40 px. En un vídeo bueno no pasa de 5 (dos rayas juntas, que a 1080 se tocan); con él a otro tamaño, miles
        return (np.abs(gris(cv2.resize(v.fotograma(RE.fuente(k), z), (108, 192), interpolation=cv2.INTER_AREA)) - gris(p[k - f0])) > 60).sum() > 16
    for k in range(f0 + min(OJO // 2, f1 - f0 - 1), f1, OJO):
        # a 1080 las rayas finas se engordan hasta su mínimo, y una pantalla llena de caritas pasa de mil sin ningún fallo: lo que falla se mira otra vez al tamaño de 4K,
        # con la persona todavía sin doblar (`DENSO` = 1), que es lo que se busca
        if fuera(k, 1.0) and fuera(k, 2.0):
            o.append(k)
    return o


def pinta(guion, n, donde, procesos):
    """Los trozos sin pérdida de los `n` primeros fotogramas del guion, en `donde`. Los que ya estaban y no han cambiado, se quedan, si son fieles a la copia de 1080."""
    import montar
    donde.mkdir(parents=True, exist_ok=True)
    tr = [(x, min(n, x + LARGO)) for x in range(0, n, LARGO)]
    nombre = lambda x, y: donde / f"{x:05d}-{y:05d}.mp4"
    with mp.get_context("spawn").Pool(procesos) as p:
        t = p.map(testigo, [(guion, x, y) for x, y in tr], chunksize=2)
    vale = [nombre(x, y).exists() and nombre(x, y).with_suffix(".npy").exists() and np.array_equal(np.load(nombre(x, y).with_suffix(".npy")), q) for (x, y), q in zip(tr, t)]

    def mira(tz):
        with mp.get_context("spawn").Pool(procesos) as p:
            return dict(zip(tz, p.map(infiel, [(guion, x, y, str(nombre(x, y))) for x, y in tz], chunksize=1)))
    mal = mira([q for q, v in zip(tr, vale) if v])
    falta = []
    for (x, y), q, v in zip(tr, t, vale):
        g = nombre(x, y).with_suffix(".npy")
        if not v or mal[x, y]:
            g.unlink(missing_ok=True)
            falta.append(((x, y), q))
    hora(f"   {Path(guion).stem}: {len(falta)} trozos de {len(tr)} por pintar")
    with mp.get_context("spawn").Pool(procesos) as p:
        for (i, _) in enumerate(p.imap(montar.trozo, [(guion, x, y, 2.0, str(nombre(x, y)), None, True) for (x, y), _ in falta])):
            (x, y), q = falta[i]
            np.save(nombre(x, y).with_suffix(".npy"), q)  # solo cuando el trozo está entero
    mal = [k for q in mira([q for q, _ in falta]).values() for k in q]
    para(not mal, f"{Path(guion).stem}: en 4K no sale como en la copia de 1080 en {', '.join(f'{k / 30:.2f}' for k in mal[:20])} s. Lo que se dibuja en el plano de la persona tiene que contar con `motor.DENSO` (GUIA.md, «El fichero que se publica»), y si es una ventana, puede enseñar un trozo que nadie pinta")
    lista = donde / "lista.txt"
    lista.write_text("".join(f"file '{nombre(x, y)}'\n" for x, y in tr))
    return lista


# ── comprimir y comprobar ──────────────────────────────────────────────────────

def fecha_propia(usadas):
    """Un momento creíble de la última semana, entre las 9 y las 21, que no lleve ninguna otra versión."""
    while True:
        d = datetime.now().astimezone() - timedelta(days=random.randint(1, 7))
        d = d.replace(hour=random.randint(9, 20), minute=random.randint(0, 59), second=random.randint(0, 59), microsecond=0)
        if all(abs((d - datetime.fromisoformat(u)).total_seconds()) > 600 for u in usadas):
            return d


def comprime(arranque, k, cuerpo, desde, audio, f, sal):
    """`arranque`: lista de trozos de la que salen `k` fotogramas (o None, si es la A entera); detrás va `cuerpo` a partir del fotograma `desde`."""
    iso = f.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000000Z")
    fechas = [x for p in ("-metadata", "-metadata:s:v:0", "-metadata:s:a:0") for x in (p, f"creation_time={iso}")]
    ent = ["-f", "concat", "-safe", "0", "-i", cuerpo]
    fil = "[0:v]null[v]"
    if arranque:
        ent += ["-f", "concat", "-safe", "0", "-i", arranque]
        fil = f"[1:v]trim=end_frame={k},setpts=PTS-STARTPTS[a];[0:v]trim=start_frame={desde},setpts=PTS-STARTPTS[b];[a][b]concat=n=2:v=1:a=0[v]"
    tmp = sal.with_name(f".{sal.name}")
    orden("ffmpeg", "-y", "-v", "error", *ent, "-i", audio, "-filter_complex", fil, "-map", "[v]", "-map", f"{2 if arranque else 1}:a", "-map_metadata", "-1", "-r", "30",
          "-c:v", "libx264", "-profile:v", "high", "-preset", "slow", "-crf", "15", "-maxrate", "20M", "-bufsize", "40M", "-pix_fmt", "yuv420p",
          "-color_range", "tv", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-c:a", "aac", "-b:a", "320k", "-ar", "48000", *fechas, "-movflags", "+faststart", tmp)
    tmp.replace(sal)
    os.utime(sal, (f.timestamp(),) * 2)


def ficha(f):
    d = json.loads(orden("ffprobe", "-v", "error", "-count_packets", "-show_entries",
                         "stream=codec_type,codec_name,profile,width,height,pix_fmt,color_space,r_frame_rate,nb_read_packets,duration:format=duration,size,bit_rate:format_tags=creation_time",
                         "-of", "json", f, capture_output=True, text=True).stdout)
    v, a = (next(q for q in d["streams"] if q["codec_type"] == t) for t in ("video", "audio"))
    return v, a, d["format"]


def suena(f):
    e = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(f), "-map", "0:a", "-af", "ebur128=peak=true:framelog=quiet", "-f", "null", "-"], capture_output=True, text=True).stderr
    e = e[e.rindex("Summary"):]
    return float(re.search(r"I:\s+(-?[\d.]+)", e)[1]), float(re.search(r"Peak:\s+(-?[\d.]+)", e)[1])


def pequeno(f):
    r = orden("ffmpeg", "-v", "error", "-i", f, "-vf", "scale=108:192:flags=area,format=gray", "-f", "rawvideo", "-", capture_output=True).stdout
    return np.frombuffer(r, np.uint8).reshape(-1, 192, 108).astype(np.int16)


def distintos(a, b, tope=14):
    """Los tramos en que no se ve lo mismo, mirando todos los fotogramas en pequeño. `tope`: 14 entre dos ficheros de aquí; 60 contra una copia para mirar: pintada en 4K y
    bajada, la línea queda un píxel más fina y no llega a 60 niveles en ningún punto; una palabra cambiada o la línea en otro sitio los pasan en decenas."""
    n, o = min(len(a), len(b)), []
    for k in np.flatnonzero((np.abs(a[:n] - b[:n]) > tope).reshape(n, -1).sum(1) > 4):
        if o and k - o[-1][1] <= 3:
            o[-1][1] = k
        else:
            o.append([k, k])
    return len(a) - len(b), [f"{x / 30:.2f}-{y / 30:.2f} s" for x, y in o]


def comprueba(f, n, iguales=()):
    """`iguales`: [(nombre, sus fotogramas en pequeño, desde cuál de los de `f` se compara, tope)]."""
    v, a, m = ficha(f)
    lu, pk = suena(f)
    mb, mbps, dif = int(m["size"]) / 1e6, int(m["bit_rate"]) / 1e6, float(a["duration"]) - float(v["duration"])
    fe = m.get("tags", {}).get("creation_time")
    o = [((v["width"], v["height"]) == (1080, 1920), f"{v['width']}x{v['height']}"), (v["codec_name"] == "h264" and v["profile"] == "High", f"{v['codec_name']} {v['profile']}"),
         (v["pix_fmt"] == "yuv420p" and v.get("color_space") == "bt709", f"{v['pix_fmt']} {v.get('color_space')}"), (v["r_frame_rate"] == "30/1", f"{v['r_frame_rate']} fps"),
         (int(v["nb_read_packets"]) == n, f"{v['nb_read_packets']} fotogramas de {n}"), (abs(dif) < .05, f"el sonido acaba {1000 * dif:+.0f} ms respecto a la imagen"),
         (mb < TOPE_MB, f"{mb:.0f} MB a {mbps:.1f} Mbps"), (abs(lu + 14) <= .5, f"{lu} LUFS"), (pk <= -1, f"pico {pk} dBTP"), (bool(fe), f"fecha {fe}")]
    p = pequeno(f)
    for nombre, q, desde, tope in iguales:
        s, d = distintos(p[desde:], q, tope)
        o.append((s == 0 and not d, f"igual que {nombre}" if s == 0 and not d else f"DISTINTA de {nombre}: {s:+d} fotogramas y cambia en {', '.join(d[:20]) or 'nada más'}"))
    for bien, q in o:
        print("  " if bien else "✗ ", q)
    return all(q[0] for q in o), p, {"mb": round(mb), "mbps": round(mbps, 1), "lufs": lu, "pico": pk}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("guion", type=Path)
    ap.add_argument("carpeta", type=Path)
    ap.add_argument("--hooks", nargs="+", type=int, choices=HOOKS)
    ap.add_argument("--audio", nargs="*", default=[], metavar="HOOK=MEZCLA.wav")
    ap.add_argument("--como", type=Path)
    ap.add_argument("--procesos", type=int, default=4)
    a = ap.parse_args()
    nom, C = a.guion.stem, a.carpeta.resolve()
    hay = [1] + preparados(nom)
    a.hooks = sorted({*(a.hooks or hay)})
    para({*a.hooks} <= {*hay}, f"No están preparados los hooks {[h for h in a.hooks if h not in hay]}: ./boli corta")
    X = C / "codigo" / nom
    if AQUI != X.resolve():
        shutil.rmtree(X, ignore_errors=True)
        X.mkdir(parents=True)
        todos = max(3, *hay)  # siempre se publican tres; si hay preparado un 4 o un 5, también
        print(f"{nom}: hooks {', '.join(map(str, a.hooks))}" + ("" if len(a.hooks) == todos else f". OJO: se publican los {'tres' if todos == 3 else todos}; {'faltan por preparar' if len(hay) < todos else 'no se han pedido'} los demás"), flush=True)
        for f in [*AQUI.glob("*.py"), *AQUI.glob("*.swift"), *(a.guion.resolve().with_name(f"{nom}{h}.py") for h in ("", *(f"-h{k}" for k in HOOKS[1:])))]:
            if f.exists():
                shutil.copy2(f, X)
        shutil.copytree(AQUI / "recursos", X / "recursos")
        q = [f"{k.split('=', 1)[0]}={Path(k.split('=', 1)[1]).resolve()}" for k in a.audio]
        os.execv(sys.executable, [sys.executable, str(X / "exporta.py"), str(X / a.guion.name), str(C), "--hooks", *map(str, a.hooks), "--procesos", str(a.procesos),
                                  *(["--audio", *q] if q else []), *(["--como", str(a.como.resolve())] if a.como else [])])
    import montar
    import motor as M
    import segura
    P = C / "piezas" / nom
    P.mkdir(parents=True, exist_ok=True)
    guion = {h: str(a.guion if h == 1 else a.guion.with_name(f"{nom}-h{h}.py")) for h in HOOKS}
    V = {h: montar.carga(guion[h]) for h in sorted({1, *a.hooks})}
    N = {h: round(v.dura * M.FPS) for h, v in V.items()}
    for h in V:
        segura.exige(V[h], f"{nom}, hook {h}: ")
    J = {h: V[h].g for h in V if h > 1}
    corte = {h: round(g.cuerpo * M.FPS) + g.empalme for h, g in J.items() if h in a.hooks}  # el fotograma de A en que entra el cuerpo común
    M.LIGERO = True
    for h, g in J.items():
        para(N[h] - round(g.dt * M.FPS) == N[1], f"El hook {h} no acaba como el 1: si has vuelto a traer el corte, trae otra vez sus hooks")
        para("empalme" in json.loads((g.B / "hook.json").read_text()), f"El hook {h} no tiene empalme: antes, ./boli hooks {nom}")
        for k in (corte[h], corte[h] + 7, corte[h] + 15):
            para(np.array_equal(V[1].fotograma(k, .25), V[h].fotograma(k + round(g.dt * M.FPS), .25)), f"El hook {h} ya no empalma en el fotograma {k}: pasa otra vez ./boli hooks {nom}")
    M.LIGERO = False

    hora("1 sonido")
    audio = {int(q.split("=", 1)[0]): Path(q.split("=", 1)[1]) for q in a.audio}
    a_mano = set(audio)

    def suelto(h):
        d = P / f"sonido-{LETRA[h]}"
        d.mkdir(exist_ok=True)
        with open(d / "registro.txt", "w") as r:
            orden(sys.executable, AQUI / "sonido.py", guion[h], V[h].g.B / "audio/corte.wav", d / "mezcla.wav", "--capas", d, stdout=r)
        return d / "mezcla.wav"
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(3) as e:
        audio |= dict(zip([h for h in a.hooks if h not in audio], e.map(suelto, [h for h in a.hooks if h not in audio])))

    hora("2 y 3 pintar en 4K y bajar a 1080")
    lista = {1: pinta(guion[1], N[1], P / "A", a.procesos)}
    for h, k in corte.items():
        lista[h] = pinta(guion[h], k + round(J[h].dt * M.FPS), P / LETRA[h], a.procesos)
    F = C / "entrega.json"
    reg = json.loads(F.read_text()) if F.exists() else {}
    hechas = {}
    for h in a.hooks:
        hora(f"4 y 5 comprimir la {LETRA[h]}")
        viejo = reg.get(f"{nom}-{LETRA[h]}", {})
        f = datetime.fromisoformat(viejo["fecha"]) if viejo else fecha_propia([q["fecha"] for q in [*reg.values(), *hechas.values()]])
        sal = C / f"{nom}-{LETRA[h]}.mp4"
        k = corte.get(h, 0)
        comprime(lista[h] if h > 1 else None, k + round(J[h].dt * M.FPS) if h > 1 else 0, lista[1], k, audio[h], f, sal)
        cancion = {q: viejo[q] for q in ("cancion_fichero", "cancion_pide") if viejo.get(q)} or viejo.get("llevaba")  # sale sin ella: `boli musica` le vuelve a poner la misma
        hechas[f"{nom}-{LETRA[h]}"] = {**({"llevaba": cancion} if cancion else {}), **({"mezcla": "a mano"} if h in a_mano else {}), "hook": h, "dura": round(N[h] / M.FPS, 2), "fecha": f.isoformat(), "fichero": sal.name, "empalme": round((k + (round(J[h].dt * M.FPS) if h > 1 else 0)) / M.FPS, 2)}

    hora("6 comprobar")
    bien, A = True, None
    for h in sorted(a.hooks):
        sal = C / f"{nom}-{LETRA[h]}.mp4"
        print(sal.name)
        ig = [("la aprobada", pequeno(a.como), 0, 60)] if a.como and h == 1 else [("el cuerpo de la A", A[corte[h]:], corte[h] + round(J[h].dt * M.FPS), 14)] if h > 1 and A is not None else []
        ok, p, q = comprueba(sal, N[h], ig)
        A = p if h == 1 else A
        bien &= ok
        hechas[f"{nom}-{LETRA[h]}"] |= {**q, "bien": ok}
    reg = {**(json.loads(F.read_text()) if F.exists() else {}), **hechas}
    F.write_text(json.dumps(reg, ensure_ascii=False, indent=1))
    hora("BIEN" if bien else "A MIRAR", C)
    con = [x for x in CON_CANCION if x in "AB" or x in [LETRA[h] for h in a.hooks]]
    if bien and {*con} & {LETRA[h] for h in a.hooks}:
        print(f"Falta la canción de {junta(f'la {x}' for x in con)}: ./boli musica {nom}")
    raise SystemExit(0 if bien else 1)
