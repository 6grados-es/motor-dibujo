"""En qué segundos se diferencian dos vídeos, fotograma a fotograma:  python compara.py A.mp4 B.mp4

Cada fotograma a 135x240 en gris. «Distinto» es que algún punto cambie más de 25 de 255: por debajo es lo que cambia el codificador.
"""
import subprocess
import sys

import numpy as np


def lee(p):
    b = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-vf", "scale=135:240", "-pix_fmt", "gray", "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(b, np.uint8).reshape(-1, 240, 135).astype(np.int16)


a, b = map(lee, sys.argv[1:3])
n = min(len(a), len(b))
d = np.abs(a[:n] - b[:n])
m, media = d.reshape(n, -1).max(1), d.reshape(n, -1).mean(1)
q = np.flatnonzero(m > 25)
print(f"{len(a)} y {len(b)} fotogramas · distintos {len(q)} · diferencia media {media.mean():.3f} de 255 · la mayor, {m.max()} en {m.argmax() / 30:.2f} s")
for g in np.split(q, np.flatnonzero(np.diff(q) > 3) + 1):
    if len(g):
        print(f"  {g[0] / 30:.2f} a {g[-1] / 30:.2f} s, hasta {m[g].max()}")
