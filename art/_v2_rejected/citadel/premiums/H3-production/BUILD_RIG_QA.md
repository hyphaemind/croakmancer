# H3 Grimsby: build, rig y QA

Entrada aprobada de 1024 × 1024: `../H3_grimsby.png`. SHA-256 `7cbcf41db9d563caf8bcc52710e05c5779e1eaf191e0c39e3f37dfcf7d2878b4`. Los insumos no se modifican. Desde esta carpeta:

```sh
C:/Users/Garza/hyphaemind/.venv-art/Scripts/python.exe -B ../production_common.py H3
```

Para regenerar los cuatro símbolos, la hoja conjunta y el vídeo de comparación, cambiar `H3` por `all`. Requiere Pillow, NumPy, psd-tools 1.27, Node con resvg (mismo montaje que `finish_premiums.py`) y FFmpeg/FFprobe en PATH o en `PREMIUM_FFMPEG_BIN`.

## Entrega e integración

- `H3_grimsby_256.png`: PNG RGBA de runtime, reducción Lanczos del original. `H3_grimsby_glow_add_256.png`: mismo lienzo, registro `(0,0)`; sumar `RGB × alfa` a RGB destino sin cambiar alfa destino. Usar `SRC_ALPHA, ONE` para RGB recto o `ONE, ONE` para RGB premultiplicado. No recortar las dos texturas sin conservar sus desplazamientos.
- `H3_grimsby_rig_1024.psd`: `01_APPROVED_ART` tiene retrato con placa, recorte registrado y marco fijo; `02_RIG_TARGETS` y `03_FX_additive` están ocultos. El segundo grupo contiene poses de referencia, no animación embebida. Para mover una pieza rígida, ocultar su recorte registrado y activar la placa limpia completa y la pose de referencia; conservar el marco por encima de las poses y los efectos al importar. Los targets FX son Linear Dodge. Un target superpuesto de párpado debe conservar los ojos abiertos debajo.
- `H3_grimsby_idle.{gif,mp4}` y `H3_grimsby_max_win.{gif,mp4}`: 512 × 512 sobre mate oscuro. Idle en bucle; win una vez y vuelta a idle. La silla y la mano de apoyo se mueven como pieza plana separada; la manga acompaña la muñeca. El pivote intermedio `(785,607)` sube 62 px en el cuadro 12; la silla se inclina 28° y mantiene la reverencia en 20–22. Al caer, el pivote baja a la base y la escala se mantiene en X 1,12 / Y 0,85 en los cuadros 29–31, con rebote y reposo. Los ojos de la silla siguen la misma transformación; los de Grimsby permanecen anclados al rostro.

## QA y límites

- PSD reabierto y compuesto por psd-tools: máximo alfa 0/255 y RGB visible 1/255. Vista combinada sobre mate: máximo 1/255. `QA_registration.png`: original, PSD, runtime y runtime con glow, en ese orden.
- FFprobe: idle GIF/MP4 90/90 cuadros (3.000000/3.000000 s); win GIF/MP4 60/60 cuadros (2.000000/2.000000 s). Primer y último cuadro fuente idénticos al aprobado. Las hojas `QA_*.png` de animación se construyen con los clips decodificados; `QA_metrics.json` enumera los cuadros en orden de lectura e informa la diferencia de codificación.
- Repintar brazo, capa inferior y decoración oculta de la silla. La placa de fondo es una interpolación difusa, no un cuerpo ni una silla reconstruidos en volumen. No incluye atlas, rig Spine ni validación en Photoshop o en el juego.
