import bpy,glob,os,json,sys
for filename in sorted(glob.glob('Source/REAWAKENED*.blend')):
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(filename))
    assert len(bpy.data.scenes)==16 and len(bpy.context.scene.objects)==15
    assert bpy.data.images['Metro512.png'].packed_file
    assert len([c for c in bpy.data.collections if c.asset_data])==15
    for sc in bpy.data.scenes:
        if sc==bpy.context.scene:continue
        roots=[ob for ob in sc.objects if not ob.parent]
        assert len(roots)==1 and roots[0].location.length<.00001
    print('REOPENED',filename)
bpy.ops.wm.read_factory_settings(use_empty=True)
for filename in sorted(glob.glob('GLB/*/*.glb')):
    assert bpy.ops.import_scene.gltf(filepath=os.path.abspath(filename))=={'FINISHED'}
    meshes=[o for o in bpy.context.selected_objects if o.type=='MESH']
    assert len(meshes)==(3 if int(os.path.basename(filename)[:2])>=14 else 5)
    print('IMPORTED',filename,sum(len(o.data.polygons) for o in meshes))
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete()
