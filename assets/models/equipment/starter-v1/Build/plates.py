"""Studio contact prints and index plate. Uses oidn 0.2.1."""

from PIL import Image, ImageDraw, ImageFont, ImageFilter
from pathlib import Path
import numpy as np
import json, os, oidn
from math import sin, cos, pi

data = json.load(open(os.environ.get("FORGE_DATA", "/tmp/forge.json")))
renders = Path(os.environ.get("RENDERS", "/tmp"))
device = oidn.NewDevice()
oidn.CommitDevice(device)


def develop(id):
    im = Image.open(renders / f"{id}.png").convert("RGBA")
    w, h = im.size
    rgb = np.array(im.convert("RGB"), dtype=np.float32) / 255
    dst = np.zeros_like(rgb)
    f = oidn.NewFilter(device, "RT")
    for k, arr in [("color", rgb), ("output", dst)]:
        oidn.SetSharedFilterImage(f, k, arr, oidn.FORMAT_FLOAT3, w, h)
    oidn.CommitFilter(f)
    oidn.ExecuteFilter(f)
    assert not oidn.GetDeviceError(device)
    oidn.ReleaseFilter(f)
    # Keep fine machining grain and high-contrast details.
    alpha = im.getchannel("A")
    wt = (np.asarray(alpha.filter(ImageFilter.MinFilter(3)))[:, :, None] / 255) * 0.9
    output = Image.fromarray(
        np.uint8(np.clip((rgb * (1 - wt) + dst * wt) * 255, 0, 255))
    )
    output = output.filter(ImageFilter.UnsharpMask(radius=1.4, percent=65, threshold=5))
    output.putalpha(alpha)
    return output


from functools import lru_cache


@lru_cache(None)
def paper(w, h):
    y, x = np.mgrid[:h, :w]
    strength = np.exp(-2.7 * ((x / w - 0.51) ** 2 + (y / h - 0.43) ** 2))
    grit = np.random.default_rng(152).normal(0, 1.45, (h, w))
    rgb = np.uint8(
        (
            np.array([8, 12, 19])
            + strength[:, :, None] * [24, 29, 34]
            + grit[:, :, None]
        ).clip(0, 255)
    )
    return Image.fromarray(rgb)


def paste(panel, art, center, maxsize):
    art = art.crop(art.getbbox())
    art.thumbnail(maxsize, Image.Resampling.LANCZOS)
    j, k = center[0] - art.width // 2, center[1] - art.height // 2
    shadow = art.getchannel("A").filter(ImageFilter.GaussianBlur(art.height * 0.036))
    panel.paste(
        (3, 5, 9),
        (
            j,
            k + round(art.height * 0.046),
            j + art.width,
            k + art.height + round(art.height * 0.046),
        ),
        shadow,
    )
    panel.paste(art, (j, k), art)


ink = "#e3e3df"
muted = "#9caaba"
gold = "#d1ad78"
line = "#39434e"


@lru_cache(None)
def font(size, style):
    return ImageFont.truetype(
        "/usr/share/fonts/opentype/urw-base35/" + style + ".otf", size
    )


def label(draw, x, y, s, size, color=ink, style="NimbusSans-Regular", anchor="lm"):
    draw.text((x, y), s, font=font(size, style), fill=color, anchor=anchor)


serif = "C059-Roman"
mono = "NimbusMonoPS-Bold"
names = ["Fighter", "Assassin", "Tanker", "Mage", "Ranger", "Healer"]


def badge(d, x, y, i):
    def stroke(points, color=gold, b=3, rot=False):
        d.line(
            [(x + (-v if rot else u), y + (u if rot else v)) for u, v in points],
            fill=color,
            width=b,
            joint="curve",
        )

    def circle(r, c=gold, b=2):
        d.ellipse((x - r, y - r, x + r, y + r), outline=c, width=b)

    circle(59, line)
    for a in range(4):
        dx = cos(a * pi / 2)
        dy = sin(a * pi / 2)
        d.line(
            (x + dx * 54, y + dy * 54, x + dx * 64, y + dy * 64), fill=muted, width=2
        )
    if i in (0, 1):
        for k in [1] if i == 0 else [-1, 1]:
            s = 0 if i == 0 else k * 13
            stroke(
                [
                    (s, -42),
                    (s - 6, -25),
                    (s - 5, 12),
                    (s + 5, 12),
                    (s + 6, -25),
                    (s, -42),
                ]
            )
            stroke([(s - 13, 8), (s - 8, 12), (s + 8, 12), (s + 13, 8)])
            stroke([(s, 13), (s, 35)], b=5)
            stroke([(s - 4, 35), (s + 4, 35)])
    if i == 2:
        stroke(
            [(0, -36), (-29, -25), (-26, 10), (0, 36), (26, 10), (29, -25), (0, -36)]
        )
        stroke([(0, 34), (0, -35)])
        stroke([(-27, -8), (27, -8)])
    if i == 3:
        circle(23)
        for r in (False, True):
            stroke([(0, -43), (-9, 0), (0, 43), (9, 0), (0, -43)], rot=r)
    if i == 4:
        stroke([(-34, 32), (-31, 13), (-13, -19), (13, -31), (34, -32), (-34, 32)])
        stroke([(-21, -21), (24, 24)])
        stroke([(-19, -7), (-22, -22), (-8, -19)])
    if i == 5:
        stroke(
            [
                (-8, -33),
                (8, -33),
                (8, -8),
                (29, -8),
                (29, 8),
                (8, 8),
                (8, 33),
                (-8, 33),
                (-8, 8),
                (-29, 8),
                (-29, -8),
                (-8, -8),
                (-8, -33),
            ]
        )


def index():
    w = 2220
    h = 2640
    im = Image.new("RGB", (w, h), "#0a0e15")
    d = ImageDraw.Draw(im)
    label(d, 70, 101, "REAWAKENED", 87, ink, serif)
    label(d, 2147, 78, "STARTER EQUIPMENT", 38, ink, serif, "rm")
    label(d, 2147, 126, "E - R A N K    /    V O L .   0 1", 22, gold, mono, "rm")
    d.line((68, 188, 2152, 188), gold, 2)
    for i, name in enumerate(names):
        top = 198 + 390 * i
        badge(d, 193, top + 149, i)
        label(d, 193, top + 259, name.upper(), 33, ink, serif, "mm")
        d.line((68, top + 388, 2152, top + 388), line, 2)
        for j in range(3):
            id = name[0] + str(j + 1)
            left = 340 + 604 * j
            panel = paper(604, 386).copy()
            # Blend the cell boundary into the plate
            panel = Image.composite(
                panel,
                Image.new("RGB", panel.size, "#0a0e15"),
                Image.fromarray(
                    np.uint8(
                        np.outer(
                            np.sin(np.linspace(0, pi, 386)),
                            np.sin(np.linspace(0, pi, 604)),
                        )
                        ** 0.45
                        * 255
                    )
                ),
            )
            art = Image.open(renders / f"Print_{id}.png")
            paste(panel, art, (302, 168), (550, 293))
            im.paste(panel, (left, top))
            title = data[id]["title"].title()
            width = font(28, "NimbusSans-Regular").getlength(title)
            x = left + 302 - int(width / 2) - 26
            label(d, x, top + 351, id, 24, gold, mono)
            label(d, x + 52, top + 351, title, 28)
            d.line((left, top + 83, left, top + 305), line, 1)
    label(d, 70, h - 53, "H U N T E R    A R M O R Y", 21, muted, mono)
    label(d, w - 70, h - 53, "06 CLASSES   /   18 SETS", 22, muted, mono, "rm")
    im.save("Showcase.jpg", quality=95, subsampling=0)


if __name__ == "__main__":
    for id, item in data.items():
        if os.getenv("ONLY") and id not in os.getenv("ONLY").split():
            continue
        if os.getenv("REUSE_PRINTS"):
            art = Image.open(renders / f"Print_{id}.png")
        else:
            art = develop(id)
            art.save(renders / f"Print_{id}.png")
        panel = paper(1280, 960).copy()
        paste(panel, art, (640, 468), (1170, 752))
        d = ImageDraw.Draw(panel)
        label(d, 44, 48, "REAWAKENED", 29, ink, serif)
        label(
            d,
            1236,
            48,
            "E - R A N K    /    " + names["FATMRH".index(id[0])].upper(),
            21,
            gold,
            mono,
            "rm",
        )
        label(d, 44, 906, id, 32, gold, mono)
        label(d, 121, 906, item["title"].title(), 36, ink, serif)
        d.line((44, 863, 1236, 863), line, 1)
        label(d, 1236, 906, "STARTER EQUIPMENT     /     01", 20, muted, mono, "rm")
        slug = next(Path("GLB").glob(id + "*.glb")).stem
        panel.save(f"Previews/{slug}.jpg", quality=95, subsampling=0)
        print(slug, flush=True)
    if not os.getenv("ONLY"):
        index()
