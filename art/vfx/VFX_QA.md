# Croakmancer · Fase 7 · Control de calidad VFX

`QA_vfx.png` recoge una muestra de cada par de capas y cuatro fotogramas **decodificados del MP4** por efecto. Cada `*_preview.mp4` tiene la duración exacta del efecto, sin entrada, cola ni audio añadidos. Usa el tablero 6×5 de `art/citadel/symbols/board_mockup_6x5.png`, reducido de 1920×1080 a 1280×720.

| ID | Qué se ve en la previsualización | Fotogramas a 30 fps | Duración | Tamaño de cada atlas | Ancho sugerido a 1080p |
| --- | --- | ---: | ---: | ---: | ---: |
| X1 · Fireball | Núcleo naranja y oro que cruza la tercera fila; cuatro símbolos bajos se carbonizan y se deshacen en cenizas. | 36 | 1,20 s | 2048×2048 | 375 px |
| X2 · Transmute | Frente violeta con vetas y chispas que recorre los seis rodillos. Los símbolos bajos se estrechan de canto y muestran otra cara. | 24 | 0,80 s | 2048×1024 | 765 px |
| X3 · Dud | Anillo de humo continuo (torus) gris violáceo que se levanta de una celda izquierda, con brillo lila suave arriba a la izquierda y vetas internas que giran con el aro; se abre, se eleva, decae un poco y se deshace en jirones. | 18 | 0,60 s | 2048×1024 | 302 px |
| X4 · Stage Up | Carga violeta tenue, rayo azul ramificado en el cuarto rodillo y pulso esmeralda localizado. Sin pantalla blanca. | 60 | 2,00 s | 2048×2048 | 840 px |
| X5 · Royal Hoard | Corona de agua esmeralda, gotas balísticas y ondas sobre el cuenco de la derecha. | 15 | 0,50 s | 1024×1024 | 260 px |
| X6 · Tumble | Estallido dorado en cuatro celdas; se retiran los símbolos premiados y caen sustitutos de muestra. | 9 | 0,30 s | 1024×1024 | 215 px |

## Entrega e integración

- Un par PNG RGBA por efecto: `*_flipbook.png` (color, mezcla normal) y `*_glow_add.png` (emisión aditiva). Celdas cuadradas de 256×256; los JSON enumeran sus rectángulos en orden horizontal por filas, pivote desde la esquina superior izquierda, escala sugerida y evento. Son secuencias de una sola ejecución; inicio, fin y celdas sin usar son transparentes.
- Las dos capas comparten el rectángulo y el pivote. Texturas de alfa recto: para el brillo, `SRC_ALPHA, ONE` (si el cargador ya premultiplica, `ONE, ONE`; no multiplicar dos veces). Muestrear con filtro lineal sin mipmaps de atlas. El margen transparente y los dos píxeles de extensión cromática evitan sangrado y bordes negros al filtrar.
- `particles/`: `sparks`, `embers`, `droplets` y `stars`, cada uno en base y brillo RGBA de 64×64. El brillo por separado permite desactivarlo o escalarlo sin modificar el sprite.
- El ruido multicapa y su advección, los trazos, las ramas fractales, las gotas y los destellos son procedurales, con semillas fijas; ni los iconos W1 ni las capas de brillo de símbolos están incorporados a los atlas. El tablero sí se usa en los MP4 y en la hoja QA. El código de previsualización simula las transformaciones de celdas sobre una imagen plana y no determina resultados de juego.

## Control de calidad

- `ffprobe` comprobó los seis MP4: H.264, `yuv420p`, 1280×720, 30 fps y el número de fotogramas y la duración de la tabla. La comprobación de PNG valida dimensiones, alfa, márgenes, celdas sin uso, extremos transparentes y canales de emisión sin contorno negro.
- La revisión de la hoja y los recortes decodificados motivó suavizar la carga del rayo, reducir el blanco en el fuego y en el impacto, dar más relieve y lectura al humo y separar gotas de la corona. Se usó grano sub-LSB al cuantizar el alfa para reducir bandas. No se apreciaron franjas negras ni bandas marcadas en las muestras finales revisadas.
- X4: en el MP4 decodificado, la prueba de regresión detectó un solo tramo luminoso a partir del fotograma 12. En el máximo, el 7,52 % de la imagen subió al menos 32 unidades de luma (escala 0–255) frente al primer fotograma. La carga no supera el umbral de detección del 0,5 % del área. Es una prueba local de regresión, no una certificación clínica ni de accesibilidad.

## Reproducir

Desde la raíz del repositorio, con Python, NumPy, Pillow y FFmpeg/FFprobe:

```bash
python -B art/vfx/build_vfx.py
python -B art/vfx/build_vfx.py --verify-only
```

Si los ejecutables no están en `PATH`, añadir `--ffmpeg-bin RUTA_AL_DIRECTORIO_BIN`. El build lee el tablero una vez y escribe los atlas, JSON, partículas, MP4 y hoja QA. Los fotogramas de inspección de `_frames/` son regenerables e ignorados por Git.

## Segunda pasada (revisión de calidad)

X2, X3 y X5 se rehicieron para una lectura pintada a mano premium; X1, X4 y X6 no cambiaron (ya aprobados) y sus atlas, MP4 y JSON quedaron bit a bit idénticos a la primera entrega.

- **X2 Transmute:** la fina línea tipo rayo se sustituyó por una lámina ancha y suave (vela violeta de 30 a 46 px) con desintegración de borde guiada por ruido, un filo delantero blanco violáceo pintado con trazo duro, cuatro estelas traseras con fragmentación propia y las mismas chispas sin runas. Conserva el aplastamiento tipo volteo de carta en las celdas que cruza (0,80 s, sin cambios de temporización).
- **X3 Dud (aro de humo):** el disco torus difuso se sustituyó por un anillo de lóbulos pintados (9 exteriores, giro horario; un atisbo tenue de rizo interior, giro antihorario) con sombreado de falsa esfera por lóbulo (luz clave superior izquierda), núcleo oscuro visible a través del agujero y desintegración por ruido en el último tercio. Se añadió un leve hundimiento antes de ascender, para la lectura cómica de "fallo".
- **X5 Royal Hoard (salpicadura):** se añadieron una capa inferior suave para dar volumen, un realce de cresta pintado y nítido, espuma blanca rota por ruido en la cresta y niebla fina de rociado iluminada en verde, sobre la corona, gotas y onda de anillo ya existentes.

Verificación repetida: `ffprobe` confirma 24/18/15 fotogramas a 30 fps (0,80 s, 0,60 s, 0,50 s) sin cambios; `build_vfx.py --verify-only` pasó (alfa, márgenes, celdas sin uso, extremos transparentes, canal de brillo no recortado); `art/vfx` pesa 10,5 MB, muy por debajo de los 60 MB. Antes de sobrescribir los archivos comprometidos se archivó la versión previa en `art/_v2_rejected/vfx/`.

## Tercera pasada (X3, cuerpo volumétrico continuo)

El aro de lóbulos pintados de X3 se leía, a escala de tablero, como cuentas grises sueltas y no como humo. Se rehízo solo la función de pintura de X3; X1, X2, X4, X5 y X6 quedaron bit a bit idénticos (temporización, posición, eventos y JSON sin cambios).

- **Cuerpo continuo:** el anillo ya no se arma con lóbulos discretos; es un perfil radial gaussiano continuo alrededor de un centro, con variación de densidad por ruido angular sin costuras (muestreado sobre un círculo en espacio de ruido) en vez de bultos separados.
- **Sombreado de torus por píxel:** una normal de superficie aproximada (desplazamiento radial dentro del tubo más el abombamiento hacia la cámara) da una sola luz clave continua arriba a la izquierda y una sombra continua en el resto, reemplazando el sombreado por lóbulo.
- **Vetas internas:** ruido tangencial cuya fase avanza con el giro del aro pinta estrías internas que visiblemente rotan con el humo.
- **Agujero y núcleo:** el agujero queda claramente vacío salvo en los primeros fotogramas (el aro aún no se ha abierto, efecto de "bocanada"); un óvalo oscuro bajo el centro del agujero marca el envés más oscuro del núcleo.
- **Brillo lila y borde difuso:** un realce lila suave recorre el borde exterior solo en el cuadrante superior izquierdo; el borde exterior se deforma con ruido (nunca un círculo duro) y al final del tercio final una máscara de ruido de mayor escala fragmenta el cuerpo en jirones que se desvanecen.
- **Movimiento:** sin cambios de temporización (18 fotogramas, 0,60 s); conserva el hundimiento (caída triste) antes de subir, sale como bocanada desde la celda de la varita, sube mientras se expande y gira lentamente, decae un poco y al final se adelgaza y rompe en jirones que se apagan.

Verificación: `ffprobe` confirma 18 fotogramas a 30 fps (0,60 s) sin cambios en el MP4 de X3; una rejilla `select`+`tile` de 6 fotogramas y un recorte a 2× del fotograma de mayor tamaño del aro, revisados visualmente a escala de tablero, muestran un torus de humo continuo con agujero visible, núcleo más oscuro, brillo lila superior izquierdo y borde difuso, ya no cuentas separadas; `build_vfx.py --verify-only` pasó; `sha256sum` confirmó que los atlas, JSON y MP4 de X1, X2, X4, X5 y X6 no cambiaron ni un bit; `art/vfx` pesa cerca de 10,98 MB, muy por debajo de los 60 MB. La versión anterior de X3 (atlas, brillo, MP4, JSON) y la hoja `QA_vfx.png` previa se archivaron en `art/_v2_rejected/vfx/` con sufijo `_v2b` porque ya existía un archivo con el nombre base de la primera pasada.

## Pendiente de artista e integración

No hubo repintado manual ni validación dentro del juego. Para el acabado final, pintar a mano variaciones de las lenguas del fuego y de las crestas del agua, revisar la lectura del humo en el tablero móvil y probar el brillo sobre las variantes del pantano. En motor, usar los símbolos y celdas del evento (no los de la muestra), sincronizar varita, salto del sapo, contador, expansión de rodillos y sonido, y ajustar el modo de movimiento reducido para eliminar el destello. Validar la composición y la luminancia de la escena completa en móvil y escritorio, sobre todo si se superponen celebraciones.

## Maestros 2× nativos

X1 a X6 tienen atlas de color y emisión `*_2x.png`, con celdas de 512×512 en la misma rejilla, de hasta 4096×4096. Cada entrada `scale2x` incluye nombres de atlas, rectángulos, margen, tamaño y los mismos pivotes, órdenes, fotogramas y 30 fps. Las cuatro partículas y sus mapas de emisión se vuelven a dibujar a 128×128. El ruido y las trayectorias usan las mismas semillas y unidades relativas; la geometría se rasteriza de nuevo, sin ampliar los PNG 1×. Se decodificaron y comprobaron ambas densidades; los 12 atlas 1×, 8 mapas de partículas 1×, 6 MP4 y la hoja QA regenerados conservaron sus SHA-256. La comparación del fotograma 05 de X5 muestra la misma corona con bordes, espuma y gotas más definidos en 2×.
