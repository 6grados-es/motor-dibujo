"""Cuántos sonidos por minuto lleva un guion:  python densidad.py GUION.py     (los aprobados, de 60 a 82)"""
import sys
from collections import Counter

import montar

v, q = montar.con_sonido(sys.argv[1])
o = q["sucesos"]
c, n = Counter(x.tipo for x in o), len(o) * 60 / v.dura
print(f"{'  ' if 60 <= n <= 82 else '✗ '} {len(o)} sonidos en {v.dura:.1f} s = {n:.0f} por minuto (los aprobados, de 60 a 82) · distintos {len(c)}")
