# H2 Ignatia: build, rig y QA

Entrada aprobada de 1024 × 1024: `../H2_ignatia.png`. SHA-256 `a2a6f64f7283dc97a199566bb1259320085b52036635389f2cd63f20f0d9f258`. Los insumos no se modifican. Desde esta carpeta:

```sh
C:/Users/Garza/hyphaemind/.venv-art/Scripts/python.exe -B ../production_common.py H2
```

Para regenerar los cuatro símbolos, la hoja conjunta y el vídeo de comparación, cambiar `H2` por `all`. Requiere Pillow, NumPy, psd-tools 1.27, Node con resvg (mismo montaje que `finish_premiums.py`) y FFmpeg/FFprobe en PATH o en `PREMIUM_FFMPEG_BIN`.

## Entrega e integración

- `H2_ignatia_256.png`: PNG RGBA de runtime, reducción Lanczos del original. `H2_ignatia_glow_add_256.png`: mismo lienzo, registro `(0,0)`; sumar `RGB × alfa` a RGB destino sin cambiar alfa destino. Usar `SRC_ALPHA, ONE` para RGB recto o `ONE, ONE` para RGB premultiplicado. No recortar las dos texturas sin conservar sus desplazamientos.
- `H2_ignatia_rig_1024.psd`: `01_APPROVED_ART` tiene retrato con placa, recorte registrado y marco fijo; `02_RIG_TARGETS` y `03_FX_additive` están ocultos. El segundo grupo contiene poses de referencia, no animación embebida. Para mover una pieza rígida, ocultar su recorte registrado y activar la placa limpia completa y la pose de referencia; conservar el marco por encima de las poses y los efectos al importar. Los targets FX son Linear Dodge. Un target superpuesto de párpado debe conservar los ojos abiertos debajo.
- `H2_ignatia_idle.{gif,mp4}` y `H2_ignatia_max_win.{gif,mp4}`: 512 × 512 sobre mate oscuro. Idle en bucle; win una vez y vuelta a idle. El cubo y ambas manos que lo agarran son un recorte conjunto, con las mangas desplazadas para seguir las muñecas. Pivote `(343,566)`: cinco cuadros de bajada, subida de ~87 px por curva Back y pausa en los cuadros 14 y 15. Las lenguas sintéticas triplican su longitud nominal por encima del marco; el penacho pintado original no se escala tres veces. Vapor durante unos 0,6 s por el tercio superior, brasas y rebote cálido sobre mejilla y mentón.

## QA y límites

- PSD reabierto y compuesto por psd-tools: máximo alfa 0/255 y RGB visible 1/255. Vista combinada sobre mate: máximo 1/255. `QA_registration.png`: original, PSD, runtime y runtime con glow, en ese orden.
- FFprobe: idle GIF/MP4 90/90 cuadros (3.000000/3.000000 s); win GIF/MP4 60/60 cuadros (2.000000/2.000000 s). Primer y último cuadro fuente idénticos al aprobado. Las hojas `QA_*.png` de animación se construyen con los clips decodificados; `QA_metrics.json` enumera los cuadros en orden de lectura e informa la diferencia de codificación.
- Repintar muñecas, las mangas y el fondo anteriormente tapados por el cubo para ampliar el rango de movimiento. No incluye atlas, rig Spine ni validación en Photoshop o en el juego.
