"""Shop-card hero icons for the three base towers (Star Cannon, Nebula Bloom, Solar Prism).

    python shop_icon_post.py <hero render dir> <out dir> [size=512]

Input: <PREFIX>_0_0_hero.png from base_towers_v2.py (--views hero). Output: <PREFIX>_ShopIcon.png, square, transparent.
The tower is cropped tight, given Solar Prism's painted finish with a bold black outline, sharpened so it still reads
at the ~60-80 px it is drawn at on a shop card, and set on a soft back-glow in the tower's accent colour.
"""
import runpy, sys
from pathlib import Path
from PIL import Image, ImageFilter, ImageEnhance, ImageChops

HERE = Path(__file__).resolve().parent
finish = runpy.run_path(str(HERE / 'solar_prism_post.py'))['finish']
ACCENT = {'SC': (255, 190, 90), 'NB': (190, 120, 255), 'SP': (140, 205, 255), 'GS': (176, 96, 255)}


def icon(src, dst, prefix, size=512):
    tmp = Path(dst).with_suffix('.finish.png')
    finish(src, tmp, 7, 3, 0)                                   # bold outline + painted finish at full render size
    im = Image.open(tmp).convert('RGBA'); tmp.unlink()
    im = im.crop(im.getchannel('A').point(lambda v: 255 if v > 8 else 0).getbbox())
    inner = int(size * .9); k = inner / max(im.size)
    im = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.Resampling.LANCZOS)
    rgb = Image.merge('RGB', im.split()[:3]).filter(ImageFilter.UnsharpMask(radius=1.6, percent=90, threshold=1))
    rgb = ImageEnhance.Contrast(rgb).enhance(1.08); im = Image.merge('RGBA', (*rgb.split(), im.getchannel('A')))
    canvas = Image.new('RGBA', (size, size)); x, y = (size - im.width) // 2, (size - im.height) // 2 + int(size * .02)
    glow_a = Image.new('L', (size, size)); glow_a.paste(im.getchannel('A'), (x, y))
    glow_a = glow_a.filter(ImageFilter.GaussianBlur(size * .06)).point(lambda v: int(min(255, v * .75)))
    glow = Image.new('RGBA', (size, size), ACCENT[prefix] + (0,)); glow.putalpha(glow_a)
    canvas.alpha_composite(glow); canvas.alpha_composite(im, (x, y))
    canvas.save(dst); return dst


if __name__ == '__main__':
    src, out = Path(sys.argv[1]), Path(sys.argv[2]); size = int(sys.argv[3]) if len(sys.argv) > 3 else 512
    out.mkdir(parents=True, exist_ok=True)
    for prefix in ('SC', 'NB', 'SP', 'GS'):
        f = src / f'{prefix}_0_0_hero.png'
        if f.exists(): print(icon(f, out / f'{prefix}_ShopIcon.png', prefix, size))
