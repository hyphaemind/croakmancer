from math import hypot

from PIL import Image, ImageChops, ImageDraw, ImageFilter


def mask(box, path, feather=0):
    x, y, right, bottom = box
    size = right - x, bottom - y
    layer = Image.new('L', (size[0] * 4, size[1] * 4))
    points = [path[:2]]
    for i in range(2, len(path), 6):
        a, b = points[-1]
        c, d, e, f, g, h = path[i:i+6]
        for j in range(1, 17):
            t = j / 16
            u = 1 - t
            points.append((u**3*a + 3*u*u*t*c + 3*u*t*t*e + t**3*g,
                           u**3*b + 3*u*u*t*d + 3*u*t*t*f + t**3*h))
    ImageDraw.Draw(layer).polygon([(round(4*(a-x)), round(4*(b-y))) for a, b in points], 255)
    alpha = layer.resize(size, Image.Resampling.LANCZOS)
    return alpha.filter(ImageFilter.GaussianBlur(feather)) if feather else alpha


def throne_atlas(source):
    source = source.convert('RGB')
    atlas = Image.new('RGBA', (680, 608))
    plate = 320, 248, 704, 680
    face = 402, 346, 622, 454
    chin = 410, 416, 614, 522
    diadem = 420, 256, 604, 378
    arms = 354, 510, 670, 644
    mantle = 336, 412, 688, 570
    crown = [428,293, 430,289,436,298,442,302, 444,311,450,317,456,321,
             462,324,462,310,460,306, 451,302,457,291,457,286, 461,288,468,294,470,296,
             466,304,473,318,477,320, 477,315,475,312,481,305, 490,308,485,316,491,324,
             501,319,501,304,505,298, 495,287,495,284,512,262, 529,283,529,286,519,298,
             522,311,527,320,533,324, 539,316,534,308,543,305, 549,312,547,317,547,320,
             554,315,558,306,554,296, 557,293,562,289,567,286, 568,293,573,301,564,306,
             562,312,562,324,568,321, 581,314,577,300,595,293, 600,302,589,314,585,318,
             578,330,585,343,573,354, 570,358,577,362,572,368, 540,376,495,375,452,367,
             448,361,456,359,449,352, 438,341,447,334,439,318, 433,314,427,303,428,293]
    lips = [425,442, 432,452,477,428,501,430, 509,431,515,431,523,430,
            547,428,592,452,599,442]
    brow = [425,442, 420,445,416,449,415,447, 413,433,428,423,435,400,
            434,369,448,352,485,373, 498,372,526,372,539,373, 575,352,591,369,589,400,
            597,423,612,433,609,447, 608,449,604,445,599,442,
            592,452,547,428,523,430, 515,431,509,431,501,430, 477,428,432,452,425,442]
    jaw = lips + [605,439,610,444,609,448, 607,470,574,487,552,505,
                  533,518,491,518,472,505, 449,487,417,470,415,448, 414,444,419,439,425,442]
    hands = [363,610, 361,581,377,558,402,557, 443,555,449,556,474,535,
             489,522,492,514,510,519, 527,524,532,518,543,531, 568,556,587,555,622,557,
             649,558,663,583,661,611, 616,633,589,586,546,579, 555,594,539,606,530,622,
             534,634,524,633,520,641, 514,641,508,641,504,641, 499,635,490,635,494,623,
             490,611,476,613,478,602, 469,597,472,590,474,583, 444,582,407,633,363,610]
    backing = source.crop(plate)
    paint = backing.copy()
    for y in range(250, 550):
        for x in range(397, 628):
            r = hypot(x-512, y-391)
            if y < 415:
                if y < 340 and r > 112:
                    color = source.getpixel((421, max(268, min(342, round(391-(r*r-91**2)**.5)))))
                else:
                    color = source.getpixel((410 + (x % 9), min(411, max(354, y))))
            else:
                d = abs(x-512)
                if d > 37 + (512-y)*.65:
                    color = source.getpixel((398 if x < 512 else 625, max(435, min(493, y))))
                else:
                    color = source.getpixel((min(533, max(489, x)), 504))
            paint.putpixel((x-320,y-248), color)
    cuts = [mask(plate, path) for path in (crown, brow, jaw)]
    king = ImageChops.lighter(cuts[0], ImageChops.lighter(cuts[1], cuts[2]))
    backing.paste(paint.filter(ImageFilter.GaussianBlur(2)), mask=king.filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.GaussianBlur(1)))
    fill = backing.copy()
    for y in range(516, 624):
        for x in range(360, 664):
            u = min(1, abs(x-512) / 106)
            color = tuple(round(a*(1-u) + b*u) for a,b in zip((110,108,53), (24,13,28)))
            fill.putpixel((x-320, y-248), color if y > 542 else (53,43,25))
    backing.paste(fill, mask=mask(plate, hands).filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(1)))
    edge = Image.new('L', backing.size)
    ImageDraw.Draw(edge).rounded_rectangle((12, 9, 372, 420), 21, fill=255)
    backing.putalpha(edge.filter(ImageFilter.GaussianBlur(4)))
    atlas.paste(backing, (0, 0))
    for box, path, xy in ((face, brow, (396, 0)), (chin, jaw, (396, 116)),
                          (diadem, crown, (396, 232)), (arms, hands, (0, 440))):
        part = source.crop(box)
        part.putalpha(mask(box, path))
        atlas.paste(part, xy)
    collar = backing.crop((16, 164, 368, 322))
    collar.putalpha(mask(mantle, [342,515, 365,392,419,429,512,419, 605,429,659,392,682,515,
                                  675,569,609,543,512,554, 415,543,349,569,342,515], 6))
    atlas.paste(collar, (324, 440))
    return atlas
