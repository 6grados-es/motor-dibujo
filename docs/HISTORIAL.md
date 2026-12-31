# Historial: lo que se aprendió haciendo los vídeos

Este motor se hizo vídeo a vídeo, entre las personas que salen en ellos y su Claude. Aquí está lo que salió mal o no gustó, con sus palabras cuando ayudan, y cómo quedó resuelto. **Léelo entero antes del primer vídeo**: casi todo lo que se te va a ocurrir hacer mal ya se hizo.

Lo del corte está aparte, en `CORTE.md`.

## La línea

| Qué pasó | Cómo quedó |
|---|---|
| «Ahora simplemente son como monigotes pintados encima.» Se tumbaron dos tandas enteras | La línea lleva el vídeo: cada figura se convierte en la siguiente y por ella se pasa a otra escena. El recorrido se escribe antes que el código |
| De una petición de negro para UN punto salieron cinco vídeos negros | La persona está en pantalla el 70 % o más. Una nota sobre un momento no es norma para todo el vídeo |
| La cámara barría de la persona a la persona. «Transiciones de arriba a abajo, izquierda a derecha, todo el rato, sin cambiar de toma, no me gusta» | De la persona a la persona, corte seco y otro tamaño. Solo se baja o se sale de lado si al otro lado hay otra pantalla |
| Un dibujo que no se reconocía (un iceberg que se leía como una línea que lo rodea) | Si no se entiende de un vistazo, no cuenta nada: otro dibujo |
| Un vídeo entero se quedó sin efectos de cámara: «se queda con eso todo el rato» | Abrir, cerrar, alejar, entrar por un dibujo. Transiciones variadas, ninguna dos veces seguidas |
| Un círculo negro encima de la cara, con todas las comprobaciones en BIEN | Los números cazan fallos, pero se miran todas las hojas |

## El arranque y el título

| Qué pasó | Cómo quedó |
|---|---|
| El título iba partido, una mitad encima de la cabeza y otra debajo. «Cuando está partido en dos no da tiempo de leerlo» | Un bloque, junto, centrado y grande |
| Diez palabras en el título | Siete como mucho |
| El vídeo abría con la persona quieta y el recuadro abriéndose despacio | El fotograma 0 es una escena que ya se mueve, y algo cambia cada 0,3 s |
| Ganchos con muchos colores y muchas piezas: «esa versión ultra colorida no me gusta nada» | Un objeto, una acción, tres elementos como mucho |
| Una foto apaisada de un perro salía con la cara cortada. «Nunca tiene que haber caras cortadas de ningún tipo, ni de perros» | La foto se hace pequeña hasta que cabe entera, o se busca otra vertical |
| El logo de la herramienta de la que se habla llegaba tarde | Desde el fotograma 0 |

## Lo que se dibuja

| Qué pasó | Cómo quedó |
|---|---|
| Una lista de ropa con prendas dibujadas en una tienda: «que la foto del vestido sea un vestido real» | Los productos, con foto real de licencia libre. El dibujo, para ideas y personas |
| Ventanas llenas de texto donde se podía enseñar la cosa | Se dibuja lo que se dice, no se escribe |
| Personas falsas representadas con su letra inicial | Una carita dibujada, distinta en cada una |
| La línea blanca sobre una web clara no se veía | Webs y apps en oscuro |

## Instagram por encima

| Qué pasó | Cómo quedó |
|---|---|
| Títulos bajo los botones y textos tras el nombre de la cuenta | El motor coloca solo cada cosa dentro de la zona segura al montar, y `segura` lo dice. Lo que hay que leer, entre 250 y 1670 de alto, y de ancho hasta 1020 (hasta 900 por debajo del 880) |
| Una franja de texto grande medía bien y aun así un botón le tapaba una letra | `./boli instagram VIDEO v1` y se mira con los ojos |

## El sonido

| Qué pasó | Cómo quedó |
|---|---|
| El mismo soplido en todas las transiciones: «se hace súper pesado» | Un sonido distinto en cada una, y silencio en lo demás |
| Se oía «como un bzzz» en los primeros segundos | Eran los graves de los golpes, que un móvil no sabe reproducir. Se quita todo por debajo de 170 Hz en los efectos, y en los tres primeros segundos, dos golpes como mucho |
| La canción tapaba palabras | 22 dB por debajo de la voz, medido en el fichero acabado y no a ojo |
| Al medir la mezcla, los números no cuadraban | La voz estaba 3 milésimas desplazada. Se alinea antes de comparar |

## Varias versiones del mismo vídeo

| Qué pasó | Cómo quedó |
|---|---|
| Se parecían demasiado entre sí | Cada una lleva su receta, sus pausas, su zoom, su pulso y sus dibujos |
| En las volteadas, un muro de vídeos salía vacío, una lista empezaba por el 5 y un aro caía en la palabra de al lado | El motor endereza letras, fotos y logos. Lo que se lee o señala algo va marcado (`T.recto`, `g.sobre`), y cada versión volteada se mira a tamaño real |
| Un triángulo de reproducir apuntaba hacia atrás | Todo lo que tenga sentido de lectura va en `T.recto`, y se comprueba en la volteada |

## La forma de trabajar

- **Primero, uno.** Se hace un vídeo, se enseña y se espera antes de lanzar varios.
- **Lo aprobado no se rehace.** Un cambio es cirugía: fuera del tramo no cambia nada, y `./boli compara` lo demuestra.
- **Cada cambio, un fichero con otro nombre.** Una vez se pisó un vídeo mientras alguien lo estaba revisando, y revisó otro.
- **Una cosa pesada a la vez.** Con varias, el Mac se quedaba sin memoria y se paraba todo.
- **Una hora sin avanzar, se para** y se cuenta.
- **No se dice que algo está bien sin haberlo medido o mirado.** Y lo que no se ha podido comprobar, se dice.
