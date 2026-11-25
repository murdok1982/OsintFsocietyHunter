"""Genera build/osintfsocietyhunter.ico a partir de la marca (mira + capucha)."""

from pathlib import Path

from PIL import Image, ImageDraw

out = Path(__file__).resolve().parent.parent / "build" / "osintfsocietyhunter.ico"
out.parent.mkdir(parents=True, exist_ok=True)

ORANGE = (255, 138, 0, 255)
ORANGE_HI = (255, 167, 51, 255)
BLUE = (0, 168, 255, 255)
NAVY = (8, 13, 22, 255)
SURFACE = (16, 25, 39, 255)
BORDER = (37, 55, 75, 255)

S = 256
img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
d.rounded_rectangle((6, 6, S - 6, S - 6), radius=58, fill=NAVY, outline=BORDER, width=8)

c = S // 2
# Retícula
d.ellipse((c - 96, c - 96, c + 96, c + 96), outline=ORANGE, width=9)
d.ellipse((c - 72, c - 72, c + 72, c + 72), outline=ORANGE_HI, width=3)
for x0, y0, x1, y1 in (
    (c - 8, 22, c + 8, 64), (c - 8, S - 64, c + 8, S - 22),
    (22, c - 8, 64, c + 8), (S - 64, c - 8, S - 22, c + 8),
):
    d.rounded_rectangle((x0, y0, x1, y1), radius=6, fill=ORANGE)

# Capucha / silueta anónima
hood = [
    (c, 42), (c - 46, 58), (c - 64, 104), (c - 58, 160),
    (c - 28, 206), (c, 222), (c + 28, 206), (c + 58, 160),
    (c + 64, 104), (c + 46, 58),
]
d.polygon(hood, fill=SURFACE, outline=ORANGE)
inner = [(c, 70), (c - 32, 88), (c - 40, 120), (c - 30, 158), (c, 190), (c + 30, 158), (c + 40, 120), (c + 32, 88)]
d.polygon(inner, fill=NAVY)

# Ojos y detalle
d.line((c - 24, 120, c - 8, 126), fill=ORANGE_HI, width=6)
d.line((c + 24, 120, c + 8, 126), fill=ORANGE_HI, width=6)
d.line((c - 16, 154, c + 16, 154), fill=BLUE, width=4)
d.ellipse((c - 4, c - 4, c + 4, c + 4), fill=ORANGE)

img.save(out, sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
print(f"Icon: {out}")
