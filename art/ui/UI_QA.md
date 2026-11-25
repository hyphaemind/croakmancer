# Croakmancer: QA del kit UI, fase 6

## Piezas y cortes

| Pieza | Archivos / acabado | Tamaño 1× → 2× | Insets izq., sup., der., inf. (1× → 2×) |
|---|---|---|---|
| F1 | `F1_reel_frame_9slice`: piedra, oro y cuatro esmeraldas con capa `_glow`. Se retiró el negro exterior y el de la abertura; se conservó la piedra oscura. | 96×96 → 192×192 | 32,32,32,32 → 64,64,64,64 |
| U1 | `U1_panel_9slice`: se retiró solo el matte negro conectado al exterior; la pizarra central queda opaca. | 96×96 → 192×192 | 32,32,32,32 → 64,64,64,64 |
| U2 | `U2_normal`, `U2_hover`, `U2_pressed` y sus versiones `_9slice`. Se retiró el blanco y se ajustó el contraste. Hover tiene brillo verde interior y `_glow`; pressed tiene sombra interior, menor luminancia y baja 2 px (4 px a 2×). | 192×64 → 384×128 | Normal/hover: 34,18,34,18 → 68,36,68,36. Pressed: 34,20,34,16 → 68,40,68,32. |
| P1 | `P1_royal_hoard_9slice`: piedra, oro y hojas de nenúfar de la toma. Exterior negro recortado, agua opaca y ondas suaves reconstruidas en el centro para dejar legible la cifra. Textura estática. | 96×96 → 192×192 | 32,32,32,32 → 64,64,64,64 |
| M1 | `M1_candle_frame_9slice`: tira horizontal derivada de U1, con pizarra más cálida. No hubo toma propia del marco. `M1_pip_empty` / `M1_pip_charged`: portavelas izquierdo y derecho de M1, recortados con escala y línea de apoyo comunes. Llama verde con `_glow` separado. | Marco 96×96 → 192×192. Pip 20×32 → 40×64. Variante `_large`: 40×64 → 80×128. | Marco: 32,13,32,13 → 64,26,64,26. |
| W1 | `W1/W1_spell_wheel` y su `_glow`; ver el rig abajo. | Rueda 224×224 → 448×448. Iconos 56×56 → 112×112. | No aplica. |

Todos los PNG del kit tienen alfa recto. Los másteres 2× se recortaron y redujeron de las tomas originales, o se generaron con sobremuestreo en el caso de las formas dibujadas por código. Los bordes keyed se descontaminaron del color del fondo y se redujeron con alfa premultiplicado. Las capas `_glow` se componen en modo aditivo usando su alfa como intensidad; no deben reemplazar las capas base. Todos los textos y cifras de las láminas son exclusivos de las pruebas, con tipografía serif de sistema. El juego renderiza sus propias etiquetas y valores.

## Configuración 9-slice

`slices.json` da los insets en píxeles por escala. No estirar los carriles: los tramos centrales de los cuatro bordes se reconstruyeron a partir de un segmento recto repetible por borde, reflejado y fundido en las uniones con las esquinas. Las esquinas conservan su tamaño; en U2 solo se estira el mármol interior, no el bisel. Si el último tramo no completa un período, `nine()` funde sus últimos 8 px (16 px a 2×) hacia el perfil inicial sin escalar el ornamento. El centro de F1 es transparente; el centro de U1, U2, M1 y P1 se estira. Los insets de F1 reservan una franja de 32 px alrededor de las celdas: en las pruebas, un fondo oscuro de carretes cubre el margen que deja el marco alrededor de la cuadrícula.

## W1: rig y giro

El esmalte oscuro que sobrevivió en el cuadrante suroeste sirvió de muestra cromática. Se reconstruyeron los cuatro cuadrantes con un degradado de esmalte esmeralda. `enamel_fields` es el respaldo sin iconos; `segment_disc` ya lo incorpora con los cuatro iconos. Usar uno u otro, no los dos. La pila completa está en `W1/spin.json`: el disco y destello giran debajo de `rim_spokes_hub`; `pointer` tiene pivote propio y rebota en cada cruce de 90°. Hay un `flare_*_glow` por cuadrante y capas de emisión separadas para el disco, los iconos encendidos y las gemas fijas. Pivote de la rueda: (112,112) a 1× y (224,224) a 2×. Coordenadas desde la esquina superior izquierda; los ángulos son horarios.

La prueba toma impulso, acelera, baja la velocidad, sobrepasa el destino 12°, retrocede y realza la bola de fuego seleccionada. El JSON incluye las poses, cruces y fotogramas de cada fase. No elige el resultado del juego. MP4 448×448 a 60 fps; secuencia PNG 224×224 con alfa, 192 fotogramas a 60 fps; GIF 320×320 a 50 fps con intervalos uniformes de 20 ms para la vista previa. Las tres duran 3,2 s. MP4 y GIF usan un fondo opaco y no tienen audio. `W1/frames/` se regenera localmente y sus fotogramas están excluidos de Git.

## Verificación y trabajo de artista pendiente

- `QA_9slice.png`: F1 con símbolos de producción a 128 px por celda, cuadrículas interiores de 768×640, 768×768 y 768×896. U1, P1 y M1 se muestran en tres tamaños; M1 incluye 0, 5 y 9 velas encendidas. Se revisaron los empalmes y la escala de los adornos. La repetición en los raíles largos de F1 es deliberada.
- `QA_buttons.png`: los tres estados a 192×64 y con 9-slice a 384×64. El fondo ajedrezado permite identificar franjas del matte blanco. El marrón más oscuro de pressed es parte del estado, no un halo.
- `QA_hud_mock.png`: composición 1920×1080 de escritorio, con fondo oscuro de prueba, Croakus a la izquierda, rueda sobre los carretes, contador y nueve velas a la derecha (cinco encendidas). No es una escena integrada en el motor.
- `W1/QA_spin.png`: fotogramas clave de la anticipación, cruce, sobrepaso, asentamiento y destello. Las pruebas automáticas validan tamaños, alfa del hueco de F1, capas, desplazamiento de pressed y datos de la secuencia. `ffprobe` confirmó el número de fotogramas, duración y cadencia de ambos vídeos.
- **Provisionales hechos en código:** bola de fuego, espiral morada y nube de humo. Sustituirlos por iconos pintados que se lean con el mismo peso a 56 px. El sapo es un recorte del símbolo pintado `T_hex_toad.png` sin cartel; no fue generado de nuevo. Conviene que un artista armonice el puntero y el esmalte liso con la pintura del aro y diseñe un marco de velas propio si la dirección pide un motivo distintivo. En U2 anchos, la veta central se alarga en beneficio de la legibilidad y el bisel conserva su tamaño; para una versión definitiva de gran formato, se puede pintar una veta horizontal específica.

## Regenerar

Desde la raíz del repositorio, con Pillow, NumPy y ffmpeg en `PATH` (o definido en `FFMPEG`):

```bash
C:/Users/Garza/hyphaemind/.venv-art/Scripts/python.exe -B art/ui/build_ui.py
C:/Users/Garza/hyphaemind/.venv-art/Scripts/python.exe -B art/ui/test_ui.py
```

`--skip-animation` regenera texturas y maquetas sin tocar los vídeos, las poses ni la secuencia. La construcción lee `art/_raw/v7/` y los símbolos existentes; no genera tomas ni modifica las fuentes. Las operaciones de recorte y retoque se registran arriba.
