#!/usr/bin/env python3
"""Draw reproducible fictional signatures for the public demo using Pillow."""
import json
import math
import random
from pathlib import Path

from PIL import Image, ImageDraw


ROOT = Path(__file__).resolve().parents[1]
SIZE = (220, 150)
SUPERSAMPLE = 3
MOTIFS = (
    [(0, .25), (.23, -.34), (.62, -.9), (.64, -.41), (.26, .24), (.78, .05), (1, -.2)],
    [(0, .15), (.18, -.38), (.51, -.48), (.48, -.12), (.27, .24), (.68, .51), (1, -.15)],
    [(0, .15), (.35, -.66), (.72, -.52), (.72, -.17), (.27, -.13), (.4, .52), (.78, .3), (1, -.24)],
    [(0, .25), (.23, -.19), (.48, -.35), (.49, .24), (.69, -.32), (.87, .24), (1, -.14)],
    [(0, .08), (.4, -.72), (.77, -.53), (.32, -.09), (.17, .49), (.62, .45), (1, -.12)],
    [(0, .1), (.33, -.55), (.63, .46), (.55, .83), (.29, .45), (.67, -.09), (1, -.23)],
)


def smooth(points):
    """Sample a Catmull–Rom spline through the stroke's control points."""
    padded = [points[0], *points, points[-1]]
    for a, b, c, d in zip(padded, padded[1:], padded[2:], padded[3:]):
        for i in range(10):
            t = i / 10
            yield tuple(
                .5 * (2 * v + (w - u) * t + (2 * u - 5 * v + 4 * w - x) * t**2
                      + (3 * v - u - 3 * w + x) * t**3)
                for u, v, w, x in zip(a, b, c, d)
            )
    yield points[-1]


def draw_stroke(draw, points, weight, shade):
    scaled = [(x * SUPERSAMPLE, y * SUPERSAMPLE) for x, y in smooth(points)]
    for index, (start, end) in enumerate(zip(scaled, scaled[1:])):
        progress = (index + .5) / len(scaled)
        width = weight * (.47 + .49 * math.sin(math.pi * progress) ** .4
                          + .12 * math.sin(progress * 21))
        draw.line((start, end), fill=shade, width=max(1, round(width * SUPERSAMPLE)))


def signature(family, key, variation=1):
    style = random.Random(family)
    sample = random.Random(key)
    image = Image.new("L", tuple(side * SUPERSAMPLE for side in SIZE), 255)
    draw = ImageDraw.Draw(image)
    count = style.choice([3, 4, 5])
    span, height = style.uniform(136, 163), style.uniform(32, 53)
    left = (SIZE[0] - span) / 2 + sample.uniform(-6, 6)
    center = sample.uniform(73, 85)
    rise = style.uniform(7, 23)
    weight = style.uniform(1.9, 3.7) * sample.uniform(.9, 1.25)
    shade = sample.randint(14, 42)
    for i in range(count):
        motif = style.choice(MOTIFS)
        width = span / count
        offset = style.uniform(-8, 8) + sample.uniform(-4, 4) * variation
        points = [
            (left + (i + x) * width + sample.uniform(-2, 2) * variation - y * 7,
             center + offset + y * height * (1 if i == 0 else .74) - i * rise / count
             + sample.uniform(-2.5, 2.5) * variation)
            for x, y in motif
        ]
        draw_stroke(draw, points, weight * sample.uniform(.76, 1.17), shade)
    if style.random() < .72:
        draw_stroke(draw, [(left + span * .34, center + 19), (left + span * .69, center + 11),
                           (left + span * 1.01, center + 5), (left + span * 1.06, center - 2)],
                    weight * .75, shade)
    return image.resize(SIZE, Image.Resampling.LANCZOS)


def affine(image, params):
    angle, sx, sy = map(math.radians, [params["angle"], *params["shear"]])
    dx, dy = params["shift"]
    a = math.cos(angle - sy) / math.cos(sy)
    c = math.sin(angle - sy) / math.cos(sy)
    b = -a * math.tan(sx) - math.sin(angle)
    d = -c * math.tan(sx) + math.cos(angle)
    a, b, c, d = (value / params["scale"] for value in (d, -b, -c, a))
    x, y = (size / 2 for size in SIZE)
    matrix = (a, b, x - a * (x + dx) - b * (y + dy),
              c, d, y - c * (x + dx) - d * (y + dy))
    return image.transform(SIZE, Image.Transform.AFFINE, matrix, Image.Resampling.BICUBIC, fillcolor=255)


def main():
    trace = json.loads((ROOT / "frontend/public/trace.json").read_text())
    output = ROOT / "data/signatures"
    output.mkdir(parents=True, exist_ok=True)

    def save(image, key):
        image.save(output / f"{key}.webp", lossless=True)

    inference = trace["inference"]
    genuine_key = inference["results"][0]["query"]["key"]
    genuine_family = "enrolled-demo-writer"
    for group in ("training", "preview"):
        for index, sample in enumerate(trace.get(group, {}).get("batch", [])):
            key = sample["key"]
            family = genuine_family if group == "preview" else f'{sample["writer"]}/{sample["name"]}'
            image = signature(family, genuine_key if group == "preview" and index == 0 else key)
            save(image, key)
            for letter, transform in zip("ab", sample["affine"]):
                save(affine(image, transform), key + letter)
    for item in inference["references"]:
        save(signature(genuine_family, item["key"]), item["key"])
    for result in inference["results"]:
        key = result["query"]["key"]
        save(signature(genuine_family, key, variation=2.8 if result["kind"] == "imitation" else 1), key)


if __name__ == "__main__":
    main()
