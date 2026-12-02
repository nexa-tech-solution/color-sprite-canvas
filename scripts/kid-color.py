"""Colour a line-art page like a child using the bucket tool: flat bright fills, a few gaps, crayon grain.
Usage: python3 kid-color.py <line-art.png> <out-dir> [count]   (needs Pillow)"""
import random, sys
from collections import deque
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw, ImageFilter

W, H = 760, 1140  # same size the app uploads

# Zones of cute/ocean-friends.png in 0..1 coords: (x0, y0, x1, y1, palette key). First match wins.
ZONES = [
    (0.10, 0.06, 0.99, 0.34, "whale"),
    (0.47, 0.31, 0.99, 0.52, "turtle"),
    (0.00, 0.31, 0.47, 0.66, "octopus"),
    (0.38, 0.55, 0.70, 0.73, "fish"),
    (0.73, 0.53, 0.94, 0.80, "seahorse"),
    (0.00, 0.66, 0.47, 0.90, "crab"),
    (0.50, 0.75, 0.84, 0.98, "star"),
]
PALETTES = [
    dict(water=(150, 215, 250), sand=(245, 222, 160), weed=(90, 200, 110), whale=[(80, 140, 235), (170, 200, 255)],
         turtle=[(110, 200, 90), (160, 110, 60)], octopus=[(250, 140, 60)], fish=[(255, 140, 30), (255, 255, 255)],
         seahorse=[(255, 210, 60)], crab=[(235, 70, 70)], star=[(255, 130, 190)], bubble=(210, 240, 255)),
    dict(water=(120, 200, 235), sand=(250, 230, 180), weed=(60, 180, 140), whale=[(150, 120, 230)],
         turtle=[(70, 180, 120), (230, 180, 70)], octopus=[(240, 90, 160), (255, 170, 210)], fish=[(255, 120, 40), (255, 220, 120)],
         seahorse=[(255, 180, 60), (250, 120, 90)], crab=[(250, 100, 60)], star=[(255, 200, 60)], bubble=(255, 255, 255)),
    dict(water=(255, 255, 255), sand=(240, 210, 150), weed=(120, 210, 80), whale=[(60, 170, 230), (255, 190, 210)],
         turtle=[(150, 220, 90), (120, 180, 60)], octopus=[(170, 110, 240)], fish=[(255, 150, 50)],
         seahorse=[(250, 220, 90), (255, 160, 200)], crab=[(255, 80, 90), (255, 140, 60)], star=[(255, 160, 80)], bubble=(180, 230, 255)),
]


def regions(mask):
    """Connected white areas of a 0/1 bytearray as lists of pixel indices."""
    seen = bytearray(len(mask)); out = []
    for start in range(len(mask)):
        if not mask[start] or seen[start]:
            continue
        seen[start] = 1; q = deque([start]); px = []
        while q:
            i = q.popleft(); px.append(i); x = i % W
            for j in (i - 1 if x else -1, i + 1 if x < W - 1 else -1, i - W, i + W):
                if 0 <= j < len(mask) and mask[j] and not seen[j]:
                    seen[j] = 1; q.append(j)
        out.append(px)
    return out


def colour(px, pal, rng, background):
    xs = [i % W for i in px[:: max(1, len(px) // 200)]]; ys = [i // W for i in px[:: max(1, len(px) // 200)]]
    cx, cy = sum(xs) / len(xs) / W, sum(ys) / len(ys) / H
    if px is background:
        return pal["water"]
    if len(px) < 90:  # eyes, dots, tiny gaps: kids leave most of these
        return pal["bubble"] if rng.random() < 0.25 else None
    if cy > 0.9 or (cy > 0.82 and len(px) > 4000):
        return pal["sand"]
    for x0, y0, x1, y1, key in ZONES:
        if x0 <= cx <= x1 and y0 <= cy <= y1:
            return rng.choice(pal[key])
    return pal["weed"] if len(px) > 400 else pal["bubble"]


def render(art, pal, seed, skip):
    rng = random.Random(seed)
    gray = art.convert("L")
    mask = bytearray(1 if v > 170 else 0 for v in gray.getdata())
    regs = regions(mask)
    background = max(regs, key=len)
    fill = Image.new("RGB", (W, H), (255, 255, 255)); data = fill.load()
    for px in regs:
        c = colour(px, pal, rng, background)
        if c is None or (px is not background and rng.random() < skip):
            continue
        j = tuple(max(0, min(255, v + rng.randint(-12, 12))) for v in c)  # each bucket pick differs a little
        for i in px:
            data[i % W, i // W] = j
    # Crayon grain + a couple of scribbles past the lines.
    grain = Image.effect_noise((W, H), 28).convert("RGB")
    fill = Image.blend(fill, ImageChops.multiply(fill, grain), 0.18)
    d = ImageDraw.Draw(fill)
    for _ in range(rng.randint(2, 4)):
        x, y = rng.randint(60, W - 60), rng.randint(120, H - 120)
        col = rng.choice([v for v in pal.values() if isinstance(v, tuple)])
        pts = [(x + rng.randint(-40, 40), y + rng.randint(-25, 25)) for _ in range(6)]
        d.line(pts, fill=col, width=rng.randint(5, 9), joint="curve")
    lines = gray.filter(ImageFilter.MinFilter(3)).point(lambda v: 255 if v > 170 else v).convert("RGB")
    return ImageChops.multiply(fill, lines)  # outlines stay crisp on top, like the app


if __name__ == "__main__":
    src, out = Path(sys.argv[1]), Path(sys.argv[2]); n = int(sys.argv[3]) if len(sys.argv) > 3 else 3
    out.mkdir(parents=True, exist_ok=True)
    art = Image.open(src).convert("RGB").resize((W, H), Image.LANCZOS)
    for k in range(n):
        img = render(art, PALETTES[k % len(PALETTES)], seed=k + 7, skip=[0.06, 0.12, 0.18][k % 3])
        img.save(out / f"kid-{k + 1}.webp", quality=88)
        print(out / f"kid-{k + 1}.webp")
