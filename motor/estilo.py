"""¿Lleva la línea el vídeo, o son dibujos pintados encima? Lo mide sin pintar nada, contra los dos vídeos aprobados.

  python estilo.py guiones/mios/VIDEO.py

- «mueve»: % del tiempo en que LA línea está dibujando o recogiendo. «hueco»: el rato más largo sin ella en pantalla.
- «de cero»: cuántas veces por minuto empieza sin venir de la figura de antes. Cuantas menos, más es una sola línea.
- «sueltos»: dibujos por minuto que no traza ella (sin contar letras ni cifras). Es lo que hace que parezcan monigotes pintados encima.
- «viajes»: transiciones por minuto que hace una forma (entrar, salir, recorte), y «pasos» de cámara; «iguales», los que van de la persona a la persona.
"""
import sys

import numpy as np

import montar
import motor as M
import trazo as T


def carga(f):
    return montar.carga(f)


def mide(v):
    L, ts, mv, hay = v.lin, np.arange(0, v.dura, 1 / M.FPS), [], []
    for t in ts:
        a, b = L.cola(t), L.cabeza(t)
        mv.append(abs(L.cabeza(t + 1 / M.FPS) - b) + abs(L.cola(t + 1 / M.FPS) - a) > 1e-4)
        hay.append(b - a > .02 and any(len(q[0]) > 1 for q in L.trozos(t)))
    h, peor, donde = 0, 0, 0
    for t, q in zip(ts, hay):
        h = 0 if q else h + 1
        if h > peor:
            peor, donde = h, t
    mi = v.dura / 60
    per = lambda n: isinstance(v.esc.get(n), M.Persona)
    sue = [s for s in v.sue if not isinstance(s.tz[0], (T.Letras,)) and not any(isinstance(q, T.Letras) for q in s.tz) and s.dur > .02]
    q = v.presencia()
    return dict(figuras=len(L.f) / mi, mueve=100 * np.mean(mv), visible=100 * np.mean(hay), hueco=peor / M.FPS, donde=donde - peor / M.FPS, cero=sum(f.nuevo for f in L.f) / mi, sueltos=len(sue) / mi,
                viajes=sum(len(p.mueve) for p in v.por) / mi, pasos=len(v.pasos) / mi, iguales=sum(per(p.de) and per(p.a) for p in v.pasos), llena=q[0], ventana=q[1], sin=q[2])


APROBADOS = {"200-euros (aprobado)": dict(figuras=57, mueve=58, visible=97, hueco=.7, cero=14, sueltos=76, viajes=14, pasos=3, iguales=0, llena=58, ventana=28, sin=14),
             "uno aprobado": dict(figuras=55, mueve=61, visible=98, hueco=.9, cero=8, sueltos=24, viajes=11, pasos=2, iguales=0, llena=72, ventana=15, sin=13)}
LISTON = [("figuras por minuto", "figuras", 50, 62), ("% que se mueve", "mueve", 55, 100), ("% que se ve", "visible", 95, 100), ("rato sin línea", "hueco", 0, 1.05), ("empezadas de cero por minuto", "cero", 0, 15),
          ("sueltos por minuto", "sueltos", 0, 80), ("viajes por minuto", "viajes", 11, 18), ("pasos de la persona a la persona", "iguales", 0, 0), ("% en que llena la pantalla", "llena", 55, 100), ("% sin la persona", "sin", 0, 15)]


def fila(n, r):
    donde = f" en {r['donde']:4.1f}" if "donde" in r else " " * 8
    print(f"{n[-33:]:34}{r['figuras']:8.0f}{r['mueve']:9.0f}{r['visible']:9.0f}{r['hueco']:8.1f}{donde}{r['cero']:8.0f}{r['sueltos']:12.0f}{r['viajes']:12.0f}{r['pasos']:10.0f} ({r['iguales']}){r['llena']:15.0f}/{r['ventana']:.0f}/{r['sin']:.0f}")


if __name__ == "__main__":
    print(f"{'':34}figuras/min  mueve%  visible%  hueco(s)  de cero/min  sueltos/min  viajes/min  pasos/min (iguales)  llena/ventana/sin él")
    for n, r in APROBADOS.items():
        fila(n, r)
    for f in sys.argv[1:]:
        r = mide(carga(f))
        fila(f, r)
        for n, k, a, b in LISTON:
            if not a - .5 <= r[k] <= b + (.5 if k != "hueco" else 0):
                print(f"✗  {n}: {r[k]:.1f} (de {a} a {b})")
