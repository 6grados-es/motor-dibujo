# Motor de dibujo

Le das a Claude un vídeo tuyo en bruto, hablando a cámara, y te devuelve un vídeo vertical acabado. Él lo corta, quita los trabones y pone una línea blanca de rotulador que dibuja a mano lo que vas diciendo, se convierte de una cosa en otra y te lleva de una escena a la siguiente. Le pone los sonidos y la canción, y lo compara con los vídeos de `referencia/` hasta que está a la altura.

Mira primero uno de [`referencia/`](referencia/): `podcast-bot-whatsapp.mp4`, `cliente-bot-whatsapp.mp4` o `de-pie-100-clientes.mp4`. Así es como queda, y encima le pones tú la canción.

![Un vídeo hecho con este motor, una foto cada medio segundo](referencia/hojas/podcast-bot-whatsapp/hoja-1.jpg)

## Qué necesitas

| | |
|---|---|
| **Un Mac con chip de Apple** | M1 o más nuevo, con macOS 14 o más y 16 GB de memoria. No funciona en Windows ni en un Mac con Intel |
| **Claude Code** | La aplicación de Claude para Mac, con un plan que incluya Claude Code. Es quien edita |
| **Sitio** | 12 GB para instalar y de 3 a 5 más por cada vídeo. Vale un disco externo |

**No hace falta CapCut, Premiere, After Effects ni ninguna otra aplicación.** Tampoco cuentas ni pagos aparte de tu plan de Claude.

## Instalar, una sola vez

1. Descarga esta carpeta: arriba a la derecha, botón verde **Code**, **Download ZIP**. Ábrelo y mueve la carpeta a tu **carpeta personal**, la que tiene el icono de una casita. Mejor ahí que en Documentos o en el Escritorio: muchos Mac los copian a iCloud, y tus grabaciones ocupan mucho.
2. Abre la aplicación de **Claude**, entra en **Code** y elige esa carpeta.
3. Escribe: **«prepara este Mac»**.

Claude te explica qué va a instalar y lo hace. En algún momento puede pedirte que pegues una línea en la aplicación Terminal o que escribas la contraseña de tu Mac. La contraseña la escribes tú, nunca se la des a nadie, tampoco a Claude. Tarda de 10 a 40 minutos y termina diciendo **LISTO**.

## Editar un vídeo

Escribe **«edita este vídeo»** y arrastra el fichero. Si tienes el texto que leíste, pégalo también: ayuda, pero no hace falta.

1. En unos minutos te enseña **el corte**, sin nada encima. Míralo bien: es el mejor momento para cambiar algo.
2. Con tu OK, te propone **tres arranques** dibujados. Eliges uno, o le dices que elija él.
3. Dibuja el resto y lo revisa. Son unas horas. Déjalo enchufado y con la tapa abierta.
4. Te enseña **el vídeo acabado**. Le dices qué cambiarías, con tus palabras y el segundo, y cambia solo eso.

Lo que le corrijas se lo apunta para los siguientes.

El manual completo, con consejos para grabar y qué hacer si algo falla, está en [`MANUAL.md`](MANUAL.md).

## De quién es cada cosa

Puedes usar el motor para tus vídeos y pasarle este enlace a quien quieras. No lo revendas. Los vídeos de `referencia/` son de la persona que sale en ellos y solo sirven para comparar: no se vuelven a publicar ni se usa su cara o su voz. Los sonidos los fabrica el propio motor, no son de nadie. Los logos son de sus marcas. Las canciones las pones tú.

¿Prefieres escenas en 3D en vez de dibujos? Es otro motor: [motor storytelling Blender](https://github.com/6grados-es/motor-storytelling-blender).
