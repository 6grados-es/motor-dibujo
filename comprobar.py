"""¿Está este Mac listo? Dice qué hay, qué falta y cómo se arregla. No instala ni cambia nada.      ./boli comprueba"""
import os
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.dont_write_bytecode = True
AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI / "motor"))
import ajustes as A  # noqa: E402

falta = []


def di(bien, que, arreglo="", obliga=True):
    print(f"  {'bien  ' if bien else 'FALTA ' if obliga else 'aviso '} {que}" + ("" if bien else f"\n          → {arreglo}"), flush=True)
    if not bien and obliga:
        falta.append(que)


r = lambda *a: subprocess.run([str(x) for x in a], capture_output=True, text=True)
print("Motor de dibujo en este Mac")
di(r("uname", "-sm").stdout.strip() == "Darwin arm64", "Mac con chip de Apple", "usa la gráfica y la visión de macOS")
cod = r("ffmpeg", "-hide_banner", "-encoders").stdout if shutil.which("ffmpeg") else ""
di("hevc_videotoolbox" in cod and "libx264" in cod, "ffmpeg", "./boli instala")
di(shutil.which("swiftc"), "las herramientas de Apple", "xcode-select --install")
di(r(A.PY, "-c", "import cv2, numpy, scipy, PIL").returncode == 0, "las cuentas de imagen y sonido", "./boli instala")
di((A.CASA / "bin/silueta").exists(), "la silueta de la persona", "./boli instala (¿está conectado el disco?)")
di(A.WHISPER.exists() and r(A.WHISPER, "-I", "-c", "import mlx_whisper").returncode == 0, "el oído, para cortar sin fallos", "./boli instala")
q = r(A.PY, "-B", "-c", f"import sys; sys.path[:0] = [{str(AQUI / 'motor')!r}, {str(AQUI / 'corte')!r}]; import guia, gancho, caras, encaja, exporta_recetas, musica, corta, revisa; print('va')")
di("va" in q.stdout, "el motor arranca", (q.stderr.strip().splitlines() or ["?"])[-1])
codigo = A.codigo()
hecho = A.CASA / ".probado"
if not falta and "--todo" not in sys.argv and hecho.exists() and hecho.read_text() == codigo:
    di(True, "las pruebas del motor (pasadas en este Mac con este mismo código; ./boli comprueba --todo las repite)")
elif not falta:  # dibujan un vídeo inventado y miran lo que sale: un par de minutos. Solo se repiten si el código cambia
    print("  …      paso las pruebas del motor, un par de minutos", flush=True)
    P = [("corte/pruebas_corte.py", "el corte: sus casos de prueba"), ("motor/prueba_gancho.py", "el gancho dibujado"), ("motor/prueba_zona.py", "la zona segura de Instagram"), ("motor/prueba_varia.py", "las versiones")]
    with ThreadPoolExecutor(max(2, min(4, os.cpu_count() // 3))) as e:
        for (f, n), q in zip(P, e.map(lambda x: r(A.PY, "-B", AQUI / x[0]), P)):
            di(q.returncode == 0, n, (q.stdout + q.stderr).strip()[-400:])
    if not falta:
        hecho.write_text(codigo)
di(A.chrome(), "un navegador para pintar las pantallas de apps", "instala Google Chrome. Solo hace falta si en el vídeo sale una app", obliga=False)
n = len(A.canciones()[0]) if A.CANCIONES.exists() else 0
di(n, f"tus canciones ({n})", "deja en canciones/ los .mp3 que tengas permiso de usar. Sin ellas el vídeo sale igual, solo con la voz y los efectos", obliga=False)
di(shutil.which("claude"), "la orden claude (el corte le pregunta sola)", "no hace falta: el corte deja la pregunta escrita y la contesta el Claude con el que estás hablando", obliga=False)
libre = shutil.disk_usage(A.CASA if A.CASA.exists() else Path.home()).free / 1e9
di(libre > 15, f"sitio: {libre:.0f} GB libres en {A.CASA}", 'un vídeo ocupa de 3 a 5 GB. Para usar un SSD, crea ajustes.json con {"taller": "/Volumes/MI-SSD/boli-blanco"} y repite ./boli instala', obliga=libre < 5)
lib = re.search(r"(\d+)%", r("memory_pressure").stdout.split("percentage")[-1])
di(lib and int(lib[1]) >= 30, f"memoria libre: {lib[1] if lib else '?'} %", "cierra aplicaciones antes de sacar un vídeo", obliga=False)
print("\nLISTO. Dile a Claude: «edita este vídeo», y arrástrale el fichero" if not falta else f"\nFALTA: {len(falta)}")
sys.exit(bool(falta))
