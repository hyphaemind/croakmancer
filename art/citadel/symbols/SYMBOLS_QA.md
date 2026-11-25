# Croakmancer: símbolos sin marco, build y QA

## Reconstrucción

Desde la raíz del repo:

```sh
C:/Users/Garza/hyphaemind/.venv-art/Scripts/python.exe -B art/citadel/symbols/finish_symbols.py
```

Requiere Pillow, NumPy, psd-tools 1.27, `ffmpeg` y `ffprobe`. Se pueden fijar los ejecutables con `FFMPEG` y `FFPROBE`. La opción `--stills-only` actualiza las imágenes fijas, pero no las secuencias ni el informe de métricas. No se llama a generadores ni se modifica el arte de entrada. `frames/` se entrega localmente y es regenerable; `.gitignore` evita que se añadan por accidente centenares de PNG.

## Arte entregado

- **L1 a L5, S y T:** maestro RGBA de 1024² y reducciones Lanczos premultiplicadas de 256² y 128². El recorte quita el fondo azul marino conectado al borde, el reflejo de suelo de los frascos y las velas del libro y la tableta. En T se abre además el hueco encerrado entre los brazos, la frente y el cartel. Se conserva la madera original, sin texto ni multiplicador horneado.
- **Retoque por código, no por un artista:** saturación +10 %, contraste +6 %, máscara de enfoque, color local por familia y clonado de cuero/piedra para reconstruir la zona afectada por la cera. El pergamino se giró para leer casi horizontal. El brillo que venía pintado dentro de cada objeto se conserva como parte de su material; la emisión reforzada se entrega aparte, no incluye suelo ni velas.
- **PSD editables:** `<ID>_<nombre>.psd` de 1024×1024 para L1 a L5, S y T. De abajo arriba: corona de S (solo en S), recorte, contraluz de S recortado a la silueta o luz interior de L5 (solo para `win`), y emisión en Sobreexposición lineal (Añadir). La emisión y la luz de `win` se guardan ocultas porque no integran el PNG fijo. La recomposición desde las capas reabiertas dio un error máximo de 1/255 en RGB y 0 en alfa frente al maestro. Los PNG fijos 1× y los demás PNG de símbolos regenerados conservaron su SHA-256.
- **Emisión:** `<ID>_glow_add_256.png`, registrado al mismo origen que el sprite. RGB con alfa recto. Mezclar `SRC_ALPHA, ONE` para RGB y `ZERO, ONE` para alfa; si el cargador ya premultiplica, usar `ONE, ONE` para RGB. No recortar por separado los sprites y los mapas de emisión sin guardar los offsets.
- **Win:** siete secuencias de 40 PNG RGBA a 30 fps (1,333 s). Los bajos anticipan en 4 fotogramas, crecen a 1,15 con sobrepaso, brillan y se asientan. Las partículas quedan detrás. L5 ilumina el signo y las grietas. S articula la tapa cerca de 10°, muerde, congela tres cuadros en el golpe y emite llamas y onda violeta. T salta y alza el cartel con los brazos, sin pintar texto. La emisión sigue una envolvente por animación, sin estrobo.
- **Land:** L1 y S, 12 PNG RGBA a 60 fps (0,200 s). Impacto al 70 % de la altura, rebote y regreso exacto a la pose base. L1 compensa el ancho para preservar área; S reparte la compensación entre ancho y profundidad implícita para no cortar el libro. Los 18 clips GIF/MP4 son de 512² sobre el mismo mate oscuro que el QA de H1. El GIF redondea los tiempos a centésimas; usar la secuencia PNG para tiempo exacto.
- **Tablero:** composición de 1920×1080 sobre `base_A.png`, sin cambios píxel a píxel fuera de la cuadrícula. Se reconstruyó el mate de las celdas oculto por los antiguos símbolos y se conservaron sus bordes. No se cambió el tablero HTML. El recorte nativo mide 768×640. Hay 30 celdas, 2 S, 1 T, todos los premiums en sus marcos originales y ninguna línea de premio señalada. `symbols_lineup_128.png` reúne los 12 símbolos sin ampliarlos.

## Evidencia y revisión humana

`QA_metrics.json` registra 304 fotogramas y 34 PNG de entrega/revisión. El build abre todos los PNG, valida modo y medidas y exige esquinas transparentes en las capas y secuencias, y opacidad completa en las láminas. Las regiones de control del suelo, las velas y el hueco de T tienen alfa máximo 0. En el borde se mide la distancia euclídea RGB al azul estimado de cada fuente (alfa entre 32 y 224); el JSON incluye media, percentil 5 y fracción de muestras a distancia ≤20. Las medias a 128 px, en orden L1–L5, S, T, son **121,33 / 129,36 / 114,81 / 145,24 / 108,22 / 102,89 / 170,71**; ninguna muestra a 128 px queda a distancia ≤20. Es una comprobación de halo, no un criterio de color para el material. El lado alfa largo de S supera en aproximadamente un 7 % la media de los bajos. `ffprobe` contó los cuadros decodificados de los 18 clips; se decodificó además una muestra de cada uno. Se revisaron las láminas `QA_win_lows.png`, `QA_win_specials.png` y `QA_land.png`, la alineación y la cuadrícula nativa.

## Revisión de fase 4: jerarquía del Hexbook

`finish_symbols.py --scatter-only` conserva el libro y los demás símbolos. S recibe un contraluz violeta con rebote turquesa, una corona radiante inclinada detrás del recorte y un mapa de emisión más amplio. La corona respeta la celda y queda detrás de la tapa durante la mordida. En `land` el libro rebota por separado y la pose final coincide exactamente con el maestro. Se regeneraron los PNG de 1024, 256 y 128 px, el mapa aditivo, los cuatro clips de S y las tres láminas de tablero/alineación. La comparación píxel a píxel de la cuadrícula muestra cambios únicamente en las dos celdas S. Los originales están en `art/_v2_rejected/`.

Contraste medido a 128×128 sobre el mismo mate RGB (12, 20, 27): diferencia de medias respecto a la celda vacía. Y′ Rec. 709 y croma RGB (máx. − mín.) en escala 0–255; saturación HSV en escala 0–1. Un color puede tener saturación HSV alta y aportar poco contraste cromático si también es oscuro. `QA_metrics.json` guarda las medias y los deltas completos.

| Símbolo | ΔY′ | ΔSat. HSV | ΔCroma |
| --- | ---: | ---: | ---: |
| H1 | 46,01 | −0,032 | 25,77 |
| H2 | 49,47 | −0,001 | 37,29 |
| H3 | 38,34 | −0,185 | 2,49 |
| H4 | 41,80 | −0,084 | 20,75 |
| H5 | 42,33 | −0,155 | 10,00 |
| L1 | 13,32 | +0,023 | 20,67 |
| L2 | 15,63 | +0,030 | 21,99 |
| L3 | 31,55 | +0,029 | 24,32 |
| L4 | 23,21 | −0,026 | 10,07 |
| L5 | 41,94 | −0,048 | 22,66 |
| **S** | **50,45** | −0,031 | **41,46** |
| T | 21,36 | +0,030 | 18,91 |

S queda primero en luma y croma, no en saturación HSV media. En la revisión visual de la miniatura y del tablero, la corona lleva la vista al libro sin esconder los dientes ni el broche. Se verificaron con `ffprobe` 40 fotogramas a 30 fps en `win` y 12 a 60 fps en `land`, en GIF y MP4. La distancia media al azul en el borde de S a 128 px pasa de 102,89 a 215,31; el borde incluye ahora la corona intencional.

Para la versión de un artista: repintar el cuero y la piedra en las zonas clonadas; suavizar los bordes más finos del cristal y del hueco del cartel; dibujar un interior completo del Hexbook, dientes inferiores y contornos del lomo al abrir; separar manos, brazos y cartel en capas para controlar las articulaciones. Verificar que el multiplicador quepa y sea legible sobre la madera en el motor. No hay prueba en juego, de atlas ni certificación fotosensible; el JSON registra luma para revisión, no certifica destellos.
