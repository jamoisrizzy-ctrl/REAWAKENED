"""Offline review lighting. Reads exported maps, never alters runtime pixels."""
import numpy as np
from PIL import Image, ImageDraw, ImageFont


def light(root, material):
    def load(key):
        return np.asarray(Image.open(root/material['maps'][key]), float)/255
    c = load('baseColor')**2.2
    n = load('normal')*2 - 1
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    ao, r, m = np.split(load('orm'), 3, axis=2)
    # Near-frontal orthographic camera and a pair of large studio strip lights.
    # Approximate environment response to inspect roughness and relief together.
    u, v = np.meshgrid(np.linspace(-1, 1, len(n)), np.linspace(1, -1, len(n)))
    x, y, z = np.split(n, 3, axis=2)
    spec_x = 2*x*z + .34*u[..., None]
    spec_y = 2*y*z + .34*v[..., None]
    width = .08 + .61*r**2
    key = np.maximum(0, -.62*x+.62*y+.48*z)
    strip = np.exp(-((spec_x-.49*spec_y+.29)/width)**2)
    rim = np.exp(-((spec_y-.39)/width)**2)
    env = .26 + (.52*strip+.31*rim+.32)*(1-.65*r) + .24*spec_y
    fresnel = .04*(1-m) + m*c
    reflection = fresnel*env.clip(.07, 1.7)
    diffuse = c*(1-m)*(.51+.85*key)
    radiance = ao*(diffuse+reflection)
    return Image.fromarray(np.rint(255*radiance.clip(0, 1)**(1/2.2)).astype('uint8'))


def contact_sheet(root, manifest):
    w, h = 1248, 2840
    sheet = Image.new('RGB', (w, h), '#171b1d')
    draw = ImageDraw.Draw(sheet)
    paper, accent, muted = '#f5f4ed', '#ff9549', '#abb7b8'

    def label(x, y, words, size=15, color=muted, bold=False, anchor='la'):
        face = 'DejaVuSans-Bold.ttf' if bold else 'DejaVuSansMono.ttf'
        draw.text((x, y), words, font=ImageFont.truetype(face, size), fill=color, anchor=anchor)

    label(46, 31, 'REAWAKENED    /    MATERIAL LIBRARY', 17, accent)
    label(44, 58, 'Seoul building props', 44, paper, True)
    label(w-46, 43, 'PROPS   /   01 – 32', 16, anchor='ra')
    label(w-46, 77, '256 × 256    +    01 × 512    /    PBR    /    V1', 16, paper, anchor='ra')
    for i, mat in enumerate(manifest['materials']):
        x, y = 46+294*(i%4), 141+328*(i//4)
        tile = light(root, mat).resize((274, 274), Image.Resampling.LANCZOS)
        sheet.paste(tile, (x, y))
        label(x, y+284, f'{i+1:02}', 16, accent)
        label(x+30, y+283, mat['name'], 16, paper, True)
        label(x+30, y+304, mat['category'].upper()+'   /   '+str(mat['tileMillimeters'])+' mm', 13)
        if mat['resolution'][0] == 512:
            label(x+274, y+304, '512 px', 13, accent, anchor='ra')
    draw.line((46, h-64, w-46, h-64), '#495052')
    label(46, h-43, 'OFFLINE LIGHTING STUDY    /    ONE REPEAT PER SWATCH')
    label(w-46, h-43, 'BASE COLOR  +  NORMAL  +  ORM', anchor='ra')
    sheet.save(root/manifest['contactSheet'])
