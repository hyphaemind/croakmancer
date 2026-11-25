# Croakmancer · Fase 7 · Control de calidad VFX

`QA_vfx.png` recoge una muestra de cada par de capas y cuatro fotogramas **decodificados del MP4** por efecto. Cada `*_preview.mp4` tiene la duración exacta del efecto, sin entrada, cola ni audio añadidos. Usa el tablero 6×5 de `art/citadel/symbols/board_mockup_6x5.png`, reducido de 1920×1080 a 1280×720.

| ID | Qué se ve en la previsualización | Fotogramas a 30 fps | Duración | Tamaño de cada atlas | Ancho sugerido a 1080p |
| --- | --- | ---: | ---: | ---: | ---: |
| X1 · Fireball | Núcleo naranja y oro que cruza la tercera fila; cuatro símbolos bajos se carbonizan y se deshacen en cenizas. | 36 | 1,20 s | 2048×2048 | 375 px |
| X2 · Transmute | Frente violeta con vetas y chispas que recorre los seis rodillos. Los símbolos bajos se estrechan de canto y muestran otra cara. | 24 | 0,80 s | 2048×1024 | 765 px |
| X3 · Dud | Aro gris violáceo que se levanta de una celda izquierda, se abre y se disipa. | 18 | 0,60 s | 2048×1024 | 302 px |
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

## Pendiente de artista e integración

No hubo repintado manual ni validación dentro del juego. Para el acabado final, pintar a mano variaciones de las lenguas del fuego y de las crestas del agua, revisar la lectura del humo en el tablero móvil y probar el brillo sobre las variantes del pantano. En motor, usar los símbolos y celdas del evento (no los de la muestra), sincronizar varita, salto del sapo, contador, expansión de rodillos y sonido, y ajustar el modo de movimiento reducido para eliminar el destello. Validar la composición y la luminancia de la escena completa en móvil y escritorio, sobre todo si se superponen celebraciones.
