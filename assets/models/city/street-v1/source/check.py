"""Read-only verification, Python 3.11+ with NumPy and Pillow."""
from pathlib import Path
from hashlib import sha256
import struct,json
import numpy as np
from PIL import Image
root=Path(__file__).resolve().parents[1]
pack=json.loads((root/'manifest.json').read_text())
mats=pack['materials']
models=pack['models']
def verify(r):
    raw=(root/r['file']).read_bytes()
    assert sha256(raw).hexdigest()==r['sha256']
    sig,version,size,h,kind=struct.unpack_from('<4sIII4s',raw)
    assert (sig,version,size,kind)==(b'glTF',2,len(raw),b'JSON')
    doc=json.loads(raw[20:20+h])
    assert struct.unpack_from('<I4s',raw,20+h)==(len(raw)-28-h,b'BIN\0')
    assert len(doc['nodes'])==1 and doc['nodes'][0]['mesh']==0
    def block(i):
        v=doc['bufferViews'][i]
        a=v['byteOffset'];b=a+v['byteLength']
        assert a%4==0 and b<=doc['buffers'][0]['byteLength']
        return raw[28+h+a:28+h+b]
    def read(i):
        rec=doc['accessors'][i]
        x=np.frombuffer(block(rec['bufferView']),dtype={5126:'<f4',5123:'<u2'}[rec['componentType']])
        assert np.isfinite(x).all()
        return x.reshape(rec['count'],-1)
    points=[]
    for p in doc['meshes'][0]['primitives']:
        mat=doc['materials'][p['material']]
        k=mat['name']
        assert r['id'] in mats[k]['models']
        settings=mat['pbrMetallicRoughness']
        for name,ref in [('baseColor',settings['baseColorTexture']),('normal',mat['normalTexture']),('orm',settings['metallicRoughnessTexture'])]:
            image=doc['images'][doc['textures'][ref['index']]['source']]
            assert block(image['bufferView'])==(root/mats[k]['maps'][name]).read_bytes()
        ids=read(p['indices']).reshape(-1,3)
        assert len(ids)==r['byMaterial'][k]
        pts,norm,uv=[read(p['attributes'][attr]).astype(float) for attr in ('POSITION','NORMAL','TEXCOORD_0')]
        assert np.allclose(np.linalg.norm(norm,axis=1),1,atol=1e-5)
        points.append(pts)
        a,b,c=pts[ids].transpose(1,0,2)
        cross=np.cross(b-a,c-a)
        assert (np.linalg.norm(cross,axis=1)>1e-11).all(),r['id']
        assert (np.sum(cross*norm[ids[:,0]],axis=1)>0).all(),r['id']
        a,b,c=uv[ids].transpose(1,0,2)
        det=np.linalg.det(np.stack([b-a,c-a],axis=1))
        assert (abs(det)>1e-12).all(),(r['id'],k,min(abs(det)))
        if k=='seoul-wayfinding':assert uv.min()>=0 and uv.max()<=1
        if r['group'] in ('RD','SW','MK'):
            ratio=np.sqrt(abs(det)/np.linalg.norm(cross,axis=1))*mats[k]['repeat_m']
            assert np.max(abs(ratio-1))<.02,(r['id'],k,ratio.min(),ratio.max())
    points=np.vstack(points)[:,[0,2,1]]*[1,-1,1]
    assert np.allclose([points.min(0),points.max(0)],r['bounds_m'],atol=1e-5)
    if r['group']=='RD':assert list(r['byMaterial'])==['street-asphalt']
    if r['group']=='SW':assert 'weathered-gray-concrete' in r['byMaterial']
    assert len(r['byMaterial'])<=3
    assert (root/r['source']).exists()
    with Image.open(root/r['preview']) as im:im.verify()
    return points
assert len(models)==len(set(r['id'] for r in models))==45
verts={r['id']:verify(r) for r in models}
# Confirm matching plan edges on both sides of the bend and all junction quadrants.
def edge(code,rad):
    p=verts[code]
    return {tuple(np.round(x,5)) for x in p[np.isclose(np.linalg.norm(p[:,:2],axis=1),rad),:2]}
for sw,rad in [('SW06',4),('SW07',12)]:
    assert edge(sw,rad)==edge('RD08',rad) and len(edge(sw,rad))==17
for sx in (-1,1):
    for sy in (-1,1):
        for x,y in edge('SW05',2):
            point=np.array([(6-x)*sx,(6-y)*sy,0])
            assert np.linalg.norm(verts['RD07']-point,axis=1).min()<1e-5
            if sy==1:assert np.linalg.norm(verts['RD06']-point,axis=1).min()<1e-5
for k,m in mats.items():
    assert m['models']==[r['id'] for r in models if k in r['byMaterial']]
    for ch,f in m['maps'].items():
        if f:
            with Image.open(root/f) as im:assert im.size==(m['resolution'],)*2
    if m['source']=='source/textures.py':
        orm=np.array(Image.open(root/m['maps']['orm']))
        assert np.array_equal(orm[:,:,1],np.array(Image.open(root/m['maps']['roughness'])))
print('PASS: 45 GLBs, map bytes, geometry, UVs, normals, placement edges, previews and manifest')
print('Triangles:',sum(r['triangles'] for r in models),'max:',max(r['triangles'] for r in models))
print('Slots:',sum(len(r['byMaterial']) for r in models),'library materials:',len({m['slug'] for m in mats.values() if m['source']!='source/textures.py'}))
