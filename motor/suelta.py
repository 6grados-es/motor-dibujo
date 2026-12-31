"""Unos fotogramas sueltos de un guion, uno al lado de otro:  python suelta.py GUION.py salida.png 3.2 4.1 …"""
import sys

import cv2
import numpy as np

import montar

v = montar.carga(sys.argv[1])
I = [v.fotograma(round(float(t) * 30), .4) for t in sys.argv[3:]]
for i, t in zip(I, sys.argv[3:]):
    cv2.putText(i, t, (8, 30), 0, .8, (0, 255, 255), 2)
cv2.imwrite(sys.argv[2], np.hstack(I))
