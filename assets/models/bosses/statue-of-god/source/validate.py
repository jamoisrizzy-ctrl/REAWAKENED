"""Run with blender -b --python-exit-code 1 -P source/validate.py."""
from pathlib import Path
import bpy, os, json, struct
os.chdir(Path(__file__).resolve().parents[1])
clips={f.stem for f in Path("animations").glob("*.fbx")}
assert len(clips)==8
for f in sorted(Path("exports").glob("*.glb")):
    b=f.read_bytes()
    n=struct.unpack_from("<I",b,12)[0]
    g=json.loads(b[20:20+n])
    acc=g['accessors']
    triangles=sum(acc[p['indices']]['count']//3 for m in g['meshes'] for p in m['primitives'])
    boss="Statue" in f.name
    assert triangles<=(20000 if boss else 5000)
    assert len(g["images"])==3
    assert bool(g.get("skins"))==boss
    if boss:
        assert len(g["skins"][0]["joints"])==22
        for m in g['meshes']:
            for p in m['primitives']:
                assert {'POSITION','NORMAL','TEXCOORD_0','JOINTS_0','WEIGHTS_0'} <= set(p['attributes'])
                assert 'WEIGHTS_1' not in p['attributes']
    if f.stem=='StatueOfGod':
        assert {a['name'] for a in g['animations']}==clips
        for a in g['animations']:
            for ch in a['channels']:
                if ch['target']['path']!='weights':continue
                name=g['nodes'][ch['target']['node']]['name']
                key=acc[a['samplers'][ch['sampler']]['output']]
                buf=g['bufferViews'][key['bufferView']]
                values=struct.unpack_from("<%df"%key["count"],b,28+n+buf.get('byteOffset',0)+key.get('byteOffset',0))
                if a['name']=='SinisterSmile' and name=='Visage':assert (values[0],values[-1])==(0,1)
                if a['name']=='Rise' and name!='Visage':assert (values[0],values[-1])==(1,0)
    print(f,triangles,'triangles')
for f in sorted([*Path("animations").glob("*.fbx"),*Path("exports").glob("*.fbx")]):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(f))
    objects=bpy.context.scene.objects
    if f.stem=="StoneThrone":
        assert len(objects)==1 and objects[0].type=='MESH'
        continue
    assert len(objects["StatueOfGod"].data.bones)==22
    assert "StoneThrone" not in objects
    for o in objects:
        if o.type!="MESH":continue
        assert all(1<=len(v.groups)<=4 and abs(sum(g.weight for g in v.groups)-1)<.0001 for v in o.data.vertices)
        sk=o.data.shape_keys
        if not sk or f.stem not in clips:continue
        fc=sk.animation_data.action.fcurves[0]
        v=(fc.keyframe_points[0].co.y,fc.keyframe_points[-1].co.y)
        if f.stem in ("SinisterSmile","EyeBeamCharge") and o.name=="Visage": assert v==(0,1),(f,v)
        if f.stem=="Rise" and o.name!="Visage": assert v==(1,0),(f,v)
    print("Passed",f)
print("All exports passed")
