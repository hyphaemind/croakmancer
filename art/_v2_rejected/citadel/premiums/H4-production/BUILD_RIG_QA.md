# H4 Mossbeard: build, rig y QA

Entrada aprobada de 1024 × 1024: `../H4_mossbeard.png`. SHA-256 `3ca69dab607e570268cdcd34a48e74356f12f5f3a8a644bbf780c9a5abc6ba1c`. Los insumos no se modifican. Desde esta carpeta:

```sh
C:/Users/Garza/hyphaemind/.venv-art/Scripts/python.exe -B ../production_common.py H4
```

Para regenerar los cuatro símbolos, la hoja conjunta y el vídeo de comparación, cambiar `H4` por `all`. Requiere Pillow, NumPy, psd-tools 1.27, Node con resvg (mismo montaje que `finish_premiums.py`) y FFmpeg/FFprobe en PATH o en `PREMIUM_FFMPEG_BIN`.

## Entrega e integración

- `H4_mossbeard_256.png`: PNG RGBA de runtime, reducción Lanczos del original. `H4_mossbeard_glow_add_256.png`: mismo lienzo, registro `(0,0)`; sumar `RGB × alfa` a RGB destino sin cambiar alfa destino. Usar `SRC_ALPHA, ONE` para RGB recto o `ONE, ONE` para RGB premultiplicado. No recortar las dos texturas sin conservar sus desplazamientos.
- `H4_mossbeard_rig_1024.psd`: `01_APPROVED_ART` tiene retrato con placa, recorte registrado y marco fijo; `02_RIG_TARGETS` y `03_FX_additive` están ocultos. El segundo grupo contiene poses de referencia, no animación embebida. Para mover una pieza rígida, ocultar su recorte registrado y activar la placa limpia completa y la pose de referencia; conservar el marco por encima de las poses y los efectos al importar. Los targets FX son Linear Dodge. Un target superpuesto de párpado debe conservar los ojos abiertos debajo.
- `H4_mossbeard_idle.{gif,mp4}` y `H4_mossbeard_max_win.{gif,mp4}`: 512 × 512 sobre mate oscuro. Idle en bucle; win una vez y vuelta a idle. Anticipación hasta el cuadro 6, máximo en 14–15, reasentamiento tras 23 y retorno a reposo antes del final. La barba es un recorte editable en reposo y una deformación continua de la pintura en la animación. El desplazamiento radial alrededor de `(487,641)` alcanza aproximadamente 17 % en el núcleo con caída suave; respeta ojos y boca. Los halos cálidos muestrean los píxeles de las ventanas, siguen la deformación y levantan esporas.

## QA y límites

- PSD reabierto y compuesto por psd-tools: máximo alfa 0/255 y RGB visible 1/255. Vista combinada sobre mate: máximo 1/255. `QA_registration.png`: original, PSD, runtime y runtime con glow, en ese orden.
- FFprobe: idle GIF/MP4 90/90 cuadros (3.000000/3.000000 s); win GIF/MP4 60/60 cuadros (2.000000/2.000000 s). Primer y último cuadro fuente idénticos al aprobado. Las hojas `QA_*.png` de animación se construyen con los clips decodificados; `QA_metrics.json` enumera los cuadros en orden de lectura e informa la diferencia de codificación.
- Separar mechones y pintar debajo de ellos si se necesita volumen independiente o movimiento fuera del rango del ronquido. No incluye atlas, rig Spine ni validación en Photoshop o en el juego.
