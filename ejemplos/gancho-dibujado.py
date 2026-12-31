"""El gancho dibujado (`docs/GANCHOS.md`), en corto: dos arranques de modelo, sacados de los que eligió el autor. Se leen y se copian a un guion.

  EL HOOK 1, una multitud que se multiplica: dos personas, y de cada una salen más hasta que no caben; todas salen despedidas y por el hueco está él
  EL HOOK 2, un objeto enorme que se rompe: dedos de todos los colores le dan golpes a una bombilla, se agrieta y revienta; donde estaba, se abre el círculo con él

Lo que tienen en común, que es la regla: el título en un bloque y el logo desde el fotograma 0, color de relleno, algo distinto cada tres décimas y la persona dentro antes de 2,4 s.
El resto del vídeo aquí no está: después del gancho se ve a la persona sola y el recuadro se cierra. `./boli prueba` monta este fichero con una persona inventada.
"""
from guia import *  # noqa: F403
import caras as CA  # noqa: E402
import gancho as G  # noqa: E402
import motor as M  # noqa: E402

VIDEO = "NOMBRE_DEL_VIDEO"
OPCION = {1: 1, 2: 2}  # qué edición lleva cada hook. Un hook que no esté aquí va con el arranque de siempre
ENTRA = {1: 1.46, 2: 1.26}  # cuándo entra la persona en cada edición


def se_multiplica(g, abre):
    """Edición 1. Arriba y abajo, una persona; y de cada una, 4, 12, 35 y 88. El título, en medio."""
    esc = g.esc["negro"] = CA.Gente()
    cuantas, cuando = [1, 4, 12, 35, 88], [-1, .2, .5, .8, 1.1]
    for sem, y0, y1 in ((908, 40, 730), (1109, 1190, 1880)):
        sitios = [G.rejilla(40, y0, 1040, y1, n) for n in cuantas]
        for i in reversed(range(cuantas[-1])):  # las nuevas, por detrás de las que ya estaban
            grupo = next(j for j, n in enumerate(cuantas) if i < n)
            (x, y), r = sitios[-1][0][i], sitios[-1][1]

            def va(t, i=i, sitios=sitios):
                """Dónde está y cuánto mide: en cada grupo pasa del sitio que tenía al nuevo, más pequeña; al final sale despedida."""
                j = max(0, sum(t >= c for c in cuando) - 1)
                de, a = ((*sitios[k][0][i % cuantas[k]], sitios[k][1]) for k in (max(0, j - 1), j))
                p = 1 - (1 - min(1, max(0, (t - cuando[j]) / .2))) ** 3 if j else 1
                x, y, z = (u + (v - u) * p for u, v in zip(de, a))
                y += .13 * z * math.sin(12 * t + 1.7 * i)
                return *G.explota(x, y, abre, 540, 960)(t), z * (1 + 3 * max(0, t - abre))
            esc.cara(sem + i, x, y, r, a=cuando[grupo], dura=.16 if grupo else 0, mov=G.ruta(x, y, r, va), g=3.4).crece = .62
    G.pum(g, abre, cy=960)
    g.titular_centro(("BLACK MIRROR", "LO PREDIJO"), abre - .02, caja=(938, 1176), quita=.08)
    esc.logo(455, 750, 170, mov=crece_y_sale(abre))


def se_rompe(g, abre):
    """Edición 2. La bombilla, enorme; los dedos le dan, cada golpe la agrieta y revienta un pelo antes de que entre la persona. Abajo, el corro que grita."""
    esc = g.esc["negro"] = CA.Gente()
    cx, cy, R, parte = 540, 470, 262, abre - .13
    CA.multitud(esc, 27, lambda x, y: y > 1400 and math.hypot(x - 540, y - 1465) > 135, abre, cx, cy)
    dedos = np.linspace(-math.pi - .32, .32, 11)

    def escena(t):
        golpe_ = sum(math.exp(-(t - a) / .06) * (t >= a) for a in np.arange(.02, parte, .1))
        o = []
        if t < parte:
            o += CA.bombilla(cx + 9 * golpe_ * math.sin(70 * t), cy + 9 * golpe_ * math.cos(53 * t), R * (1 + .025 * golpe_), .03 * golpe_ * math.sin(40 * t), roto=max(.08, t / parte))
        for i, w in enumerate(dedos):
            d = R + 34 + 95 * abs(math.sin(math.pi * (t * 5 + i * .37))) + 1500 * max(0, t - parte) ** 1.3
            o += CA.mano(cx + d * math.cos(w), cy + d * math.sin(w), w + math.pi, 96, CA.COLORES[i % 7])
        return o
    esc.vivo(escena)
    esc.vivo(CA.cachos(cx, cy, R, parte, n=34, v=2100))
    G.pum(g, abre, cy=cy)
    g.titular_centro(("MIS CLIENTES", "DESTROZARON", "MI IDEA"), abre - .01, caja=(985, 1350), quita=.08)
    esc.logo(465, 1392, 150)


def crece_y_sale(abre):
    """El logo, quieto hasta que se abre el círculo; entonces se viene encima."""
    return lambda t: (lambda k: M.afin(k, 540 * (1 - k), 960 * (1 - k)))(1 + 5 * max(0, t - abre) ** 1.3)


def monta():
    g = Guia(VIDEO)
    g.persona([(1.0 + .14 * (i % 2), .012) for i in range(len(g.tr))], fondo=lambda t: .46)
    cierra = g.dura - .62

    op = G.opcion(g, OPCION)
    abre = ENTRA.get(op, .52)
    if op:
        {1: se_multiplica, 2: se_rompe}[op](g, abre)
        g.esc["cierre"] = M.Lisa()
    else:
        g.arranque_reel(abre, caja=(420, 1026), aire=100, luego=1.6).cierra = (2.0, 2.01)

    # … aquí va el vídeo …

    final = g.portal("final", "cierre" if op else "negro", "prota", (0, 0, W, H), [("salir", cierra, .52, M.al_reves(curva_recorte))], cuadro_reel(420, 1026), radio=44, borroso=True)
    g.raya(enmarca(final, 2, 1, 3.4, 17, 6, 17, 44, "abajo-izq", MARCO_REEL), cierra - .6, cierra + .04, "fuera:final", con=.1, nuevo=True, hasta=g.dura - .3, recoge=.26)
    v = g.video("negro", sub_y=.67)
    v.t = dict(op=op, abre=abre, cierra=cierra)
    return v


def sonido(v):
    """Cada cambio del dibujo suena, y el golpe cae cuando entra la persona."""
    q = v.t
    L = {1: [s for i, t in enumerate((.2, .5, .8, 1.1)) for s in (pop(t + .05, 5 + i, -21, 1 + .1 * i), raya(t + .03, 8 + i, .18, -20))],
         2: [s for i, t in enumerate(np.arange(.02, 1.1, .13)) for s in (S("golpe", t, golpe(.16, 190 + 25 * (i % 4), 80, .5), -21), raya(t + .02, 6 + i % 5, .1, -21))] + [S("cristal", q["abre"] - .12, rafaga(.32, 21, 1.6), -17)]}.get(q["op"], [])
    return suena(v, [*L, S("pum", q["abre"] + .03, golpe(.34, 120, 48, .2), -19), paso(v, "cierra", q["cierra"], q["cierra"] + .52)], entra=q["abre"] + .3)
