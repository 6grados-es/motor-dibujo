"""Las pantallas de las apps, hechas en vertical y en oscuro (no son capturas): GitHub, la publicación de la red social inventada, sus comentarios y el informe;
y, para los vídeos del bot, el chat de WhatsApp, el catálogo y la ficha del contacto. Nombres, edades y opiniones inventados; las caras son de vídeos gratis de Pexels.

  python pantallas.py CARPETA pantallas.json

`CARPETA/fotos/*.jpg`: las caras. `pantallas.json`: {"nombre": {"tipo": "github"} | {"tipo": "post", "caras": [...], "perfiles": "1.000"} |
{"tipo": "post", "comenta": ["cara", "Laura, 34", "texto<br>en dos líneas"]} | {"tipo": "comentarios", "lista": [["cara", "Laura, 34", "texto"], …]} |
{"tipo": "informe", "filas": [["cara o null", "etiqueta", "valor"], …]} |
{"tipo": "whatsapp", "nombre": "Laura", "cara": "laura", "mensajes": [M, …]} | {"tipo": "catalogo", "titulo": "Tu catálogo", "filas": [["foto o null", "Vestido rojo", "39 €", "12 en stock"], …]} |
{"tipo": "ficha", "nombre": "Laura", "cara": "laura", "filas": [["Pidió", "Vestido, talla M"], …]}}.
Un mensaje M es [quién, qué]: quién es "ella" (el cliente, a la izquierda), "yo" (tu WhatsApp, a la derecha en verde) o "dia" (la pastilla del centro); qué es un texto con <br>, o
{"foto": "vestido"}, {"menu": ["1  Ventas", "2  Tallas"], "texto": "Pulsa:"}, {"enlace": ["Vestido rojo", "39 €"]} o {"escribe": true} (los tres puntos). El que caería en la franja del subtítulo baja solo.
Todas salen ya dentro de la zona segura de Instagram, sin pedirlo: nada que leer por encima de y 250 ni por debajo de 1670, ni debajo de los botones, ni en la franja del subtítulo. Si algo no cabe, se para y dice qué texto se sale.
Dónde ha quedado cada mensaje, fila, tarjeta o hueco se guarda en `cajas.json`: {"pantalla": [[x, y, ancho, alto], …]}, en orden; la primera es la cabecera del chat, el hueco del vídeo en la publicación y el título en el informe. De ahí salen las cajas que rodea la línea.
`"sitio": "arriba"`: las medidas de unos vídeos antiguos (las constantes de abajo), para poder rehacerlos o para una pantalla que solo se ve dentro de una ventana.
Un PNG de 1080x1920 por pantalla, con Chrome sin ventana.
"""
import math
import sys
from pathlib import Path

import interfaz as I

# Con `"sitio": "arriba"`. Lo demás, en `cajas.json`
GITHUB = (100, 200, 880, 1240)  # la parte que se enseña a un lado: cabecera, hueco para la estrella y la cifra a mano, y «estrellas»
VENTANA = (200, 200, 680, 850)  # donde va el vídeo de la publicación
COMENTA = (54, 1392, 972, 400)  # la tarjeta del comentario; a la derecha queda sitio para un dibujo
INFORME = (60, 250, 960, 940)
FILA = [(INFORME[0], INFORME[1] + 320 * i, INFORME[2], 300) for i in range(3)]

arriba = lambda q: q.get("sitio") == "arriba"
hueco = lambda x, y, w, h: f'<div data-c class="a" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px"></div>'  # una caja que apuntar, sin pintar nada

MARCA = "M12 .297c-6.63 0-12 5.373-12 12 0 5.303 3.438 9.8 8.205 11.385.6.113.82-.258.82-.577 0-.285-.01-1.04-.015-2.04-3.338.724-4.042-1.61-4.042-1.61C4.422 18.07 3.633 17.7 3.633 17.7c-1.087-.744.084-.729.084-.729 1.205.084 1.838 1.236 1.838 1.236 1.07 1.835 2.809 1.305 3.495.998.108-.776.417-1.305.76-1.605-2.665-.3-5.466-1.332-5.466-5.93 0-1.31.465-2.38 1.235-3.22-.135-.303-.54-1.523.105-3.176 0 0 1.005-.322 3.3 1.23.96-.267 1.98-.399 3-.405 1.02.006 2.04.138 3 .405 2.28-1.552 3.285-1.23 3.285-1.23.645 1.653.24 2.873.12 3.176.765.84 1.23 1.91 1.23 3.22 0 4.61-2.805 5.625-5.475 5.92.42.36.81 1.096.81 2.22 0 1.606-.015 2.896-.015 3.286 0 .315.21.69.825.57C20.565 22.092 24 17.592 24 12.297c0-6.627-5.373-12-12-12"

CSS = """
*{box-sizing:border-box;margin:0;padding:0}
body{width:1080px;height:1920px;color:#F4F4F6;font:500 54px/1.25 -apple-system,'SF Pro Text',Inter,sans-serif;overflow:hidden;position:relative;-webkit-font-smoothing:antialiased;background:#101114}
i,em{font-style:normal;display:block}
.a{position:absolute}
.cara{border-radius:50%;object-fit:cover;object-position:50% 22%;display:block}
.gris{color:#A2A6B0}
.barra{background:#262C36;border-radius:16px;height:30px;position:absolute}
.t{background:#1B1D22;border:2px solid #2E3138;border-radius:44px}
"""


def cara(n, d, x=None, y=None):
    p = f";position:absolute;left:{x}px;top:{y}px" if x is not None else ""
    return f'<img class="cara" src="fotos/{n}.jpg" style="width:{d}px;height:{d}px{p}">'


def github(q):
    x, y, w, h = GITHUB if arriba(q) else (100, 200, 780, 1000)
    pie = 1084 if arriba(q) else 850
    return (f'<div data-c class="a" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px;background:#0D1117">'
            f'<svg class="a" style="left:54px;top:56px" width="142" height="142" viewBox="0 0 24 24"><path fill="#fff" d="{MARCA}"/></svg>'
            f'<b class="a" style="left:228px;top:58px;font-size:122px;line-height:136px;letter-spacing:-3px">GitHub</b>'
            f'<div class="a" style="left:0;right:0;top:252px;height:3px;background:#262C36"></div>'
            f'<div class="barra" style="left:54px;top:304px;width:470px"></div><div class="barra" style="left:54px;top:358px;width:300px;opacity:.6"></div>'
            f'<div class="a gris" style="left:0;right:0;top:{pie}px;text-align:center;font-size:104px;line-height:120px">estrellas</div></div>')


def post(q):
    x, y, w, h = VENTANA if arriba(q) else (200, 392, 640, 680)
    ico = '<svg width="92" height="92" viewBox="0 0 24 24" fill="none" stroke="#F4F4F6" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">%s</svg>'
    s = (hueco(x, y, w, h) + f'<div class="a" style="left:{x}px;top:{y - 138}px;display:flex;gap:26px;align-items:center"><em style="width:104px;height:104px;border-radius:50%;background:linear-gradient(135deg,#F2A33A,#D94F7A 60%,#7B4DE0)"></em>'
         f'<b style="font-size:60px;letter-spacing:-1px">Tu producto</b></div>'
         f'<div class="a" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px;border-radius:30px;background:#1B1D22"></div>'
         f'<div class="a" style="left:{x}px;top:{y + h + 28}px;display:flex;gap:34px">'
         + ico % '<path d="M12 20.5s-8-4.7-8-10.6A4.4 4.4 0 0 1 12 7.300a4.400 4.400 0 0 1 8 2.600c0 5.900-8 10.600-8 10.600z"/>' + ico % '<path d="M20.500 11.800a8.300 8.300 0 0 1-12.200 7.300L3.700 20.300l1.300-4.400a8.300 8.300 0 1 1 15.500-4.100z"/>' + "</div>")
    if q.get("perfiles"):
        s += f'<b class="a" style="right:{1080 - x - w}px;top:{y + h + 34}px;font-size:{62 if arriba(q) else 52}px;line-height:80px">{q["perfiles"]} <span class="gris" style="font-weight:500">perfiles</span></b>'
    caras = q.get("caras", [])
    n = next(n for n in range(6, 40) if math.ceil(len(caras) / n) * (840 // n) <= 290)  # cuántas por fila, para que todas quepan encima del nombre de la cuenta
    for i, c in enumerate(caras):
        s += cara(c, 122, 57 + 141 * (i % 7), 1400 + 141 * (i // 7)) if arriba(q) else cara(c, 840 // n - 18, 60 + (840 + 18) // n * (i % n), 1384 + (840 // n) * (i // n))
    if q.get("comenta"):
        c, n, txt = q["comenta"]
        x, y, w, h, d, tx, ty, eti, letra = (*COMENTA, 150, 220, 44, 46, 68) if arriba(q) else (60, 1384, 840, 280, 124, 184, 26 if txt.count("<br>") > 1 else 44, 42, 60 if txt.count("<br>") < 2 else 48)
        s += f'<div data-c class="a t" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px">{cara(c, d, 36, 40)}<div class="a" style="left:{tx}px;top:{ty}px;white-space:nowrap"><span class="gris" style="font-size:{eti}px{"" if arriba(q) else ";display:block;line-height:46px"}">{n}</span><div style="font-size:{letra}px;font-weight:600;line-height:{letra + 16}px;margin-top:10px">{txt}</div></div></div>'
    return s


def comentarios(q):
    if arriba(q):
        return "".join(f'<div data-c class="a t" style="left:54px;top:{16 + 240 * i}px;width:972px;height:208px">{cara(c, 138, 32, 33)}<div class="a" style="left:204px;top:34px;white-space:nowrap"><span class="gris" style="font-size:44px;display:block;line-height:54px">{n}</span>'
                       f'<b style="font-size:66px;font-weight:600;line-height:84px">{t}</b></div></div>' for i, (c, n, t) in enumerate(q["lista"]))
    return '<div class="a" style="left:60px;width:840px;top:250px">' + "".join(f'<div data-c data-m class="t" style="position:relative;height:200px;margin-bottom:22px">{cara(c, 128, 32, 34)}<div class="a" style="left:190px;top:32px;white-space:nowrap"><span class="gris" style="font-size:42px;display:block;line-height:52px">{n}</span>'
                                                                                 f'<b style="font-size:58px;font-weight:600;line-height:76px">{t}</b></div></div>' for c, n, t in q["lista"]) + "</div>"


def informe(q):
    ty, filas, an, alto, d, eti, letra = (86, FILA, INFORME[2], 300, 204, 72, 102) if arriba(q) else (250, [(60, 416 + 262 * i, 840, 240) for i in range(3)], 840, 240, 164, 58, 84)
    s = f'<b data-c class="a" style="left:60px;top:{ty}px;font-size:124px;line-height:136px;letter-spacing:-3px">Informe</b><span class="a gris" style="right:60px;top:{ty + 36}px;font-size:62px">1.000 perfiles</span>'
    for (x, y, w, h), (c, e, v) in zip(filas, q["filas"]):
        s += f'<div data-c class="a t" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px;border-radius:52px">' + (cara(c, d, 44 if arriba(q) else 34, 46 if arriba(q) else 38) if c else "")
        s += f'<div class="a" style="left:{(284 if arriba(q) else 230) if c else 54}px;top:{56 if arriba(q) else 42}px;white-space:nowrap"><span class="gris" style="font-size:{eti}px;display:block;line-height:{eti + 8}px">{e}</span><b style="font-size:{letra}px;line-height:{letra + 10}px;letter-spacing:-2px">{v}</b></div></div>'
    return s


WA = """
body{background:#0B141A}
.cab{left:0;top:0;width:1080px;height:206px;background:#1F2C34;display:flex;align-items:center;gap:34px;padding:0 44px}
.cab b{font-size:68px;line-height:76px;font-weight:600;display:block}
.chat{left:40px;right:40px;top:246px;display:flex;flex-direction:column;gap:26px}
.m{max-width:860px;padding:26px 36px;border-radius:38px;font-size:62px;line-height:78px;white-space:nowrap;align-self:flex-start;background:#202C33}
.m.yo{align-self:flex-end;background:#005C4B}
.m.dia{align-self:center;background:#182229;color:#9FB0B8;font-size:46px;line-height:56px;padding:14px 34px;border-radius:26px}
.m.foto{padding:12px}
.m.foto img{display:block;width:100%;min-width:460px;height:520px;object-fit:cover;border-radius:28px}
.op{border-top:2px solid rgba(255,255,255,.18);margin-top:18px;padding-top:18px;font-weight:600}
.pago{display:block;background:#00A884;color:#06251E;border-radius:24px;text-align:center;font-weight:700;padding:12px 40px;margin-top:18px}
.pts{display:flex;gap:16px;padding:18px 6px}
.pts em{width:22px;height:22px;border-radius:50%;background:#9FB0B8}
.escribe{left:40px;right:40px;top:1752px;height:120px;border-radius:60px;background:#1F2C34;color:#8696A0;font-size:52px;line-height:120px;padding-left:52px}
.lista{left:60px;right:60px;top:250px;display:flex;flex-direction:column;gap:26px}
.fila{height:216px;display:flex;align-items:center;gap:36px;padding:0 44px;white-space:nowrap}
.fila img{width:152px;height:152px;border-radius:26px;object-fit:cover}
.fila b{font-size:70px;line-height:80px;font-weight:600;display:block}
.fila span{font-size:50px;line-height:62px;display:block}
.tit{left:60px;top:92px;font-size:104px;line-height:116px;letter-spacing:-2px}
"""
BAJA = "<script>for(const m of document.querySelectorAll('[data-m]')){const r=m.getBoundingClientRect();if(r.bottom>1212&&r.top<1368)m.style.marginTop=(1380-r.top)+'px'}</script>"  # con `"sitio": "arriba"`; si no, lo hace `interfaz.ZONA_JS`
# Dentro de la zona: el nombre del contacto debajo de «Reels», los mensajes tuyos a la izquierda de los botones
EN_ZONA = """
.cab{height:392px;padding:236px 0 0 60px}
.chat{left:60px;right:180px;top:426px;gap:24px}
.m{max-width:840px}
.lista{right:180px;top:396px;gap:20px}
.lista.con{top:452px}
.fila{height:192px;gap:30px;padding:0 36px}
.fila img{width:136px;height:136px}
.fila b{font-size:62px;line-height:72px}
.fila span{font-size:46px;line-height:56px}
.tit{top:250px}
.escribe{right:180px}
"""


def whatsapp(q):
    s = f'<style>{WA}{"" if arriba(q) else EN_ZONA}</style><div class="a cab" data-c>{cara(q["cara"], 132) if q.get("cara") else ""}<div><b>{q["nombre"]}</b><span style="font-size:44px;line-height:50px;color:#00A884">{q.get("estado", "en línea")}</span></div></div><div class="a chat">'
    for quien, m in q["mensajes"]:
        cl, t = quien, m
        if isinstance(m, dict):
            t = m.get("texto", "")
            if "foto" in m:
                cl, t = cl + " foto", f'<img src="fotos/{m["foto"]}.jpg">' + (f'<div style="padding:12px 20px 6px">{t}</div>' if t else "")
            for o in m.get("menu", ()):
                t += f'<div class="op">{o}</div>'
            if "enlace" in m:
                t += f'<b>{m["enlace"][0]}</b> · {m["enlace"][1]}<span class="pago">Pagar</span>'
            if m.get("escribe"):
                t = '<div class="pts"><em></em><em></em><em></em></div>'
        s += f'<div class="m {cl}" data-c data-m>{t}</div>'
    return s + f'</div><div class="a escribe" data-deco>Mensaje</div>' + BAJA * arriba(q)


def _lista(q, cabeza, filas, con=""):
    s = f'<style>{WA}{"" if arriba(q) else EN_ZONA}</style>{cabeza}<div class="a lista {con}">'
    for f in filas:
        s += f'<div class="t fila" data-c data-m>{f}</div>'
    return s + "</div>" + BAJA * arriba(q)


def catalogo(q):
    fila = lambda foto, n, precio, stock: ((f'<img src="fotos/{foto}.jpg">' if foto else "") + f'<div><b>{n}</b><span class="gris">{stock}</span></div><b style="margin-left:auto">{precio}</b>')
    return _lista(q, f'<b class="a tit">{q["titulo"]}</b>', [fila(*f) for f in q["filas"]])


def ficha(q):
    cab = f'<div class="a" style="left:60px;top:{56 if arriba(q) else 250}px;display:flex;gap:36px;align-items:center">{cara(q["cara"], 160) if q.get("cara") else ""}<b style="font-size:104px;letter-spacing:-2px">{q["nombre"]}</b></div>'
    return _lista(q, cab, [f'<div><span class="gris">{e}</span><b>{v}</b></div>' for e, v in q["filas"]], "con")


def saca(a):
    carpeta, n, q = a
    cajas = I.pinta(carpeta, n, CSS, globals()[q["tipo"]](q), arriba(q), "--allow-file-access-from-files")
    assert q["tipo"] not in ("whatsapp", "catalogo", "ficha") or max(y + h for _, y, _, h in cajas) <= 1744, f"{n}: no cabe todo; reparte los mensajes en dos pantallas"
    return n, cajas


if __name__ == "__main__":
    I.grupo(saca, Path(sys.argv[1]).resolve(), sys.argv[2], 2)
