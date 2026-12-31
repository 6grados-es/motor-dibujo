# Cómo se juzga un vídeo de este motor

El listón son los vídeos de `referencia/`. La pregunta de fondo: puesto en el móvil al lado de uno de ellos, ¿parece del mismo nivel o parece una prueba?

Se juzga MIRANDO el vídeo: fotogramas a tamaño real y la mezcla medida. Nunca el código. Cada fallo lleva segundo, qué se ve, gravedad y el arreglo exacto. Ante la duda, falla.

**Gravedad.** GRAVE: quien sale en el vídeo lo vería y no lo publicaría. MEDIO: se nota si te fijas. LEVE: mejora. El vídeo pasa con **0 graves y 0 medios**.

## Lo medido, primero

`./boli espera VIDEO v1` enseña el parte: `revisa`, `estilo`, `segura`, `densidad` y el sonido. Los números que tiene que dar están en `GUIA.md`, «El listón». Si algo no cuadra, se arregla antes de pedir ninguna mirada.

## Tres miradas

Mejor si las hacen tres agentes que no hayan dibujado el vídeo, cada uno con una sola tarea. Se les da la hoja del vídeo (`./boli final VIDEO v1`), los trozos en grande (`./boli mira VIDEO v1 12 15`), el texto que se dice y las hojas de `referencia/`. No se les dice qué se ha cambiado ni qué esperas.

1. **La historia.** ¿Hay algo más que dibujos blancos sobre él: una pantalla de app, una foto real, una ventana o una escena a toda pantalla cada 8 o 10 segundos? ¿Se entiende sin sonido? ¿Cada dibujo enseña lo que se dice en ese momento? ¿La línea lleva de una cosa a otra, o hay algún trozo que es solo un monigote pintado encima? ¿El fotograma 0 dice de qué va?
2. **El acabado.** Fotograma a fotograma alrededor de cada cambio, tres antes y tres después: destellos, trazos que cruzan la cara, dibujos que se tocan o se cortan, letras tapadas o del revés, faltas de ortografía, algo importante bajo los botones de Instagram (`./boli instagram VIDEO v1`).
3. **A ciegas contra la referencia.** Se le dan cuatro hojas sin nombre, la del vídeo y tres de `referencia/`, y se le pide que las ordene de mejor a peor y diga por qué. Si la del vídeo queda la última, lo que diga es lo que hay que arreglar.

Se arregla, se saca otra versión (`v2`) y se repite, **cinco vueltas como mucho**. A la persona se le dice siempre cuántas vueltas ha habido, qué queda y qué no se ha podido comprobar.

## Dos cosas que un agente no puede hacer

- **Oír.** Se mide el volumen, se transcribe el fichero acabado y se compara con lo que se dice. Que suene bien lo tiene que decir la persona.
- **Saber si le gusta.** Se le enseña.
