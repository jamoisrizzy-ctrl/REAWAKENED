"""Optional. Create UV-only GLB copies so Studio doesn't import embedded image copies.
The original GLBs are left intact. Assign the shared maps in Studio afterwards.
"""
from pathlib import Path
import struct,json
for src in sorted(Path('GLB').glob('LOD?/*.glb')):
    raw=src.read_bytes()
    n=struct.unpack_from('<I',raw,12)[0]
    g=json.loads(raw[20:20+n])
    assert [entry['bufferView'] for entry in g['images']]==[0,1]
    start=g['bufferViews'][2]['byteOffset']
    buf=raw[28+n+start:]
    g['bufferViews']=g['bufferViews'][2:]
    for entry in g['bufferViews']:entry['byteOffset']-=start
    for entry in g['accessors']:entry['bufferView']-=2
    g['buffers'][0]['byteLength']=len(buf)
    del g['images'],g['textures']
    g['materials'][0]['pbrMetallicRoughness']={'metallicFactor':0,'roughnessFactor':.35}
    meta=json.dumps(g,separators=(',',':')).encode()
    meta+=b' '*((-len(meta))%4)
    dest=Path('StudioUV')/src.parent.name/src.name
    dest.parent.mkdir(parents=True,exist_ok=True)
    with dest.open('wb') as f:
        f.write(struct.pack('<4sIIII',b'glTF',2,28+len(meta)+len(buf),len(meta),0x4e4f534a));f.write(meta)
        f.write(struct.pack('<I4s',len(buf),b'BIN\0'));f.write(buf)
