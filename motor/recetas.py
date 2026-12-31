"""Las cinco recetas de multiplicar (`receta_multiplicar.py`) en este motor, para que las versiones de un vídeo no se parezcan entre sí ni en el cuerpo.

Sin `BOLI_RECETA` no cambia nada: ni un píxel ni una muestra. La pone `./boli ORDEN VIDEO --receta 1…5` para mirar una, y `./boli exporta VIDEO --numero N`, que le da a cada letra la suya.

  espejo       se voltea el fotograma entero, con sus dibujos y sus ventanas, así que nada pasa a tapar lo que no tapaba. Se leen del derecho las letras y cifras a mano, los titulares
               (que además se quedan en su sitio), los subtítulos, las capturas y fotos, los logos y lo que va marcado con `T.recto`. También cambia de lado el sonido
  saturación   solo la grabación: ni capturas, ni logos, ni los blancos de la línea
  zoom y       solo la grabación, desde el centro. La cara que siguen la línea y los dibujos es la ya ampliada
  descentrado
  velocidad    al vídeo ya montado: imagen y sonido a la vez, sin cambiar el tono. La línea sigue en su palabra. La canción se pone después, a su velocidad
  arranque     los fotogramas que se quita al principio
"""
import json
import os

NADA = dict(num=0, espejo=False, sat=1.0, vel=1.0, salta=0, zoom=0.0, descentrado=False)
R = {**NADA, **json.loads(os.environ.get("BOLI_RECETA") or "{}")}
ESPEJO, SAT, VEL, SALTA = bool(R["espejo"]), R["sat"], R["vel"], R["salta"]
ZOOM = 1 + R["zoom"]
DX, DY = (.0075, .0045) if R["descentrado"] else (0, 0)  # en pantallas


def de(q):
    """Una receta por su número (1 a 5)."""
    import ajustes
    M = ajustes.receta()
    return {**NADA, **M.RECETAS[int(q)], "num": int(q)}


def cuantos(n):
    """Los fotogramas que quedan de `n`."""
    return int((n - SALTA) / VEL + 1e-9)


def fuente(k):
    """Qué fotograma del vídeo montado es el `k` del que se publica."""
    return SALTA + int(round(k * VEL))
