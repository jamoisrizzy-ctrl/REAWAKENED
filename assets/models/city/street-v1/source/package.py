"""Pack referenced library assets once, retaining Blender-relative paths."""
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import json,sys
root=Path(__file__).resolve().parents[1]
base=root.parents[3]
pack=json.loads((root/'manifest.json').read_text())
files={p for p in root.rglob('*') if p.is_file() and p.suffix in {'.py','.md','.blend','.glb','.html','.json','.csv','.png','.jpg'}}
for m in pack['materials'].values():
    for path in m['maps'].values():
        if path:files.add((root/path).resolve())
for lib in ['city','props']:files.add(base/'assets/materials'/lib/'manifest.json')
files.add(base/'assets/materials/props/mineral-cap-sheet/basecolor.png')
with ZipFile(sys.argv[1],'w',compression=ZIP_DEFLATED,compresslevel=6) as z:
    z.writestr('START.html','<!doctype html><meta charset="utf-8"><title>REAWAKENED</title><meta http-equiv="refresh" content="0; url=assets/models/city/street-v1/index.html"><a href="assets/models/city/street-v1/index.html">Open the Street Pack V1 catalog</a>')
    z.writestr('START.txt','Extract the full archive. Open START.html or go to assets/models/city/street-v1/ for the models, Blender sources, example scene and import guide. Keep assets/materials/ alongside assets/models/ for shared Blender textures.\n')
    for f in sorted(files):z.write(f,f.relative_to(base))
with ZipFile(sys.argv[1]) as z:
    assert z.testzip() is None
    print('Verified',len(z.namelist()),'archive entries.')
