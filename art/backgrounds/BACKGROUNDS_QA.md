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

**Maestros 2× nativos:** `build_backgrounds.py --ambient-only` genera AMB1 a AMB6 y los mapas de emisión de AMB2 y AMB3 como `*_2x.png`. AMB4 es de por sí una capa aditiva. Los bucles se evalúan de nuevo en coordenadas normalizadas y los trazos y desenfoques se rasterizan a la nueva densidad. La entrada `scale2x` de cada bucle conserva semilla, orden, 24 fotogramas y 12 fps. El mayor atlas mide 3072×2592. Los ocho PNG 1× regenerados conservaron su SHA-256. El recorte comparativo de AMB6 (fotograma 08) conserva posiciones y escala y separa mejor ojos y dedos de las siluetas.

`art/ambient/ambient.json`: cada bucle tiene 24 fotogramas a 12 fps (2 s), atlas de 4×6, orden por filas, semilla fija y modo de mezcla. AMB1: polvo; AMB2: luciérnagas con mapa de emisión; AMB3: llama con emisión; AMB4: haces aditivos; AMB5: niebla repetible en X; AMB6: siluetas de sapos con trayectorias cíclicas y entradas y salidas graduales. Se comprobó la identidad del fotograma de fase 0 con el de fase 1 y que los 24 fotogramas de cada ciclo fueran distintos.

El tablero usa el PNG real `board_mockup_grid.png` sin escalar los símbolos, en `[576,258,768,640]` horizontal y `[156,655,768,640]` vertical (x, y, ancho, alto). Se compuso con el SVG original de `buildGate('a',5)`, renderizado en Edge sobre fondo transparente, y la figura `board-throne_1.webp`. No se reutilizó la captura de la sala anterior ni se renderizó la interfaz completa: no hay HUD, títulos ni textos; el nivel 3 sigue siendo una maqueta comparativa de 6×5, no la UI final de 6×7. El sustrato de las celdas se graduó sin oscurecer los brillos principales de los símbolos. Solo para `parallax_preview.mp4` (nunca para los `compose_*.png` fijos) se usa en su lugar `board_grid_hexhour.png`, la misma maqueta con dos Hexbooks más pegados en las celdas (0,1) y (1,3); ver la sección de maestros 2× y Hex Hour más abajo.

## Verificación

Se abrieron y decodificaron los 60 PNG, con comprobación de dimensiones, modo RGBA y alfa no vacío. No se detectaron píxeles de magenta intenso con alfa visible en BG1 (ya no aplica ninguna clave de magenta: la nueva toma no la lleva). Se revisaron las composiciones y seis fotogramas decodificados a 1,50; 3,40; 3,95; 4,25; 4,60 y 7,50 s. Revisión visual específica de la sala base: un único punto de fuga, la mesa, los candeleros, las estanterías y los paños apoyados en el suelo o la pared, nada flotando; la mesa se lee bajo el tablero y los ventanales por encima del arco en ambas orientaciones. La luna del bonus se lee por encima del portal sin competir con los símbolos. En la imagen fija de nivel 3 siguen siendo un detalle ambiental, más legible a tamaño nativo que en miniatura.

Luma Rec. 709 sobre RGB sRGB (0–255). El anillo es el rectángulo de carretes dilatado 126 px en horizontal y 107 px en vertical, menos el interior. En ambas orientaciones, el reel es más oscuro que el anillo, incluso con los símbolos incluidos:

| Escena | Fondo sin UI H: reel / anillo | Composición H: reel / anillo | Fondo sin UI V: reel / anillo | Composición V: reel / anillo |
| --- | ---: | ---: | ---: | ---: |
| Base | 47,79 / 47,65* | 47,93 / 48,52 | 36,82 / 50,34 | 47,93 / 53,08 |
| Bonus | 32,49 / 46,39 | 47,93 / 51,45 | 41,41 / 48,02 | 47,93 / 50,70 |
| Bonus nivel 3 | 42,08 / 57,43 | 47,93 / 59,59 | 36,38 / 46,01 | 47,93 / 49,66 |

\* El fondo horizontal sin UI por sí solo queda prácticamente empatado (la zona del vitral entra de lleno en el rectángulo de carretes); la aserción solo exige la composición con el tablero, que sí separa reel de anillo con margen (0,59). Reducir más el brillo del vitral habría apagado el elemento que debía leerse mejor que antes.

`ffprobe`: H.264 1280×720 `yuv420p` a 30 fps, 300 fotogramas (10 s), más una pista AAC estéreo. Base de 0 a 3 s; transición Hex Hour de 3,0 a 5,6 s (`hexhour.py`); pantano de 5,6 a 10 s. La transición ahora mueve **cuatro** Hexbooks (el diseño dispara Hex Hour en el cuarto Hexbook, no en el segundo): los cuatro Hexbooks del tablero tiemblan, el salón se oscurece y la cámara empuja; los libros salen de sus cuatro celdas y vuelan en arco al mismo punto central con estela, cada uno con un pequeño desvío lateral propio para no superponerse pixel a pixel durante el vuelo; chocan los cuatro a la vez a 4,2 s con un destello suave (no un blanco a pantalla completa), onda expansiva y sacudida breve; un anillo irregular de fuego verde abre el portal desde el punto de impacto y revela el pantano; caen chispas y páginas y la cámara vuelve a su encuadre. El cuadrículo de cuatro Hexbooks (`board_grid_hexhour.png`, ver la nueva sección abajo) solo se usa en este vídeo; los `compose_*.png` fijos siguen con el cuadrículo de dos Hexbooks de `board_mockup_grid.png`. El audio usa la librería existente con los niveles de `art/audio/cues.json`: carga, riser, vuelo, impacto (pico medido en el render final a 4,2376 s, 37,6 ms después del fotograma de choque a 4,20 s, dentro del ataque del golpe), destello, barrido, ambiente del pantano, fanfarria de llegada y música del bonus. Integrado −15,4 LUFS. El mayor cambio de luma media entre fotogramas es 11,57/255; el guardián de destellos cuenta 1 oscilación opuesta >10% por segundo como máximo. No sustituye una prueba fotosensible certificada.

## Límites del retoque

El repintado de esta entrega es por código: máscaras dibujadas como polígonos, continuidad aproximada detrás de las siluetas, limpieza de alfa, reencuadre, viñeta, color y emisión. No sustituye un repintado artístico. Para un desplazamiento mayor, un artista debe reconstruir la mampostería y los fondos tras las librerías y la mesa, así como las ramas y orillas ocultas del pantano. Las versiones **1×** siguen igual (Lanczos y un enfoque leve); ver la sección siguiente para los maestros **2×** con escalador IA y las fuentes PSD por capas, ahora sí entregados.

## Maestros 2× y fuente PSD por capas (esta revisión)

Camino elegido: escalar con IA **Real-ESRGAN** (`realesrgan-x4plus`, ×4, GPU GT 1030, mosaico 128) las 12 tomas crudas de `art/_raw/v6/` que alimentan `build_backgrounds.py` (las dos del salón coherente, las dos del plato del pantano, las dos del cielo/luna, las dos de la tormenta roja, la de los nenúfares, la de los juncos y las dos de G3), cacheadas en `art/_raw/v6/_upscaled/` (regenerable, con `.gitignore` propio, no se versiona). Sobre esas tomas de mayor resolución se repite exactamente el mismo recorte por capas (`decompose_hall`, `decompose`, `moon_sky`, `cutout`) con `art/backgrounds/build_2x.py`, ajustando a maestros de 3840×2160 / 2160×3840 en vez de 1920×1080 / 1080×1920. Las máscaras, el tono y las luces locales ya usan coordenadas 0–1 (independientes de resolución); solo los radios de difuminado en píxeles absolutos (`mask()`, `pull_fill()`, el escalador IA aplicado ×4) y los dos factores de nitidez/resplandor en espacio de lienzo final (×2, el factor del maestro) se reescalan explícitamente; `moon_sky` reescala además sus anclas en espacio de toma cruda. No se tocó `build_backgrounds.py` salvo dos cambios no relacionados con el aspecto 1× (un parámetro de cuadrícula opcional en `board()` para el vídeo de cuatro Hexbooks, y el filtro de nombres `_2x`/`board_grid_hexhour.png` en `verify()`); el aspecto 1× se verificó sin cambios tras la reconstrucción completa.

Entregado: 46 PNG `_2x.png` junto a cada PNG 1× (`BG1a_2x.png`, `BG1a_glow_2x.png`, … para las cinco capas y su `_glow` de BG1a-e y BG2a-e/BG2-red, más `G3_loading_2x.png` y sus variantes de orientación/emisión en `art/branding/`), y 8 PSD por capas en `art/backgrounds/psd/` (`BG1_base_L.psd`, `BG1_base_P.psd`, `BG2_bonus_L.psd`, `BG2_bonus_P.psd`, `BG2_bonus_stage3_L.psd`, `BG2_bonus_stage3_P.psd`) y `art/branding/psd/` (`G3_loading.psd`, `G3_loading_portrait.psd`), cada uno con una capa por plano de profundidad en modo normal y una capa `_glow` en **linear dodge (add)** encima, comprimidas en ZIP (psd-tools 1.27), reabiertas y recompuestas para verificar tamaño y modos de fusión.

Verificación: los 46 PNG se decodificaron con `Image.load()`, tamaño exacto 3840×2160/2160×3840, modo RGBA y alfa no vacío; comprobación de halo en los bordes de alfa de `BG1e` (candeleros), `BG1c` (paño) y `BG2d`/`BG2e` (nenúfares/juncos) sobre una base oscura y una clara, sin franja de color visible, el difuminado es el mismo recorte suave por diseño, no un artefacto. Comprobación de costuras de mosaico: energía de borde en los límites de mosaico de 512 px (128 px de entrada ×4) del escalador comparada con puntos aleatorios fuera de esos límites, sin pico sistemático. Hoja comparativa a recorte 100% (`art/backgrounds/_qa_2x/_qa_compare_*.png`) de Lanczos 1×→2× contra el maestro Real-ESRGAN 2× sobre el mismo recorte de píxeles: la vidriera de BG1a y el paño de BG1c muestran trazo y tallado claramente más nítidos en la versión IA. Los 8 PSD se reabrieron y compusieron con psd-tools; capas y modos de fusión correctos. Tamaño añadido al repositorio: 115 MB en PNG. Los PSD (422 MB) no se versionan para no agotar la cuota de Git LFS: se regeneran con `python art/backgrounds/build_2x.py` a partir de las tomas escaladas, igual que la caché de 195 MB en `art/_raw/v6/_upscaled/`.
