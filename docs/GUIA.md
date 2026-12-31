# Cómo se hace un vídeo con el motor de dibujo

Para el Claude que edita. Con esto, `PIEZAS.md`, `GANCHOS.md` y los ejemplos tiene que bastar para hacer uno sin haber visto ninguno. Las órdenes se dan desde la carpeta del motor. `VIDEO` es el nombre que le pones, el mismo para su carpeta (`taller/videos/VIDEO`) y para su guion (`guiones/mios/VIDEO.py`): en minúsculas, sin espacios ni tildes.

## Qué es

Un reel vertical en el que una línea blanca de rotulador dibuja **y lleva todas las transiciones**: rodea algo y se entra por ahí; sale, y la persona se queda metida en una pantalla; cae, y la
cámara baja con ella a otra cosa. Se tumbaron dos tandas enteras de vídeos por perder esto. Lo que dijo quien los aprueba, que manda:

- «El estilo de edición era como una cosa que iba dibujando e iba de una transición a otra.» «La línea acompaña todo el rato.» «Si no, ahora simplemente son como monigotes pintados encima.»
- «Transiciones de arriba a abajo, izquierda a derecha, todo el rato, sin cambiar de toma, no me gusta.» Se baja «porque hay otra pantalla».
- «Si estamos hablando dentro de Claude, que se vea la interfaz de Claude, y cuando hace otro zoom vuelva a aparecer yo.»
- «La mayoría de cosas es cosas encima de él.» «Es muy poco lo que él no está en pantalla.»
- «Tampoco hay montones de cosas.» «Muchos efectos diferentes que hacen que el vídeo sea súper dinámico, y los zoom in, zoom out súper bien hechos.»
- «Está chulísimo el de que hace zoom para atrás y se ven más vídeos alrededor.»
- Del sonido, cuando era el mismo en todo: «se hace súper pesado».

## Las reglas

1. **La línea lleva el vídeo.** Una figura detrás de otra, y cada una se convierte en la siguiente. Si entre dos la línea se levanta sin motivo, falta una idea.
2. **La persona en pantalla la mayor parte**, alrededor del 70 % o más. El negro dibujado entero, uno o dos momentos cortos por vídeo.
3. **El gancho, como en [`GANCHOS.md`](GANCHOS.md)**: desde el fotograma 0, una imagen enorme rellena de color que cuenta el título, con el título entero en un bloque; pasa algo que se ve y la persona entra por el dibujo antes del segundo 2,4. El título va **en un bloque, centrado y grande, debajo de su cara**, nunca partido encima y debajo de ella (29-12-2026): `g.hace_sitio`, `g.titular_junto` y `g.al_lado`, en el apartado 7. Si el título es una frase potente de reacción, va en **tres líneas gigantes**, una por golpe de lectura (AYUDAAA / CLAUDE / CLONÓ MI ARMARIO), casi a todo el ancho. El logo, grande y dentro de la escena, o fuera, nunca un iconito al lado del texto.
4. **De la persona a la persona no se barre.** Entre dos tomas suyas, corte seco y otro tamaño que se note (0,1 o más de zoom). La cámara solo baja o sale de lado si al otro lado hay otra pantalla.
5. **Si se habla de un programa, se ve el programa**, y a la persona se vuelve con otro zoom: por una foto, por un bocadillo, por un marco.
6. **Transiciones variadas**, ninguna dos veces seguidas: recuadro que se abre, muro que se aleja, ruleta, entrar por un dibujo, caer a otra pantalla, lupa, fogonazo, remolino, la app que se encoge a una tarjeta a su lado.
7. **Un sonido distinto en cada transición, y silencio en lo demás.**
8. **Pocas cosas.** Una figura a la vez, y casi todo con la línea, no con dibujos sueltos.
9. **Nada en la cara ni en el subtítulo** (franja de y 1220 a 1360). Cada dibujo se entiende de un vistazo y cabe entero en pantalla.
10. **Lo que se lee, dentro de la zona segura de Instagram y sin tapar nada**. **Lo hace el motor solo**, a la primera: el guion se escribe pensando en la persona y en la línea, no en los botones («Dentro de Instagram»).
11. **Los textos**: español de España, mayúsculas a mano y cortas, sin guiones largos. Solo lo que se dice o se deduce de ello: ni cifras ni datos inventados. En una app de ejemplo, nombres inventados.
12. **Acaba en la última palabra**, cerrando el recuadro como empezó.

Las transiciones no se preguntan: se lee el texto, se decide qué dibujo cuenta cada frase y se clava a la palabra que lo nombra.

## 1 · El corte

```bash
./boli corta VIDEO --bruto "/ruta/IMG_1234.MOV" --guion guion.txt --pista "Claude, WhatsApp"
```

Está entero en [`CORTE.md`](CORTE.md). Deja en `taller/videos/VIDEO` los planos de 1728×3072, la silueta, la caja de la cara, la voz y las palabras con su segundo. **No se corta nunca de otra manera**: ni segundos a mano, ni los de una transcripción, ni un umbral de volumen. Un vídeo se cortó así y siete bordes cayeron en medio de la voz.

Si el vídeo ya viene cortado de otro editor, `--ya-cortado`. Tiene que venir **limpio, sin subtítulos, rótulos ni música**, y se pierden dos cosas: resolución, porque aquí se hace zoom hasta 1,6, y las *asas*, los 20 fotogramas de antes o después de un corte que se ven cuando la cámara pasa de una toma a otra (`./boli asas VIDEO` calcula cuáles pide el guion y las saca; `saca` lo hace solo).

## 2 · El recorrido, antes que el código

```bash
./boli palabras VIDEO      # cada palabra con su segundo y, si se repite, su número
./boli nuevo VIDEO         # guiones/mios/VIDEO.py, que ya funciona: arranque, una transición de muestra y cierre
```

Se leen enteros `PIEZAS.md` y uno de los seis ejemplos, el que más se parezca (`../ejemplos/LEEME.md`), que además puedes ver acabado en `referencia/`. Después, en el docstring del guion, **el recorrido**: por cada frase, qué traza la línea y en qué se convierte.

    menos uso         el marco del recuadro -> da la vuelta por el borde mientras se abre -> subraya MENOS USO
    cuatro modelos    cae del subrayado y la cámara baja con ella -> la app de Claude: abre el selector y lo rodea
    una persona       la app se encoge a una tarjeta a su lado -> rodea la pantalla y la cámara se aleja: el muro

Con el recorrido escrito se repasa si cumple las doce reglas. Es donde se gana o se pierde el vídeo; el código viene después.

## 3 · El guion

Un fichero Python con tres funciones: `arregla(ws)` corrige las palabras mal oídas, `monta()` devuelve el vídeo y `sonido(v)` lo que suena. Todo se clava a las palabras: `en("Opus", 3)` es el segundo
en que se dice «Opus» por tercera vez. Se escribe por trozos, y cada uno se mira antes de seguir:

```bash
./boli hoja VIDEO "0 5" "5 10"      # un fotograma de cada tres. CADA (un número entero) dice cada cuántos: 1 los saca todos; ESCALA=.5 ANCHO=330 COLS=6, más grandes
./boli suelta VIDEO 3.2 4.1 5.0     # esos segundos, grandes
```

- **La persona.** Grabada de cerca (sentada, con la cara llena): zoom de 1,0 a 1,3. De lejos (de pie, o de medio cuerpo): el primer fotograma con 1,5 o 1,6 y el resto de 1,2 a 1,6. Sale de mirar sus fotogramas, no de copiar números. Nunca más de 1,6.
- **Los dibujos** van en el hueco que deja (al lado de la cabeza, encima, en el pecho), detrás de ella (`detras=True`) o puestos en ella (gafas, gorra). Si no hay hueco, se la lleva a un lado (`aparta`, en `ejemplos/podcast-bot-whatsapp.py`).
- **La letra dentro de una tarjeta o de un globo**, a 46 px o más. Si no cabe, menos palabras o una tarjeta más grande.
- **Los cambios de figura** se miran todos: el enlace entre dos puede cruzarle la cara. **El trazo nuevo empieza por el lado donde acabó el anterior**, y por el lado contrario a la cara: en `T.marco`, `empieza=` es `"arriba-izq"`, `"derecha"`, `"abajo"`, `"abajo-izq"` o `"izquierda"`; en `T.anillo`, `desde=` es el ángulo en radianes (0, a la derecha; -1.57, arriba). Si ni así, `nuevo=True`: la línea se levanta y empieza de cero.
- **Lo que se pisa.** Nada avisa si un dibujo cae encima de otro dibujo, de un rótulo o del subtítulo: se mira en la hoja, y otra vez en la versión.
- **Cuánto ocupa un texto a mano**, antes de pintarlo: `_, cajas = T.escribe("HOLA", 540, 300, 110)`; va de `cajas[0][0]` a `cajas[-1][0] + cajas[-1][2]`.

### Dentro de Instagram

Los botones, el nombre y la descripción tapan parte del vídeo, y Reels corta 52 px por cada lado. **No hay que calcular nada: el motor coloca al montar** (`motor/encaja.py`), también en `hoja`, en cada hook y en cada versión con espejo o zoom.

- **Lo que ya cabe no se toca, ni un píxel.** Lo que se sale se mueve lo justo y, si aun así no cabe, encoge lo justo, con todo lo suyo: la ventana con su marco y lo dibujado encima, las líneas de un titular, el subrayado con su palabra.
- **Sin tapar**: ni en la cara, ni detrás del pelo, ni en el subtítulo, ni encima de lo que ya había. Un texto que el propio guion pone encima de la cara o del subtítulo también se aparta. Si no queda sitio, se aparta él (baja, se echa a un lado, se aleja un poco) y con él lo que lleva puesto. Su barbilla no baja del subtítulo.
- **Los dibujos** pueden asomar por debajo de los botones o del nombre, y `segura` no lo cuenta como fallo. Donde más tapan: la foto de la cuenta (x de 60 a 175, y de 1430 a 1520), el nombre y la descripción (de y 1500 para abajo) y los botones (x más de 900, de y 880 para abajo). Lo que haya que entender, fuera de ahí, y se comprueba con `./boli instagram VIDEO v1`. Se arriman si se les ve menos de la mitad o si Reels les corta un lado (un vaso sin su borde), y siempre enteros: el diploma con su medalla, la máquina con su palanca, la fila de fotos con la línea que las rodea, la gráfica con el nombre de cada columna y la pila con los suyos al lado. No acaban encima de otro dibujo ni tachando lo que se lee. El que el guion saca del vídeo por un borde se queda como está.
- **Lo que el guion pone en orden se mueve entero**, a la vez y al mismo tamaño: una lista, una tabla con sus rayas, una fila de fotos o dos iguales a los lados de él, una gráfica, una línea de tiempo, las casillas con su letra y la línea que las recorre. Lo que solo une una línea que pasa (la factura de abajo y el monigote de arriba) va cada cosa por su lado.
- **Lo que lleva puesto** (cascos, gorra, gafas) va con su cabeza en cada toma, y lo escrito lo esquiva igual que a ella.
- **Lo que va pegado a algo del plano se queda en su sitio**: la pantalla del portátil (una ventana en perspectiva), su silueta y sus marcos. La línea que sale de un globo o de un marco se mueve con él.
- **Una ventana por toma.** La que salta de un lado a otro en varias tomas se mueve una sola vez para todas, y en alguna puede quedarle peor: si cambia de sitio con el corte, mejor una ventana en cada una.
- **Una pantalla sin él** (un muro, una app, un lienzo) no se mueve cosa a cosa: se encuadra entera (`motor/pantalla.py`), leyendo también lo escrito en las capturas y en las fotos. Cuenta también el dibujo que cae casi entero bajo el nombre de la cuenta y la foto que Reels corta por el lado. Si el subtítulo iba dentro de una ventana, al encogerla su borde no lo pisa.
- `./boli segura VIDEO` dice qué ha movido y cómo ha quedado: tiene que dar **ZONA SEGURA: BIEN**. Si algo no cabe ni así, `saca` y `exporta` se paran antes de montar y dicen qué es: menos palabras, otro sitio o una ventana más pequeña.
- Cuenta todo lo que se lee, aunque la cámara se vaya nada más escribirlo o lo pinte el guion: un precio que crece, letras que entran de una en una, una diapositiva o lo escrito en una pantalla.
- Lo que va fuera **a propósito**: `quieto = True` en esa ventana o en ese trazo. Para apagarlo en un vídeo entero, `coloca=False` en `g.video(…)`.
- Si encoge mucho un titular (por debajo de ×0,8), casi siempre sobran palabras: se mira en la hoja y se acorta.
- `cuadro_reel()` es el recuadro del arranque y del cierre con los lados a la vista. `enmarca(…, zona=MARCO_REEL)` es para el marco que se queda con la pantalla llena; en las transiciones, `enmarca` normal.

### Las apps

No son capturas: se pintan, sin datos de nadie. Se escribe el fichero en la carpeta del vídeo y `./boli pantallas VIDEO` saca los png, **ya dentro de la zona segura y con la franja del subtítulo libre**. Una conversación larga se junta sola; si ni así cabe, se para y dice qué texto sobra.
`"sitio": "arriba"` la deja pegada arriba: solo para lo que nunca se ve más que dentro de una ventana.

- Claude: `interfaz/estados.json` (selector de modelo, chat, agenda, foto). Los campos, al principio de `motor/interfaz.py`.
- WhatsApp, GitHub, una publicación, comentarios, un informe, un catálogo: `pantallas/pantallas.json`. Los campos, al principio de `motor/pantallas.py`. Lo mínimo, que ya funciona:

```json
{"chat": {"tipo": "whatsapp", "nombre": "Laura", "mensajes": [["ella", "Hola, ¿tenéis cita?"], ["yo", "Sí, mañana a las 10"]]}}
```

### Gente y objetos

Clips verticales gratis de Pexels, nunca de alguien que no haya dado permiso: `./boli clip VIDEO p1 descarga.mp4 2` lo recorta a su sitio desde el segundo 2. Van en `personas/`, en la carpeta del vídeo. Una foto de una persona o de un producto, real y con licencia libre, entera y sin retocar.

## 4 · El sonido, al final

`PASOS`, en `motor/guia.py`, trae 22 recetas de transición (`abre`, `cierra`, `dentro`, `fuera`, `remolino`, `baja`, `agua`, `papel`…): `paso(v, "baja", t0, t1)`. Nunca la misma dos veces seguidas. Los trazos que importan llevan
una ráfaga corta de rotulador (`raya`), y los detalles un `pop`, `clic`, `tic` o un `suelto`. El resto se dibuja callado. Los niveles ya vienen puestos respecto a la voz. Todos los efectos los fabrica el motor (`motor/foley.py`), y al mezclarlos se les quitan los graves: en un móvil un golpe grave no se oye como golpe, se oye como un zumbido.

```bash
./boli sonido VIDEO        # la mezcla, y cuánto se parece cada transición a la anterior
./boli densidad VIDEO      # sonidos por minuto
```

## 5 · El listón

```bash
./boli revisa VIDEO
./boli estilo VIDEO
./boli segura VIDEO
```

| Qué | Tiene que dar |
|---|---|
| `revisa` | 0 fotogramas con un trazo cruzando la cara. Los que haya se miran: rozar el pelo o un dibujo puesto en ella a propósito vale |
| `estilo` | 50 a 62 figuras por minuto; la línea se mueve el 55 % del tiempo o más y se ve el 95 % o más; nunca más de 1 s sin ella; hasta 15 empezadas de cero y 80 sueltos por minuto; 11 a 18 viajes; ningún paso de la persona a la persona; llena la pantalla el 55 % o más y falta el 15 % o menos. Marca con ✗ lo que se sale |
| `segura` | ZONA SEGURA: BIEN |
| `densidad` | 60 a 82 sonidos por minuto |
| `sonido` | dos transiciones seguidas, menos de 0,8 de parecido |

Los números cazan fallos; que cuadren no quiere decir que esté bien. Se mira.

## 6 · La versión

```bash
./boli saca VIDEO v1       # en segundo plano: unos minutos
./boli espera VIDEO v1     # hasta que salga el parte
./boli final VIDEO v1      # el mp4 entero en hojas
./boli mira VIDEO v1 12 15 # cada transición, a 330 px de ancho
./boli instagram VIDEO v1  # el mp4 como se ve dentro de Reels; con feed detrás, en el feed
```

La última línea del parte es el **VEREDICTO**, que junta todas las comprobaciones, y tiene que decir **TODO BIEN**. Si dice A MIRAR, se mira cada cosa y se arregla, o se sabe por qué vale. De cada texto que «dentro de Instagram» no se lea se mira por qué en `versiones/vN/zona.txt` (una palabra pillada a mitad de un movimiento no cuenta). Con otra cosa se arregla la causa. Después **se miran todas las hojas**: un círculo negro sobre la cara pasó una vez con «TODO BIEN». Preguntas para mirarlo:
¿se entiende sin sonido?, ¿la línea lleva de una cosa a otra?, ¿algo estorba, se corta por un borde o tapa la cara?, ¿hay algún trozo que sea solo un monigote pintado encima?

Cada versión queda entera en `versiones/vN/`, con su sonido por capas y su código, y ninguna se pisa: un cambio es `v2`. Retocar un vídeo aprobado es cirugía: fuera del tramo no cambia nada, y `./boli compara VIDEO v1 v2` lo dice.

Se hace **un vídeo, se enseña y se espera** antes de lanzar varios.

Lo que deja `saca` es para mirarlo y aprobarlo. **No se publica**: el fichero bueno sale en el apartado 8.

## 7 · Los demás arranques

Si la persona ha grabado varios arranques para el mismo vídeo (`Hook 1:`, `Hook 2:`… en el guion), `corta` ya ha dejado cada uno en `VIDEO-h2`, `VIDEO-h3`… hasta cinco, con el cuerpo enlazado. Con el vídeo aprobado, solo se hace otro arranque, y en el mismo guion: `VIDEO-h2.py` no existe como fichero, es `VIDEO.py` con `g.hook == 2`. Todas las órdenes lo entienden: `./boli hoja VIDEO-h2 "0 6"`, `./boli palabras VIDEO-h2`.

Cada uno lleva su propia imagen y su propio título. Antes de dibujarlos, `GANCHOS.md`.

### En el guion

En el guion, `if g.hook == 1:` con lo de siempre y `if g.hook == 2:` con el arranque nuevo:

- **Manda solo hasta el empalme**: el primer momento del cuerpo en que ya sale idéntico al del hook 1. De ahí en adelante, la imagen y los efectos son los del hook 1.
- `g.en("palabra", n)` y `g.toma(i)` cuentan como en el hook 1 y ya vienen corridos. Una palabra del hook nuevo, con `g.hk("palabra", n)`.
- Un segundo del cuerpo escrito a mano va dentro de `g.c(…)`, y un `math.sin(k * t)`, con `t - g.dt`. Es lo que casi siempre falla cuando un hook no empalma.
- Todos se publican en la misma cuenta: el mismo recuadro que se abre, y otro dibujo, en otro sitio y con otro sonido. El titular, con las palabras aprobadas de ese hook.
- **El titular del arranque, entero y quieto 1,4 s como poco.** Si el hook es corto, la cámara sale un poco después, ya con la primera frase del cuerpo. Entonces a esa toma le hacen falta sus asas, o la persona se queda congelada: `saca` y `exporta` las sacan solos, y para mirarlo antes en la hoja, `./boli asas VIDEO-h3`.
- **La voz del arranque es otra toma**, a veces dicha más bajo. Si va 1,5 dB o más por debajo de la del cuerpo, `sonido` la sube solo hasta igualarla (5 dB como mucho) y lo escribe. Si va más fuerte, se deja.

```bash
./boli hooks VIDEO v3                      # v3: la versión aprobada del hook 1
```

Dice si el hook 1 sigue como se aprobó (idéntico, o cambia solo donde has tocado) y en qué segundo se empalma cada hook. Tiene que dar **BIEN**. Después se miran los arranques nuevos en la hoja, y cada uno con su `./boli segura VIDEO-h2`.

### El título junto, sin gancho dibujado

```python
c = g.arranque_reel(abre, caja=(420, 1026), aire=100)
g.hace_sitio(abre, fuera[0], x=.3)                      # la cámara lo sube mientras el recuadro se abre; x: a qué lado queda, si al otro va un dibujo
y0, y1 = g.titular_junto("LE PAGO 200 € A CLAUDE Y TRABAJA COMO TRES PERSONAS", c, abre, fuera)   # se parte solo; `_` une dos palabras: NO_ERA
g.raya(T.subrayado(200, y1 + 36, 680, True), …)         # la línea lo subraya entero, por debajo
with g.al_lado((594, 1180)):                            # lo que se dibuja a su lado, escrito entre esas alturas, sube por encima del título
    …
```

- `fuera`: (segundo, lo que tarda en irse). Si tras irse el título la toma sigue, `vuelve=(desde, hasta)` devuelve la cámara a donde estaba.
- Con la persona más cerca, `hace_sitio(…, 900)` y `titular_junto(…, (962, 1600))`.
- Mientras está el título no hay subtítulos, y vuelven en el segundo en que se quita. Si quien se lo lleva es la cámara (`fuera` cae al final del viaje), pásale `sub=` con el segundo en que ya ha salido de su sitio, 0,2 s después de empezar a moverse: sin eso se pierden las primeras palabras de la frase siguiente.
- Un rótulo que sale después, con su subrayado, lleva su propia altura: la del título ya no vale y lo tacha.
- Un aro o un tachón sobre una palabra del título, con `g.en_titulo("5.000 €")`, y sin `detras=True`: el título va por delante de él.
- Las pantallas de una app no suben con `al_lado`: se escriben ya entre 256 y 690.

### El gancho dibujado, en el guion

El modelo es `ejemplos/gancho-dibujado.py`, con dos de los elegidos: una multitud que se multiplica y una bombilla enorme que revienta. Las piezas, en `PIEZAS.md`.

```python
import caras as CA, gancho as G
OPCION = {1: 2, 2: 1}                       # qué edición (1, 2 o 3) lleva cada hook; el que no esté aquí va con el arranque de siempre

op = G.opcion(g, OPCION)                    # en monta()
if op:
    (una, dos, tres)[op - 1](g, abre)       # cada edición, una función del guion: su lámina, su golpe de cámara y su título
    g.esc["cierre"] = M.Lisa()              # «negro» es ahora la lámina: el recuadro del final sale de «cierre»
```

- **Se escriben las tres ediciones y se miran sin tocar el guion**: `./boli hoja VIDEO "0 3" --opcion 3`. Cuando la persona elige, se pone en `OPCION`, que es lo que se saca y se exporta.
- **`./boli revisa VIDEO` avisa** si el título pasa de 7 palabras o si, antes de que entre la persona, la imagen se queda más de 0,3 s sin cambiar. El temblor de la línea no cuenta como cambio. Que se entienda y que enganche hay que mirarlo.
- La gente pequeña se mira a tamaño real (`ESCALA=1`): en la hoja pequeña la raya sale más gorda de lo que es y parece un borrón.
- **Ninguna función del guion se llama como una del motor.** `from guia import *` trae `gira`, `raya`, `pop`, `paso`, `parte`, `centro`, `moneda`…, y una tuya con el mismo nombre pisa la del motor en todo el guion sin dar error: una vez, una `gira` propia dejó el cierre sin carteles. Para girar puntos está `G.rota`. `./boli comprueba` avisa.

## 8 · El fichero que se publica

```bash
./boli exporta VIDEO           # una versión por arranque: VIDEO-A.mp4, y VIDEO-B.mp4, -C, -D y -E si hay más
./boli espera VIDEO exporta    # hasta que salga el parte
```

La orden hace los pasos, siempre en este orden: congela el código, hace el sonido, pinta en 4K, baja cada fotograma a 1080×1920 (lanczos y enfoque de 0,25), comprime **una sola vez** (H.264 High, crf 15 con tope de 20 Mbps, sonido a 320 kbps), pone a cada fichero su propia fecha de grabación, lo comprueba y lo apunta en `entrega.json`. Acaba en **BIEN** o en **A MIRAR**. Todos salen en `taller/entrega/`.

Con un solo arranque sale la A, limpia: sin espejo ni cambios. Con varios, cada letra lleva además su receta (espejo, saturación, velocidad, zoom) para que no se parezcan entre sí. `--numero 2` empieza a repartirlas por la segunda, para que dos vídeos seguidos no lleven la misma.

**La canción**, siempre después de exportar:

```bash
./boli musica VIDEO                       # las elige de canciones/
./boli musica VIDEO --a mi-cancion        # o la que diga la persona
```

La A, la B, la D y la E llevan cada una la suya; la C va sin canción. Tarda unos segundos, así que se puede repetir para probar otra: la voz y los efectos salen de `taller/entrega/piezas`, no del fichero, y la imagen se copia sin volver a comprimirla. Con `canciones/` vacía el vídeo sale igual, con la voz y los efectos.

- **Desde dónde.** Entra en su golpe, y en ningún momento se hunde más de 7 dB por debajo de su media. Si de oído queda mejor en otro sitio, `--desde-a 28.9`; si vale para más vídeos, se apunta en `canciones/canciones.json`.
- **A qué volumen.** 22 dB por debajo de la voz. Se tiene que notar, no competir. Si tapa alguna palabra, `--menos-a 2` la baja 2 dB.
- **Se escucha entera** antes de darla por buena. Tú no oyes: transcribe el fichero acabado, compáralo con lo que se dice y pídele a la persona que la escuche.

- **Nunca se publica lo que saca `saca`, ni se pasa el fichero final por otro programa**, tampoco para ponerle música. Cada compresión de más se nota en la piel y en el pelo.
- **Multiplicar sí lleva espejo, saturación, velocidad, arranque, zoom y descentrado**, y además otras pausas y otros dibujos en cada versión («Cada versión, dibujada de otra manera»). Lo hace el motor al pintar (`./boli exporta VIDEO --numero N`), nunca otro programa sobre el mp4: volteado por fuera, las letras salen al revés y el título fuera de la zona segura. Antes se mira con `./boli hoja VIDEO "0 13" --receta 5`, que es la que más cambia, y se pasa `./boli prueba VIDEO --numero 1`.
- Para que un guion aguante el espejo: una marca de visto o un signo hechos con puntos van en `T.recto(…)` (las letras de `titular`, `rotulo` y `escribe` y el visto, el play y los signos del banco ya lo llevan); un aro sobre algo de una captura, en `g.sobre(ventana, …)`; y una raya que cae de la persona a una pantalla entera empieza en `g.cruza(x)`. Un texto unido con `T.une` a otro trazo pierde la marca y saldría al revés: sepáralo. Las capturas, fotos y logos se enderezan solos, con lo que se dibuje dentro de ellos.
- Si se toca algo, se vuelve a lanzar igual: solo repinta los trozos que cambian. Cambiar solo el sonido no repinta nada.
- `entrega/piezas` guarda lo pintado sin pérdida, 1 GB por vídeo, y las capas del sonido con las que `musica` trabaja: se borra al acabar, nunca antes de la canción. `entrega/codigo` no se borra: es con lo que se sacó cada uno.
- **El 4K se compara con lo que se aprobó**: un fotograma de cada 15 tiene que ser igual que a 1080. Si no, el export se para y dice en qué segundos. Casi siempre es algo dibujado **dentro del plano de la persona**, que al exportar mide el doble: se escala con `im.shape[1] / W` y se devuelve con `M.Mips(img, M.DENSO)` (`PIEZAS.md`, «La persona»).
- Al acabar se mira cada fichero igualmente: el arranque, el empalme con el cuerpo y el último fotograma.
- El 4K gana porque los planos salen del bruto a 1728×3072. Desde un exportado de 1080 no gana nada, y `corte` lo avisa.
- Un solo fichero vale para Instagram, TikTok y Facebook. Ni 4K ni más megabits: Instagram los rechaza o los vuelve a comprimir.

## Trampas ya pagadas

- `en("palabra", n)` con el `n` equivocado no avisa: pone la figura veinte segundos tarde. Se comprueba con `palabras`; `estilo` lo canta como rato sin línea.
- Un portal abierto con `abre` por el que ya se ha entrado necesita `cierra`, o su ventana se queda puesta encima.
- Lo dibujado en una escena vuelve a salir al cerrar el portal si no lleva `quita`. Lo que tiene que encogerse con la persona va en `"dentro:<portal>"`.
- En `per.enc[i] = (z, cx, cy, empuje)`, un `cy` más pequeño **baja** la cabeza en pantalla.
- La línea y los textos blancos no se ven sobre fondos claros: webs y apps en oscuro.
- **Destellos de un fotograma.** Lo que es de una escena (velo, titular, tapa) empieza y acaba con el portal que la abre o la cierra, no 0,02 s antes o después: si no, se ve un fotograma suelto encima de otra cosa. Las comprobaciones no lo ven: se miran seguidos los tres fotogramas de antes y los tres de después de cada portal.
- Una palabra que se escribe letra a letra no puede pasar por otra que no toca. Si pasa, se escribe en 0,06 s.
- Una figura encima de la anterior sin recoger es un garabato: `borra` 0,4 s antes.
- Un dibujo que no se reconoce de un vistazo no cuenta nada. Un iceberg que seguía por debajo de la pantalla se leía como «una línea que lo rodea».
- Dos dibujos que se tocan se leen como uno raro: aire entre ellos, o uno tapa al otro.
- Un dibujo tapa a lo que se pintó antes: una caja o una hoja que cae no puede cruzar la ventana en la que se ve a la persona.
- Dentro de una ventana a la persona se la ve hablar: tiene que ser la toma de esa frase, no las asas de la de antes.
- Una app a pantalla entera no llega vacía: el primer mensaje entra con la cámara.
- Una nota sobre un momento no es norma para todo el vídeo. De una petición de negro para UN punto salieron cinco vídeos negros, y se tumbaron los cinco.
- Lo que se retoca se vuelve a mirar a 330 px de ancho; en la hoja pequeña se escapó una barba que parecía melena.
- Un clic pegado a una transición tuerce la medida de su centro en `comprueba`: se mira antes de mover el sonido.

## Cada versión, dibujada de otra manera (`motor/varia.py`, `motor/pausas.py`)

`./boli exporta VIDEO --numero N` multiplica: a cada letra le da su receta (`motor/recetas.py`) y su variación, sin escribir nada en el guion. Para apagarlo, `--sin-multiplicar` (en vez del número) saca lo mismo que antes de que existiera, con el cuerpo idéntico en todas, y admite `--como v3`; `--numero N --sin-varia` deja solo la receta. Para mirar una antes, `--receta 3 --varia B` detrás de cualquier orden.

Sale solo, en cualquier guion:

- **Las pausas.** Cada silencio entre frases, y cada hueco dentro de ellas, dura entre 4 fotogramas menos y 2 más que en el corte, distinto en cada versión. Solo se quita o se devuelve silencio medido en la voz: ninguna palabra se toca, ninguna pausa baja de 60 ms y nada se congela. Imagen, voz, subtítulos, línea y sonidos van juntos. Alargar necesita el bruto; con un corte sacado de un exportado solo se acorta. `./boli pausas VIDEO` enseña la tabla.
- **El zoom de la persona.** En cada toma, uno distinto en cada versión, entre 1,2 y 1,6: entra despacio, sale despacio, un golpe seco hacia dentro o hacia fuera al empezar una palabra, o dos. Solo si los dibujos no se le acercan más a la cara que en la aprobada; si no cabe, uno más suave, otro o el del guion.
- **La línea.** El pulso, el grosor, las entradas y, en cada toma, el sitio, el giro y el tamaño de los dibujos.
- **Las transiciones.** Otro movimiento en la mayoría.

La A lleva sus pausas y su zoom, y los dibujos, la línea y las transiciones aprobados. Con las pausas, un mismo momento cae en otro segundo en cada versión: por eso el tiempo de un dibujo sale siempre de `g.en("palabra")`, `g.toma(i)` o `g.c(segundo)`, nunca de un número a mano, y la voz, de `g.audio`.

Lo que no sale solo son **los dibujos**. El guion declara dos cosas:

```python
k = g.alt("precios", 2)           # 0, el aprobado; 1 y 2, otros dos dibujos que cuentan lo mismo
if k == 0:
    ...                           # lo de siempre, sin tocar una coma
elif k == 1:
    g.raya(...)                   # mismo esp, mismas palabras, mismo final (queda/quita) que el aprobado
else:
    ...
g.por_parejas = False             # cada letra con su reparto fijo, sin mirar cuáles van sin espejo
g.alt("reloj", solo="CE")         # solo lo cambian la C y la E
g.fijo(toma(14) + .5)             # en esa toma ni los dibujos ni la persona cambian de sitio: van pegados (un birrete en el pelo)
```

Las `g.alt` van en el cuerpo, siempre en el mismo orden y fuera de los `if g.hook`. Cada versión que no es la A lleva 7 dibujos distintos o más, y ningún momento se dibuja igual en las cinco: hacen falta unos 15 momentos con alternativa. Las dos versiones que van sin espejo son las que más se parecen: donde una lleva un dibujo, la otra lleva el otro. Un guion sin ellas se multiplica igual, pero el parte avisa de cuántos faltan. `python motor/varia.py GUION` (con `BOLI_VARIA=B`) dice cuántas lleva, su zoom y sus transiciones; `BOLI_ALT=precios:2` fuerza una para mirarla. `g.encuadra = ""` deja el zoom del guion en todas; `BOLI_PAUSAS=0`, las pausas del corte.

Antes de exportar, `./boli prueba VIDEO --numero N`: pausas, voz, labios y subtítulos, zona segura y dibujos distintos de las cinco, cada una con su hook y su receta. Después se mira cada mp4, y que ninguna haya quedado peor que la A.
