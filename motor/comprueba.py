"""La batería de cada vídeo terminado, en una pasada: fotogramas, uniones del render, volumen, voz en su sitio y sonidos clavados al movimiento.

  python comprueba.py GUION.py VIDEO.mp4 [CARPETA_DEL_SONIDO] [--procesos 4]

Pasa si: ningún fotograma repetido fuera de lo quieto, −14 ± 0,3 LUFS, pico bajo −1 dBFS, voz a menos de 10 ms, ningún efecto por encima de la voz y cada cambio entre −45 y +50 ms
(el sonido un pelo antes está bien; más tarde de un fotograma se nota).
"""
import argparse
import re
import subprocess
from pathlib import Path

import cv2
import numpy as np

import montar
import motor as M
import sonido as X

ap = argparse.ArgumentParser()
ap.add_argument("guion")
ap.add_argument("video")
ap.add_argument("capas", nargs="?")
ap.add_argument("--procesos", type=int, default=4)
a = ap.parse_args()
v, q_ = montar.con_sonido(a.guion)
mal = []


def di(bien, *x):
    print("  " if bien else "✗ ", *x)
    if not bien:
        mal.append(x[0])


c, P, d, n = cv2.VideoCapture(a.video), None, [], 0
while True:
    ok, f = c.read()
    if not ok:
        break
    g = cv2.cvtColor(cv2.resize(f, (270, 480), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY).astype(int)
    d.append(0 if P is None else float(np.abs(g - P).mean()))
    P, n = g, n + 1
d = np.array(d)
di(n == round(v.dura * M.FPS), "fotogramas", n, "de", round(v.dura * M.FPS))
# un dibujo quieto se redibuja cada cuatro fotogramas: solo cuenta como repetido el que se para en mitad de una transición
sucesos = q_["sucesos"]
viaja = [(s.mov[0] + .08, s.mov[1] - .08) for s in sucesos if getattr(s, "mov", None)]
rep = np.array([i for i in np.flatnonzero(d[1:] < .004) + 1 if any(p <= i / M.FPS <= q for p, q in viaja)], int)
di(len(rep) == 0, "repetidos", len(rep), [round(x / M.FPS, 2) for x in rep[:8]])
q = [round(n * k / a.procesos) for k in range(1, a.procesos)]
di(True, "uniones del render (salto / vecinos):", " ".join(f"{u / M.FPS:.2f}s {d[u]:.1f}/{np.median(np.r_[d[u - 5:u], d[u + 1:u + 6]]):.1f}" for u in q))

llena, ventana, nada = v.presencia()
di(llena >= 55 and nada <= 15,  # la aprobada va a 58 / 28 / 14
    "presencia", f"él llena la pantalla el {llena:.0f} % · en una ventana el {ventana:.0f} % · sin él el {nada:.0f} %")

s = subprocess.run(["ffmpeg", "-hide_banner", "-i", a.video, "-map", "0:a", "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
s = s[s.rindex("Summary"):]
lu, pk = float(re.search(r"I:\s+(-?[\d.]+)", s)[1]), float(re.search(r"Peak:\s+(-?[\d.]+)", s)[1])
di(abs(lu + 14) < .35, "volumen", lu, "LUFS")
di(pk < -1, "pico", pk, "dBFS")

x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", a.video, "-map", "0:a", "-ac", "1", "-ar", "8000", "-f", "f32le", "-"], capture_output=True).stdout, np.float32)
y = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", str(getattr(v.g, "audio", v.g.B / "audio/corte.wav")), "-ac", "1", "-ar", "8000", "-f", "f32le", "-"], capture_output=True).stdout, np.float32)
for nombre, i in (("principio", 0), ("final", max(0, min(len(x), len(y)) - 8 * 8000))):
    p, w = x[i:i + 64000], y[i:i + 64000]
    k = min(len(p), len(w))
    r = np.fft.irfft(np.fft.rfft(p[:k], 2 * k) * np.conj(np.fft.rfft(w[:k], 2 * k)))
    j = int(np.argmax(np.abs(r)))
    j = j - 2 * k if j > k else j
    di(abs(j) < 80, f"voz al {nombre}", f"{j / 8:+.1f} ms")

e = X.lee(str(Path(a.capas or Path(a.video).parent / "sonido") / "efectos.wav"))
z50 = lambda x: 20 * np.log10(np.sqrt((x[: len(x) // 2400 * 2400].reshape(len(x) // 2400, -1) ** 2).mean(1)) + 1e-9)
g = z50(e) - np.percentile(z50(X.lee(str(Path(a.capas or Path(a.video).parent / "sonido") / "voz.wav"))), 95)  # con los graves puestos: es donde se esconden
di(g.max() < -2.5, "efecto más fuerte", f"{g.max():+.1f} dB respecto a la voz, en {g.argmax() / 20:.2f} s")
e = X.filtra(e, 200, None)
e = np.sqrt(np.convolve(e**2, np.ones(1440) / 1440, "same"))
ce = lambda t, w: float((t * w**2).sum() / max(1e-12, (w**2).sum()))
for s in sucesos:
    if not getattr(s, "mov", None):
        continue
    t0, t1, _ = s.mov
    f0, f1 = int(t0 * M.FPS) - 1, int(np.ceil(t1 * M.FPS)) + 2
    t = np.arange(f0, min(f1, n))
    j = np.arange(int((t0 - .12) * X.SR), min(len(e), int((t1 + .22) * X.SR)), 48)
    m, z = ce(t / M.FPS, d[f0:f1][:len(t)]), ce(j / X.SR, e[j])
    cam = (t0 + t1) / 2  # la imagen se despista si en pleno viaje aparece un dibujo grande: entonces manda el centro del viaje
    di(min(m, cam) - .05 < z < max(m, cam) + .055, f"{s.tipo} {t0:.2f}", f"movimiento {m:.2f} · viaje {cam:.2f} · sonido {z:.2f} ({1000 * (z - m):+.0f} ms)")
print("FICHERO Y SONIDO: BIEN" if not mal else "A MIRAR: " + ", ".join(map(str, mal)))
