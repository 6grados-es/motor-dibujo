"""Las versiones de un vídeo, cada una con su hook y con su receta de multiplicar (`recetas.py`). Es `exporta.py` pintando cada versión entera: el cuerpo ya no es el mismo.

  ./boli exporta VIDEO --numero 1 [--hooks 1 2]     1: el número del vídeo; con él se reparten las cinco recetas

Antes, `./boli hooks VIDEO` en BIEN: el contenido del cuerpo es el mismo en todas; la receta lo cambia después.
El sonido se hace a su velocidad normal, se acelera sin cambiar el tono (voz y efectos, a la vez que la imagen) y se cierra otra vez a −14 LUFS. `./boli musica` va detrás, como siempre.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path


import exporta as EX
import pausas as PA
import recetas as RE
import sonido as X
from ajustes import CON_CANCION, HOOKS, LETRA, preparados
from exporta import hora, orden, para

AQUI = Path(__file__).resolve().parent


def acelera(f, n):
    """Una capa de sonido con el arranque y la velocidad de la receta, y del largo exacto de `n` fotogramas."""
    t = f.with_name(f".{f.name}")
    fil = [f"atrim=start={RE.SALTA / 30:.6f}", "asetpts=PTS-STARTPTS"] + ([f"atempo={RE.VEL}"] if RE.VEL != 1 else []) + ["apad", f"atrim=end_sample={n * 1600}"]
    orden("ffmpeg", "-y", "-v", "error", "-i", f, "-af", ",".join(fil), "-ar", "48000", "-c:a", "pcm_s24le", t)
    t.replace(f)


def una(a):
    """Una versión. Corre en su propio proceso, con su `BOLI_RECETA`."""
    import montar
    import motor as M
    h, nom, C = a.una, a.guion.stem, a.carpeta.resolve()
    L = LETRA[h]
    P, sal = C / "piezas" / nom, C / f"{nom}-{L}.mp4"
    guion = str(a.guion if h == 1 else a.guion.with_name(f"{nom}-h{h}.py"))
    v = montar.carga(guion)
    n = RE.cuantos(round(v.dura * M.FPS))
    q = RE.R
    hora(f"{nom}-{L}: receta {q['num']}, {'espejo, ' if q['espejo'] else ''}saturación {q['sat']}, velocidad {q['vel']}, quita {q['salta']} fotogramas, zoom {q['zoom']:.0%}{', descentrado' if q['descentrado'] else ''} · {n / 30:.2f} s de {v.dura:.2f}")
    import varia
    import segura
    fuera = [q for q in segura.tramos(v) if q[1] - q[0] >= .2]
    para(not fuera or os.environ.get("BOLI_ZONA") == "igual", f"{nom}-{L}: se sale de la zona segura de Instagram: " + " · ".join(f"{q[0]:.1f} a {q[1]:.1f} s, {q[2]} {q[3]}, {q[4]}" for q in fuera))
    if aviso := varia.faltan(varia.LETRA, v.g.alts):
        print("AVISO", aviso, flush=True)
    d = P / f"sonido-{L}"
    d.mkdir(parents=True, exist_ok=True)
    with open(d / "registro.txt", "w") as r:
        orden(sys.executable, AQUI / "sonido.py", guion, v.g.B / "audio/corte.wav", d / "mezcla.wav", "--capas", d, stdout=r)
    if RE.VEL != 1 or RE.SALTA:
        for x in ("voz", "efectos"):
            shutil.copy2(d / f"{x}.wav", d / f"{x}-sin-acelerar.wav")
            acelera(d / f"{x}.wav", n)
        import musica
        X.cierra(musica.lee(d / "voz.wav") + musica.lee(d / "efectos.wav"), d / "mezcla.wav")
        for x in ("sin-musica", "base"):
            (d / f"{x}.wav").unlink(missing_ok=True)
        t = lambda s: max(0.0, (s - RE.SALTA / 30) / RE.VEL)
        (d / "hondo.json").write_text(json.dumps([(t(x), t(y)) for x, y in json.loads((d / "hondo.json").read_text())]))
    lista = EX.pinta(guion, n, P / L, a.procesos)
    F = C / "entrega.json"
    reg = json.loads(F.read_text()) if F.exists() else {}
    viejo = reg.get(f"{nom}-{L}", {})
    f = datetime.fromisoformat(viejo["fecha"]) if viejo else EX.fecha_propia([k["fecha"] for k in reg.values()])
    EX.comprime(None, 0, lista, 0, d / "mezcla.wav", f, sal)
    ok, _, k = EX.comprueba(sal, n)
    cancion = {x: viejo[x] for x in ("cancion_fichero", "cancion_pide") if viejo.get(x)} or viejo.get("llevaba")
    reg = {**(json.loads(F.read_text()) if F.exists() else {}), f"{nom}-{L}": {**({"llevaba": cancion} if cancion else {}), "hook": h, "receta": q, "varia": os.environ.get("BOLI_VARIA") or "ninguna", "alternativas": v.g.alts, **({"aviso": aviso} if aviso else {}), **({"pausas": [x["cambia"][L] for x in PA.plan(v.g.B if h == 1 else v.g.B.with_name(nom))], "zoom": {f"{x}, toma {i}": e[0] for (x, i), e in v.encuadres.items()}} if PA.ACTIVA else {}), "dura": round(n / 30, 2), "fecha": f.isoformat(), "fichero": sal.name, **k, "bien": ok, **({} if L in CON_CANCION else {"cancion": "sin canción"})}}
    F.write_text(json.dumps(reg, ensure_ascii=False, indent=1))
    return ok


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("guion", type=Path)
    ap.add_argument("carpeta", type=Path)
    ap.add_argument("--numero", type=int)
    ap.add_argument("--hooks", nargs="+", type=int, choices=HOOKS)
    ap.add_argument("--procesos", type=int, default=4)
    ap.add_argument("--una", type=int)
    ap.add_argument("--sin-varia", action="store_true", help="solo la receta: el cuerpo, dibujado igual en todas")
    a = ap.parse_args()
    if a.una:
        raise SystemExit(0 if una(a) else 1)
    nom, C = a.guion.stem, a.carpeta.resolve()
    hay = [1] + preparados(nom)
    a.hooks = sorted({*(a.hooks or hay)})
    para({*a.hooks} <= {*hay}, f"No están preparados los hooks {[h for h in a.hooks if h not in hay]}")
    import ajustes
    rec = {h: RE.de(ajustes.receta().receta_de(a.numero, i)) for i, h in enumerate(HOOKS)}
    K = C / "codigo" / nom
    shutil.rmtree(K, ignore_errors=True)
    K.mkdir(parents=True)
    for f in [*AQUI.glob("*.py"), *AQUI.glob("*.swift"), a.guion.resolve()]:
        shutil.copy2(f, K)
    shutil.copytree(AQUI / "recursos", K / "recursos")
    if not a.sin_varia:
        import pausas
        if not pausas.al_dia(ajustes.VIDEOS / nom):
            hora("las pausas de cada versión")
            pausas.prepara(ajustes.VIDEOS / nom)
    mal = []
    for h in a.hooks:
        if subprocess.run([sys.executable, str(K / "exporta_recetas.py"), str(K / a.guion.name), str(C), "--una", str(h), "--procesos", str(a.procesos)], env={**os.environ, "BOLI_RECETA": json.dumps(rec[h]), "BOLI_VARIA": "" if a.sin_varia else LETRA[h]}).returncode:
            mal.append(LETRA[h])
    hora("BIEN" if not mal else f"A MIRAR: {', '.join(mal)}", C)
    if not mal:
        print(f"Falta la canción de {', '.join(x for x in CON_CANCION if x in [LETRA[h] for h in a.hooks])}: ./boli musica {nom}")
    raise SystemExit(bool(mal))
