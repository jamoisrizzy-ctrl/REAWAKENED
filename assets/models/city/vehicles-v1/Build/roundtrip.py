# Render an actual GLB after Blender re-import, outside the authoring scene.
import os,glob
exec(open('Build/mesh.py').read())
exec(open('Build/cars.py').read())
exec(open('Build/studio.py').read())
for path in sorted(glob.glob('GLB/*/02*.glb')):
    bpy.ops.import_scene.gltf(filepath=os.path.abspath(path))
    obs=list(bpy.context.selected_objects)
    for o in obs:
        if not o.parent:o.rotation_euler.z=pi/2
    render('Game_'+path.split('/')[1],1)
    for o in obs:o.hide_render=True
