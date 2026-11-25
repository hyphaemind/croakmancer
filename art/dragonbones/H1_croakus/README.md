# H1 Croakus: export DragonBones

Ver `art/dragonbones/README.md` para el detalle completo (formato, aproximaciones,
pivotes, verificación). Archivos de esta carpeta:

- `H1_croakus_ske.json`: armadura + animaciones `idle` y `win`.
- `H1_croakus_tex.json` / `_tex.png`: atlas de texturas.

Generado por `../export_dragonbones_h1.py`. Verificado
cargando ambos JSON + PNG en un runtime DragonBones real (PixiJS + pixi-dragonbones-runtime)
dentro de Edge headless, vía `../_viewer/index.html` servido por `../_viewer/server.py`.
