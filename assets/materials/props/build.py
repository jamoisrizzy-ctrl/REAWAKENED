"""Build the Seoul prop set from a surface atlas and periodic relief profiles.
All lengths in profiles are 256-grid units (also for the supersampled fan).
"""
import json
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

ROOT = Path(__file__).resolve().parent
ATLAS = Image.open(ROOT / "source.png").convert("RGB")
MATERIALS = []
SHARED = {}
PI = np.pi
sin, cos, exp = np.sin, np.cos, np.exp


def sat(a):
    return np.clip(a, 0, 1)


def rgb(a):
    return a[..., None]


def mix(a, b, amount):
    return a + (np.asarray(b) - a) * amount


def blur(a, sigma):
    return gaussian_filter(a, sigma, mode="wrap")


def delta(a, spacing):
    return (a + spacing * .5) % spacing - spacing * .5


def band(d, radius, feather=1):
    return sat(.5 + (radius - abs(d)) / feather)


def ridge(d, width):
    return exp(-(d / width)**2)


def box(u, v, a, b, r):
    """Signed distance from a rounded rectangular stamping."""
    dx, dy = abs(u) - a + r, abs(v) - b + r
    return np.hypot(dx.clip(0), dy.clip(0)) + np.minimum(np.maximum(dx, dy), 0) - r


def quilt(a):
    # Join overlapping margins along a least-error path. The short soft blend
    # follows the cut to keep fine grains instead of blurring the entire overlap.
    n = 256
    cost = np.mean((a[:, n:] - a[:, :-n])**2, axis=2)
    for i in range(1, len(cost)):
        row = np.pad(cost[i-1], 1, constant_values=np.inf)
        cost[i] += np.minimum.reduce([row[:-2], row[1:-1], row[2:]])
    path = np.empty(len(cost), int)
    path[-1] = cost[-1].argmin()
    for i in range(len(cost) - 2, -1, -1):
        start = max(0, path[i+1] - 1)
        path[i] = start + cost[i, start:path[i+1]+2].argmin()
    t = sat(.5 + (np.arange(cost.shape[1]) - path[:, None]) / 4)
    t[:, 0], t[:, -1] = 0, 1
    out = a[:, :n].copy()
    out[:, :cost.shape[1]] = mix(a[:, n:], a[:, :-n], rgb(t))
    return out


@lru_cache(None)
def swatch(index, n):
    left, top = (index % 3)*418 + 15, (index // 3)*418 + 15
    a = ATLAS.crop((left, top, left+388, top+388)).resize((336, 336), Image.Resampling.LANCZOS)
    a = np.asarray(a, float)
    if index == 0:
        # Equalize large gradients before cutting across vertical rain traces.
        a = a - gaussian_filter(a, (6, 9, 0)) + a.mean((0, 1))
    tile = quilt(quilt(a).transpose(1, 0, 2)).transpose(1, 0, 2)
    if n != 256:
        # Additional periodic padding keeps bicubic interpolation continuous.
        im = Image.fromarray(np.pad(tile.astype('uint8'), ((2, 2), (2, 2), (0, 0)), mode='wrap'))
        tile = np.asarray(im.resize((n, n), Image.Resampling.BICUBIC, box=(2, 2, 258, 258)), float)
    return tile


def save(path, data):
    im = Image.fromarray(data)
    im.save(ROOT / path, compress_level=7)
    return im


def export(path, data):
    # Identical runtime pixels always resolve to one upload, even across slugs.
    key = (data.shape, data.tobytes())
    if key not in SHARED:
        save(path, data)
        SHARED[key] = path
    return SHARED[key]


class Surface:
    def __init__(self, seed, source, color, contrast, rough, depth, metal=0, n=256):
        self.n = n
        self.rng = np.random.default_rng(seed)
        self.y, self.x = (np.indices((n, n), dtype=float) + .5) * (256/n)
        a = np.roll(swatch(source, n), self.rng.integers(0, n, 2), axis=(0, 1))
        self.raw = a
        gray = a.mean(axis=2)
        texture = gray - .7 * blur(gray, 16*n/256) - .3 * gray.mean()
        grain = np.clip(texture / texture.std(), -5, 5)
        self.grain = grain
        self.dust = self.noise(4) * .4 + self.noise(13) * .4 + self.noise(0) * .35
        self.streak = self.noise((18, 1.3))
        self.c = color + rgb(contrast * (grain + self.dust * .45))
        self.h = grain * depth
        self.r = rough + .032 * self.dust - grain * .022
        self.m = np.full_like(gray, float(metal))
        self.ao = np.ones_like(gray)

    def noise(self, scale):
        v = blur(self.rng.normal(size=(self.n, self.n)), np.array(scale)*self.n/256)
        return (v-v.mean())/v.std()

    def layer(self, mask, color, rough, metal=0, height=None):
        self.c = mix(self.c, color, rgb(mask))
        self.r = mix(self.r, rough, mask)
        self.m = mix(self.m, metal, mask)
        if height is not None:
            self.h = mix(self.h, height, mask)

    def joint(self, profile, strength=.4):
        self.ao *= 1 - profile*strength
        self.c *= rgb(1 - .24*profile)
        self.r += .08 * profile

    def enamel_wear(self, edge, threshold=2.3):
        # Paint chips expose steel at the center and a thin oxide fringe.
        grains = self.noise(.65) + .6*self.dust + .38*self.streak
        loss = sat((grains + 1.55*edge - threshold)*2)
        rust = sat(blur(loss, 1.1*self.n/256)*2.2) * .85
        self.layer(rust, [125, 78, 48] + rgb(self.dust*12), .83)
        self.layer(loss, [161, 157, 148] + rgb(grains*4), .51, .94)
        self.h -= loss * .24

    def screw(self, u, v, radius, slot_angle=0):
        d = np.hypot(u, v) / radius
        self.joint(ridge(d-1, .25), .6)
        slot = band(u*cos(slot_angle)+v*sin(slot_angle), .47, .85)*band(d, .68, .3)
        mask = band(d, .89, .9/radius)
        self.layer(mask, [199, 195, 183] + rgb(self.dust*7-slot*103), .34 + .38*slot, 1-.8*slot)
        self.h += mask*(1.1 - slot*.95) - .48*ridge(d-1, .23)
        self.ao *= 1 - slot*.5

    def write(self, name, group, mm, use, base='Metal', tints=None, note=None):
        slug = name.lower().replace(' ', '-')
        (ROOT/slug).mkdir(exist_ok=True)
        # Central derivatives in texel units. Raster Y points down, green points up.
        z = blur(self.h, .48*self.n/256)
        dx, dy = [(np.roll(z, -1, ax)-np.roll(z, 1, ax))*self.n/512 for ax in (1, 0)]
        normal = np.stack((-dx, dy, np.ones_like(z)), axis=-1) / rgb(np.sqrt(1 + dx*dx + dy*dy))
        normal = np.rint(127.5*(1 + normal)).astype('uint8')
        color = np.rint(self.c.clip(8, 248)).astype('uint8')
        orm = np.stack((self.ao.clip(.12, 1), self.r.clip(.06, .98), sat(self.m)), axis=-1)
        orm = np.rint(255*orm).astype('uint8')
        save(f'{slug}/orm.png', orm)
        maps = dict(baseColor=f'{slug}/basecolor.png', normal=f'{slug}/normal.png', orm=f'{slug}/orm.png')
        runtime = dict(baseColor=export(maps['baseColor'], color),
                       normal=export(maps['normal'], normal))
        for key in ('baseColor', 'normal'):
            if maps[key] != runtime[key]:
                # Complete offline folders. Git stores identical blobs once.
                (ROOT/maps[key]).write_bytes((ROOT/runtime[key]).read_bytes())
        runtime.update(roughness=export(f'roblox/{slug}-roughness.png', orm[:, :, 1]),
                       metalness=export(f'roblox/{slug}-metalness.png', orm[:, :, 2]) if orm[:, :, 2].any() else None)
        preview = f'previews/{slug}-10x10.png'
        small = Image.fromarray(color).resize((96, 96), Image.Resampling.LANCZOS)
        save(preview, np.tile(np.asarray(small), (10, 10, 1)))
        record = dict(id=len(MATERIALS)+1, name=name, slug=slug, category=group, use=use,
                      baseMaterial=base, tileMillimeters=mm, studsPerTile=round(mm/280, 4),
                      texelsPerStud=round(self.n*280/mm, 2), resolution=[self.n]*2,
                      maps=maps, source='source.png', preview=preview, roblox=runtime)
        if tints:
            record['optionalTints'] = tints
        if note:
            record['resolutionReason'] = note
        MATERIALS.append(record)


PAINT = {'sage': '#97B4A9', 'slate': '#667889', 'cream': '#FFE9C6'}
GLASS = {'bottle green': '#8CB8A0', 'smoke': '#827F82', 'blue': '#82ADCE'}


def glazing():
    s = Surface(1, 0, [123, 151, 155], 3.9, .118, .005)
    x, y = s.x, s.y
    spots = sat(-s.grain*.55-.55)
    s.r = .105 + spots*.23 + .026*s.streak + .018*s.dust
    s.h += .24*s.noise(21) + .05*s.noise(5) + .06*spots
    s.write('Rain marked glass', 'Glass', 840, 'Opaque shop glazing over dark interiors. Keep streaks upright.', 'SmoothPlastic', GLASS)
    smooth = s.h.copy()
    u = delta(x-4, 16)/8
    s.h += 2.7*np.sqrt(sat(1-u*u))
    s.write('Reeded glass', 'Glass', 192, 'Vertical 12 mm privacy reeds for clinic and stair doors.', 'SmoothPlastic', GLASS)
    s.h = smooth
    a, b = delta(x+y-8, 32), delta(x-y-4, 32)
    wire = np.maximum(band(a, .94), band(b, .94))
    # Embedded reinforcement stays behind the dielectric face.
    s.c = mix(s.c, [56, 69, 68], rgb(wire*.88))
    s.write('Wired safety glass', 'Glass', 160, '20 mm diagonal wire diamonds behind service window glass.', 'SmoothPlastic', GLASS)

    s = Surface(4, 0, [151, 177, 170], 4, .16, .022)
    u, v = delta(x-50, 128), delta(y-50, 128)
    d = box(u, v, 60, 60, 7)
    face = sat(.5-d)
    ripple = s.noise(7)*.55 + s.noise(2)*.09
    s.c += rgb(5*ripple - 32*ridge(d+4, 3) + 11*ridge(d+9, 2))
    s.h += face*(3 + ripple + 2*ridge(d+6, 5)) + 2*sat(-d/4)
    s.layer(1-face, [172, 169, 156]+rgb(s.dust*16), .86, height=s.dust*.19)
    s.joint(ridge(d, 1.5))
    s.write('Pressed glass block', 'Glass', 400, '190 mm hollow blocks with 10 mm mortar beds for stair halls.', 'SmoothPlastic')


def stainless():
    s = Surface(5, 1, [193, 196, 196], 6, .34, .037, 1)
    s.r += .042*s.noise((.3, 9))
    s.h += .042*s.noise((.2, 6))
    return s


def metals():
    s = stainless()
    s.write('Brushed stainless', 'Metal', 420, 'Elevator reveals, storefront rails and appliance trim. Horizontal polish.')
    s = Surface(6, 6, [193, 125, 89], 8, .41, .09, 1)
    red, green, _ = s.raw.transpose(2, 0, 1)
    patina = green-red
    # Keep granular edges while distributing patina more evenly over the repeat.
    fine = patina - blur(patina, 7)
    mottling = s.noise(4) + .45*s.noise(11)
    oxide = sat((fine + 16*mottling - 13)/29)
    s.layer(oxide, [95, 131, 114]+rgb(s.grain*12), .78+s.dust*.08, 0)
    s.m *= sat((red-62)/53)
    s.h += .27*oxide
    s.write('Patinated copper', 'Metal', 448, 'Older market flashing, downspouts and exposed copper fittings.')

    s = Surface(7, 2, [210, 209, 203], 4, .46, .042)
    chips = sat((s.raw[:, :, 0] - s.raw[:, :, 2]-14)/28)
    chips *= sat(1.05 - blur(chips, 3))
    s.layer(chips, [151, 101, 65]+rgb(s.dust*12), .78)
    s.h -= chips*.48
    s.enamel_wear(chips, 2.98)
    s.write('Chipped powder coat', 'Metal', 560, 'Shared frame, railing, gas pipe, cabinet and lightbox return paint.', tints=PAINT | {'gas yellow': '#FFD34F'})

    s = Surface(8, 1, [180, 182, 180], 8, .48, .055, 1)
    x, y = s.x-7, s.y-11
    u, v = delta(x, 32), delta(y, 32)
    sign = 1-2*((np.floor((x+16)/32)+np.floor((y+16)/32)) % 2)
    d = np.hypot((u+v*sign)/19, (u-v*sign)/4.8)
    s.h += 2.6*sat(1.35-d*1.28)
    s.joint(ridge(d-1, .31), .21)
    s.r += .13*sat(d-.5) - .12*sat(1-d)
    s.c += rgb(14*sat(1-d) - 11*sat(s.dust))
    s.write('Raised tread plate', 'Metal', 280, 'Alternating 37 mm embossed lozenges on service steps and hatch covers.')


def doors():
    s = Surface(9, 3, [127, 86, 58], 12, .5, .084)
    x, y = s.x, s.y
    d = abs(delta(x-9, 32))
    s.h -= 2.3*band(d, 1.65, 3)
    s.c += rgb(np.array([1, -6, 4, 0, -3, 6, 2, -5])[((x-9)//32).astype(int)])
    s.layer(band(d, 1.15), [58, 40, 28]+rgb(s.dust*6), .71)
    s.joint(band(d, 2.1, 3), .6)
    s.write('Oak batten door', 'Door', 480, '60 mm vertical veneer strips on café doors and narrow entry surrounds.', 'Wood')

    s = Surface(10, 8, [174, 186, 182], 5, .48, .034)
    d = box(delta(x-128, 256), delta(y-128, 256), 110, 99, 6)
    f = box(delta(x-128, 256), delta(y-128, 256), 96, 86, 4)
    s.h += 2*sat(-d/4) - 2.1*sat(-f/5) - 1.3*ridge(d+6, 1.4) - .8*ridge(f+6, 1.5)
    s.joint(ridge(d+6, 2) + ridge(f+6, 1.6))
    s.c += rgb(s.streak*2 - 10*ridge(d-1, 3))
    s.enamel_wear(ridge(d+3, 2) + ridge(f, 2), 2.85)
    s.write('Pressed steel door', 'Door', 900, 'Stack two stampings on a 900 mm apartment door leaf. Model lock and jamb separately.', tints=PAINT)

    s = stainless()
    scuff = sat((s.noise((.45, 7)) + .68*s.dust - 1.2)*1.6)
    s.r += scuff*.27
    s.c -= rgb(scuff*31)
    s.h -= scuff*.12
    s.screw(delta(x-21, 128), delta(y-16, 224), 3.6, .68)
    s.write('Scuffed kick plate', 'Door', 320, 'One repeat high along the lower door edge. 160 mm screw centers.')


def shutters():
    for perforated in (False, True):
        s = Surface(12, 8, [182, 185, 181], 5, .48, .042)
        x, y = s.x, s.y
        v = delta(y-6, 32)
        lip = ridge(v+2.6, 1.7)
        join = band(v, 1.1)
        s.h += 1.15*cos(v*PI/16) + 2*lip - 2*join - .75*ridge(v-3.2, 1)
        s.joint(join+.35*ridge(v-3.2, 1), .7)
        s.c += rgb(4*s.streak - 17*ridge(v-1, 2) + 4*s.noise((2, 22)))
        s.enamel_wear(lip, 2.81)
        if perforated:
            mid = delta(y-22, 32)
            u = delta(x-4+4*(mid < 0), 8)
            holes = band(np.hypot(u, abs(mid)-4), 2.1)
            s.layer(holes, [34, 39, 41], .86, height=-1.6)
            s.ao *= 1-.7*holes
            s.write('Perforated shutter', 'Shutter', 512, 'Vented 64 mm retail security slats with opaque recesses.', tints=PAINT)
        else:
            s.write('Interlocking shutter', 'Shutter', 512, '64 mm horizontal rolling slats for closed alley shops.', tints=PAINT)


def condenser():
    s = Surface(14, 8, [206, 204, 193], 4.6, .48, .028, n=512)
    x, y = s.x-128, s.y-128
    radius, theta = np.hypot(x, y), np.arctan2(y, x)
    inside = band(radius, 115, .5)
    s.h += 1.4*ridge(radius-117, 1.9) - 1.2*ridge(radius-120, .8)
    s.joint(ridge(radius-120, 1.1))
    # Recessed coil, three swept polymer blades, central bearing and wire cage.
    coil = band(delta(x, 2), .34, .52)
    s.layer(inside, [29, 33, 34]+rgb(coil*31+s.dust*2), .58, coil, -3+.3*coil)
    t = sat((radius-19)/90)
    sweep = delta(theta - .85*t*t + .29*t, 2*PI/3)
    blade = sat((.62 - .32*t + .13*sin(PI*t) - abs(sweep))*radius+.5)
    blade *= sat(107-radius-23*sweep**2)
    s.layer(blade, [60, 65, 64]+rgb(4*s.dust+3*s.streak), .54, height=-2+.7*sweep)
    s.layer(band(radius, 21), [71, 75, 74]+rgb(s.dust*4), .56, height=-1.2)
    s.ao *= 1 - inside*(.47 - .21*blade)
    spoke = band(radius*sin(theta*6)/6, .95, .55) * inside
    ring_dist = delta(radius-22, 5)
    rings = band(ring_dist, .76, .56)*band(radius-67, 46, .5)
    guard = np.maximum(spoke, rings)
    s.layer(guard, [190, 189, 179]+rgb(s.streak*6+s.dust*7), .48+.04*s.dust, height=.45 + .55*rings)
    s.ao = mix(s.ao, .98, guard)
    s.c -= rgb(spoke*(1-rings)*15)
    s.layer(band(radius, 19), [206, 202, 189]+rgb(s.grain*5), .45,
            height=1.5+.72*ridge(radius-16, 1.2))
    s.ao = mix(s.ao, .98, band(radius, 19))
    s.joint(ridge(radius-14, .7), .29)
    s.screw(abs(x)-111, abs(y)-111, 2.15, .73)
    s.write('Condenser fan guard', 'AC', 560, 'One square per outdoor split unit. Static opaque insert for mid-distance LOD.',
            note='At 256 px the 3.3 mm guard wires are 1.5 pixels wide and the recessed coil pitch only two. 512 resolves both.')


def cooling():
    condenser()
    s = Surface(15, 1, [151, 162, 165], 7, .47, .043, 1)
    x, y = s.x, s.y
    bend = .36*s.noise(5) + .52*sat(s.noise(8)-1)*s.noise(2)
    fin = delta(x-2+bend, 4)
    tube = delta(y-20, 64)
    gap = band(fin, .96, .87)
    s.h += .88*cos(PI*fin/2) + .35*ridge(tube, 6)
    s.layer(gap, [43, 52, 54]+rgb(5*s.dust + 28*ridge(tube, 6)), .68, .28)
    s.ao *= 1 - gap*.62
    s.write('Aluminium coil fins', 'AC', 128, '2 mm vertical fin pitch on condenser intakes and rear coils.')

    s = Surface(16, 8, [212, 210, 200], 5, .47, .03)
    u, v = delta(x-64, 128), delta(y-8, 32)
    d = box(u, v, 56, 10, 7)
    opening = sat(-d)*band(v-7, 2.9)
    s.h += sat(-d/3)*sat((v+10)/15)*4.3 - opening*1.7
    s.layer(opening, [48, 50, 47]+rgb(s.dust*6), .75)
    s.joint(opening, .69)
    s.c -= rgb(ridge(d, 1.5)*sat(.2+v/8)*16)
    s.enamel_wear(ridge(v-3.7, .9)*sat(-d), 2.93)
    s.write('Louvered AC casing', 'AC', 320, '140 mm pressed exhaust louvers on side covers and meter cupboards.', tints=PAINT)


def utilities():
    s = Surface(17, 8, [169, 181, 178], 4.5, .52, .04)
    x, y = s.x, s.y
    u, v = x-128, y-128
    d = box(u, v, 115, 115, 4)
    s.h += 1.5*sat(-d/3) - 1.5*ridge(d, 1.2)
    s.joint(ridge(d, 1.6), .77)
    s.c -= rgb(54*ridge(d, 1.25) + 3*s.streak)
    # Folded barrel hinges and a recessed service latch.
    a, b = u+115, abs(v)-76
    hinge = sat(.5-box(a, b, 4.6, 15, 1))
    s.h += hinge*(2.3 + 2*ridge(a, 3) - 1.2*ridge(b, .75))
    s.c -= rgb(hinge*(15+48*ridge(b, .8)))
    s.ao = mix(s.ao, .96, hinge)
    latch = np.hypot(u-92, v)
    s.h -= ridge(latch, 10)*2.5
    s.joint(ridge(latch-10, 1.3))
    s.screw(u-92, v, 6.5, .14)
    s.enamel_wear(ridge(d+2, 1.7) + hinge*.8, 2.97)
    s.write('Utility access panel', 'Utility', 420, 'Lockable inspection doors on stacked telecom and distribution cabinets.', tints=PAINT)

    s = stainless()
    u = delta(x-12, 32)
    v = delta(y-32, 64)
    d = box(u, v, 5.3, 21, 5)
    s.h -= 1.85*sat(1-d/2) + .8*ridge(u-13, 1.7)
    s.layer(sat(.5-d), [42, 45, 44]+rgb(s.dust*4), .74)
    s.joint(sat(1-d/2), .66)
    s.write('Slotted cable tray', 'Utility', 192, '8 × 32 mm punched slots along wiring runs. Use geometry for visible edges.')

    s = Surface(19, 2, [217, 166, 47], 6, .57, .056)
    black = band(delta(x+y-32, 128), 32)
    s.layer(black, [46, 46, 42]+rgb(s.grain*4), .61+.05*s.dust)
    loss = sat(-s.grain*.72 - 1.15 + .25*s.dust)
    s.layer(loss, [142, 136, 119]+rgb(12*s.dust), .75)
    s.h -= .22*loss
    s.write('Hazard stripe paint', 'Utility', 424, '75 mm diagonal bands on basement bollards, transformer curbs and corner guards.', 'SmoothPlastic')


def roofs():
    s = Surface(20, 5, [76, 119, 100], 7.4, .58, .068)
    x, y = s.x, s.y
    cracks = sat((s.grain-1.25)*.7)
    s.h -= cracks*.39
    s.r += cracks*.22
    s.c += rgb(2.6*s.noise(12))
    s.write('Jade polyurethane', 'Rooftop', 1120, 'Sun-faded liquid waterproofing on villa roofs and parapet upstands.', 'SmoothPlastic')

    s = Surface(21, 4, [69, 68, 67], 13, .88, .23)
    v = delta(y-28, 256)
    s.h += .95*sat(v+.5)*exp(-abs(v)/20)
    s.joint(ridge(v, 1.15), .48)
    s.c -= rgb(13*ridge(v+1, 2.1))
    s.write('Mineral cap sheet', 'Rooftop', 900, 'Torch-on bitumen with 900 mm exposed courses for lift overruns.', 'Asphalt')

    s = stainless()
    u, v = delta(x-128, 256), delta(y-128, 256)
    d = box(u, v, 114, 114, 14)
    # Cold-pressed tank plate. Broad dome is relief only, no lighting in color.
    radial = np.hypot(u, v)
    ribs = ridge(abs(u)-abs(v), 8)*sat((radial-65)/18)
    s.h += 4*sat(-d/12) + 15*sat(1-(radial/97)**2)**1.6
    s.h += 3*ribs*sat(-d/6) + 1.7*ridge(radial-86, 4) - ridge(d+3, 2)
    s.joint(ridge(d, 2) + .56*ridge(radial-91, 2))
    s.c -= rgb(5*s.streak + 6*ridge(d, 4))
    s.screw(delta(x-32, 64), abs(v)-121, 2.7, .68)
    s.screw(abs(u)-121, delta(y-32, 64), 2.7, -.57)
    s.write('Water tank cassette', 'Rooftop', 1000, 'One pressed square per meter of sectional stainless roof tank. Model silhouette separately.')


def pipes():
    s = Surface(23, 8, [198, 196, 185], 5.6, .44, .03)
    y = s.y
    v = delta(y-68, 256)
    socket = band(v, 24, 2.6)
    rim = ridge(abs(v)-22, 1.25)
    s.h += 2.4*socket + .87*rim - .8*ridge(v+25, 1)
    s.c -= rgb(3*s.streak + 30*ridge(v+25, 1.4) + 7*socket)
    s.joint(ridge(abs(v)-25, 1.3), .56)
    s.write('PVC socket pipe', 'Pipe', 320, 'One wrap around 102 mm OD. Use once at a coupling and crop the plain interval for straight runs.', 'SmoothPlastic', PAINT)

    s = Surface(24, 1, [198, 197, 188], 6, .39, .054, 1)
    v = delta(y+s.x/4-10, 64)
    crease = abs(s.noise(4)+.24*s.noise(1))
    fold = ridge(crease, .28)
    s.h += .25*fold + .2*s.noise(3) + .98*sat(v+.5)*exp(-abs(v)/7)
    s.c -= rgb(9*fold + 17*ridge(v, 1))
    s.r += .11*fold
    s.joint(ridge(v, 1.2))
    s.write('Foil spiral jacket', 'Pipe', 224, 'Four 56 mm foil tape laps per wrap on insulated refrigerant lines.')

    s = Surface(25, 7, [48, 49, 48], 3.4, .61, .046)
    v = delta(y-4, 16)
    s.h += 2.7*band(v, 4, 4)
    s.joint(band(v-8, 2.6, 3), .43)
    s.c += rgb(5*band(v, 4, 3))
    s.r -= .13*band(v, 4, 3)
    s.write('Flexible conduit', 'Pipe', 80, '5 mm ring pitch on 25 mm electrical hose. Orient bands across the axis.', 'SmoothPlastic')


def signs():
    s = Surface(26, 8, [228, 224, 211], 4, .28, .014)
    x, y = s.x, s.y
    s.c += rgb(2.2*s.streak)
    s.write('Opal acrylic', 'Sign', 700, 'Unlettered projecting lightboxes. Overlay Hangul and illumination separately.', 'SmoothPlastic',
            {'pharmacy': '#63C69B', 'cobalt': '#487DC4', 'vermilion': '#FF5D43'})

    s = Surface(27, 7, [37, 39, 39], 2.8, .59, .048)
    u, v = delta(x-8, 16), delta(y-7, 16)
    d = np.hypot(u, v)
    s.h += 2*sat(1-(d/5)**2) + .88*ridge(d-5.6, .8) + 1.8*ridge(v+5, .87)
    s.joint(ridge(d-4, 1), .54)
    s.layer(band(d, 3.35), [121, 118, 107]+rgb(4*s.dust), .21+.03*s.dust)
    s.layer(band(d, 1.6), [171, 153, 92]+rgb(s.grain*6), .24)
    s.write('LED sign matrix', 'Sign', 160, 'Unlit 10 mm pitch outdoor display with visors. Add content at the sign level.', 'SmoothPlastic')

    s = Surface(28, 8, [219, 216, 208], 4, .51, .022)
    weave = cos(x*PI/2)*cos(y*PI/2)
    s.h += .13*weave + .34*s.noise((19, 3))
    s.r += weave*.07
    s.c += rgb(weave*9 + 3*s.streak)
    s.write('Woven sign vinyl', 'Sign', 128, 'Close-up PVC scrim for tensioned banners and long fascias.', 'Fabric',
            {'ochre': '#F6AE48', 'indigo': '#475489', 'sea green': '#3D9886'})


def details():
    s = Surface(29, 7, [206, 151, 52], 6, .72, .092)
    x, y = s.x, s.y
    d = np.hypot(delta(x-32, 64), delta(y-32, 64))
    stud = sat((12.4-d)/3.7)
    s.h += 4.2*stud - 1.6*ridge(np.maximum(abs(x-128), abs(y-128))-127, 1.6)
    s.joint(ridge(d-12, 1.9), .24)
    s.joint(ridge(np.maximum(abs(x-128), abs(y-128))-127, 1.7), .53)
    s.r -= stud*.19
    s.c += rgb(9*stud - 9*ridge(d-12, 2))
    s.write('Tactile warning tile', 'Detail', 300, '300 mm entrance warning tile with sixteen domes. For scenery only.', 'Concrete')

    s = Surface(30, 7, [68, 77, 75], 5.3, .57, .06)
    u, v = delta(x+2*y-17, 64), delta(x-2*y-3, 64)
    gap = sat((np.minimum(abs(u), abs(v))-6)/2)
    s.h += .12*np.where(abs(u)<abs(v), u, -v)*(1-gap)
    s.layer(gap, [24, 27, 27]+rgb(s.dust*2), .79, height=-2.2)
    s.joint(gap, .63)
    s.write('Expanded mesh', 'Detail', 192, 'Painted 48 × 24 mm diamonds over a dark backing on security screens.', tints=PAINT)

    s = Surface(31, 7, [76, 74, 70], 9, .62, .14, .68)
    d = box(delta(x-10, 32), delta(y-64, 128), 6.8, 51, 5)
    rust = sat((s.raw[:, :, 0]-s.raw[:, :, 2]-10)/23)
    s.layer(rust, [132, 80, 45]+rgb(8*s.grain), .88)
    s.layer(sat(.5-d), [28, 27, 24]+rgb(s.dust*3), .87, height=-3)
    s.joint(sat(1-d/3), .78)
    s.h -= 1.23*ridge(d-1, 2)
    s.write('Iron trench grate', 'Detail', 300, 'Opaque cast drain insert for shop thresholds and basement ramps.')

    s = Surface(32, 8, [209, 197, 173], 6, .77, .046)
    stripe = band(delta(x-48, 128), 32)
    s.layer(stripe, [119, 63, 54]+rgb(s.grain*5 + 3*s.streak), .79+.03*s.dust)
    thread = sin(PI*x/2)*sin(PI*y/2)
    seam = delta(x-81, 256)
    stitch = ridge(abs(seam)-2, .76)*band(delta(y, 4), 1.3)
    s.h += .17*thread + .9*ridge(seam, 4) - .35*stitch
    s.c += rgb(thread*11 - 26*stitch + s.noise((21, 2))*3)
    s.write('Striped market canvas', 'Detail', 400, '100 mm stripes along the fall of retractable street market awnings.', 'Fabric')


if __name__ == '__main__':
    from sheet import contact_sheet
    for folder in ('roblox', 'previews'):
        (ROOT/folder).mkdir(exist_ok=True)
    for group in (glazing, metals, doors, shutters, cooling, utilities, roofs, pipes, signs, details):
        group()
    manifest = dict(version=1, resolution=[256, 256],
                    colorSpace=dict(baseColor='sRGB', normal='linear tangent +Y', orm='linear'),
                    orm=dict(r='ambient occlusion', g='roughness', b='metalness'),
                    metersPerStud=.28, contactSheet='previews/prop-materials.png',
                    materials=MATERIALS)
    (ROOT/'manifest.json').write_text(json.dumps(manifest, indent=2, ensure_ascii=False)+'\n')
    contact_sheet(ROOT, manifest)
    print(f'{len(MATERIALS)} materials, {len(SHARED)} unique runtime maps')
