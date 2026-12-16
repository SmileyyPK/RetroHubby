"""Draw the RetroHubby icon (pixel gamepad with a signal) from one list of rectangles.

Writes assets/icon.svg, retrohubby/web/icon.svg, packaging/icon.png and, on macOS,
packaging/icon.icns. Run: python packaging/make_icon.py (needs Pillow).
"""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
BG, PANEL, RED, WHITE, DARK = '#070708', '#101012', '#ff2a3d', '#f5f5f6', '#070708'

# (x, y, w, h, colour) on a 100 x 100 canvas, pixel art on a 4-unit grid
RECTS = [
    # signal waves: phones joining the hub
    (46, 22, 8, 8, WHITE),
    (38, 18, 4, 4, WHITE), (42, 14, 16, 4, WHITE), (58, 18, 4, 4, WHITE),
    (30, 14, 4, 4, WHITE), (34, 10, 4, 4, WHITE), (38, 6, 24, 4, WHITE),
    (62, 10, 4, 4, WHITE), (66, 14, 4, 4, WHITE),
    # gamepad body
    (22, 36, 56, 2, RED),
    (18, 38, 64, 4, RED),
    (14, 42, 72, 24, RED),
    (14, 66, 24, 8, RED), (62, 66, 24, 8, RED),
    (18, 74, 16, 6, RED), (66, 74, 16, 6, RED),
    # d-pad
    (24, 50, 18, 6, DARK), (30, 44, 6, 18, DARK),
    # buttons
    (62, 44, 8, 8, WHITE), (70, 52, 8, 8, WHITE),
    # middle
    (46, 50, 8, 4, DARK),
]


def svg() -> str:
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" shape-rendering="crispEdges">',
             '<rect width="100" height="100" rx="24" fill="%s"/>' % PANEL]
    for x, y, w, h, c in RECTS:
        parts.append('<rect x="%d" y="%d" width="%d" height="%d" fill="%s"/>' % (x, y, w, h, c))
    parts.append('</svg>')
    return '\n'.join(parts) + '\n'


def png(size: int) -> Image.Image:
    scale = 8   # draw big, then shrink: clean rounded corners
    big = size * scale
    k = big / 100
    img = Image.new('RGBA', (big, big), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, big - 1, big - 1), radius=round(24 * k), fill=PANEL)
    for x, y, w, h, c in RECTS:
        d.rectangle((round(x * k), round(y * k), round((x + w) * k) - 1, round((y + h) * k) - 1), fill=c)
    return img.resize((size, size), Image.LANCZOS)


def main():
    text = svg()
    for target in (ROOT / 'assets/icon.svg', ROOT / 'retrohubby/web/icon.svg'):
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, 'utf-8')
    png(1024).save(ROOT / 'packaging/icon.png')
    png(256).save(ROOT / 'packaging/icon.ico', sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    if sys.platform == 'darwin' and shutil.which('iconutil'):
        with tempfile.TemporaryDirectory() as tmp:
            iconset = Path(tmp) / 'icon.iconset'
            iconset.mkdir()
            for s in (16, 32, 128, 256, 512):
                png(s).save(iconset / ('icon_%dx%d.png' % (s, s)))
                png(s * 2).save(iconset / ('icon_%dx%d@2x.png' % (s, s)))
            subprocess.run(['iconutil', '-c', 'icns', str(iconset), '-o', str(ROOT / 'packaging/icon.icns')], check=True)


if __name__ == '__main__':
    main()
