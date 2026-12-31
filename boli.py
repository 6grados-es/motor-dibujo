"""boli: la única orden del motor de dibujo.   ./boli ORDEN …      (VIDEO es el nombre que le pones al vídeo, sin espacios ni tildes: mi-video)

  Una vez por Mac
    instala                          su Python, la silueta y la escucha; al final, comprueba
    comprueba                        qué hay y qué falta en este Mac

  Un vídeo
    corta VIDEO --bruto X.MOV        1. del vídeo en bruto al corte, sin fallos: lo oye, elige las tomas buenas, quita trabones y prepara los planos (corta -h)
    revisa-corte VIDEO               vuelve a oír el corte entero y dice qué está mal
    palabras VIDEO                   lo que se dice, con su segundo y su número: con eso se escribe el guion
    nuevo VIDEO                      2. un guion de partida en guiones/mios/VIDEO.py, que ya funciona
    pantallas VIDEO                  pinta las apps: interfaz/estados.json (Claude) y pantallas/pantallas.json (WhatsApp, GitHub…)
    clip VIDEO NOMBRE FICHERO [S]    un clip de gente (Pexels) recortado a su sitio en personas/, desde el segundo S
    asas VIDEO                       los fotogramas de antes o después de un corte que se ven al pasar la cámara (`saca` lo hace solo)
    hoja VIDEO "0 6" ["6 12"]        3. fotogramas de un tramo      CADA=3 COLS=13 ANCHO=200 ESCALA=.33
    suelta VIDEO 3.2 [4.1 …]         unos fotogramas sueltos, más grandes
    revisa VIDEO                     dónde cruza la línea la cara; y del gancho dibujado, si el título es largo o la imagen se para
    estilo VIDEO                     ¿lleva la línea el vídeo? contra los aprobados
    segura VIDEO                     ¿algo de lo que hay que leer se sale de la zona segura de Instagram?
    densidad VIDEO                   sonidos por minuto
    sonido VIDEO                     la mezcla, y si dos transiciones seguidas se parecen

  La versión
    saca VIDEO v1                    4. sonido, vídeo y comprobaciones, en segundo plano (nunca pisa una versión)
    espera VIDEO v1                  cómo va; al acabar enseña el parte. Si dice TODAVÍA NO, se repite
    final VIDEO v1                   el mp4 entero en hojas: se miran todas
    mira VIDEO v1 12 15              un trozo del mp4, más grande
    instagram VIDEO v1 [feed]        el mp4 como se ve dentro de Reels (o del feed), para revisarlo; no es para publicar
    compara VIDEO v1 v2              (o dos mp4) en qué segundos se diferencian dos vídeos

  Lo que se publica, con la versión ya aprobada
    (los demás hooks)                5. si has grabado varios arranques, `corta` ya los ha preparado (hasta el 5). Su arranque se escribe en el mismo guion; VIDEO-h2, VIDEO-h3… valen en todas las órdenes de arriba
    hooks VIDEO [v1]                 dónde se empalma cada hook con el cuerpo, y si el hook 1 sigue como en esa versión
    exporta VIDEO [--numero 2]       6. una versión por hook, en calidad final y en segundo plano, multiplicadas: cada una con su receta, sus pausas, su zoom, su línea y sus dibujos. Luego: espera VIDEO exporta
    exporta … --sin-varia            las mismas, solo con la receta: el cuerpo dibujado, encuadrado y dicho igual en todas
    pausas VIDEO                     lo que dura cada pausa en cada versión, y si voz, labios y subtítulos siguen juntos (`motor/pausas.py`); al exportar se hace solo
    prueba [VIDEO --numero 1]        si el motor coloca solo en la zona segura (`motor/prueba_zona.py`), si va el gancho dibujado (`motor/prueba_gancho.py`) y si multiplicar funciona: con una voz inventada y, con VIDEO, con sus cinco versiones (`motor/prueba_varia.py`)
    hoja, segura, hooks… --receta 5 --varia B   cualquier orden, con una de las cinco recetas y con el cuerpo de esa versión
    hoja, suelta, revisa… --opcion 3   cualquier orden de mirar, con otra edición del gancho dibujado (1, 2 o 3); la que se saca y se exporta es la que dice el guion
    exporta VIDEO --sin-multiplicar [--como v1]   el cuerpo, idéntico en todas, y solo cambia el hook
    musica VIDEO [--a X] [--b Y]     7. la canción de la A, la B y las demás; la C va sin ella. Sin decir cuáles, las elige de canciones/ (musica --help: volumen y dónde entra)
"""
import fcntl
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
MOTOR = AQUI / "motor"
sys.path.insert(0, str(MOTOR))
import ajustes  # noqa: E402

PLAZAS = int(os.environ.get("BOLI_PLAZAS", 4))  # lo pesado de todos los vídeos, a la vez
os.dup2(os.open(os.devnull, os.O_RDONLY), 0)  # ffmpeg lee de la entrada: dentro de un bucle «while read» se comía las líneas que faltaban
ENV = {**os.environ, "BOLI_RAIZ": str(AQUI), "PATH": f"{os.environ.get('PATH', '')}:/opt/homebrew/bin", "OMP_NUM_THREADS": "1", "VECLIB_MAXIMUM_THREADS": "1", "PYTHONDONTWRITEBYTECODE": "1"}


def fin(x):
    raise SystemExit(x)


def turno(n, de="plaza"):
    """Coge `n` plazas de trabajo pesado y espera si no las hay. Se sueltan solas al acabar el proceso, aunque muera."""
    d = ajustes.CASA / "turnos"
    d.mkdir(parents=True, exist_ok=True)
    cola, mias = open(d / f"cola-{de}", "w"), []
    fcntl.flock(cola, fcntl.LOCK_EX)
    tope = PLAZAS if de == "plaza" else 1
    while len(mias) < min(n, tope):
        for i in range(tope):
            if i not in [k for k, _ in mias] and len(mias) < min(n, tope):
                f = open(d / f"{de}-{i}", "w")
                try:
                    fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    mias.append((i, f))
                except OSError:
                    f.close()
        if len(mias) < min(n, tope):
            time.sleep(.25)
    fcntl.flock(cola, fcntl.LOCK_UN)
    return mias


def py(script, *a, donde=MOTOR, **k):
    if not ajustes.PY.exists():
        fin("Falta el Python de este motor: ./boli instala")
    return subprocess.run([str(ajustes.PY), str(Path(donde) / script), *map(str, a)], env=ENV, **k).returncode


def dice(script, *a, donde=MOTOR):
    """Como `py`, pero devuelve lo que ha escrito, además de enseñarlo."""
    r = subprocess.run([str(ajustes.PY), str(Path(donde) / script), *map(str, a)], env=ENV, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    print(r.stdout, end="", flush=True)
    return r.stdout + (f"\nha fallado {script}" if r.returncode else "")


def veredicto(p, z):
    """Una sola línea con todo lo que han dicho las comprobaciones."""
    o = [f"ha fallado {k}" for k, x in p.items() if "ha fallado" in x or "Traceback" in x]
    n = re.search(r"cruces con la cara: (\d+)", p["revisa"])
    if n and int(n[1]):
        o.append(f"un trazo cruza la cara en {n[1]} fotogramas (rozar el pelo vale: se mira)")
    if "AVISO" in p["revisa"]:
        o.append("el gancho tiene avisos")
    if "✗" in p["estilo"]:
        o.append("el estilo se sale de los aprobados (✗)")
    if "✗" in p["densidad"]:
        o.append("sonidos por minuto fuera de 60 a 82")
    if "BIEN" not in p["comprueba"]:
        o.append("el fichero o el sonido")
    n = re.search(r"(\d+) textos que no se leen y (\d+) a medias", z)
    if not n or n[1] != "0" or n[2] != "0":
        o.append("textos tapados dentro de Instagram")
    return "VEREDICTO: TODO BIEN. Falta mirarlo con los ojos" if not o else "VEREDICTO: A MIRAR · " + " · ".join(o)


def fichero(g):
    """El fichero de un guion: `VIDEO-h2.py`, `VIDEO-h3.py`… son `VIDEO.py` montado con otro hook (`montar.modulo`)."""
    return g if g.exists() else g.with_name(re.sub(ajustes.H, "", g.stem) + ".py")


def busca(n):
    f = [x / f"{n}.py" for x in [*sorted((AQUI / "guiones").glob("*/")), AQUI / "ejemplos"]]
    f = [x for x in f if fichero(x).exists()]
    return next((x for x in f if x.parent.name == "mios"), f[0] if f else None)


def guion(n):
    """El guion de un vídeo, por su nombre o por su ruta."""
    if n.endswith(".py"):
        return Path(n).resolve() if fichero(Path(n)).exists() else fin(f"no existe {n}")
    return busca(n) or fin(f"No hay guion «{n}» en guiones/ ni en ejemplos/. Para empezar uno: ./boli nuevo {n}")


def carpeta(n, tiene="tramos.json"):
    """La carpeta de un vídeo, por su nombre o por el fichero de su guion."""
    d = ajustes.VIDEOS / Path(n).stem
    return d if (d / tiene).exists() else fin(f"{d} no está preparada: ./boli corta {Path(n).stem} --bruto X.MOV")


def vistas(n):
    d = carpeta(n) / "vistas"
    d.mkdir(exist_ok=True)
    return d


def hoja(n, *tramos):
    if not 0 < len(tramos) < 5 or any(len(x.split()) != 2 for x in tramos):
        fin('de uno a cuatro tramos entre comillas: ./boli hoja VIDEO "0 6" "6 12"')
    G, V, e, P = guion(n), vistas(n), os.environ.get, []
    _t = turno(len(tramos))
    for x in tramos:
        a, b = x.split()
        o = V / f"hoja-{float(a):05.1f}-{float(b):05.1f}.png"
        P.append((o, subprocess.Popen([str(ajustes.PY), str(MOTOR / "montar.py"), str(G), str(o), "--hoja", a, b, "--cada", e("CADA", "3"), "--escala", e("ESCALA", ".33"), "--ancho", e("ANCHO", "200"), "--columnas", e("COLS", "13")], env=ENV)))
    mal = [o for o, p in P if p.wait()]
    print("\n".join(str(o) for o, _ in P if o not in mal))
    return len(mal)


def instagram(n, v, modo="reels"):
    a = mp4(n, v)
    if modo not in ("reels", "feed") or not a.exists():
        fin(f"{a} no está montado" if modo in ("reels", "feed") else "reels o feed")
    o, _t = a.with_name(f"{a.stem}-en-{modo}.mp4"), turno(1)
    return py(ajustes.ZONA, "ver", a, o, "--modo", modo) or print(o)


def zona(V, mp4):
    """Lee el vídeo montado dentro de Instagram y resume. El detalle, en `zona.txt`; los fotogramas no se guardan."""
    with open(V / "zona.txt", "w") as f:
        mal = py(ajustes.ZONA, "mide", mp4, V / "zona", stdout=f, stderr=f)
    x = (V / "zona.txt").read_text()
    for d in ("limpio", "reels", "feed"):
        shutil.rmtree(V / "zona" / d, ignore_errors=True)
    return "DENTRO DE INSTAGRAM: no se ha podido medir" + f" ({V / 'zona.txt'})" if mal else \
        f"DENTRO DE INSTAGRAM: {x.count('NO SE LEE')} textos que no se leen y {x.count('a medias')} a medias ({V / 'zona.txt'})"


def saca(n, v, *resto):
    B, G = carpeta(n), guion(n)
    V, log = B / "versiones" / v, B / f"{v}.log"
    if (V / f"{B.name}-{v}.mp4").exists():
        fin(f"{V} ya está montada: usa otro número. Las versiones no se pisan")
    with open(log, "w") as f:
        subprocess.Popen([sys.executable, "-B", str(AQUI / "boli.py"), "_saca", str(G), v], stdout=f, stderr=f, stdin=subprocess.DEVNULL, start_new_session=True)
    print(f"en marcha. Luego: ./boli espera {n} {v}")


def _saca(g, v):
    G = Path(g)
    B = ajustes.VIDEOS / G.stem
    V = B / "versiones" / v
    mp4 = V / f"{G.stem}-{v}.mp4"
    subprocess.run(["taskpolicy", "-B", "-p", str(os.getpid())], capture_output=True)  # macOS frena mucho lo que se lanza en segundo plano
    C, S = V / "codigo", V / "sonido"
    C.mkdir(parents=True, exist_ok=True)
    S.mkdir(exist_ok=True)
    for f in [*MOTOR.glob("*.py"), fichero(G)]:  # se monta con la copia guardada: lo que se toque después no entra a medias
        (C / f.name).write_bytes(f.read_bytes())
    shutil.copytree(MOTOR / "recursos", C / "recursos", dirs_exist_ok=True)
    G, di = C / G.name, lambda x: print(time.strftime("%H:%M:%S"), x, flush=True)
    try:
        _u, _t = turno(1, "saca"), turno(2)
        asas(str(g))
        di("la zona segura")
        if py("segura.py", G, donde=C):  # antes de montar: si algo no cabe, se arregla en el guion y no se pierde el cuarto de hora
            return di("NO SE MONTA: lo de arriba no cabe en la zona segura de Instagram. Menos palabras, otro sitio o una ventana más pequeña")
        di("sonido")
        if py("sonido.py", G, B / "audio/corte.wav", S / "mezcla.wav", "--capas", S, donde=C):
            return di("el sonido ha fallado")
        di("imagen")
        if py("montar.py", G, mp4, "--audio", S / "mezcla.wav", "--tasa", "12M", "--procesos", os.environ.get("BOLI_PROCESOS", 3), donde=C):
            return di("el montaje ha fallado")
        di("comprobaciones")
        partes = {k: dice(f"{k}.py", G, *q, donde=C) for k, q in (("revisa", ()), ("estilo", ()), ("densidad", ()), ("comprueba", (mp4, S)))}
        z = zona(V, mp4)
        print(z, flush=True)
        print(veredicto(partes, z), flush=True)
        di(f"{mp4}")
    except (SystemExit, Exception) as e:
        di(f"NO HA SALIDO: {e}")
    finally:
        print("ACABADO", flush=True)


def espera(n, v):
    log = carpeta(n) / f"{v}.log"
    for _ in range(36):
        x = log.read_text() if log.exists() else fin("no se ha lanzado: ./boli " + (f"exporta {n}" if v == "exporta" else f"saca {n} {v}"))
        if "ACABADO" in x.splitlines():
            return print(x[-6000:])
        time.sleep(3)
    print("\n".join(x.splitlines()[-3:]), "\nTODAVÍA NO: repite la orden", sep="")


def mp4(n, v):
    return carpeta(n) / "versiones" / v / f"{Path(n).stem}-{v}.mp4"


def final(n, v):
    V = vistas(n)
    for f in V.glob("final-*.png"):
        f.unlink()
    _t = turno(1)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(mp4(n, v)), "-vf", "fps=4,scale=198:-1,tile=13x4", str(V / "final-%d.png")], check=True)
    print("\n".join(map(str, sorted(V.glob("final-*.png")))))


def mira(n, v, a, b):
    o = vistas(n) / f"mira-{a}.png"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", a, "-to", b, "-i", str(mp4(n, v)), "-vf", "fps=6,scale=330:-1,tile=6x3", "-frames:v", "1", str(o)], check=True)
    print(o)


def hooks(n, v=None):
    c = carpeta(n) / "versiones" / v / "codigo" if v else None
    if c and not c.exists():
        fin(f"no existe {c}")
    _t, G = turno(2), guion(n)
    r = py("prueba_hooks.py", G, *([c] if c else []))
    if not r:  # si algo no cuadra se quedan, para mirarlos
        for f in (ajustes.CASA / "tmp").glob(f"{G.stem}-*.npy"):
            f.unlink()
    return r


def exporta(n, *a):
    """Los ficheros que se publican. `--como v3`: que la A sea esa versión."""
    G, a = guion(n), list(a)
    if re.search(ajustes.H, G.stem):
        fin(f"Se exporta el vídeo con todos sus hooks: ./boli exporta {G.stem[:-3]}")
    if "--sin-multiplicar" in a:
        a.remove("--sin-multiplicar")
        if "--numero" in a:
            fin("--numero es para multiplicar, y --sin-multiplicar, para que el cuerpo salga idéntico: uno de los dos")
    elif "--numero" not in a[:-1]:
        a += ["--numero", "1"]  # el 1: la A sale limpia, sin espejo ni cambios
    if "--como" in a[:-1]:
        i = a.index("--como") + 1
        f = mp4(n, a[i]) if not Path(a[i]).is_file() else Path(a[i]).resolve()
        a[i] = str(f) if f.exists() else fin(f"no existe {f}")
    if subprocess.run(["pgrep", "-f", f"_exporta {re.escape(str(G))}"], capture_output=True).returncode == 0:
        fin(f"{n} ya se está exportando: ./boli espera {n} exporta, y después la siguiente")
    log = carpeta(n) / "exporta.log"
    with open(log, "w") as f:
        subprocess.Popen([sys.executable, "-B", str(AQUI / "boli.py"), "_exporta", str(G), *a], stdout=f, stderr=f, stdin=subprocess.DEVNULL, start_new_session=True)
    k = 1 + len(ajustes.preparados(G.stem))
    print(f"en marcha: {'unos minutos' if k == 1 else f'un rato: van {k} arranques'}. Luego: ./boli espera {n} exporta")


def _exporta(g, *a):
    subprocess.run(["taskpolicy", "-B", "-p", str(os.getpid())], capture_output=True)
    try:
        _u, _t = turno(1, "saca"), turno(2)
        for h in ("", *(f"-h{k}" for k in ajustes.HOOKS[1:])):
            if (ajustes.VIDEOS / f"{Path(g).stem}{h}/tramos.json").exists():
                asas(f"{g[:-3]}{h}.py")
        sys.stdout.flush()
        if py("exporta_recetas.py" if "--numero" in a else "exporta.py", g, ajustes.ENTREGA, "--procesos", os.environ.get("BOLI_PROCESOS", 3), *a):
            print("NO ESTÁ LISTO: lo de arriba dice por qué", flush=True)
    except (SystemExit, Exception) as e:
        print("NO HA SALIDO:", e, flush=True)
    finally:
        print("ACABADO", flush=True)


def musica(n="--help", *a):
    """Las canciones, sobre lo ya exportado: todas menos la C."""
    if re.search(ajustes.H + r"|\.py$", n):
        fin(f"La canción se le pone al vídeo entero: ./boli musica {re.sub(ajustes.H, '', Path(n).name.removesuffix('.py'))}")
    _t = turno(1)
    return py("musica.py", n, ajustes.ENTREGA, *a)


def nuevo(n):
    if re.search(ajustes.H, n):
        fin(f"El hook {n[-1]} no lleva guion aparte: en el de {n[:-3]}, «if g.hook == {n[-1]}:» (docs/GUIA.md, «Los demás hooks»)")
    d = AQUI / "guiones/mios"
    f = d / f"{n}.py"
    if f.exists():
        fin(f"{f} ya existe")
    o = carpeta(n) / "origen.json"
    k = json.loads(o.read_text()).get("tomas_hook", 1) if o.exists() else 1
    d.mkdir(parents=True, exist_ok=True)
    f.write_text((AQUI / "ejemplos/esqueleto.py").read_text().replace("NOMBRE_DEL_VIDEO", n).replace("TOMAS_HOOK = 1 ", f"TOMAS_HOOK = {k} "))
    print(f"{f}\nYa se puede mirar: ./boli hoja {n} \"0 4\"")


def asas(n, donde=MOTOR):
    """Saca del bruto las asas que pide el guion y no están. Con un exportado no se puede: lo de antes y después del corte no está."""
    B = carpeta(n)
    r = subprocess.run([str(ajustes.PY), str(Path(donde) / "asas.py"), str(guion(n))], env=ENV, capture_output=True, text=True)
    if r.returncode:
        fin(r.stderr)
    q = [x for x in r.stdout.split() if not (B / f"planos/{int(x[:-1]):02d}{x[-1]}.mp4").exists()]
    if not q:
        return print("asas: ninguna que sacar")
    o = json.loads((B / "origen.json").read_text()) if (B / "origen.json").exists() else {}
    if o.get("via") != "bruto":
        return print(f"OJO: la cámara pasa de una toma a otra y faltan las asas {' '.join(q)}: esa toma se queda parada mientras pasa. No está la grabación de la que salió: "
                     "ese paso, por un portal, o el corte desde el bruto")
    print("asas:", *q)
    return py("prepara.py", B, "--bruto", o["bruto"], "--asas", *q, donde=AQUI / "corte")


def pantallas(n):
    B, r = ajustes.VIDEOS / n, 0
    hay = [(s, B / d, B / d / j) for s, d, j in (("interfaz.py", "interfaz", "estados.json"), ("pantallas.py", "pantallas", "pantallas.json")) if (B / d / j).exists()]
    if not hay:
        fin(f"escribe antes {B}/interfaz/estados.json o {B}/pantallas/pantallas.json (docs/GUIA.md, «Las apps»)")
    for s, c, j in hay:
        r |= py(s, c, j)
    return r


def clip(n, nombre, f, s="0"):
    o = ajustes.VIDEOS / n / "personas" / f"{nombre}.mp4"
    o.parent.mkdir(parents=True, exist_ok=True)
    # nueve segundos siempre: si el clip se acaba antes, vuelve a empezar
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-stream_loop", "-1", "-ss", s, "-t", "9", "-i", f, "-an", "-vf", "scale=432:768:force_original_aspect_ratio=increase,crop=432:768,fps=30", "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", str(o)], check=True)
    print(o)


def instala():
    return subprocess.run(["bash", str(AQUI / "instalar.sh")]).returncode


def con_turno(s, *fijo):
    def f(n, *a):
        _t = turno(1)
        return py(s, guion(n), *fijo, *a)
    return f


def sonido(n):
    B, _t = carpeta(n), turno(1)
    return py("sonido.py", guion(n), B / "audio/corte.wav", vistas(n) / "mezcla.wav")


def pausas(n):
    return py("pausas.py", guion(n))


def prueba(n=None, *a):
    hecho = ajustes.CASA / ".probado"
    if n and hecho.exists() and hecho.read_text() == ajustes.codigo():  # las del motor ya pasaron con este mismo código: solo la de este vídeo
        return py("prueba_varia.py", guion(n), *a)
    return py("prueba_zona.py") or py("prueba_gancho.py") or py("prueba_varia.py", *([guion(n), *a] if n else []))


def suelta(n, *t):
    o, _t = vistas(n) / "suelta.png", turno(1)
    return py("suelta.py", guion(n), o, *t) or print(o)


def palabras(n):
    f = busca(n)
    return py("palabras.py", carpeta(n, "palabras.json"), *([fichero(f)] if f else []))


def compara(*q):
    """Dos mp4, o un vídeo y dos de sus versiones."""
    if len(q) == 3:
        q = [mp4(q[0], v) for v in q[1:]]
    if len(q) != 2 or not all(Path(x).is_file() for x in q):
        fin("./boli compara VIDEO v1 v2   o   ./boli compara A.mp4 B.mp4")
    return py("compara.py", *q)


ORDENES = dict(instala=instala, comprueba=lambda *a: subprocess.run([sys.executable, "-B", str(AQUI / "comprobar.py"), *a]).returncode, corta=lambda *a: py("corta.py", *a, donde=AQUI / "corte"), **{"revisa-corte": lambda n: py("revisa.py", n, donde=AQUI / "corte")}, palabras=palabras, nuevo=nuevo, pantallas=pantallas,
               clip=clip, asas=asas, hoja=hoja, suelta=suelta, revisa=con_turno("revisa.py"), estilo=con_turno("estilo.py"), segura=con_turno("segura.py"), densidad=con_turno("densidad.py"), sonido=sonido, saca=saca, _saca=_saca, espera=espera, final=final,
               mira=mira, hooks=hooks, pausas=pausas, prueba=prueba, exporta=exporta, _exporta=_exporta, musica=musica, instagram=instagram, compara=compara)

if __name__ == "__main__":
    o, *a = sys.argv[1:] or ["ayuda"]
    if o not in ORDENES:
        fin(__doc__)
    if "--receta" in a[:-1]:  # mirar el vídeo con una de las cinco recetas de multiplicar (`motor/recetas.py`)
        i = a.index("--receta")
        import recetas
        ENV["BOLI_RECETA"] = os.environ["BOLI_RECETA"] = json.dumps(recetas.de(a[i + 1]))
        del a[i:i + 2]
    if "--varia" in a[:-1]:  # el cuerpo dibujado como en la versión A, B, C, D o E (`motor/varia.py`)
        i = a.index("--varia")
        ENV["BOLI_VARIA"] = os.environ["BOLI_VARIA"] = a[i + 1].upper()
        del a[i:i + 2]
    for e in (ENV, os.environ):  # solo cuenta la de esta orden, no la que hubiera en la terminal
        e.pop("BOLI_OPCION", None)
    if "--opcion" in a[:-1]:  # mirar otra edición del gancho dibujado (`motor/gancho.py`)
        i = a.index("--opcion")
        if o in ("saca", "_saca", "exporta", "_exporta", "hooks", "pausas"):
            fin("--opcion es para mirar: la edición que se saca o se exporta se dice en el guion, en OPCION")
        if a[i + 1] not in ("1", "2", "3"):
            fin("--opcion es 1, 2 o 3")
        ENV["BOLI_OPCION"] = os.environ["BOLI_OPCION"] = a[i + 1]
        del a[i:i + 2]
    try:
        sys.exit(ORDENES[o](*a) or 0)
    except TypeError as e:
        if "argument" not in str(e):
            raise
        fin(f"a «{o}» le falta o le sobra algo.\n{__doc__}")
