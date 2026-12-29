"""Annotate the fixed-scale rig render using the same order as the manifest."""

from PIL import Image, ImageDraw
from plates import label, gold, ink, muted, line, mono, serif, data

im = Image.open("/tmp/mannequins.png")
w, h = im.size
plate = Image.new("RGB", (w, h + 158), "#111922")
plate.paste(im, (0, 110), im)
d = ImageDraw.Draw(plate)
label(d, 46, 61, "REAWAKENED", 45, ink, serif)
label(
    d,
    w - 46,
    61,
    "R6   /   MOUNT CHECK     +     0.28 m PER STUD",
    25,
    gold,
    mono,
    "rm",
)
d.line((46, 103, w - 46, 103), line, 2)
for i, (key, s) in enumerate(data.items()):
    x = int((i % 6 + 0.5) * w / 6)
    y = 110 + int(((i // 6) - 1) * 8.6 * 0.28 * w / 11.44 + h * 0.5 + 224)
    label(d, x, y, key + "   " + s["title"].upper(), 19, muted, mono, "mm")
plate.save("R6.jpg", quality=94, subsampling=0)
