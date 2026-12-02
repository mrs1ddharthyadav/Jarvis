"""Draws the Jarvis arc-reactor icon (jarvis.ico)."""
import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

S = 512
CYAN = (41, 230, 255)


def draw() -> Image.Image:
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    c = S / 2
    bg = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(bg)
    d.ellipse([8, 8, S - 8, S - 8], fill=(3, 14, 22, 255), outline=(*CYAN, 255), width=10)
    img.alpha_composite(bg)

    glow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    g = ImageDraw.Draw(glow)
    # segmented ring
    for i in range(12):
        a0 = i * 30 + 4
        g.arc([70, 70, S - 70, S - 70], a0, a0 + 20, fill=(*CYAN, 255), width=26)
    # inner thin ring and triangle
    g.ellipse([140, 140, S - 140, S - 140], outline=(*CYAN, 200), width=6)
    pts = [(c + 96 * math.cos(math.radians(a)), c + 96 * math.sin(math.radians(a))) for a in (-90, 30, 150)]
    g.polygon(pts, outline=(*CYAN, 230), width=8)
    img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(10)))
    img.alpha_composite(glow)

    core = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    k = ImageDraw.Draw(core)
    for r, alpha in ((70, 90), (52, 170), (36, 255)):
        k.ellipse([c - r, c - r, c + r, c + r], fill=(200, 250, 255, alpha))
    img.alpha_composite(core.filter(ImageFilter.GaussianBlur(6)))
    return img


if __name__ == "__main__":
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "jarvis.ico")
    draw().save(out, sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    draw().resize((256, 256)).save(out.with_suffix(".png"))
    print(f"Wrote {out}")
