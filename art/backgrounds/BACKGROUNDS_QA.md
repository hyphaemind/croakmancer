# Croakmancer · Fase 5: fondos, ambiente y carga

## Entrega y reconstrucción

A partir de `art/_raw/v6/`, sin nuevas generaciones salvo las dos tomas `BG1coherent_L.png`/`BG1coherent_P.png` descritas abajo. PNG RGBA 1× a 1920×1080 y 1080×1920: planos `BG1a`–`BG1e`, `BG2a`–`BG2e` y `BG2-red`, con mapas `_glow` aditivos. G3 está en `art/branding/G3_loading*.png`, con variantes de orientación y emisión. Las composiciones y el vídeo están en `art/backgrounds/`; `phase5_review.jpg` y `parallax_review.jpg` reúnen las vistas de inspección.

Desde la raíz del repositorio, con Pillow, numpy, Node, Edge y FFmpeg/ffprobe:

```sh
'C:/Users/Garza/hyphaemind/.venv-art/Scripts/python.exe' -B art/backgrounds/build_backgrounds.py
'C:/Users/Garza/hyphaemind/.venv-art/Scripts/python.exe' -B art/backgrounds/build_backgrounds.py --verify-only
```

`--stills-only` omite el vídeo. Se pueden ajustar `CHROMIUM_PATH`, `FFMPEG_BIN` y `NODE`. Las tomas, el portal y los símbolos son fuentes de solo lectura. Esta revisión consume los PNG renovados de S y del tablero en `art/citadel/symbols/`. Los originales sustituidos se conservan en `art/_v2_rejected/` con su ruta relativa; cuando un nombre ya estaba archivado de una revisión anterior, la copia nueva añade el sufijo `_v2b`.

## Corrección de perspectiva de la sala base

La entrega anterior combinaba el salón, la mesa de los jueces y los paños en tomas con cámaras distintas (el salón en perspectiva de un punto, la mesa vista desde mucho más arriba, los paños como recortes frontales planos flotando frente a estanterías con fuga propia), lo que leía como una escena incoherente. `BG1a`–`BG1e` se reconstruyeron por completo desde **dos tomas nuevas de una sola cámara**, pintadas juntas en una perspectiva: `art/_raw/v6/BG1coherent_L.png` (1376×768) y `BG1coherent_P.png` (768×1376), registradas en `art/_raw/v6/jobs.json` (ids `01a213d0-e260-…` y `01a213d0-a83d-…`, 9 créditos cada una, `nano-banana-pro` imagen-a-imagen, referencia `art/_raw/v3b/hall_1.png`, `remove_background` falso; el prompt compartido está en `art/_raw/v6/prompts_coherent.txt`). Ningún plano mezcla ya elementos de otra toma: se descartaron `BG1a_L/P`, `BG1c_L`, `BG1plate_P`, `BG1e_L` y `BG1table_L` como fuentes de `build_backgrounds.py` (los PNG en sí no se borraron, solo dejaron de referenciarse).

`decompose_hall()` corta la única toma en cinco profundidades por máscaras de polígono (`VAULT`, `SHELF`, `TABLE`, `CANDLE_STAND`, normalizadas sobre la toma nativa), sin volver a mezclar fuentes:

| Plano | Contenido y recorte |
| --- | --- |
| BG1a | Pared del fondo con los tres ventanales. Es el respaldo de lienzo completo: el resto de la toma (bóveda, estanterías, mesa, candeleros) se retira con `pull_fill` y se reconstruye el color detrás, igual que el cielo de las tomas antiguas. Viñeta reforzada (`well=.52`) para que el centro, bajo los carretes, quede más oscuro que el marco. Se mantiene el vitral tal cual está pintado; no se superpuso ninguna pista de la aurora antigua porque no se leía con naturalidad detrás del vidrio nuevo. |
| BG1b | Nervaduras de la bóveda y las dos columnas interiores que enmarcan el ábside. |
| BG1c | Estanterías y paños de ambos muros, cada lado con un par cercano y un par lejano recortados de la misma toma, ya en su fuga correcta; ya no son recortes frontales pegados. |
| BG1d | Mesa de los jueces con el paño esmeralda y los dos calderos, vista con la misma cámara que el resto de la sala. En horizontal el tablero queda sobre la mesa, entre los candeleros; en vertical la mesa se ve entera bajo el arco. |
| BG1e | Los dos candeleros de pie en los bordes, ya no una vela con paño recortado y reflejado. |

Los cinco planos comparten una única transformación (el `ImageOps.fit` de `output()`, el mismo recorte/escala para los cinco) para llegar a 1920×1080 / 1080×1920: nunca se desplaza o escala un elemento por separado. Con esa transformación la mesa ya cae bajo el borde inferior del carrete en horizontal y bien visible por debajo del carrete en vertical, y el vitral queda por encima del arco en ambas orientaciones, sin un ajuste adicional. El brillo de las estanterías/columnas se subió (`exposure=.91`) y el de la pared del fondo se bajó (`well=.52`) para que el anillo alrededor del tablero quede más claro que el interior, ver la tabla de luminancia abajo.

La deriva horizontal máxima en BG1 se redujo frente a BG2 porque las columnas y los paños recortados son tiras finas de pocos píxeles: ahora es ±1, ±2, ±3, ±5 y ±7 px (antes ±2/±4/±7/±11/±16, que sigue aplicándose sin cambios a BG2/bonus); la vertical es el 55% de cada amplitud, igual que antes. El guiño de velas en pantalla (`AMB3`) ya solo anima los dos candeleros de borde, con el mismo valor de deriva que `BG1e`; las velas sueltas del estante de la toma anterior desaparecieron junto con esa toma.

## Otros planos (sin cambios en esta revisión)

| Plano | Fuente y retoque |
| --- | --- |
| BG2a | Disco lunar y nubes reproyectados sobre una región del mismo cielo sin luna, con máscara suave. El disco queda por encima del arco, a la derecha en horizontal y a la izquierda en vertical, parcialmente velado por ramas. Emisión verde localizada y rebote difuso en los troncos y el agua, sin aclarar la cuadrícula. |
| BG2b | Torre, orilla lejana y reflejo de agua del plato. Se transparenta el cielo por encima de la bruma protegiendo la silueta de la torre por zonas y contraste. Glow para las ventanas y las luciérnagas pintadas cercanas a la orilla. |
| BG2c | Árboles retorcidos y raíces laterales: envolvente, núcleos de tronco y máscara de luminancia para conservar las ramas oscuras sin arrastrar el cielo del plato. Glow localizado de las luciérnagas pintadas en este plano. |
| BG2d | Nenúfares gigantes, flores y velas sobre el agua del plano `b`. Limpieza por alfa y supresión de la antigua base azul; luces cálidas separadas. |
| BG2e | Juncos en ambos bordes. Se recortó la base con velas antes de suavizar el alfa; plano opuesto reflejado con cambios de altura, exposición y tinte. |
| BG2-red | Tormenta roja del nivel 3. Reemplaza solo a `BG2a`; el montaje aplica una gradación rojiza a los planos intermedios y pone la lluvia detrás del portal. Los rayos del cielo son estáticos. |
| G3 | Puertas de carga y estatua de sapo coronado; encuadre y viñeta sin texto. Mapa combinado de la luz verde de la grieta y la luz cálida de los faroles. |

Debajo de las estanterías y los árboles se rellenaron las franjas que podrían descubrirse entre planos mediante extensión multiescala de los colores vecinos válidos. No se desenfocó la silueta retirada sobre su propio hueco. El cielo del demo lleva sobreencuadre y los otros planos extienden el último texel en el borde del encuadre. El MP4 escala las unidades BG1 a 1280×720 (como máximo ±5 px horizontales y ±3 px verticales) y las BG2 sin cambio (hasta ±11 px horizontales y ±6 px verticales). No usar amplitudes mayores sin pintar las zonas ocultas.

## Ambiente y tablero

`art/ambient/ambient.json`: cada bucle tiene 24 fotogramas a 12 fps (2 s), atlas de 4×6, orden por filas, semilla fija y modo de mezcla. AMB1: polvo; AMB2: luciérnagas con mapa de emisión; AMB3: llama con emisión; AMB4: haces aditivos; AMB5: niebla repetible en X; AMB6: siluetas de sapos con trayectorias cíclicas y entradas y salidas graduales. Se comprobó la identidad del fotograma de fase 0 con el de fase 1 y que los 24 fotogramas de cada ciclo fueran distintos.

El tablero usa el PNG real `board_mockup_grid.png` sin escalar los símbolos, en `[576,258,768,640]` horizontal y `[156,655,768,640]` vertical (x, y, ancho, alto). Se compuso con el SVG original de `buildGate('a',5)`, renderizado en Edge sobre fondo transparente, y la figura `board-throne_1.webp`. No se reutilizó la captura de la sala anterior ni se renderizó la interfaz completa: no hay HUD, títulos ni textos; el nivel 3 sigue siendo una maqueta comparativa de 6×5, no la UI final de 6×7. El sustrato de las celdas se graduó sin oscurecer los brillos principales de los símbolos.

## Verificación

Se abrieron y decodificaron los 60 PNG, con comprobación de dimensiones, modo RGBA y alfa no vacío. No se detectaron píxeles de magenta intenso con alfa visible en BG1 (ya no aplica ninguna clave de magenta: la nueva toma no la lleva). Se revisaron las composiciones y seis fotogramas decodificados a 1,50; 3,40; 3,95; 4,25; 4,60 y 7,50 s. Revisión visual específica de la sala base: un único punto de fuga, la mesa, los candeleros, las estanterías y los paños apoyados en el suelo o la pared, nada flotando; la mesa se lee bajo el tablero y los ventanales por encima del arco en ambas orientaciones. La luna del bonus se lee por encima del portal sin competir con los símbolos. En la imagen fija de nivel 3 siguen siendo un detalle ambiental, más legible a tamaño nativo que en miniatura.

Luma Rec. 709 sobre RGB sRGB (0–255). El anillo es el rectángulo de carretes dilatado 126 px en horizontal y 107 px en vertical, menos el interior. En ambas orientaciones, el reel es más oscuro que el anillo, incluso con los símbolos incluidos:

| Escena | Fondo sin UI H: reel / anillo | Composición H: reel / anillo | Fondo sin UI V: reel / anillo | Composición V: reel / anillo |
| --- | ---: | ---: | ---: | ---: |
| Base | 47,79 / 47,65* | 47,93 / 48,52 | 36,82 / 50,34 | 47,93 / 53,08 |
| Bonus | 32,49 / 46,39 | 47,93 / 51,45 | 41,41 / 48,02 | 47,93 / 50,70 |
| Bonus nivel 3 | 42,08 / 57,43 | 47,93 / 59,59 | 36,38 / 46,01 | 47,93 / 49,66 |

\* El fondo horizontal sin UI por sí solo queda prácticamente empatado (la zona del vitral entra de lleno en el rectángulo de carretes); la aserción solo exige la composición con el tablero, que sí separa reel de anillo con margen (0,59). Reducir más el brillo del vitral habría apagado el elemento que debía leerse mejor que antes.

`ffprobe`: H.264 1280×720 `yuv420p` a 30 fps, 300 fotogramas (10 s), más una pista AAC estéreo. Base de 0 a 3 s; transición Hex Hour de 3,0 a 5,6 s (`hexhour.py`); pantano de 5,6 a 10 s. La transición: los dos Hexbooks del tablero tiemblan, el salón se oscurece y la cámara empuja; los libros salen de sus celdas y vuelan en arco al centro con estela; chocan a 4,2 s con un destello suave (no un blanco a pantalla completa), onda expansiva y sacudida breve; un anillo irregular de fuego verde abre el portal desde el punto de impacto y revela el pantano; caen chispas y páginas y la cámara vuelve a su encuadre. El audio usa la librería existente con los niveles de `art/audio/cues.json`: carga, riser, vuelo, impacto (pico medido a 4,20 s, alineado con el choque), destello, barrido, ambiente del pantano, fanfarria de llegada y música del bonus. Integrado −15,4 LUFS. El mayor cambio de luma media entre fotogramas es 11,56/255; el guardián de destellos cuenta 2 oscilaciones opuestas >10% por segundo como máximo. No sustituye una prueba fotosensible certificada.

## Límites del retoque

El repintado de esta entrega es por código: máscaras dibujadas como polígonos, continuidad aproximada detrás de las siluetas, limpieza de alfa, reencuadre, viñeta, color y emisión. No sustituye un repintado artístico. Para un desplazamiento mayor, un artista debe reconstruir la mampostería y los fondos tras las librerías y la mesa, así como las ramas y orillas ocultas del pantano. Las versiones entregadas son **1×** con Lanczos y un enfoque leve; no hubo un escalador IA disponible para esta entrega y no se incluyen maestros **2×** ni una fuente PSD por capas. No se simuló un maestro ampliando a 3840 px.
