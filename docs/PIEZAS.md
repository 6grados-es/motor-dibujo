# Las piezas

Con qué se escribe un guion. Lo que falte aquí está en la primera línea de cada clase y función de `motor/`, y puesto en uso en `ejemplos/podcast-bot-whatsapp.py` y `ejemplos/de-pie-100-clientes.py`.

## Los ficheros de `motor/`

| Fichero | Qué hace |
|---|---|
| `guia.py` | Lo que se usa en un vídeo nuevo: la persona y sus planos, el arranque, los titulares, los monigotes, los portales por un dibujo y los sonidos. `from guia import *` |
| `trazo.py` | Las figuras, cada una de un solo trazo: marco, anillo, espiral, tachado, subrayado, monigote, `muneco` (el que explica, con codos, manos y gestos), pin, reloj, lupa, bocadillo, engranaje, gráfica, flecha; y las mayúsculas y cifras a mano (`escribe`) |
| `dibujos.py` | El banco de dibujos (`g.dibujo("camiseta", …)`), con lo que tapa cada uno, y globos, cajas, rayos y arcos |
| `motor.py` | La línea, los portales, la cámara, las escenas, el cristal de la lupa, los pasos, el fogonazo, los subtítulos y el desenfoque |
| `interfaz.py`, `pantallas.py` | Pintan las pantallas de apps, sin datos de nadie |
| `sonido.py` | Los instrumentos y la mezcla, a -14 LUFS |
| `asas.py` y la carpeta `corte/` | Del bruto a los planos, la silueta, la cara, la voz y las palabras |
| `gancho.py`, `caras.py` | El gancho dibujado: la lámina, por dónde entra la persona, la gente y los objetos |
| `encaja.py`, `pantalla.py` | Colocan cada cosa dentro de la zona segura de Instagram, sin tapar nada, al montar el vídeo. No se llaman: lo hace el motor |
| `segura.py`, `prueba_zona.py` | Comprueban cómo ha quedado (`boli segura`) y que el colocador sigue funcionando (`boli prueba`) |
| `prueba_gancho.py` | El título y el ritmo del gancho dibujado (`boli revisa`), y que sus modelos siguen funcionando (`boli prueba`) |
| `montar.py` | La hoja de fotogramas o el vídeo para mirar |
| `prueba_hooks.py` | Que el hook 1 no ha cambiado y dónde se empalman los demás con el cuerpo (`boli hooks`) |
| `exporta.py` | Los ficheros que se publican, en la calidad final, y su comprobación |
| `revisa.py`, `estilo.py`, `densidad.py`, `comprueba.py`, `compara.py` | Lo que se mide |
| `ajustes.py` | Las rutas, todas |

## El tiempo y el espacio

- `en("palabra", n)`: el segundo en que se dice por vez `n`; `en("palabra", n, True)`, cuando acaba. `toma(i)`: en qué segundo empieza la toma `i`. Nunca un número suelto.
- Coordenadas de 1080×1920. Cada cosa dice en qué **espacio** se dibuja (`esp`): `"pantalla"`, fija; `"en:ESCENA"`, pegada a esa escena y se va con ella; `"dentro:PORTAL"` y `"fuera:PORTAL"`, a un lado u otro de una
  ventana, y se mueve con el zoom; `"tira:PORTAL"`, sobre una app; `"lienzo:ESCENA"`, sobre un fondo negro con cámara.
- `sitios={"escena": (columna, fila)}` en `g.video(…)`: dónde está cada escena respecto a las demás, para los pasos de cámara.

## Los demás hooks

- `g.hook`: de 1 a 5. El arranque de cada uno, dentro de su `if`. `g.hk("palabra", n)`: el segundo de una palabra del hook que se monta.
- `g.aspecto`: 1, 2 o 3, a cuál se parece. El 4 lleva el del 1 y el 5, el del 2: `if g.aspecto == 1:` vale para el 1 y el 4.
- `g.c(t)`: un segundo del cuerpo escrito a mano, contado en el vídeo del hook 1. `g.dt`: lo que se corre el cuerpo; un `math.sin(k * t)` pide `t - g.dt`.
- `g.tomas(lista)`: para `solo=` y `prota.solo`, la lista de tomas más las del hook que se monta, que pueden ir al final de la lista. Por eso `g.persona` necesita encuadres de más si un hook tiene más tomas que el 1.

## El gancho dibujado

Cómo se monta en el guion está en `docs/GUIA.md`, apartado 7; en uso, en `ejemplos/gancho-dibujado.py`. `import caras as CA, gancho as G`.

- `G.opcion(g, {hook: edición})`: 1, 2 o 3, o 0 si ese hook no lleva gancho dibujado.
- `esc = g.esc["negro"] = CA.Gente()`: la lámina, a pantalla llena. Lo que se pone después tapa a lo de antes. `mov=` es una función del tiempo que da una matriz.
  - `esc.cara(semilla, x, y, radio, a=, gesto=, busto=)`: una persona; cada semilla, una distinta. Gestos: `contento risa enfadado furioso dudando sorprendido serio triste`. `CA.multitud(…)` llena la pantalla menos donde digas.
  - `esc.vivo(f)`: un dibujo que cambia de forma. `f(t)` da piezas `(tipo, puntos, color, grosor)`: `"r"`, relleno con raya blanca; `"p"`, relleno; `"l"`, raya; `"t"`, tubo de color. Hechas: `CA.bombilla`, `CA.cachos` (sus pedazos) y `CA.mano`. Colores, en `CA.COLORES`.
  - `esc.dibujo(nombre o trazos, x, y, alto)`: algo del banco. `esc.logo(x, y, ancho)`: el de Claude; otro, con `ruta=`. `esc.foto(ruta, x, y, ancho)`.
- `g.titular_centro(líneas, hasta, caja=(y0, y1))`: el título, en un bloque y desde el fotograma 0, lo más grande que quepa en ese hueco. Hasta que se va no hay subtítulos.
- Por dónde entra la persona: `G.pum(g, abre, cx, cy)`, un círculo que crece; `G.asoma(g, abre, forma, (x, y, ancho))`, una puerta o un móvil del dibujo; `G.cae(g, abre, hacia=(0, 1))`, la cámara se va de la lámina a su plano. Con `asoma` y `cae` el título va pegado a la lámina: `en, _ = G.cae(…)` y `titular_centro(…, esp=en)`.
- Para mover: `G.rejilla` (sitios para `n` caras), `G.ruta` (el `mov` de una cara), `G.explota` (todo sale despedido) y `G.rota` (gira puntos; `gira`, la del motor, da una matriz).

## La persona

- `g.persona([(zoom, empuje), …])`: un encuadre por toma. El empuje es lo que se acerca, despacio, mientras habla. Una lista en una toma cambia de tamaño dentro de ella.
- `g.plano(nombre, zoom, empuje, sitio, solo=[tomas])`: otro encuadre, como si hubiera más cámaras. `sitio` es dónde le cae la cara y, por tanto, dónde queda hueco para dibujar.
- `per = g.esc["prota"]` (la escena se llama así sea quien sea): `per.cara(t)` da la caja de su cara, para ponerle cosas que la sigan. Con `r` el radio y `(x, y)` el centro: gorra en `y − .95r`, birrete en `y − .82r`, gafas en `y − .2r`, sombrero de ala en `y − .84r`.
- `fondo=` apaga el fondo; `luz=`, a la persona; `mancha=` apaga una lámpara del plano; `margen = 130` guarda imagen de los lados si al entrar por una forma se ve el borde estirado.
- Pintar algo dentro de su propio plano (agua hasta el pecho, algo que flota), para que se encoja y se recorte con ella: una `M.Persona` con su `prepara(t)`, que cambia `self.img`. Al exportar, ese plano mide **el doble**: todo lo que se dibuja se escala con
  `d = im.shape[1] / W` y la imagen se devuelve con `M.Mips(im, M.DENSO)`. Sin eso, en la copia de mirar sale bien y en el fichero final sale a otro tamaño.

## La línea

- `g.raya(trazo, a, b, esp, …)`: la línea dibuja esa figura entre los segundos `a` y `b`. La figura anterior se recoge y su raya **es** la siguiente. `con=`, lo que tarda el enlace; `hasta=` y `recoge=`, cuándo se quita; `nuevo=True`, la empieza sin
  enlace; `ritmo=curva_paso`, para ir por delante de la cámara.
- `enmarca(portal, …, empieza="abajo-izq")`: el marco de un portal. `empieza` decide por dónde, para que el enlace no le cruce la cara.
- `g.pinta`, `g.dibujo`, `Suelto`: lo que va aparte de la línea. Pocos.
- `g.titular(líneas, a, detras=True)`: el texto grande a mano, detrás de la cabeza. Ajusta solo el ancho (`x=` lo fuerza), y el motor lo mete en la zona segura. `g.rotulo(texto, caja, a)`: dentro de una caja.
- La raya nunca está quieta: se vuelve a trazar cada 0,12 s. Lo hace solo el motor.

## Las transiciones

- `g.arranque_reel(abre, caja, aire, luego)`: el del principio. Recuadro limpio, una vuelta de la línea, se abre en 0,46 s descubriendo los titulares y sigue por el borde, por dentro de lo que enseña Reels (`cuadro_reel`, `MARCO_REEL`). Es el aprobado; las formas de `g.arranque` no convencieron.
- `g.hace_sitio(abre, hasta, barbilla, x=, vuelve=)`, `g.titular_junto(título, c, abre, quita)`, `g.en_titulo(trozo)` y `with g.al_lado((y0, y1)):`: el título en un bloque bajo su cara, y los dibujos a su lado, por encima. Cómo se usan juntos, en `docs/GUIA.md`, apartado 7.
- `g.portal(nombre, fuera, dentro, caja, [("entrar"|"salir", t, dura)])`: una ventana con otra escena detrás. Entrar, de 0,56 a 0,74 s; salir, 0,7 s. Al acabar la frase que lo pide, no en cada corte.
- `g.en_forma` y `g.en_dibujo`: entrar o salir por una forma o por una ventana dibujada. `tarda=1.5` si al entrar se ve el borde estirado. Se miran a buen tamaño los fotogramas del 70 al 90 % del zoom.
- `Paso(nombre, de, a, t, dura)`: la cámara baja, sube o sale de lado a la escena vecina, con la línea por delante. Solo hacia otra pantalla. `fino=3`, más desenfoque.
- Un `g.portal` con la caja de la pantalla entera, `recorte=` (la forma según se abre) y `curva_recorte`: el recuadro se abre sin zoom. Con `M.al_reves(curva_recorte)` se cierra: es el final (en `esqueleto.py`).
- `Rejilla`: el muro de vídeos que se aleja y la ruleta que salta de uno a otro. La línea va por la calle que queda entre las fotos.
- `Cristal` con `persona(clara=…)`: a oscuras, su contorno se vuelve una lupa que la ilumina. Queda muy bien.
- `Fogonazo(t)`: la fuga de luz que tapa un cambio de encuadre. `Velo(polígono, color, …)`: el agua.

## Las escenas que no son la persona

- `Interfaz(páginas, baja)`: una app entera, página a página, con sus estados `[(t, png), …]` fundidos. Lo que se rodea se dibuja en `"tira:<portal>"`.
- `Clips([(t, ruta), …])`: vídeos verticales que cambian, para una tarjeta con caras.
- `Lienzo(vista, [(t, dura, vista), …])` y el `Mundo` de `g` (escenas `"hondo"`): fondo negro con cámara. Poco rato.
- `g.monigote(…, lleva="gorra", detras=True)`: el que explica. Habla con el volumen de la voz.

## El sonido

`sonido(v)` devuelve `suena(v, [ … ], entra=segundo)`. Los tiempos se pasan en `v.t`, para que imagen y sonido lean los mismos.

- `paso(v, "receta", t0, t1)`: la transición, centrada en su movimiento. Recetas: `abre cierra dentro fuera remolino lado lado-izq salto baja sube cristal aleja recoge fino mecanismo papel agua puerta camara hoja-metal corto grave`.
- `raya(t)`, `pop(t)`, `clic(t)`, `tic(t)`, `moneda(t)` y `suelto("nombre-de-la-biblioteca", t, nivel, desde, cuánto)`.
- Los niveles van en dB respecto a la voz: transición grande de -8 a -14; solo el fogonazo llega a -5; rotulador y detalles, de -20 a -23.
- `Cambio(nombre, nivel, S…, S…)` junta varios sonidos en una transición y calibra el conjunto. El mismo soplido con otra semilla se parece un 0,99: por encima de 0,8 se cambia de instrumento, no de parámetros.

## Lo medido en el reel de referencia

- La curva del zoom, en el logaritmo de la escala: `.45·smoothstep + .55·smootherstep` (`curva_zoom`). El recuadro casi no se mueve los primeros 0,25 s y se dispara al final (`curva_recorte`); la cámara sale rápido y frena largo (`curva_paso`). Con otras se nota.
- Una figura no desaparece: se deshace y su línea se va a ser la siguiente. Nada se queda quieto sin función.
- El grosor es constante en pantalla aunque la cámara se acerque. El sonido va igual que el movimiento o un poco antes, nunca tarde.

## El banco, entero

Dibujos de `motor/dibujos.py`, para `D.pon("nombre", x, y, alto)` (los pies en `x, y`): `movil`, `portatil`, `monitor`, `navegador`, `robot`, `camara`, `claqueta`, `play`, `informe`, `hoja`, `nomina`, `periodico`, `calendario`, `diapo`, `sobre`, `codigo`, `camiseta`, `vestido`, `tienda`, `jamon`, `paquete`, `perro`, `perro-dino`, `caca`, `etiqueta`, `moneda`, `billete`, `bolsa`, `base`, `ojo`, `cerebro`, `campana`, `cascos`, `coche`, `furgo`, `disco`, `testigo`, `matricula`, `llave`, `gorra`, `birrete`, `gafas`, `corona`, `escafandra`, `pelo-loco`, `auriculares`, `corbata`, `excavadora`, `cubo`, `vaso`, `chupito`, `tic`, `equis`, `estrella`, `corazon`, `bombilla`, `rayo`, `claude`, `torii`, `taza`, `megafono`, `bandera`, `candado`.

Verlos todos: `.venv/bin/python -B motor/dibujos.py banco.png`.

Letras a mano de `T.escribe`: `!$%+,-./0123456789:=?ABCDEFGHIJKLMNOPQRSTUVWXYZ¿ÁÉÍÑÓ×Ú€`. Su alto va en píxeles (110 es un titular): con 1 o 2 sale un garabato.
