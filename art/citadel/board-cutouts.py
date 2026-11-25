"""Make the board-only hand-masked SF-C props. Requires Pillow."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageChops, ImageOps

HERE = Path(__file__).resolve().parent
RAW = HERE.parent / '_raw' / 'SF-C'
# Traces in 192x192 contact-sheet coordinates; retain colored rims, discard cast shadows.
TRACES = {
    'L1': [(81,18),(88,15),(104,15),(116,20),(117,26),(114,35),(115,45),(120,52),(133,60),(143,68),(151,81),(156,96),(157,112),(153,131),(145,147),(132,159),(118,168),(104,172),(88,172),(73,169),(59,162),(46,151),(36,137),(31,119),(31,103),(35,88),(42,74),(53,63),(64,56),(70,49),(73,38),(73,25)],
    'L2': [(81,19),(89,19),(98,21),(104,24),(106,30),(100,35),(97,45),(99,67),(103,86),(110,106),(119,127),(124,145),(123,155),(118,162),(107,169),(95,173),(84,173),(70,170),(61,165),(54,158),(53,152),(57,135),(66,110),(74,83),(78,62),(80,44),(80,34),(73,30),(72,25),(75,22)],
    'S': [(94,25),(103,25),(110,19),(115,25),(124,18),(131,25),(141,22),(148,29),(157,30),(164,41),(163,51),(157,54),(157,64),(151,84),(153,101),(160,112),(156,122),(165,127),(159,133),(163,141),(155,146),(157,153),(143,158),(133,163),(125,164),(114,157),(109,168),(99,168),(95,182),(87,181),(80,170),(72,178),(64,168),(63,154),(50,148),(41,142),(29,135),(26,127),(30,117),(39,104),(45,89),(54,72),(61,54),(69,46),(69,33),(79,35),(87,27)],
}
for key, coords in TRACES.items():
    source = Image.open(RAW / f'{key}.png').convert('RGBA')
    mask = Image.new('L',source.size)
    ImageDraw.Draw(mask).polygon([(round(x*source.width/192),round(y*source.height/192)) for x,y in coords],fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(1.5))
    source.putalpha(mask)
    source = source.crop(mask.getbbox()); source.thumbnail((320,320),Image.Resampling.LANCZOS)
    source.save(HERE / f'board-{key.lower()}.webp',lossless=True)

# The v3b throne is painted on neutral navy. Keep positive warm/moss opponent color.
for plate in ('throne_1',):
    source = Image.open(RAW.parent / 'v3b' / f'{plate}.png').convert('RGBA')
    r,g,b,_ = source.split()
    opponent = ImageChops.subtract(ImageChops.lighter(r,g),b,scale=1,offset=32)
    mask = opponent.point([round(255*min(1,max(0,(v-12)/16))) for v in range(256)])
    mask = mask.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(1.15))
    source.putalpha(mask)
    # Replace the single baked left candle with the original right brass finial.
    # Keep all flame silhouettes exclusive to the charge meter.
    finial = ImageOps.mirror(source.crop((673,117,717,188)))
    source.paste((0,0,0,0),(215,0,382,188))
    source.alpha_composite(finial,(307,117))
    source = source.crop(source.getbbox()); source.thumbnail((680,680),Image.Resampling.LANCZOS)
    source.save(HERE / f'board-{plate}.webp', lossless=True)
