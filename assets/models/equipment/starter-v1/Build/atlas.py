"""Derive the entire equipment palette from project surfaces and two new swatches."""

from PIL import Image, ImageDraw
import numpy as np
from scipy.ndimage import gaussian_filter as blur
from pathlib import Path

root = Path("../../../materials")
out = Path("Textures")
rng = np.random.default_rng(742)
# x,y,w,h in top-left pixel coordinates (includes guard pixels)
tiles = dict(
    steel=(0, 0, 160, 80),
    edge=(160, 0, 96, 40),
    brass=(160, 40, 96, 40),
    iron=(0, 80, 160, 64),
    black=(160, 80, 96, 64),
    hide=(0, 144, 96, 112),
    oak=(96, 144, 64, 112),
    linen=(160, 144, 96, 48),
    blue=(160, 192, 48, 64),
    green=(208, 192, 48, 64),
)


def build():
    atlas = np.zeros((256, 256, 9))
    for name, (x, y, w, h) in tiles.items():
        Y, X = np.mgrid[:h, :w]

        def noise(s):
            a = blur(rng.standard_normal((h, w)), s)
            return (a - a.mean()) / a.std()

        def read(src, crop=None):
            layers = []
            for channel in ["basecolor", "normal", "orm"]:
                im = Image.open(root / src / (channel + ".png")).convert("RGB")
                if crop:
                    im = im.crop(crop)
                layers.append(
                    np.asarray(im.resize((w, h), Image.Resampling.LANCZOS), float)
                )
            return np.dstack(layers)

        a = atlas[y : y + h, x : x + w]
        grain = noise(0.4)
        mottling = noise(3) + 0.7 * noise(9)
        if name in ["steel", "edge", "brass", "iron", "black"]:
            a[:] = read("props/brushed-stainless")
            scuff = read("props/scuffed-kick-plate", (30, 30, 226, 226))
            a[:, :, :6] = 0.53 * a[:, :, :6] + 0.47 * scuff[:, :, :6]
            tone, rough = {
                "steel": ([163, 169, 177], 94),
                "edge": ([216, 218, 217], 71),
                "iron": ([86, 90, 99], 117),
                "black": ([47, 46, 50], 137),
                "brass": ([176, 137, 88], 107),
            }[name]
            wear = Image.new("L", (w, h))
            pen = ImageDraw.Draw(wear)
            for i in range(w * h // 120):
                u, v = rng.integers([w, h])
                pen.line(
                    (u, v, u + rng.normal() * 8, v + rng.normal() * 4),
                    int(rng.uniform(12, 60)),
                )
            marks = np.array(wear, float)
            patina = (
                (a[:, :, 0] - a[:, :, 0].mean()) * 0.8
                + grain * 7
                + mottling * 8
                + marks
            )
            a[:, :, :3] = np.array(tone) + patina[:, :, None]
            a[:, :, 7] = rough + grain * 10 + mottling * 10 - marks * 0.7
            a[:, :, 8] = 235
            relief = marks * 0.23 + grain * 3
        elif name in ("linen", "oak"):
            a[:] = (
                read("props/oak-batten-door", (5, 1, 32, 254))
                if name == "oak"
                else read("props/striped-market-canvas", (75, 8, 133, 248))
            )
            if name == "linen":
                a[:, :, :3] *= [0.86, 0.8, 0.71]
                relief = grain * 4 + 3 * np.cos(Y * 2)
            else:
                a[:, :, :3] *= [0.84, 0.75, 0.65]
                relief = noise([6, 0.7]) * 6
        elif name == "hide":
            pores = noise(0.75)
            wrinkles = abs(noise((1.4, 3.5)))
            val = grain * 5 + pores * 6 + wrinkles * 7 + mottling * 6
            a[:, :, :3] = [63, 40, 32] + val[:, :, None]
            a[:, :, 7] = 165 + grain * 12 - mottling * 8
            relief = pores * 7 + wrinkles * 8
        else:
            light = np.clip(
                0.37
                + 0.22 * noise(6)
                + 0.12 * noise(2)
                + 0.6 * np.exp(-abs(noise(5)) * 6),
                0,
                1,
            )
            tone = [26, 146, 255] if name == "blue" else [41, 222, 138]
            a[:, :, :3] = (
                np.array(tone) * (0.5 + light[:, :, None])
                + 185 * light[:, :, None] ** 4
            )
            a[:, :, 7:] = [53, 48]
            relief = grain * 1.5
        dy, dx = np.gradient(relief)
        a[:, :, 3] += 128 * (a[:, :, 3] == 0)
        a[:, :, 4] += 128 * (a[:, :, 4] == 0)
        a[:, :, 3] -= dx
        a[:, :, 4] += dy
        a[:, :, 5] = (
            np.sqrt(np.maximum(0, 127**2 - ((a[:, :, 3:5] - 128) ** 2).sum(2))) + 128
        )
        a[:, :, 6] = 255
    atlas = np.clip(atlas, 0, 255).astype("uint8")
    for suffix, idx in [
        ("Color", slice(0, 3)),
        ("Normal", slice(3, 6)),
        ("ORM", slice(6, 9)),
        ("Roughness", 7),
        ("Metalness", 8),
    ]:
        Image.fromarray(atlas[:, :, idx]).save(out / f"Forge256_{suffix}.png")


if __name__ == "__main__":
    build()
