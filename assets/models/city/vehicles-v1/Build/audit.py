"""Read each final container, check axes, maps, extents and indexed geometry."""
from pathlib import Path
import struct,json,csv,hashlib
import numpy as np
from PIL import Image
validation=json.load(open('Validation.json'))
reports=validation['reports']
assert len(reports)==30 and not any(r['numErrors']+r['numWarnings'] for r in reports.values())
def digest(d):return hashlib.sha256(d).hexdigest()
textures={}
for f in sorted(Path('Textures').glob('*.png')):
    im=Image.open(f)
    assert im.size==(512,512)
    textures[f.stem]=dict(bytes=f.stat().st_size,sha256=digest(f.read_bytes()),size=im.size,mode=im.mode)
types=['Sedan']*4+['SUV']*3+['Bus']*2+['Commercial']*4+['Two-wheeler']*2
budgets={'Sedan':[10000,2800],'SUV':[10000,2800],'Commercial':[10000,2800],'Bus':[12000,3400],'Two-wheeler':[5500,1900]}
rows=[]
assets=[]
files=sorted(Path('GLB').glob('LOD?/*.glb'))
for file in files:
    raw=file.read_bytes()
    signature,ver,size,n,magic=struct.unpack_from('<4sIIII',raw)
    assert signature==b'glTF' and ver==2 and size==len(raw)
    g=json.loads(raw[20:20+n])
    assert len(g['materials'])==1 and len(g['images'])==2
    data=raw[28+n:]
    def getbuf(j):
        v=g['bufferViews'][j];start=v['byteOffset']
        return data[start:start+v['byteLength']]
    def read(j):
        a=g['accessors'][j]
        return np.frombuffer(getbuf(a['bufferView']),dtype={5123:'<u2',5126:'<f4'}[a['componentType']]).reshape(a['count'],-1)
    for img in g['images']:assert digest(getbuf(img['bufferView']))==textures[img['name']]['sha256']
    meshes=[]
    for mesh in g['meshes']:
        prim=mesh['primitives'][0];xyz=read(prim['attributes']['POSITION'])
        idx=read(prim['indices']).reshape(-1,3)
        assert len(set(idx.ravel()))==len(xyz)
        a,b,c=xyz[idx].transpose(1,0,2)
        areas=np.linalg.norm(np.cross(b-a,c-a),axis=1)
        assert np.all(areas>0)
        meshes.append((xyz,len(idx)))
    bounds=[];tris=0;parts=[]
    for node in g['nodes'][1:]:
        xyz,t=meshes[node['mesh']]
        if 'rotation' in node:
            assert node['rotation']==[0,1,0,0]
            xyz=xyz*[-1,1,-1]
        xyz=xyz+node.get('translation',[0,0,0])
        bounds.append(xyz);tris+=t
        xyz0=node.get('translation',[0,0,0])
        parts.append(dict(name=node['name'],triangles=t,mesh_id=node['mesh'],origin_m=[round(v,5) for v in xyz0]))
    z=np.vstack(bounds)
    assert abs(z[:,1].min())<.0001 and z[:,1].max()>1
    w,h,l=map(lambda x:round(float(x),3),np.ptp(z,axis=0))
    ix=int(file.name[:2])-1
    level=int(file.parent.name[-1])
    assert tris<=budgets[types[ix]][level]
    axles=[p['origin_m'][2] for p in parts[1:]]
    assert min(axles)<0<max(axles)
    summary=dict(id=file.stem,category=types[ix],lod=level,triangles=tris,provisional_cap=budgets[types[ix]][level],body_triangles=parts[0]['triangles'],stored_triangles=sum(t for xyz,t in meshes),stored_vertices=sum(len(xyz) for xyz,t in meshes),mesh_nodes=len(parts),mesh_resources=len(meshes),materials=len(g['materials']),length_m=l,width_m=w,height_m=h,wheelbase_m=round(max(axles)-min(axles),3),glb_bytes=len(raw),file=str(file))
    rows.append(summary)
    assets.append(dict(**summary,sha256=digest(raw),parts=parts))
assert len(rows)==30
for hi,lo in zip(rows[:15],rows[15:]):
    assert hi['id']==lo['id'] and hi['wheelbase_m']==lo['wheelbase_m']
    assert hi['triangles']>lo['triangles']
    print(hi['id'],hi['triangles'],lo['triangles'],hi['length_m'],hi['width_m'],hi['height_m'])
with open('Optimization.csv','w') as f:
    out=csv.DictWriter(f,fieldnames=rows[0].keys());out.writeheader();out.writerows(rows)
totals=[sum(r['triangles'] for r in rows if r['lod']==lev) for lev in (0,1)]
print('TOTAL',totals,'reduction',100-100*totals[1]/totals[0])
json.dump(dict(title='REAWAKENED Vehicle Pack V1',units='metres',glb_axes=dict(up='+Y',forward='-Z',right='+X'),provisional_budgets=budgets,fleet_triangles=totals,images=textures,assets=assets),open('Optimization.json','w'),indent=2)
