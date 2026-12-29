"""Run inside Blender with --python-exit-code 1 from the asset directory."""
import bpy
from pathlib import Path
from mathutils import Vector
from math import dist

root = Path(__file__).resolve().parents[1]
expected = {'Heart':672, 'Spirals':384, 'Crown':192, 'Veil':192}
baseline = {}
for color in ('Blue', 'Red'):
    bpy.ops.wm.open_mainfile(filepath=str(root/'Blender'/(color+'Gate.blend')))
    scene = bpy.context.scene
    images = [img for img in bpy.data.images if img.source=='FILE']
    assert len(images)==8
    for img in images:
        assert img.packed_file, img.name
        assert tuple(img.size)==(512 if 'Vortex' in img.name else 256,)*2
    assert scene.frame_end==288 and scene.render.fps==24
    triangles = sum(len(o.data.loop_triangles) for o in scene.objects if o.type=='MESH')
    assert triangles==2324, triangles
    for name in ['Discharge','Rubble','Mist','Dust']:
        keys=scene.objects[name].data.shape_keys
        assert len(keys.key_blocks)==289
        scene.frame_set(168)
        assert keys.eval_time==keys.key_blocks[167].frame
    for f, unstable in [(1,False),(97,False),(145,True),(240,True),(289,False)]:
        scene.frame_set(f)
        heart=scene.objects['Heart'].rotation_euler.z
        arms=scene.objects['Spirals'].rotation_euler.z
        scene.frame_set(f-1 if f>1 else 2)
        d=(heart-scene.objects['Heart'].rotation_euler.z)*24
        e=(arms-scene.objects['Spirals'].rotation_euler.z)*24
        assert d*e<0 and (abs(d)>3)==unstable and (abs(e)>5)==unstable
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(root/'FBX'/(color+'Gate.fbx')),use_image_search=False)
    objects=bpy.context.scene.objects
    assert {o.name:len(o.data.loop_triangles) for o in objects}==expected
    for o in objects:
        assert len(o.data.uv_layers)==1
        assert all(-.001<=c<=1.001 for uv in o.data.uv_layers[0].data for c in uv.uv)
        coords=[tuple(v.co) for v in o.data.vertices]
        assert baseline.setdefault(o.name,coords)==coords
        assert all(p.normal.z>0 for p in o.data.polygons)
        midpoint=sum((Vector(v) for v in o.bound_box),Vector())*o.scale/8
        print(color,o.name,'box size',o.dimensions[:],'center',midpoint[:])
    assert all(i.size[0]>0 for i in bpy.data.images)
    assert any(i.name==color+'Vortex.png' for i in bpy.data.images)
    print(color,'passed',sum(expected.values()),'FBX triangles,',triangles,'including staging in Blender')
