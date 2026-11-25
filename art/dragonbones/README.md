# Exportación DragonBones de los premium H1-H5

Cada carpeta `<id>_<nombre>/` contiene un proyecto DragonBones 5.5 independiente:

- `<nombre>_ske.json`: armadura (huesos, slots, skin, animaciones `idle` y `win`).
- `<nombre>_tex.json` + `<nombre>_tex.png`: atlas de texturas (máx. 2048 px, relleno de 2 px, sin recortes/trim).

Generado por `export_dragonbones.py` (H2-H5) y `export_dragonbones_h1.py` (H1), a partir
de los mismos rigs Python de `art/citadel/premiums/production_common.py` y
`art/citadel/wise-production/build_wise.py` usados para renderizar los MP4/GIF
aprobados, así que la reproducción en un runtime DragonBones a su framerate nativo
(30 fps H2-H5, 25 fps H1) debería verse muy parecida a esos clips.

## Estructura común (H2, H3, H5)

- Huesos: `root` → `frame` (marco, estático), `base` (retrato con el hueco del objeto
  ya repintado con la nueva placa, estático), `part` (el objeto que se mueve: cubo+manos
  para H2, silla+mano para H3, nube para H5), posicionado en el mismo pivote que usa el
  rig Python (`part_pose`/`bucket_motion`/`chair_motion`).
- 2 slots `glow_*` adicionales con las placas de luz propias del rig (`light_plates()`),
  animadas solo en alfa (color `aM` 0-100 %) siguiendo las mismas curvas de pulso/flare
  que ya usa `effects()` para el MP4.
- Animación `idle` (90 cuadros, bucle): el hueso `part` no se mueve (igual que en el
  Python original, donde `p=0` en reposo); solo cambia el brillo de los `glow_*`.
- Animación `win` (60 cuadros, una vez): el hueso `part` recibe **un keyframe por cuadro
  original** (`translateFrame`/`rotateFrame`/`scaleFrame`, duración 1 cada uno), copiado
  directamente de `bucket_motion`/`chair_motion`/`part_pose` cuadro a cuadro. Es una
  animación "horneada", no curvas reducidas: así cualquier runtime conforme reproduce
  exactamente la misma trayectoria que ya se validó en el MP4.

## H4 Mossbeard (aproximación distinta)

La barba de Mossbeard no es un recorte rígido en el Python original: es una
**deformación radial continua de la pintura** (`beard_warp`), que no tiene equivalente
directo en huesos rígidos de DragonBones. Se aproximó con un hueso `part` que solo
**escala** (sin rotar ni trasladar) una cantidad proporcional al mismo parámetro `p` que
usa `beard_warp`, dando un "hinchado" sutil que recuerda el ronquido sin reproducir el
desplazamiento radial pixel a pixel. Documentado también en `README.md` de esta carpeta.

## H3 Grimsby (pivote fijo, aproximación)

`chair_motion()` usa un pivote que se **mueve verticalmente** durante el colapso final
(cuadros 25-40, de Y=607 a Y≈865). DragonBones anima huesos alrededor de un pivote
**fijo** (la posición de reposo del hueso). Se usó el pivote inicial fijo `(785,607)`
para toda la animación; el resultado es visualmente casi idéntico salvo un pequeño
desvío de posición en los últimos cuadros del colapso.

## H1 Croakus (sin pieza móvil)

La corona nunca se levanta en la coreografía aprobada (H1 "está perfectamente quieto,
solo un reflejo cruza la corona"). El armature tiene de todas formas un hueso/slot
`crown` estático (para que el rig esté "listo" si una animación futura la levanta,
ver sección 9 del brief) sobre la nueva placa `skin` pintada (lo que estaba bajo la
corona). Animaciones:
- `idle`: solo el `glint` (reflejo) en alfa, igual que el MP4.
- `win`: parpadeo (`blink_L_screen`/`blink_R_screen`, alfa desde la curva `blink(t)`
  exacta de `build_wise.py`) + un brillo `glow` + **una sola imagen dorada representativa**
  (`gold(2.2)`) con alfa en fade in/out durante la ventana de la explosión dorada
  (1.64-2.92 s). El verdadero estallido de partículas doradas cambia de forma cuadro a
  cuadro (posiciones aleatorias); eso **no** se reprodujo (sería un sistema de
  partículas, no un rig de huesos); se aproximó con un solo destello que aparece y
  desaparece en la misma ventana de tiempo. Ídem para humo/vapor/lluvia/rayo/partículas
  de H2-H5: se omitieron del export DragonBones (recomendado: implementarlos como VFX
  de partículas del motor de juego, usando los flipbooks ya exportados en
  `art/citadel/premiums/H*-production/`), no como parte del rig de huesos.

## Qué se omitió deliberadamente (documentado, no un error)

- Vapor y llamas de H2 (`steam()`, `fire_plume()`): procedurales, sin un sprite fijo.
- Partículas (brasas, esporas, destellos mágicos) de H2/H3/H4.
- Lluvia y rayo de H5 (`rain()`, `bolt()`).
- Explosión dorada de partículas real de H1 (`gold(t)`), sustituida por un único brillo.
- Respiración por deformación de píxeles (`body_breath`) en H2/H3/H5: no se tradujo a
  hueso (el efecto es sutil, <2% de desplazamiento vertical local).
- El modo de mezcla aditivo (Linear Dodge) de los `glow_*` se dejó en `normal` en el
  slot (no se fijó `blendMode`): cambiar la cadena exacta que entiende cada runtime
  puede variar; queda como mejora futura documentada en la skill `dragonbones-export`.

## Verificación

Ver `art/dragonbones/_viewer/index.html` + `server.py`: sirve este export, `pixi.js` y
`pixi-dragonbones-runtime` (ambos como dependencias npm instaladas, ver
`THIRD_PARTY_LICENSES.txt`) a través de un servidor HTTP local, y reproduce cuadro a
cuadro con `PixiFactory.advanceTime()` (sin depender del reloj real), capturando cada
cuadro a PNG vía `canvas.toDataURL()`. Verificado en Edge headless para los 5
personajes × 2 animaciones: carga sin errores y el cuadro renderizado coincide
visualmente con el MP4 aprobado (incluida la pieza móvil revelando el área
recién pintada, sin desgarros).
