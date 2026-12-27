"""Read-only asset checks. Run with python check.py from any working directory."""
import json
from collections import Counter
from hashlib import sha256
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read(path, size, mode='RGB'):
    p = ROOT / path
    require(p.resolve().is_relative_to(ROOT), path)
    with p.open('rb') as f:
        header = f.read(26)
    require(header[24:26] == bytes((8, 2 if mode == 'RGB' else 0)), f'{path} expected opaque {mode}8')
    with Image.open(p) as im:
        require(im.format == 'PNG' and im.mode == mode and im.size == size, f'{path} format or size')
        require('transparency' not in im.info, f'{path} tRNS chunk')
        return np.array(im)


def seams(pixels, path):
    # Compare wrap to regular differences, including peaks from periodic hardware.
    # A small absolute floor avoids false positives on rare paint chips.
    worst = 0
    for axis in (0, 1):
        a = pixels.astype(float)
        lines = abs(a - np.roll(a, 1, axis)).mean(axis=1-axis)
        edge, rest = lines[0], lines[1:]
        mean = rest.mean(axis=0)
        limit = np.maximum(3*mean, 1.35*np.percentile(rest, 99, axis=0)) + 2
        require((edge <= limit).all(), f'{path} axis {axis} wrap {edge} exceeds {limit}')
        worst = max(worst, edge.mean()/max(.1, mean.mean()))
    return worst


def main():
    pack = json.loads((ROOT/'manifest.json').read_text())
    items = pack['materials']
    city = json.loads((ROOT.parent/'city/manifest.json').read_text())['materials']
    require(len(items) == len({m['slug'] for m in items}) == 32, 'Expected 32 unique materials')
    require(pack['metersPerStud'] == .28, 'Scale')
    require({m['slug'] for m in items}.isdisjoint(m['slug'] for m in city), 'City slug collision')
    known = {sha256((ROOT.parent/'city'/m['maps']['baseColor']).read_bytes()).digest() for m in city}
    expected = {pack['contactSheet'], 'source.png'}
    read(pack['contactSheet'], (1248, 2840))
    read('source.png', (1254, 1254))
    uploads = {}
    surfaces = set()
    for i, item in enumerate(items, 1):
        slug = item['slug']
        mm = item['tileMillimeters']
        n = 512 if slug == 'condenser-fan-guard' else 256
        require(item['resolution'] == [n, n] and (n == 256 or item['resolutionReason']), slug)
        require(item['id'] == i and item['source'] == 'source.png' and item['use'], slug)
        require(item['studsPerTile'] == round(mm/280, 4) and item['texelsPerStud'] == round(n*280/mm, 2), slug)
        paths = item['maps']
        require(paths == {k: f'{slug}/{k.lower()}.png' for k in ('baseColor', 'normal', 'orm')}, slug)
        expected.update(paths.values())
        require(sha256((ROOT/paths['baseColor']).read_bytes()).digest() not in known, f'City copy in {slug}')
        maps = {k: read(p, (n, n)) for k, p in paths.items()}
        signature = sha256(b''.join(a.tobytes() for a in maps.values())).digest()
        require(signature not in surfaces, f'Duplicate finish {slug}')
        surfaces.add(signature)
        ratio = max(seams(a, paths[k]) for k, a in maps.items())
        normal = maps['normal']/127.5-1
        error = abs(np.linalg.norm(normal, axis=2)-1).max()
        require((normal[:, :, 2] > 0).all() and error < .007, f'{slug} bad tangent normals')
        require(np.ptp(normal[:, :, :2], axis=(0, 1)).max() > .01 and
                np.ptp(maps['baseColor'], axis=(0, 1)).max() > 0, f'{slug} blank')
        if slug == 'flexible-conduit':
            # The top of every raised ring faces +Y and the bottom faces -Y.
            green = normal[:, :, 1]
            require(green[0::16].mean() > .4 and green[7::16].mean() < -.4, 'Inverted green channel')
        maps['roughness'], maps['metalness'] = maps['orm'][:, :, 1], maps['orm'][:, :, 2]
        require(np.ptp(maps['roughness']) > 0, f'{slug} blank roughness')
        for k in ('baseColor', 'normal', 'roughness', 'metalness'):
            path = item['roblox'][k]
            if k == 'metalness' and not maps[k].any():
                require(path is None, f'{slug} redundant black metalness')
                continue
            require(path, f'{slug} missing {k}')
            expected.add(path)
            data = read(path, (n, n), 'RGB' if maps[k].ndim == 3 else 'L')
            require(np.array_equal(data, maps[k]), f'{slug} wrong Roblox {k}')
            digest = sha256(data.tobytes()).digest()
            require(uploads.setdefault(digest, (path, n)) == (path, n), f'{path} duplicate runtime asset')
        expected.add(item['preview'])
        preview = read(item['preview'], (960, 960))
        tile = Image.fromarray(maps['baseColor']).resize((96, 96), Image.Resampling.LANCZOS)
        require(np.array_equal(preview, np.tile(tile, (10, 10, 1))), f'{slug} stale 10x10 preview')
        print(f'{i:02}  {slug:24} max wrap/mean {ratio:.2f}    normal length error {error:.5f}')
    disk = {p.relative_to(ROOT).as_posix() for p in ROOT.rglob('*.png')}
    require(disk == expected, f'Unexpected or missing PNGs {disk ^ expected}')
    print(f'PASS  {len(items)} materials, {len(disk)} PNGs, {len(uploads)} unique uploads',
          dict(Counter(n for path, n in uploads.values())))


if __name__ == '__main__':
    main()
