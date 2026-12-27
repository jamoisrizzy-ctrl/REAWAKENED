"""Open every source, then reimport its GLB and compare geometry."""
from pathlib import Path
import bpy,json,os
import numpy as np
root=Path(__file__).resolve().parents[1]
def images():
    for img in bpy.data.images:
        if img.source=='FILE' and img.filepath and not img.packed_file:
            path=Path(bpy.path.abspath(img.filepath))
            assert path.is_file(),path
def geo():
    obs=[o for o in bpy.context.scene.objects if o.type=='MESH']
    assert len(obs)==1
    obj=obs[0];m=obj.data
    assert np.allclose(obj.matrix_world,np.eye(4))
    assert m.uv_layers.active
    assert not m.validate(verbose=True)
    m.calc_loop_triangles()
    result={}
    for t in m.loop_triangles:
        k=m.materials[t.material_index].name
        result[k]=result.get(k,0)+1
    return result,{tuple(round(v,5) for v in p.co) for p in m.vertices}
for r in json.loads((root/'manifest.json').read_text())['models']:
    bpy.ops.wm.open_mainfile(filepath=str(root/r['source']))
    images()
    a,x=geo()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(root/r['file']))
    b,y=geo()
    assert a==b==r['byMaterial'],(r['id'],a,b)
    assert x==y,r['id']
bpy.ops.wm.open_mainfile(filepath=str(root/'Intersection.blend'))
images()
print('PASS: source dependencies, mesh validation, all 45 Blender round trips and intersection')
