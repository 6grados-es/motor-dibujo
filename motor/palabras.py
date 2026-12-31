"""Lo que se dice en un vídeo, con su segundo:  python palabras.py CARPETA [GUION.py]

Cada palabra sale como se la llama en el guion: `Opus3=24.10-24.42` es `en("Opus", 3)`, la tercera vez que se dice. Con el guion, ya corregidas por su `arregla`.
Debajo, las tomas: en qué segundo empieza cada una y qué se dice en ella. De un hook que no es el 1 solo salen las suyas, que en el guion son `hk("palabra", n)`.
"""
import json
import sys
from collections import Counter
from pathlib import Path

import montar

B = Path(sys.argv[1])
ws = json.loads((B / "palabras.json").read_text())
if len(sys.argv) > 2:
    ws = montar.modulo(sys.argv[2]).arregla(ws)
c, o = Counter(), []
for w in ws:
    k = w["p"].strip(".,¿?¡!:")
    c[k] += 1
    o.append(f"{k}{c[k] if c[k] > 1 else ''}={w['t']:.2f}-{w['f']:.2f}")
print(" ".join(o), "\n")
suyas = json.loads((B / "hook.json").read_text())["tomas"] if (B / "hook.json").exists() else None
for i, q in enumerate(json.loads((B / "tramos.json").read_text())):
    if suyas is not None and i not in suyas:
        continue
    a, b = q["t"] / 30, (q["t"] + q["n"]) / 30
    print(f"toma {i:2}  {a:6.2f} a {b:6.2f}  ", " ".join(w["p"] for w in ws if a - .1 <= (w["t"] + w["f"]) / 2 < b - .1 or (i == 0 and w["t"] < a)))
