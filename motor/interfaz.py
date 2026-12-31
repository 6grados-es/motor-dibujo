"""La interfaz de Claude, rehecha en vertical y en oscuro (no es una captura): el selector de modelos y conversaciones de ejemplo.

  python interfaz.py CARPETA estados.json

`CARPETA/logo.png` es la estrella de Claude (si no está, se copia sola). `estados.json`: {"nombre": {"tipo": "menu", "elegido": "Haiku", "abierto": true} | {"tipo": "chat", "modelo": "Sonnet", "globos": [["yo", "texto"], ["claude", "html"], …]}}.
Sale ya dentro de la zona segura de Instagram, sin pedirlo: el nombre del modelo debajo de «Reels», los mensajes a la izquierda de los botones y ninguno en la franja del subtítulo. Una conversación larga se junta sola;
si ni así cabe, se para y dice qué texto se sale: se parte en dos estados. `"sitio": "arriba"` la deja pegada arriba, solo para lo que se ve nada más que dentro de una ventana.
(`"zona"` y `"prieto"` son los dos sitios que se pedían a mano en unos vídeos antiguos: siguen saliendo igual, para poder rehacerlos.)
Saca un PNG de 1080x1920 por estado, con Chrome sin ventana, y deja en `cajas.json` dónde ha quedado cada globo o cada fila: {"estado": [[x, y, ancho, alto], …]}; en una conversación, la primera caja es el nombre del modelo.
Las del selector, también en `FILA`.
"""
import html
import json
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import ajustes

CHROME = ajustes.chrome()
MODELOS = [("Fable", "Para lo más difícil"), ("Opus", "Para trabajo complejo"), ("Sonnet", "Para el día a día"), ("Haiku", "Para lo rápido")]
MENU = (100, 350, 880, 848)  # x, y, ancho, alto del selector
FILA = {m: (MENU[0] + 24, MENU[1] + 24 + 200 * i, MENU[2] - 48, 200) for i, (m, _) in enumerate(MODELOS)}
PASTILLA = (330, 96, 420, 116)  # el nombre del modelo en una conversación con `"sitio": "arriba"`; en las demás baja `BAJA` px. Mejor, de `cajas.json`
BAJA = 140

CSS = """
*{box-sizing:border-box;margin:0;padding:0}
body{width:1080px;height:1920px;background:#262624;color:#FAF9F5;font:500 54px/1.32 -apple-system,'SF Pro Text',Inter,sans-serif;overflow:hidden;position:relative;-webkit-font-smoothing:antialiased}
.hola{position:absolute;left:0;right:0;top:70px;text-align:center;font:400 76px/1.15 'New York','Tiempos Headline',Georgia,serif;letter-spacing:-1px}
.hola img{width:96px;display:block;margin:0 auto 22px}
.caja{position:absolute;left:60px;right:60px;top:1390px;height:270px;background:#30302E;border:2px solid #45443F;border-radius:52px;padding:44px 50px;color:#A6A39A;font-size:52px}
.caja b{position:absolute;right:150px;bottom:40px;color:#E8E6DC;font-weight:500;font-size:46px}
.caja i{position:absolute;right:40px;bottom:30px;width:84px;height:84px;border-radius:26px;background:#D97757}
.caja i:after{content:'';position:absolute;left:39px;top:22px;width:6px;height:42px;background:#fff;border-radius:3px}
.caja i:before{content:'';position:absolute;left:28px;top:24px;width:26px;height:26px;border:solid #fff;border-width:6px 0 0 6px;transform:rotate(45deg) translate(1px,1px);border-radius:4px}
.menu{position:absolute;left:%dpx;top:%dpx;width:%dpx;height:%dpx;background:#30302E;border:2px solid #4A4943;border-radius:52px;padding:22px;box-shadow:0 30px 90px rgba(0,0,0,.5)}
.fila{height:200px;border-radius:36px;padding:30px 38px;position:relative}
.fila.si{background:#45443F}
.fila b{display:block;font-weight:600;font-size:80px;line-height:88px;letter-spacing:-1px}
.fila span{display:block;color:#A6A39A;font-size:42px;line-height:52px}
.fila.si:after{content:'';position:absolute;right:54px;top:66px;width:58px;height:30px;border:solid #D97757;border-width:0 0 10px 10px;transform:rotate(-45deg);border-radius:4px}
.top{position:absolute;left:%dpx;top:%dpx;width:%dpx;height:%dpx;border-radius:40px;text-align:center;font-weight:600;font-size:66px;line-height:%dpx}
.top small{font-size:44px;color:#A6A39A;margin-left:14px}
.chat{position:absolute;left:60px;right:60px;top:300px}
.yo{background:#141413;border-radius:46px;padding:34px 46px;margin:0 0 56px auto;width:fit-content;max-width:820px;font-size:60px}
.cl{margin:0 0 60px;font-size:60px;padding-left:112px;position:relative}
.cl>img{position:absolute;left:0;top:4px;width:76px}
.dia{background:#30302E;border:2px solid #45443F;border-radius:40px;margin-top:34px;overflow:hidden}
.dia p{padding:32px 40px;display:flex;gap:36px;font-size:56px}
.dia p+p{border-top:2px solid #45443F}
.dia u{text-decoration:none;color:#D97757;font-weight:600}
""" % (*MENU, *PASTILLA, PASTILLA[3])

ZONA = ".top{top:%dpx}.chat{left:64px;right:92px;top:440px}" % (PASTILLA[1] + BAJA)
PRIETO = ".chat{top:384px}.yo{padding:26px 46px;margin-bottom:30px}.cl{margin-bottom:34px}"
SITIO = {"arriba": "", "zona": ZONA, "prieto": ZONA + PRIETO, None: ZONA + ".chat{right:180px}.yo{max-width:800px}" + PRIETO.replace(".", ".prieto .") + """
.hola{top:250px;font-size:72px;line-height:88px}.hola img{display:inline-block;width:72px;margin:0 24px -10px 0}
.caja{right:180px}
"""}
# Coloca y mide, ya pintado: junta los mensajes si no caben encima del subtítulo, baja el que caería en su franja y apunta dónde queda cada cosa (`data-c`) y qué texto se sale de la zona. Lo que lleva `data-deco` es decorado
ZONA_JS = """<script>
const caja=e=>{const r=e.getBoundingClientRect();return[r.x,r.y,r.width,r.height].map(Math.round)}, piezas=[...document.querySelectorAll('[data-m]')], b=document.body
const fin=()=>Math.max(0,...piezas.map(e=>e.getBoundingClientRect().bottom))
if(b.dataset.sitio!=='libre'){
 if(fin()>1212)b.classList.add('prieto')
 for(const m of piezas){const r=m.getBoundingClientRect();if(r.bottom>1212&&r.top<1368)m.style.marginTop=(parseFloat(getComputedStyle(m).marginTop)+1380-r.top)+'px'}
}
const sale=[],w=document.createTreeWalker(b,NodeFilter.SHOW_TEXT)
while(w.nextNode()){const n=w.currentNode;if(!n.data.trim()||n.parentElement.closest('script,style,[data-deco]'))continue
 const g=document.createRange();g.selectNodeContents(n)
 for(const r of g.getClientRects()){const d=r.bottom>880?900:1020,k=.16*r.height
  const q=r.top+k<250?'arriba':r.bottom-k>1670?'abajo':r.left<56?'por la izquierda':r.right>d+4?(d===900?'debajo de los botones':'por la derecha'):r.bottom-k>1240&&r.top+k<1332&&r.right>330&&r.left<750?'en el subtítulo':''
  if(q)sale.push([n.data.trim().slice(0,40),q])}}
b.dataset.mide=JSON.stringify({cajas:[...document.querySelectorAll('[data-c]')].map(caja),sale:b.dataset.sitio==='libre'?[]:sale})
</script>"""


def pagina(q):
    if q["tipo"] == "menu":
        filas = "".join(f'<div data-c class="fila{" si" if m == q["elegido"] else ""}"><b>{m}</b><span>{d}</span></div>' for m, d in MODELOS)
        return f'<div class="hola"><img src="logo.png">¿Qué hacemos hoy?</div>' + (f'<div class="menu">{filas}</div>' if q.get("abierto") else "") + f'<div class="caja"{" data-deco" if q.get("abierto") else ""}>Escribe a Claude<b>{q["elegido"]}</b><i></i></div>'
    g = "".join(f'<div data-m data-c class="yo">{x}</div>' if quien == "yo" else f'<div data-m data-c class="cl"><img src="logo.png">{x}</div>' for quien, x in q["globos"])
    return f'<div data-c class="top">{q["modelo"]}<small>⌄</small></div><div class="chat">{g}</div>'


def chrome(*orden, sale=None):
    """Chrome sin ventana, hasta tres veces: con el Mac cargado a veces no llega a abrir. Devuelve lo que escribe. Vale lo que deja y no cómo sale: a veces acaba bien y se atasca al cerrarse."""
    for _ in range(3):
        if sale:
            Path(sale).unlink(missing_ok=True)
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
            try:
                r = subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1", "--window-size=1080,1920", f"--user-data-dir={d}", *orden], capture_output=True, text=True, timeout=60)
            except subprocess.TimeoutExpired as e:
                r = subprocess.CompletedProcess(orden, 1, (e.stdout or b"").decode(), str(e))
        if Path(sale).exists() and Path(sale).read_bytes()[-8:-4] == b"IEND" if sale else "</html>" in r.stdout:
            return r.stdout
    raise SystemExit(f"Chrome ha fallado tres veces con {Path(orden[-1]).name}: {r.stderr[-300:]}")


def pinta(carpeta, n, css, cuerpo, libre=False, *orden):
    """El PNG de una página, y dónde ha quedado cada cosa. Si un texto se sale de la zona segura (y no es `libre`), se para y lo dice."""
    h = carpeta / f"{n}.html"
    h.write_text(f'<!doctype html><meta charset="utf-8"><style>{css}</style><body data-sitio="{"libre" if libre else "zona"}">{cuerpo}{ZONA_JS}</body>')
    chrome(*orden, f"--screenshot={carpeta / n}.png", h.as_uri(), sale=f"{carpeta / n}.png")
    r = json.loads(html.unescape(re.search(r'data-mide="([^"]*)"', chrome(*orden, "--dump-dom", h.as_uri()))[1]))
    h.unlink()
    if r["sale"]:
        raise SystemExit(f"{n}: no cabe en la zona segura. " + "; ".join(f"«{t}» se sale {q}" if "subt" not in q else f"«{t}» cae {q}" for t, q in r["sale"][:4]) + ". Parte la línea con <br>, acorta el texto o reparte en dos pantallas.")
    return r["cajas"]


def grupo(saca, carpeta, orden, hilos):
    """Todas las pantallas del json `orden`. Lo que quede dentro se apunta en `cajas.json`; lo que no, se dice todo de una vez."""
    def una(a):
        try:
            return *saca((carpeta, *a)), None
        except SystemExit as e:
            return a[0], None, str(e)
    with ThreadPoolExecutor(hilos) as p:
        r = list(p.map(una, json.loads(Path(orden).read_text()).items()))
    k = carpeta / "cajas.json"
    k.write_text(json.dumps((json.loads(k.read_text()) if k.exists() else {}) | {n: q for n, q, mal in r if not mal}, indent=1))
    print(*(n for n, _, mal in r if not mal))
    if any(mal for *_, mal in r):
        raise SystemExit("\n".join(mal for *_, mal in r if mal))


def saca(a):
    carpeta, n, q = a
    return n, pinta(carpeta, n, CSS + SITIO[q.get("sitio")], pagina(q), q.get("sitio") is not None)


if __name__ == "__main__":
    c = Path(sys.argv[1]).resolve()
    if not (c / "logo.png").exists():
        shutil.copy(Path(__file__).parent / "recursos/claude.png", c / "logo.png")
    grupo(saca, c, sys.argv[2], 4)
