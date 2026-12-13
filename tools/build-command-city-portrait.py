"""Draw the Stage 1-3 Command portrait on the story portraits' 64-pixel grid."""
from pathlib import Path
import runpy

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
Canvas = runpy.run_path(str(ROOT / "tools/build-prologue-art.py"))["Canvas"]
portrait = Canvas(64, 64)

ink = (27, 23, 49)
uniform = (47, 65, 103)
blue = (58, 81, 121)
light_blue = (84, 111, 150)
deep = (33, 42, 69)
ivory = (237, 228, 205)
ivory_shadow = (177, 171, 163)
gold = (222, 179, 91)
dark_gold = (151, 109, 66)
skin = (239, 187, 149)
skin_light = (250, 205, 167)
skin_shadow = (199, 136, 112)
skin_deep = (159, 104, 97)
hair = (49, 44, 61)
silver = (128, 126, 137)


def shape(color, *points):
    mask = Image.new("1", (64, 64))
    ImageDraw.Draw(mask).polygon(points, fill=1)
    for y in range(64):
        for x in range(64):
            if mask.getpixel((x, y)):
                portrait.set(x, y, color)


# The collar and shoulder armour line up with the other dialogue busts.
shape(uniform, (8, 63), (9, 59), (14, 55), (24, 51), (40, 51), (51, 54), (56, 59), (57, 63))
shape(deep, (40, 52), (51, 55), (57, 62), (57, 63), (37, 63))
shape(ivory, (9, 59), (14, 55), (21, 53), (23, 56), (16, 59), (14, 63), (8, 63))
shape(ivory_shadow, (44, 53), (51, 55), (56, 59), (56, 62), (49, 59))
shape(skin_shadow, (27, 43), (36, 44), (38, 53), (34, 56), (27, 53))
shape(blue, (25, 49), (30, 53), (32, 59), (24, 55))
shape(blue, (38, 50), (34, 54), (32, 59), (41, 54))
shape(gold, (24, 51), (25, 51), (29, 56), (27, 55))
shape(dark_gold, (39, 51), (40, 51), (38, 55), (35, 56))
portrait.rect(31, 59, 33, 63, deep)
portrait.rect(16, 57, 20, 58, gold)
portrait.set(41, 59, gold)
portrait.set(43, 59, dark_gold)

# A squared jaw and restrained expression set Command apart from the guards.
shape(hair, (16, 22), (46, 20), (50, 26), (48, 40), (44, 44), (19, 42), (15, 32))
shape(skin_shadow, (19, 31), (16, 31), (16, 36), (19, 39), (23, 36))
shape(skin_shadow, (45, 31), (49, 30), (50, 34), (47, 38), (43, 36))
shape(skin, (22, 23), (41, 23), (46, 27), (46, 37), (43, 43), (38, 48), (29, 48), (24, 44), (20, 39), (19, 28))
shape(skin_shadow, (41, 25), (46, 27), (46, 37), (43, 43), (38, 48), (30, 48), (27, 46), (35, 44), (40, 39), (42, 32))
shape(skin_light, (21, 29), (25, 27), (31, 27), (33, 30), (30, 33), (29, 38), (25, 40), (21, 37))
shape(silver, (17, 26), (20, 26), (20, 31), (18, 33), (17, 32))
shape(silver, (44, 26), (47, 26), (48, 31), (46, 32))
portrait.rect(23, 29, 28, 29, hair)
portrait.set(29, 30, hair)
portrait.rect(36, 29, 41, 29, hair)
portrait.set(35, 30, hair)
for left in (23, 36):
    portrait.rect(left, 32, left+5, 32, ink)
    portrait.rect(left+1, 33, left+4, 34, ivory)
    portrait.rect(left+2, 33, left+3, 35, uniform)
    portrait.set(left+2, 33, (163, 188, 211))
portrait.set(33, 36, skin_shadow)
portrait.rect(32, 38, 34, 38, skin_deep)
portrait.rect(29, 42, 36, 42, (115, 73, 76))
portrait.rect(31, 44, 35, 44, skin_deep)
portrait.set(24, 38, skin_shadow)
portrait.set(41, 38, skin_deep)

# Service cap, gold insignia, and a small earpiece.
shape(deep, (13, 21), (15, 16), (21, 12), (28, 10), (40, 10), (46, 12), (50, 16), (51, 21), (47, 25), (17, 25))
shape(uniform, (15, 19), (19, 15), (27, 12), (40, 12), (46, 14), (49, 17), (43, 20), (25, 21))
shape(blue, (16, 19), (19, 16), (26, 13), (35, 12), (37, 13), (30, 15), (20, 19))
portrait.rect(19, 22, 46, 23, gold)
portrait.rect(37, 23, 46, 23, dark_gold)
shape(ink, (16, 24), (46, 24), (49, 25), (46, 27), (21, 27), (16, 26))
portrait.rect(31, 16, 35, 17, dark_gold)
portrait.rect(32, 17, 34, 19, gold)
portrait.set(33, 16, ivory)
portrait.rect(47, 31, 49, 36, blue)
portrait.rect(48, 32, 49, 34, light_blue)
portrait.set(49, 35, (141, 205, 219))
portrait.set(47, 36, ink)
portrait.outline(ink)
portrait.image(4).save(ROOT / "assets/prologue/portraits/command_city.png")

