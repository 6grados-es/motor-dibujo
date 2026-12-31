"""Enseña cualquier vídeo 9:16 como se ve dentro de Instagram, con su interfaz real, y mide qué texto se tapa.

    python zona.py ver   VIDEO [SALIDA.mp4] [--modo reels|feed]      vídeo a pantalla completa de iPhone (1206×2622)
    python zona.py foto  VIDEO SEGUNDO SALIDA.png [--modo reels|feed]
    python zona.py mide  VIDEO CARPETA [--cada 0.5]                  qué texto queda debajo o fuera, y si aún se lee

Los nombres y las fotos de plantilla/ son inventados. Lo que fabrica una vez (el lector de texto compilado) lo guarda en taller/zona.
"""
import argparse, json, os, re, shutil, subprocess, unicodedata
from concurrent.futures import ThreadPoolExecutor
from difflib import SequenceMatcher
try:
    import numpy as np
    from PIL import Image
except ImportError:
    raise SystemExit('A este Python le faltan numpy o Pillow: usa ./boli instagram')

CASA = os.environ.get('ZONA_CASA') or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'taller/zona'); AQUI = os.path.dirname(os.path.abspath(__file__)); CAPAS = f'{AQUI}/plantilla'
W, H = 1206, 2622


def dura(v):
    return float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', v], capture_output=True, text=True, check=True).stdout)


def rampa():
    """Máscara del desenfoque de abajo: el vídeo se va borrando entre 2230 y 2373 y sigue, borroso, tras la barra de comentarios."""
    p = f'{CASA}/rampa.png'; os.makedirs(CASA, exist_ok=True)
    if not os.path.exists(p):
        y = np.arange(2200, H); Image.fromarray(np.repeat((np.interp(y, [2230, 2345], [0, 1]) * 255).astype(np.uint8)[:, None], W, 1)).save(p)
    return p


def filtro(modo, dur, ini=0., entra='[0:v]'):
    ov = '[1:v]scale=out_color_matrix=bt709:out_range=tv,format=yuva444p[ui];'
    if modo == 'feed':
        return ov + entra + 'scale=1206:2144:flags=bicubic,format=yuv444p,crop=1206:1893:0:125,pad=1206:2622:0:417:black[v];[v][ui]overlay=format=yuv444[o]'
    return ov + (entra + 'scale=1335:2373:flags=bicubic,format=yuv444p,crop=1206:2373:64:0,split[v][r];[r]crop=1206:150:0:2223,vflip,scale=1206:249[r2];[v][r2]vstack,split[s][t];'
                 '[t]crop=1206:422:0:2200,gblur=sigma=38[b];[2:v]format=gray[m];[b]format=yuva444p[b2];[b2][m]alphamerge[b3];[s][b3]overlay=0:2200:format=yuv444[f];'
                 f"[3:v]format=rgba,geq=r=255:g=255:b=255:a='255*lte(X,1110*(T+{ini})/{dur})'[p];[f][ui]overlay=format=yuv444[g];[g][p]overlay=48:2325:format=yuv444:shortest=1[o]")


def entradas(modo, r='30'):
    e = ['-loop', '1', '-framerate', r, '-i', f'{CAPAS}/{modo}.png']
    return e if modo == 'feed' else e + ['-loop', '1', '-framerate', r, '-i', rampa(), '-f', 'lavfi', '-i', f'color=white:s=1110x6:r={r}']


def ver(v, sal, modo, crf='22'):
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', v, *entradas(modo), '-filter_complex', filtro(modo, dura(v)), '-map', '[o]', '-map', '0:a?', '-t', str(dura(v)),
                    '-c:v', 'h264_videotoolbox', '-q:v', '58', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709',
                    '-c:a', 'aac', '-b:a', '160k', '-movflags', '+faststart', sal], check=True)


def foto(v, t, sal, modo):
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{t:.3f}', '-i', v, *entradas(modo), '-filter_complex', filtro(modo, dura(v), t) + ';[o]scale=in_color_matrix=bt709,format=rgb24[z]',
                    '-map', '[z]', '-frames:v', '1', sal], check=True)


def normal(t):
    t = unicodedata.normalize('NFD', t.lower()); return re.sub(r'[^a-z0-9€%]+', ' ', ''.join(c for c in t if unicodedata.category(c) != 'Mn')).split()


def leer(fotos):
    b, f = f'{CASA}/texto', f'{AQUI}/texto.swift'; os.makedirs(CASA, exist_ok=True)
    if not os.path.exists(b) or os.path.getmtime(b) < os.path.getmtime(f):
        if not shutil.which('swiftc'): raise SystemExit('Falta swiftc: xcode-select --install')
        subprocess.run(['swiftc', '-O', f, '-o', f'{b}-{os.getpid()}'], check=True); os.replace(f'{b}-{os.getpid()}', b)
    o = subprocess.run([b, *fotos], capture_output=True, text=True, check=True).stdout
    return {os.path.basename(d['f']): d['t'] for d in map(json.loads, o.splitlines())}


def fotogramas(v, car, cada, modo=None):
    shutil.rmtree(car, ignore_errors=True); os.makedirs(car); f = 1 / cada      # sin los de otra pasada
    if modo is None: c = ['ffmpeg', '-v', 'error', '-y', '-i', v, '-vf', f'fps={f}:round=down', '-q:v', '2']
    else: c = ['ffmpeg', '-v', 'error', '-y', '-i', v, *entradas(modo, str(f)), '-filter_complex', filtro(modo, dura(v), 0, f'[0:v]fps={f}:round=down[e];[e]') + ';[o]format=yuvj420p[z]', '-map', '[z]', '-q:v', '2', '-t', str(dura(v))]
    subprocess.run([*c, f'{car}/%04d.jpg'], check=True); return sorted(os.path.join(car, x) for x in os.listdir(car) if re.fullmatch(r'\d{4}\.jpg', x))


def quien(modo, x0, y0, x1, y1):
    """Nombre de lo que hay encima, en coordenadas de pantalla."""
    Z = dict(reels=[('la cabecera «Reels / Friends»', 60, 215, 1160, 305), ('la hora y la batería', 120, 60, 1110, 130), ('los botones de la derecha', 1062, 1090, 1176, 2256),
                    ('la foto de quien lo ha republicado', 70, 1884, 222, 2026), ('el nombre de la cuenta', 48, 2070, 655, 2184), ('la descripción', 48, 2200, 950, 2276),
                    ('la barra de progreso', 48, 2322, 1158, 2334), ('la barra de comentarios', 0, 2373, W, H)],
             feed=[('el nombre de la cuenta', 30, 440, 692, 550), ('el botón de seguir', 858, 442, 1180, 556), ('la foto de quien lo ha republicado', 58, 2128, 210, 2272), ('el botón del sonido', 1084, 2188, 1166, 2270)])[modo]
    return [n for n, a, b, c, d in Z if min(x1, c) > max(x0, a) and min(y1, d) > max(y0, b)]


def se_sale(x0, y0, x1, y1, aire=8):
    """Por dónde se sale una línea de la norma (README.md), en píxeles del vídeo de 1080×1920. aire: lo que baila la caja que da el lector."""
    der = 900 if y1 > 880 + aire else 1020
    return ' y '.join(t for t, si in ((f'x desde {x0:.0f}', x0 < 60 - aire), (f'x hasta {x1:.0f}', x1 > der + aire), (f'y desde {y0:.0f}', y0 < 250 - aire), (f'y hasta {y1:.0f}', y1 > 1670 + aire)) if si)


def mide(v, car, cada=.5):
    """Lee cada fotograma limpio y dentro de Instagram. De cada línea: cuánto cae fuera, cuánto queda debajo de algo y qué palabras se siguen leyendo. Y, aunque se lea, si se sale de la
    norma: un título de lado a lado pasa por debajo de los botones, y como sus iconos son de trazo fino tapan menos del 1 % y no salía."""
    M = json.load(open(f'{CAPAS}/medidas.json')); os.makedirs(car, exist_ok=True)
    with ThreadPoolExecutor(3) as ex: F = dict(zip(('limpio', 'reels', 'feed'), ex.map(lambda m: fotogramas(v, f'{car}/{m}', cada, None if m == 'limpio' else m), ('limpio', 'reels', 'feed'))))
    L = leer(F['limpio']); sal = []
    for modo in ('reels', 'feed'):
        k = M[modo]; T = np.asarray(Image.open(f'{CAPAS}/{modo}-tapa.png')) > 60; vx0, vy0, vx1, vy1 = k['ve']; toca = []
        for n, lineas in sorted(L.items()):
            for t, conf, x0, y0, x1, y1 in lineas:
                if conf < .5 or len(''.join(normal(t))) < 2: continue
                X0, X1 = (x * k['escala'] + k['x'] for x in (x0, x1)); Y0, Y1 = (y * k['escala'] + k['y'] for y in (y0, y1))
                a, b, c, d = max(X0, vx0), max(Y0, vy0), min(X1, vx1), min(Y1, vy1); den = max(0, c - a) * max(0, d - b); fuera = 1 - den / ((X1 - X0) * (Y1 - Y0))
                bajo = float(T[int(b):int(d) + 1, int(a):int(c) + 1].mean()) if den > 0 else 0.
                if fuera > .02 or bajo > .01 or modo == 'reels' and se_sale(x0, y0, x1, y1): toca.append((n, t, (X0, Y0, X1, Y1), fuera, bajo, (x0, y0, x1, y1)))
        C = leer([f'{car}/{modo}/{n}' for n in sorted({q[0] for q in toca}) if os.path.exists(f'{car}/{modo}/{n}')]) if toca else {}
        for n, t, (X0, Y0, X1, Y1), fuera, bajo, orig in toca:
            hay = ' '.join(w for u in C.get(n, []) if u[2] < X1 + 20 and u[4] > X0 - 20 and u[3] < Y1 + 10 and u[5] > Y0 - 10 for w in normal(u[0]))
            P = normal(t); J = hay.split(); ok = [p for p in P if any(SequenceMatcher(None, p, j).ratio() >= .8 for j in J) or (len(p) > 3 and p in hay.replace(' ', ''))]
            sal.append(dict(modo=modo, s=round((int(n[:4]) - 1) * cada, 2), texto=t, fuera=round(fuera, 2), bajo=round(bajo, 2), leido=round(len(''.join(ok)) / max(1, len(''.join(P))), 2),
                            por=quien(modo, X0, Y0, X1, Y1) + (['el borde de la pantalla'] if fuera > .02 else []), norma=se_sale(*orig) if modo == 'reels' else '', caja=[round(x) for x in orig], alto=round(Y1 - Y0)))
    # Junta la misma línea en fotogramas seguidos.
    J = []
    for q in sorted(sal, key=lambda q: (q['modo'], q['s'])):
        g = next((g for g in reversed(J) if g['modo'] == q['modo'] and q['s'] - g['hasta'] <= cada * 1.5 and SequenceMatcher(None, g['texto'], q['texto']).ratio() > .7 and abs(g['caja'][1] - q['caja'][1]) < 120), None)
        if g: g['hasta'] = q['s']; g['n'] += 1; g['leidos'].append(q['leido']); g['fuera'] = max(g['fuera'], q['fuera']); g['bajo'] = max(g['bajo'], q['bajo']); g['por'] = sorted(set(g['por']) | set(q['por'])); g['norma'] = g['norma'] or q['norma']
        else: J.append(dict(modo=q['modo'], desde=q['s'], hasta=q['s'], n=1, texto=q['texto'], leidos=[q['leido']], fuera=q['fuera'], bajo=q['bajo'], por=q['por'], norma=q['norma'], caja=q['caja'], alto=q['alto']))
    json.dump(J, open(f'{car}/informe.json', 'w'), ensure_ascii=False, indent=1)
    for g in J:
        m = sorted(g['leidos'])[len(g['leidos']) // 2]; print(f"{g['modo']:5} {g['desde']:5.1f}-{g['hasta']:5.1f}  {'NO SE LEE' if m < .5 else 'a medias ' if m < .95 else 'se lee   '} fuera {g['fuera']:.0%} debajo {g['bajo']:.0%}  «{g['texto']}» y {g['caja'][1]}-{g['caja'][3]} x {g['caja'][0]}-{g['caja'][2]} · {', '.join(g['por']) or 'nada encima'}{f" · se sale de la zona: {g['norma']}" if g['norma'] else ''}")
    return J


if __name__ == '__main__':
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); s = a.add_subparsers(dest='que', required=True)
    p = s.add_parser('ver'); p.add_argument('video'); p.add_argument('salida', nargs='?'); p.add_argument('--modo', default='reels', choices=['reels', 'feed'])
    p = s.add_parser('foto'); p.add_argument('video'); p.add_argument('segundo', type=float); p.add_argument('salida'); p.add_argument('--modo', default='reels', choices=['reels', 'feed'])
    p = s.add_parser('mide'); p.add_argument('video'); p.add_argument('carpeta'); p.add_argument('--cada', type=float, default=.5)
    n = a.parse_args()
    if n.que == 'mide': mide(n.video, n.carpeta, n.cada)
    if n.que == 'ver': ver(n.video, n.salida or os.path.splitext(n.video)[0] + f'-en-{n.modo}.mp4', n.modo)
    if n.que == 'foto': foto(n.video, n.segundo, n.salida, n.modo)
