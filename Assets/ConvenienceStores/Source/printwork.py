"""Two shared sheets. Artwork generated at 3x and filtered to 512 for type."""

from PIL import Image, ImageDraw, ImageFont
from functools import lru_cache
from math import sin, cos
from pathlib import Path
import os, random

out = Path(__file__).resolve().parents[1] / "Textures"
out.mkdir(exist_ok=True)
random.seed(132)
S = 3
font = os.getenv("SEOUL_FONT", "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc")


@lru_cache(None)
def face(n):
    return ImageFont.truetype(font, n * S, index=1)


def sheet():
    global im, d
    im = Image.new("RGB", (512 * S, 512 * S), "#fffbea")
    d = ImageDraw.Draw(im)


def save(name):
    im.resize((512, 512), Image.Resampling.LANCZOS).save(out / (name + ".png"), optimize=True)


def rect(x, y, w, h, c, r=0):
    d.rounded_rectangle(tuple(round(i * S) for i in (x, y, x + w, y + h)), r * S, c)


def oval(x, y, r, c, h=None):
    h = h or r
    d.ellipse(tuple(round(i * S) for i in (x - r, y - h, x + r, y + h)), c)


def poly(p, c):
    d.polygon([(round(x * S), round(y * S)) for x, y in p], c)


def label(x, y, t, n, c, w=512, stroke=0, edge="white"):
    while face(n).getlength(t) > w * S and n > 4:
        n -= 1
    f = face(n)
    l, a, r, b = f.getbbox(t)
    d.text(
        (x * S - (r + l) / 2, y * S - (a + b) / 2),
        t,
        font=f,
        fill=c,
        stroke_width=round(stroke * S),
        stroke_fill=edge,
    )


white = "#fffcf1"
ink = "#162439"
orange = "#ffaf23"
mint = "#28e4c0"
lemon = "#ffe447"
brands = [
    ("#07584b", orange, "골목단짝", "GOLMOK   •   MARKET", "슈퍼"),
    ("#273491", mint, "새벽별", "SAEBYEOL   24H", "24시"),
    ("#b72131", lemon, "도시한입", "DOSI   •   MART", "편의점"),
]
sheet()
for i, (bg, c, t, sub, side) in enumerate(brands):
    y = i * 96
    rect(0, y, 512, 96, bg)
    rect(384, y, 128, 96, c)
    if i == 0:
        oval(57, y + 48, 33, c)
        poly([(31, y + 45), (57, y + 24), (83, y + 45)], bg)
        rect(39, y + 44, 36, 23, bg)
        rect(52, y + 51, 10, 17, c)
    elif i == 1:
        for x, z, s in [(54, y + 48, 36), (81, y + 25, 10)]:
            poly(
                [
                    (
                        x + cos(k * 0.785398) * s * (0.37 if k % 2 else 1),
                        z + sin(k * 0.785398) * s * (0.37 if k % 2 else 1),
                    )
                    for k in range(8)
                ],
                c,
            )
    else:
        oval(57, y + 48, 34, c)
        for x, z in [(78, 26), (87, 43), (68, 16)]:
            oval(x, y + z, 10, bg)
        for j in range(3):
            rect(39 + j * 12, y + 51 - j * 7, 8, 15 + j * 7, bg)
    label(204, y + 39, t, 51, white, 203, 1, white)
    label(205, y + 78, sub, 12, c, 194)
    rect(309, y + 18, 2, 60, c)
    label(347, y + 41, "24" if i else "동네", 29, c, 51)
    label(347, y + 68, "OPEN" if i else "슈퍼", 13, white)
    label(448, y + 47, side, 44, bg, 104, 1, bg)
for j, (bg, fg, t, t2, t3) in enumerate(
    [
        ("#ffce35", "#bc2233", "1+1", "행사상품", "하나 더!"),
        ("#136459", white, "ICE", "아이스커피", "₩1,500"),
        ("#ff5536", white, "2+1", "인기과자", "이달의 행사"),
        ("#3870c4", white, "택배", "접수 가능", "365일"),
    ]
):
    x = 96 * j
    y = 288
    rect(x, y, 96, 128, bg)
    label(x + 48, y + 15, t2, 12, fg)
    label(x + 48, y + 41, t, 32, fg, 78, 1, fg)
    if j == 1:
        poly([(x + 32, 356), (x + 64, 356), (x + 60, 391), (x + 36, 391)], "#bc692e")
        rect(x + 30, 353, 36, 5, white)
        rect(x + 51, 346, 3, 9, white)
        label(x + 48, 371, "BEAN", 9, white)
    elif j == 3:
        rect(x + 28, 354, 40, 34, "#d69555")
        rect(x + 43, 354, 10, 20, white)
    else:
        for a in [-12, 12]:
            rect(x + 36 + a, 355 + a / 3, 22, 36, fg, 4)
            label(x + 47 + a, 371 + a / 3, "맛", 14, bg)
    label(x + 48, y + 114, t3, 14, fg)
for j, t in enumerate(
    ["계산대", "라면 조리", "시원한 음료", "신선식품", "과자 · 안주", "컵라면", "생활용품", "커피 · 차"]
):
    x = j % 4 * 128
    y = 416 + j // 4 * 48
    rect(x, y, 128, 48, ink)
    rect(x + 8, y + 11, 5, 26, [orange, lemon, mint, "#ff7770"][j % 4])
    label(x + 69, y + 23, t, 20, white, 93)
rect(384, 288, 128, 64, "#1156a1")
label(448, 309, "성수로", 21, white)
label(448, 334, "Seongsu-ro   37", 11, white)
rect(384, 352, 128, 64, ink)
label(448, 374, "24 HOUR", 21, white)
label(448, 398, "연 중 무 휴", 11, orange)
save("StoreGraphics")
sheet()
colors = [
    "#d43324",
    "#f99115",
    "#2b953f",
    "#3a2757",
    "#fab825",
    "#b13e28",
    "#2d83cc",
    "#f36975",
    "#e03c14",
    "#154187",
    "#efb933",
    "#a51920",
    "#108067",
    "#5d2c16",
    "#fe6481",
    "#ef8b1d",
    "#1856af",
    "#cf262a",
    "#2d9e4e",
    "#faa515",
    "#099aaf",
    "#ca5f87",
    "#7655a8",
    "#5a3525",
    "#f1eee3",
    "#f6e099",
    "#176c73",
    "#cd3a2e",
    "#7ab9db",
    "#ffffe2",
    "#233f6d",
    "#fd984a",
]
names = "불맛 감자 완두 김 롤콘 초코 쌀칩 딸기 열면 바다 우동 짬뽕 녹차 모카 사과 망고 샘물 톡! 청포도 오렌지 소다 피치 포도 블랙 우유 두유 보리차 홍차 생수 요거트 라떼 유자".split()
for j, (cc, name) in enumerate(zip(colors, names)):
    x = j % 8 * 64
    y = j // 8 * 96
    fg = ink if j in [4, 10, 24, 25, 28, 29] else white
    rect(x, y, 64, 96, cc)
    for u in range(0, 64, 3):
        rect(x + u, y, 1, 6, fg)
        rect(x + u, y + 91, 1, 5, fg)
    label(x + 32, y + 12, "하루   •   FRESH", 6, fg)
    if j < 16:
        oval(x + 32, y + 61, 30, white, 19)
        for k in range(10):
            u = x + random.randint(14, 49)
            v = y + random.randint(52, 68)
            oval(u, v, 8, "#853e13", 6)
            oval(
                u,
                v - 2,
                8,
                random.choice(
                    ["#ffcc53", "#f9952a", "#ec6225"]
                    if j not in [2, 3, 5, 13]
                    else ["#489643", "#74351b", "#a7c053"]
                ),
                5,
            )
            rect(u, v - 2, 2, 1, white)
        label(x + 32, y + 30, name, 24, fg, 56, 1.4, ink if fg == white else white)
    else:
        poly(
            [(x, y + 57), (x + 64, y + 36), (x + 64, y + 58), (x, y + 76)],
            "#e9ede0" if fg == white else "#4976ad",
        )
        oval(x + 32, y + 59, 15, cc)
        oval(x + 32, y + 59, 11, [lemon, white, "#a5de5a", orange][j % 4])
        label(x + 32, y + 31, name, 23, fg, 57)
    label(x + 32, y + 85, ["ORIGINAL", "100%", "순한맛", "NEW"][j % 4], 7, fg)
for j in range(8):
    x = j * 64
    rect(x, 384, 64, 28, white)
    rect(x + 3, 387, 12, 21, "#ffb92a" if j % 3 else "#da3733")
    label(x + 37, 395, "%d00" % (10 + j * 2), 13, ink)
    for k in range(20):
        rect(x + 19 + k * 2, 403, random.choice([0.5, 1.5]), 5, ink)
for j in range(4):
    x = j * 128
    rect(x, 412, 128, 36, [ink, "#393f4b", "#ffc024", "#cd2f19"][j])
    if j == 0:
        label(x + 41, 430, "₩ 4,500", 16, mint)
        for k in range(6):
            rect(x + 82 + (k % 3) * 12, 420 + k // 3 * 11, 10, 9, white)
    else:
        label(
            x + 64, 430, ["", "00:30    ●  ▶", "미세요 PUSH", "아이스크림"][j], 16, white if j != 2 else ink
        )
palette = "17212b 364455 73818b cad2d0 f6f6ee e6c294 b37945 603e31 07584b ffaf23 273491 28e4c0 b72131 ffe447 478348 204734 81abb8 355261 fff1d4 bbc6da ff6239 eaa157 233157 546444 f5e9cf 91c446 154537 486678 723f52 941623 9faaa6 e2dace".split()
for j, c in enumerate(palette):
    rect(j % 16 * 32, 448 + j // 16 * 32, 32, 32, "#" + c)
save("Merchandise")
