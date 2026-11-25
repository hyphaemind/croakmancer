# Croakmancer · Fase 5: fondos, ambiente y carga

## Entrega y reconstrucción

A partir de `art/_raw/v6/`, sin nuevas generaciones. PNG RGBA 1× a 1920×1080 y 1080×1920: planos `BG1a`–`BG1e`, `BG2a`–`BG2e` y `BG2-red`, con mapas `_glow` aditivos. G3 está en `art/branding/G3_loading*.png`, con variantes de orientación y emisión. Las composiciones y el vídeo están en `art/backgrounds/`; `phase5_review.jpg` y `parallax_review.jpg` reúnen las vistas de inspección.

Desde la raíz del repositorio, con Pillow, numpy, Node, Edge y FFmpeg/ffprobe:

```sh
'C:/Users/Garza/hyphaemind/.venv-art/Scripts/python.exe' -B art/backgrounds/build_backgrounds.py
'C:/Users/Garza/hyphaemind/.venv-art/Scripts/python.exe' -B art/backgrounds/build_backgrounds.py --verify-only
```

`--stills-only` omite el vídeo. Se pueden ajustar `CHROMIUM_PATH`, `FFMPEG_BIN` y `NODE`. Las tomas, el portal y los símbolos son fuentes de solo lectura. Esta revisión consume los PNG renovados de S y del tablero en `art/citadel/symbols/`. Los originales sustituidos se conservan en `art/_v2_rejected/` con su ruta relativa.

## Separación de planos

| Plano | Fuente y retoque |
| --- | --- |
| BG1a | Aurora por los ventanales. Tomas independientes para cada formato; emisión suave de la aurora. |
| BG1b | Pared, ojivas, faroles y paños distantes. La toma horizontal se recorta a `(43, 20, 1333, 748)` para retirar el magenta. Se libera el vidrio claro por polígonos, luminancia y diferencia de canales fríos; quedan los parteluces y una transición suave. Los paños pequeños se tomaron de la tela del primer plano. |
| BG1c | Estanterías laterales y velas del plano medio. Polígonos trazados sobre una retícula normalizada, con bordes suavizados en las uniones con la pared. Las llamas puntuales del montaje reciben animación y emisión separadas. |
| BG1d | Mesa de los jueces de `BG1table_L.png`, con madera, paño esmeralda, tres sillas y dos calderos. Sustituye las balaustradas. En horizontal el tablero queda sobre la franja del paño y entre las dos sillas exteriores; en vertical se ve la mesa entera bajo el portal. Se conservan el plano de deriva y el mapa aditivo, con luz verde de los calderos y puntos cálidos de las velas. |
| BG1e | Una vela con estandarte por borde; se descartó por completo el lado derecho de la toma removida. La copia reflejada es más pequeña, oscura y baja. Glows cálidos localizados. |
| BG2a | Disco lunar y nubes reproyectados sobre una región del mismo cielo sin luna, con máscara suave. El disco queda por encima del arco, a la derecha en horizontal y a la izquierda en vertical, parcialmente velado por ramas. Emisión verde localizada y rebote difuso en los troncos y el agua, sin aclarar la cuadrícula. |
| BG2b | Torre, orilla lejana y reflejo de agua del plato. Se transparenta el cielo por encima de la bruma protegiendo la silueta de la torre por zonas y contraste. Glow para las ventanas y las luciérnagas pintadas cercanas a la orilla. |
| BG2c | Árboles retorcidos y raíces laterales: envolvente, núcleos de tronco y máscara de luminancia para conservar las ramas oscuras sin arrastrar el cielo del plato. Glow localizado de las luciérnagas pintadas en este plano. |
| BG2d | Nenúfares gigantes, flores y velas sobre el agua del plano `b`. Limpieza por alfa y supresión de la antigua base azul; luces cálidas separadas. |
| BG2e | Juncos en ambos bordes. Se recortó la base con velas antes de suavizar el alfa; plano opuesto reflejado con cambios de altura, exposición y tinte. |
| BG2-red | Tormenta roja del nivel 3. Reemplaza solo a `BG2a`; el montaje aplica una gradación rojiza a los planos intermedios y pone la lluvia detrás del portal. Los rayos del cielo son estáticos. |
| G3 | Puertas de carga y estatua de sapo coronado; encuadre y viñeta sin texto. Mapa combinado de la luz verde de la grieta y la luz cálida de los faroles. |

Debajo de las estanterías y los árboles se rellenaron las franjas que podrían descubrirse entre `b` y `c` mediante extensión multiescala de los colores vecinos válidos. No se desenfocó la silueta retirada sobre su propio hueco. El cielo del demo lleva sobreencuadre y los otros planos extienden el último texel en el borde del encuadre. En unidades de un lienzo horizontal 1×, la deriva horizontal máxima de `a` a `e` es ±2, ±4, ±7, ±11 y ±16 px; la vertical es el 55% de cada amplitud. El MP4 escala estas unidades a 1280×720 (como máximo ±11 px horizontales y ±6 px verticales). No usar amplitudes mayores sin pintar las zonas ocultas.

## Ambiente y tablero

`art/ambient/ambient.json`: cada bucle tiene 24 fotogramas a 12 fps (2 s), atlas de 4×6, orden por filas, semilla fija y modo de mezcla. AMB1: polvo; AMB2: luciérnagas con mapa de emisión; AMB3: llama con emisión; AMB4: haces aditivos; AMB5: niebla repetible en X; AMB6: siluetas de sapos con trayectorias cíclicas y entradas y salidas graduales. Se comprobó la identidad del fotograma de fase 0 con el de fase 1 y que los 24 fotogramas de cada ciclo fueran distintos.

El tablero usa el PNG real `board_mockup_grid.png` sin escalar los símbolos, en `[576,258,768,640]` horizontal y `[156,655,768,640]` vertical (x, y, ancho, alto). Se compuso con el SVG original de `buildGate('a',5)`, renderizado en Edge sobre fondo transparente, y la figura `board-throne_1.webp`. No se reutilizó la captura de la sala anterior ni se renderizó la interfaz completa: no hay HUD, títulos ni textos; el nivel 3 sigue siendo una maqueta comparativa de 6×5, no la UI final de 6×7. El sustrato de las celdas se graduó sin oscurecer los brillos principales de los símbolos.

## Verificación

Se abrieron y decodificaron los 60 PNG, con comprobación de dimensiones, modo RGBA y alfa no vacío. No se detectaron píxeles de magenta intenso con alfa visible en BG1. Se revisaron las composiciones y seis fotogramas decodificados a 1,50; 3,40; 3,95; 4,25; 4,60 y 7,50 s. La mesa enmarca el tablero sin tapar sus celdas; la luna se lee por encima del portal sin competir con los símbolos. En la imagen fija de nivel 3 siguen siendo un detalle ambiental, más legible a tamaño nativo que en miniatura.

Luma Rec. 709 sobre RGB sRGB (0–255). El anillo es el rectángulo de carretes dilatado 126 px en horizontal y 107 px en vertical, menos el interior. En ambas orientaciones, el reel es más oscuro que el anillo, incluso con los símbolos incluidos:

| Escena | Fondo sin UI H: reel / anillo | Composición H: reel / anillo | Fondo sin UI V: reel / anillo | Composición V: reel / anillo |
| --- | ---: | ---: | ---: | ---: |
| Base | 33,55 / 54,08 | 47,93 / 55,25 | 45,91 / 47,03 | 47,93 / 49,56 |
| Bonus | 32,49 / 46,39 | 47,93 / 51,45 | 41,41 / 48,02 | 47,93 / 50,70 |
| Bonus nivel 3 | 42,08 / 57,43 | 47,93 / 59,59 | 36,38 / 46,01 | 47,93 / 49,66 |

`ffprobe`: H.264 1280×720 `yuv420p` a 30 fps, 300 fotogramas (10 s), más una pista AAC estéreo. Base de 0 a 3 s; transición Hex Hour de 3,0 a 5,6 s (`hexhour.py`); pantano de 5,6 a 10 s. La transición: los dos Hexbooks del tablero tiemblan, el salón se oscurece y la cámara empuja; los libros salen de sus celdas y vuelan en arco al centro con estela; chocan a 4,2 s con un destello suave (no un blanco a pantalla completa), onda expansiva y sacudida breve; un anillo irregular de fuego verde abre el portal desde el punto de impacto y revela el pantano; caen chispas y páginas y la cámara vuelve a su encuadre. El audio usa la librería existente con los niveles de `art/audio/cues.json`: carga, riser, vuelo, impacto (pico medido a 4,20 s, alineado con el choque), destello, barrido, ambiente del pantano, fanfarria de llegada y música del bonus. Integrado −15,4 LUFS. El mayor cambio de luma media entre fotogramas es 11,82/255; el guardián de destellos cuenta 2 oscilaciones opuesta >10% por segundo como máximo. No sustituye una prueba fotosensible certificada.

## Límites del retoque

El repintado de esta entrega es por código: máscaras dibujadas como polígonos, clave de color, continuidad aproximada detrás de las siluetas, limpieza de alfa, reencuadre, viñeta, color y emisión. No sustituye un repintado artístico. Para un desplazamiento mayor, un artista debe reconstruir la mampostería y los fondos tras las librerías, así como las ramas y orillas ocultas. Las versiones entregadas son **1×** con Lanczos y un enfoque leve; no hubo un escalador IA disponible para esta entrega y no se incluyen maestros **2×** ni una fuente PSD por capas. No se simuló un maestro ampliando a 3840 px.
