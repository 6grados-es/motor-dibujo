# El gancho dibujado

Los dos primeros segundos deciden si alguien se queda. Esto es lo que se aprendió enseñando muchos ganchos, de tres en tres, y quedándose siempre con el que elegía la persona que sale en los vídeos. Es gusto y oficio, no datos de retención.

## Primero, el fotograma 0

Se para el vídeo en 0,00 y tiene que cumplir las cuatro. Con una que falle, no se enseña.

1. **Ya se sabe de qué va**: lo que importa del tema, grande y a la vista. Nada que haya que esperar a que se abra.
2. **Es armonioso**: pocas cosas, colocadas, el protagonista en el centro. Nada suelto, cortado ni del revés.
3. **Ya se está moviendo**: el golpe ha empezado en 0,01.
4. **Lo que se mueve va en orden.** Se duplica en fila o va todo hacia un punto. Avalanchas y montones, nunca.

## Las reglas

1. **Una sola imagen que es el título.** Se tapa el título y se sigue entendiendo. Si dice «destrozaron mi idea», la idea se rompe delante de ti.
2. **Un objeto enorme en el centro**, que todos conocen, de la mitad al ancho entero de la pantalla. Tres elementos como mucho.
3. **Pasa algo, y se ve el antes y el después**: entero y roto, cerrado y abierto, vacío y lleno. El cambio cae antes del segundo 1,3.
4. **Color con equilibrio.** Relleno, como de rotulador, con borde blanco sobre negro. Sin rayos de fondo, colores saturados a pantalla completa, contornos gordos de pegatina ni confeti.
5. **Nunca quieto.** Desde el fotograma 0 hasta que entra la persona siempre llega, crece o cambia algo. Más de 0,3 s parado se rehace. `./boli revisa VIDEO` lo avisa.
6. **El título, entero desde el fotograma 0**, siete palabras como mucho, en un bloque centrado y grande. Nunca partido en dos sitios, y nada lo cruza. Si es una frase de reacción, en tres líneas gigantes, una por golpe de lectura.
7. **La persona entra por el dibujo**, entre el segundo 1,4 y el 2,4: por la bombilla rota, por la pantalla del móvil, por la puerta que se abre. Con la cara entera.
8. **Todo dibujado con el motor. Cero emojis.** Si hay gente, cada cara es distinta. Se admiten logos oficiales y fotos reales.

Y siempre: si se habla de una marca, su logo desde el fotograma 0, grande y como parte de la escena, nunca un iconito al lado del título. Nada en los ojos ni en la boca. Nunca una cara cortada, tampoco la de un animal. Tras el gancho, directo a la respuesta.

## Lo que se elegía

- **Se ve el proceso, no solo el estallido.** Entra una cosa y sale otra, o se pasa de A a B delante de ti. Ganaron el medidor que va de NO a SÍ, la batería que se vacía y la hucha que se llena y revienta. Perdieron el cañón y la puerta que explota.
- **El objeto del título, en pantalla y en grande.** «Te falta IA en el armario» ganó con un armario enorme y una percha vacía que se llena. Perdió el espejo, sin armario.
- **De uno a muchos.** Primero uno solo en grande al que le pasa algo, y la cámara se aleja y enseña los demás. Diez figuras pequeñas desde el principio quedaban las últimas.
- **Alguien hace lo que dice el título, sin parar.** Un protagonista, un gesto, y se repite.

## Cómo se trabaja

- **Tres opciones por gancho**, con el mismo título y la misma voz, y tres mecanismos distintos: romper, abrir, multiplicar, encender, chocar, tragar, inflar, despegar. La persona elige.
- Antes de enseñarlas, se miran en fotogramas, uno cada 0,2 s, contra estas reglas.
- **Al tocar solo el gancho, se compara el cuerpo entero con el vídeo de antes** (`./boli compara A.mp4 B.mp4`). Una vez, una función del gancho con el mismo nombre que una del motor dejó el cierre sin sus seis carteles.

El código está en `GUIA.md`, «El gancho dibujado, en el guion», y dos hechos, en `ejemplos/gancho-dibujado.py`. Las piezas, en `motor/gancho.py` (las láminas y las maneras de entrar) y `motor/caras.py` (gente, manos, bombillas).
