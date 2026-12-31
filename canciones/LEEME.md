# Tus canciones

Ninguna viene con el motor: son de sus autores. Deja aquí los `.mp3` (o `.m4a`, `.wav`) que **tengas permiso de usar**, de más de 20 segundos y más largos que tu vídeo. Sin ninguna, el vídeo sale entero, solo con la voz y los efectos.

Si quieres decir algo más de alguna, crea `canciones.json` en esta carpeta, con el nombre del fichero sin `.mp3`:

```json
{"mi-cancion": {"entra": [12.5], "favorita": true, "estilo": "clásica"}}
```

- `entra`: el segundo de la canción en que empieza el vídeo. Sin él, se busca solo donde suena fuerte.
- `favorita`: sale en una versión de cada vídeo.
- `estilo`: dos versiones del mismo vídeo no llevan dos canciones del mismo estilo.
- `"no": true`: está en la carpeta, pero no se usa.
