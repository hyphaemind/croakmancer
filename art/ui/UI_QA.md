# Croakmancer: QA del kit UI, fase 6

## Piezas y cortes

| Pieza | Archivos / acabado | Tamaño 1× → 2× | Insets izq., sup., der., inf. (1× → 2×) |
|---|---|---|---|
| F1 | `F1_reel_frame_9slice`: piedra, oro y cuatro esmeraldas con capa `_glow`. Se retiró el negro exterior y el de la abertura; se conservó la piedra oscura. | 96×96 → 192×192 | 32,32,32,32 → 64,64,64,64 |
| U1 | `U1_panel_9slice`: se retiró solo el matte negro conectado al exterior; la pizarra central queda opaca. | 96×96 → 192×192 | 32,32,32,32 → 64,64,64,64 |
| U2 | `U2_normal`, `U2_hover`, `U2_pressed` y sus versiones `_9slice`. Se retiró el blanco y se ajustó el contraste. Hover tiene brillo verde interior y `_glow`; pressed tiene sombra interior, menor luminancia y baja 2 px (4 px a 2×). | 192×64 → 384×128 | Normal/hover: 34,18,34,18 → 68,36,68,36. Pressed: 34,20,34,16 → 68,40,68,32. |
| P1 | `P1_royal_hoard_9slice`: piedra, oro y hojas de nenúfar de la toma. Exterior negro recortado, agua opaca y ondas suaves reconstruidas en el centro para dejar legible la cifra. Textura estática. | 96×96 → 192×192 | 32,32,32,32 → 64,64,64,64 |
| M1 | `M1_candle_frame_9slice`: tira horizontal derivada de U1, con pizarra más cálida. No hubo toma propia del marco. `M1_pip_empty` / `M1_pip_charged`: portavelas izquierdo y derecho de M1, recortados con escala y línea de apoyo comunes. Llama verde con `_glow` separado. | Marco 96×96 → 192×192. Pip 20×32 → 40×64. Variante `_large`: 40×64 → 80×128. | Marco: 32,13,32,13 → 64,26,64,26. |
| W1 | `W1/W1_spell_wheel` y su `_glow`; ver el rig abajo. Fuego, vórtice y humo sustituidos por los recortes pintados `W1i_*`. | Rueda 224×224 → 448×448. Iconos 56×56 → 112×112. | No aplica. |
| B1 y B2 | `../buy_cards/B1_bribe_the_king` y `B2_royal_backfire`. Las ilustraciones se recortaron por dentro de los marcos de origen y comparten el borde de piedra y oro de F1. En B2 se quitó el divisor dorado y se fundió el cielo con la tormenta. Tercio superior oscuro y vacío; `_glow` de carretes y relámpago. | 320×480 → 640×960 | No aplica. |
| G1 | `../branding/G1_emblem`: sapo coronado, varitas cruzadas y cinta dorada vacía. Se corrigió el alfa interior de la túnica; emisión de gemas y puntas. | 512×512 → 1024×1024 | No aplica. |
| G2 | `../branding/G2_bigwin_{bronze,silver,gold,rainbow}_9slice`: extremos tallados, esmalte esmeralda vacío, metal diferenciado y `_glow` de gemas y reflejos. El arcoíris (segunda pasada) usa un barrido de matiz completo rojo-naranja-dorado-verde-azul-violeta a lo largo del metal desenrollado, con el valor tomado del relieve original y una veta de brillo que se desplaza con la posición y la luz; esmalte y gemas quedan enmascarados sin teñir. | 128×128 → 256×256; uso 4:1 (prueba 512×128). | 56,28,56,25 → 112,56,112,50. |

Todos los PNG del kit tienen alfa recto. Los másteres 2× se recortaron y redujeron de las tomas originales, o se generaron con sobremuestreo en el caso de las formas dibujadas por código. Los bordes keyed se descontaminaron del color del fondo y se redujeron con alfa premultiplicado. Las capas `_glow` se componen en modo aditivo usando su alfa como intensidad; no deben reemplazar las capas base. Todos los textos y cifras de las láminas son exclusivos de las pruebas, con tipografía serif de sistema. El juego renderiza sus propias etiquetas y valores.

## Configuración 9-slice

`slices.json` da los insets en píxeles por escala. Las entradas G2 tienen `directory: ../branding`, relativa al manifiesto. No estirar los carriles: se repite un tramo reconstruido conservando las esquinas. Si el último tramo no completa un período, `nine()` funde sus últimos 8 px (16 px a 2×) hacia el perfil inicial. F1 tiene centro transparente. U1, M1, P1 y G2 estiran su centro. U2 usa `centerMode: tile-x`: repetir el centro horizontalmente con la misma regla de remate, sin escalar el ancho de la veta. Si varía la altura, ajustar solo el alto. El motivo se repite visiblemente en botones muy anchos. Los insets de F1 reservan una franja de 32 px alrededor de las celdas; el fondo de carretes cubre el margen en las pruebas.

## W1: rig y giro

El esmalte oscuro que sobrevivió en el cuadrante suroeste sirvió de muestra cromática. Se reconstruyeron los cuatro cuadrantes con un degradado de esmalte esmeralda. `enamel_fields` es el respaldo sin iconos; `segment_disc` ya lo incorpora con los cuatro iconos. Usar uno u otro, no los dos. La pila completa está en `W1/spin.json`: el disco y destello giran debajo de `rim_spokes_hub`; `pointer` tiene pivote propio y rebota en cada cruce de 90°. Hay un `flare_*_glow` por cuadrante y capas de emisión separadas para el disco, los iconos encendidos y las gemas fijas. Pivote de la rueda: (112,112) a 1× y (224,224) a 2×. Coordenadas desde la esquina superior izquierda; los ángulos son horarios.

La prueba toma impulso, acelera, baja la velocidad, sobrepasa el destino 12°, retrocede y realza la bola de fuego seleccionada. El JSON incluye las poses, cruces y fotogramas de cada fase. No elige el resultado del juego. MP4 448×448 a 60 fps; secuencia PNG 224×224 con alfa, 192 fotogramas a 60 fps; GIF 320×320 a 50 fps con intervalos uniformes de 20 ms para la vista previa. Las tres duran 3,2 s. MP4 y GIF usan un fondo opaco y no tienen audio. `W1/frames/` se regenera localmente y sus fotogramas están excluidos de Git.

La bola de fuego conserva su silueta pintada; el vórtice se recortó en círculo dentro del arco descartado y la nube se aisló por color y conectividad conservando el destello central. Los tres tienen `_glow` propio. El sapo se conservó sin cambios. Los iconos de código y demás piezas sustituidas están en `art/_v2_rejected/ui/`.

## G2: irrupción y ascenso

`../branding/G2_bigwin_burst.json` recoge poses, destellos y fotogramas de cambio: bronce (Big Hex), plata (Mega Hex), oro (Epic Hex), arcoíris (CROAKMANCER). Los nombres son metadatos; el campo para el premio queda vacío. La entrada tiene sobrepaso de escala, barrido de luz y salvas laterales de monedas y sapos, más densas en cada ascenso. Los destellos iluminan el marco, no toda la pantalla. La moneda se dibujó por código y el sapo viene de W1; los sprites se entregan separados.

MP4 de 768×432 a 60 fps; 240 PNG de 768×432 con alfa; GIF de 576×324 a 50 fps. Duran 4 s. MP4 y GIF llevan fondo opaco y no tienen audio. La secuencia PNG de `../branding/frames/` se regenera y no se guarda en Git. El JSON es una referencia de implementación, no un proyecto de Spine ni código integrado al motor: quedan el contador y título, la condición `win > bet`, omisión por toque, turbo, movimiento reducido y audio.

## Verificación y trabajo de artista pendiente

- `QA_9slice.png`: F1 con símbolos de producción a 128 px por celda, cuadrículas interiores de 768×640, 768×768 y 768×896. U1, P1 y M1 se muestran en tres tamaños; M1 incluye 0, 5 y 9 velas encendidas. Se revisaron los empalmes y la escala de los adornos. La repetición en los raíles largos de F1 es deliberada.
- `QA_buttons.png`: los tres estados a 192×64 y con 9-slice a 384×64. El fondo ajedrezado permite identificar franjas del matte blanco. El marrón más oscuro de pressed es parte del estado, no un halo.
- `QA_hud_mock.png`: composición 1920×1080 de escritorio, con fondo oscuro de prueba, Croakus a la izquierda, rueda sobre los carretes, contador y nueve velas a la derecha (cinco encendidas). No es una escena integrada en el motor.
- `W1/QA_spin.png`: fotogramas clave de la anticipación, cruce, sobrepaso, asentamiento y destello. Las pruebas automáticas validan tamaños, alfa del hueco de F1, capas, desplazamiento de pressed y datos de la secuencia. `ffprobe` confirmó el número de fotogramas, duración y cadencia de ambos vídeos.
- `QA_buy_menu.png` y `QA_bigwin.png`: maquetas de 1920×1080. La primera usa el fondo base oscurecido, U1, B1/B2 y botones U2; la segunda muestra los cuatro G2 a 512×128 sobre el tablero. Cifras y rótulos son de prueba. Se revisaron alfas sobre fondos claros y oscuros, iconos a 56 px, zonas de texto vacías y muestras decodificadas de ambos formatos de vídeo. `../branding/QA_G2_burst.png` muestra los cuadros clave.
- **Acabado hecho por código:** decupado y corrección de alfa, marcos comunes, fundido de B2, recolor del metal, máscaras de emisión, sprites y animación, maquetas. B1/B2, G1, los cuatro G2 y los tres iconos nuevos tienen PSD en 2× con emisión separada y oculta por defecto. No equivale a un retoque manual. Conviene que un artista refine el arranque difuso del relámpago B2, los encuentros de los adornos G2 con los carriles repetidos y la textura del esmalte y puntero W1. No se hizo una prueba de reconocimiento cronometrado con jugadores ni se probó la integración móvil.

## Segunda pasada: arcoíris G2

La revisión encontró que el tier arcoíris se leía como verde azulado, no como arcoíris. La función de teñido pasaba la fase de la onda por menos de un semiciclo completo a lo largo del metal, así que apenas cubría verde-turquesa-violeta y nunca llegaba al rojo ni al naranja. Se sustituyó por un barrido de matiz HSV completo (matiz ≈ origen de la banda × 0,80, con una pequeña variación por fila y por luminancia): rojo-naranja en el extremo izquierdo, dorado y verde en el centro, azul y violeta en el extremo derecho, manteniendo el valor desde la luminancia original (así el relieve esculpido sigue siendo legible) y una veta de brillo sinusoidal para la variación guiada por la luz. Esmalte y gemas quedan fuera porque la máscara `metal` (basada en diferencias r-g y r-b) no cambió. Se reconstruyeron `G2_bigwin_rainbow_9slice(.png/.psd/_2x.png)`, la animación `G2_bigwin_burst.mp4/.gif/.json` completa (sus cuatro tramos, 240 fotogramas a 60 fps, el último desde el fotograma 174 ya en arcoíris), `QA_G2_burst.png` y `QA_bigwin.png`. El `_glow` del arcoíris no cambió de bytes: se deriva de la banda base sin teñir y de la máscara `metal` compartida, no del color final, así que su emisión era correcta desde la primera pasada. `test_ui.py` (7 pruebas) pasó de nuevo tras la reconstrucción. Antes de sobrescribir los archivos comprometidos se archivó la versión previa en `art/_v2_rejected/branding/` y `art/_v2_rejected/ui/`.

## Regenerar

Desde la raíz del repositorio, con Pillow, NumPy, psd-tools y ffmpeg/ffprobe disponibles (`FFMPEG` puede señalar la ruta al ejecutable):

```bash
C:/Users/Garza/hyphaemind/.venv-art/Scripts/python.exe -B art/ui/build_ui.py
C:/Users/Garza/hyphaemind/.venv-art/Scripts/python.exe -B art/ui/test_ui.py
```

`--skip-animation` regenera texturas y maquetas sin tocar los vídeos, las poses ni la secuencia. La construcción lee `art/_raw/v7/` y los símbolos existentes; no genera tomas ni modifica las fuentes. Las operaciones de recorte y retoque se registran arriba.
