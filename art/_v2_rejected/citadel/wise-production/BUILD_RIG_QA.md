# H1 02 Wise esmeralda — build, rig y QA

**Entrada:** `../H1_wise.png` (RGBA 1024², SHA-256 `a0b9cbb992fd54e5d9f75e8f9b757128d5b42bf03b144eed02fdc92604610334`). No se vuelve a encuadrar, repintar ni escribir la entrada. Build local desde esta carpeta:

```sh
C:/Users/Garza/hyphaemind/.venv-art/Scripts/python.exe -B build_wise.py
```

Usa Pillow, NumPy y psd-tools 1.27.0 de ese entorno más `ffmpeg` y `ffprobe` en PATH. Todas las salidas y los fotogramas temporales se escriben aquí; los temporales se retiran tras comprobar la decodificación. No importa otros pipelines ni llama servicios externos.

## Entrega e integración

- `H1_wise_256.png`: retrato aprobado reducido a 256×256, RGBA, sin efectos nuevos. `H1_wise_glow_add_256.png`: mismo lienzo, origen superior izquierdo `(0,0)`, sin recorte ni offset. RGB con alfa recto: sumar `RGB_fuente × alfa_fuente` al RGB destino y preservar alfa destino (`SRC_ALPHA, ONE` para RGB, `ZERO, ONE` para alfa). Si el cargador premultiplica, usar `ONE, ONE` para RGB. No recortar cada textura de forma independiente en el atlas sin guardar offsets. Refuerza dos esmeraldas de la corona y la del collar; es un efecto opcional independiente.
- `H1_wise_rig_1024.psd`: 3 grupos y 12 capas raster con offsets. `01_APPROVED_ART` visible: fondo/retrato, corona, 2 cajas de textura de ojos abiertos y marco. Las piezas visibles son cortes registrados y disjuntos de una pintura plana: mantenerlas fijas. `02_BLINK_CLOSED_targets` y `03_FX_additive_targets` ocultos: 4 piezas de párpado cerrado y 3 capas FX (`Linear Dodge`). Al activar los párpados cerrados, **no** ocultar las capas de ojos abiertos; la pintura inferior sostiene los contornos. La capa de destello de corona está centrada en `(580,177)` a 1024². El oro del PSD es una referencia del fotograma 2.00 s, no una emisión fija ni un atlas de partículas.
- `H1_wise_idle.{gif,mp4}`: pose fija, destello de corona de 0.90 a 2.06 s, máximo en 1.48 s. `H1_wise_max_win.{gif,mp4}`: cierre lento desde 0.40 s, cerrado entre 1.04 y 1.16 s, abierto a 1.60 s; después sale el oro por los laterales (emisión desde 1.64 s, muestra fuerte a 2.00 s, disipado antes del último cuadro). Los clips no hornean el glow estático opcional. GIF en bucle; en juego disparar max-win una vez y volver a idle. GIF y MP4 son pruebas 512×512 sobre mate oscuro, sin alfa; los PNG de runtime sí lo tienen.

## Plan de rig

- Mantener el arte aprobado fijo bajo dos slots/bloques de párpado por ojo, arriba y abajo. Las coordenadas usan el punto de vista del jugador y el origen superior izquierdo. Ojo izquierdo: caja de textura `(428,282)–(522,357)`, extremos de abertura alrededor de `(436,320)` y `(515,325)`, altura máxima de 19 px cerca de `x=478`. Derecho: caja `(671,292)–(711,354)`, extremos `(678,330)` y `(707,322)`, altura de ~17 px en `x=701`. No reflejar un ojo para obtener el otro. `QA_geometry.png` muestra el recorte 4× con escala; los nudos completos de ambos bordes están en `EYES` dentro del build.
- Para replicar el cierre, fijar contornos externos y mover los bordes de párpado superior/inferior hacia el 76 % de la altura local de la abertura; comprimir el espacio de la pupila hasta ocluirla. Usar targets raster y mallas con pivotes/controles en los extremos de cada abertura, o regenerar texturas intermedias desde el build. Los fotogramas entregados usan deformación de textura, no fundido entre ojos abiertos/cerrados. Animar opacidad aditiva del slot de glint en idle y una emisión lateral en max-win; mantener la exclusión elíptica de cara y corona del build.

## QA y límites

- El PSD se reabrió con psd-tools. Composición editable: alfa exacto y error RGB máximo de 1/255 en píxeles visibles. Vista combinada: alfa y píxeles opacos exactos; máximo 1/255 contra el aprobado sobre mate. Los targets de párpado activados reproducen el fotograma cerrado dentro de 1/255. Registrados visualmente en `QA_registration.png`. Overlay sin píxeles fuera del alfa del sprite.
- `ffprobe` contó 75 fotogramas a 25 fps, 3.000 s, en cada uno de los cuatro archivos. Revisados visualmente ambos párpados ampliados a 0.00/0.72/1.08/1.40/2.00 s y las pruebas GIF/MP4 de glint y oro. El oro no modifica píxeles de la región ocular a 2.00 s. `QA_metrics.json` y `QA_*.png` documentan medidas y vistas decodificadas.
- No hay `.spine`, atlas animado, prueba de importación en Photoshop/Spine ni prueba dentro del juego. Las separaciones de la pintura plana no incluyen arte oculto detrás de la corona o del marco para movimientos independientes.
