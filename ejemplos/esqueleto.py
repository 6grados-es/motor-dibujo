"""NOMBRE_DEL_VIDEO.

EL RECORRIDO, antes que nada. Por cada frase, qué traza la línea y en qué se convierte; entre fila y fila no se levanta de la pantalla:

  lo que se dice      qué traza -> en qué se convierte
  el arranque         el marco del recuadro -> da la vuelta por el borde mientras se abre -> subraya el titular
  …                   …
  el final            lo último que haya -> el marco: el recuadro se cierra como empezó

Los sitios (el titular, la palabra de abajo, el círculo) son de muestra: mira en la hoja dónde está su cara y el subtítulo, y muévelos.
Este fichero ya funciona: trae el arranque, UNA transición de muestra (se entra por un círculo) y el cierre. Falta el vídeo entero.
Primero el vídeo con el hook 1. Aprobado, los demás hooks se escriben aquí mismo, con `g.hook`: solo cambia el arranque.
"""
from guia import *  # noqa: F403
import dibujos as D  # noqa: E402,F401
import motor as M  # noqa: E402
import trazo as T  # noqa: E402


TOMAS_HOOK = 1  # cuántas tomas del principio son el hook 1: desde ahí, el cuerpo, igual en todos
TITULAR = {1: ("EL TITULAR", "LO IMPORTANTE"), 2: ("OTRO TITULAR", "OTRA COSA"), 3: ("EL TERCERO", "Y LO SUYO"),
           4: ("EL CUARTO", "COMO EL UNO"), 5: ("EL QUINTO", "COMO EL DOS")}  # el 4 y el 5, si los hay


def arregla(ws):
    """Las palabras que se oyeron mal: {"como sale": "como es"}. Si hay que cambiar solo una de varias iguales, mirando su segundo."""
    for w in ws:
        w["p"] = {}.get(w["p"], w["p"])
    return ws


def monta():
    g = Guia("NOMBRE_DEL_VIDEO", arregla)
    en, toma, n = g.en, g.toma, len(g.tr)  # en("palabra", 2) = el segundo en que se dice por segunda vez; toma(3) = en qué segundo empieza la toma 3

    # ── la persona: un corte, un tamaño que se note. (zoom, empuje): el empuje es lo que se acerca, despacio, dentro de la toma ──
    prota = g.persona([(1.0 + .14 * (i % 2), .012) for i in range(n)], fondo=lambda t: .46)
    # otro encuadre, como si hubiera otra cámara: las transiciones van de uno a otro
    g.plano("cerca", 1.3, .012)

    # ── los tiempos, todos juntos y clavados a palabras (aquí, a las tomas, porque aún no se sabe qué se dice) ──
    abre = .52
    fin_titular = toma(TOMAS_HOOK) if n > TOMAS_HOOK else 2.4  # donde empieza el cuerpo. De aquí en adelante, ningún segundo escrito a mano sin g.c(…)
    entra = fin_titular + 1.2
    vuelve = entra + 2.6
    cierra = g.dura - .62

    # 1 · el arranque del reel: solo la persona, cerca; el recuadro se abre y descubre el titular
    # en los demás hooks, el mismo recuadro y otro dibujo, en otro sitio: «if g.aspecto == 2:» (el 2 y el 5; el 4 va como el 1), con sus palabras en g.hk("palabra")
    c = g.arranque_reel(abre, caja=(420, 1026), aire=100, luego=fin_titular - 1.0)
    c.cierra = (fin_titular + .2, fin_titular + .21)
    sube = lambda d: (lambda t: M.afin(1, 0, d * (1 - c.p(t))))
    g.titular([(TITULAR[g.hook][0], 250, 110)], abre - .1, quita=(fin_titular, .004), esp="en:prota", detras=True, recorte="cuadro", mov=sube(200))
    sub = T.subrayado(150, 1558, 660, True)
    g.titular([(TITULAR[g.hook][1], 1436, 104)], abre - .1, quita=(fin_titular, .004), esp="en:prota", recorte="cuadro", mov=sube(420 + 1026 - 36 - (1436 + 104)))  # nace entero dentro del recuadro y baja con él. A la izquierda: a la derecha van los botones de Instagram
    g.raya(sub, fin_titular - 1.0, fin_titular - .5, "en:prota", con=.3, g=9)

    # 2 · la muestra: la línea dibuja un círculo a su lado, y por él se entra a otro plano suyo
    x, y, r = 850, 1000, 150
    aro = T.anillo(x, y, r, r, 1.0, -2.2, 5, 2.4, 0.0)
    g.en_forma("aro", aro, (x, y), r, 420, [("entrar", entra, .62)], entra + .3, fuera="prota", dentro="cerca", abre=(entra - .5, entra - .3), tarda=1.5)
    g.raya(aro, fin_titular + .1, entra - .4, "fuera:aro", con=.2, g=9, hasta=entra + .5, recoge=.3)

    # … aquí va el vídeo: una figura detrás de otra, con g.raya(…), g.titular(…), g.portal(…), g.dibujo(…) …

    # 3 · se cierra como empezó, en la última palabra
    corte = cuadro_reel(420, 1026)
    pose = lambda p: M.afin(.965 + .035 * p, W / 2 * .035 * (1 - p), 100 * (1 - p))
    final = g.portal("final", "negro", "cerca", (0, 0, W, H), [("salir", cierra, .52, M.al_reves(curva_recorte))], corte, radio=44, pose=pose, borroso=True)
    g.raya(enmarca(final, 2, 1, 3.4, 17, 6, 17, 44, "abajo-izq", MARCO_REEL), cierra - 1.0, cierra + .04, "fuera:final", con=.36, hasta=g.dura - .3, recoge=.26)

    v = g.video("negro", sitios={"prota": (0, 0), "cerca": (0, 0), "hondo": (0, 1)}, sub_y=.67)
    v.t = dict(abre=abre, sub=fin_titular - 1.0, entra=entra, cierra=cierra)  # los tiempos que necesita el sonido
    return v


def sonido(v):
    """Uno distinto en cada transición (`PASOS`, en guia.py) y silencio en lo demás. Los tiempos son los de la imagen."""
    q = v.t
    L = [
        suelto("click-mechanical-click-3", q["abre"] - .1, -21, 0, .3, ancla="inicio"), paso(v, "abre", q["abre"], q["abre"] + .46),
        raya(q["sub"] + .1, 5, .16),
        paso(v, "dentro", q["entra"], q["entra"] + .62),
        paso(v, "cierra", q["cierra"], q["cierra"] + .52),
    ]
    return suena(v, L, entra=q["abre"] + .4)
