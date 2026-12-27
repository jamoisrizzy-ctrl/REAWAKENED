"""Reimport individual GLBs and render with common neutral daylight."""
import bpy,json,sys,math
from pathlib import Path
from mathutils import Vector as V
root=Path(__file__).resolve().parents[1]
pack=json.loads((root/'manifest.json').read_text())
def init(w=640,h=640,samples=8):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene
    sc.render.engine='CYCLES'
    sc.cycles.samples=samples
    sc.cycles.max_bounces=2
    sc.cycles.diffuse_bounces=1
    sc.cycles.glossy_bounces=1
    sc.cycles.use_denoising=False
    sc.cycles.use_adaptive_sampling=False
    sc.cycles.sample_clamp_indirect=2
    sc.render.resolution_x=w;sc.render.resolution_y=h
    sc.render.resolution_percentage=100
    sc.render.image_settings.file_format='PNG'
    sc.render.image_settings.color_mode='RGB'
    sc.view_settings.view_transform='AgX'
    sc.view_settings.look='AgX - Medium High Contrast'
    sc.world=bpy.data.worlds.new('Sky')
    sc.world.color=(.62,.76,.98)
    light=bpy.data.lights.new('Sun','SUN')
    light.energy=5.3;light.angle=.12;light.color=(1,.87,.70)
    sun=bpy.data.objects.new('Key',light)
    sc.collection.objects.link(sun)
    sun.rotation_euler=V((.78,.65,-1.15)).to_track_quat('-Z','Y').to_euler()
    cam=bpy.data.objects.new('Camera',bpy.data.cameras.new('Catalog'))
    sc.camera=cam;sc.collection.objects.link(cam)
    return sc,cam
def single(r):
    sc,cam=init(samples=20 if r['group']=='PR' else 8)
    sc.cycles.max_bounces=1
    bpy.ops.import_scene.gltf(filepath=str(root/r['file']))
    obj=next(o for o in sc.objects if o.type=='MESH')
    g=r['group'];id=r['id']
    floor=r['bounds_m'][0][2]
    bpy.ops.mesh.primitive_plane_add(size=500,location=(0,0,floor-.001))
    m=bpy.data.materials.new('Sweep')
    m.diffuse_color=(.053,.062,.079,1) if g=='MK' else (.435,.477,.498,1)
    bpy.context.object.data.materials.append(m)
    az=.51;up=.38
    if g=='MK':az=.21;up=2.1
    if g in ['RD','SW'] or id in ['PR18','PR19']:up=1.35
    if id in ['PR01','PR02','PR03','PR04','PR05','PR06','PR20']:az=.31;up=.18
    if id=='MK09':az=-.7
    view=V((math.sin(az),-math.cos(az),up)).normalized()
    rot=(-view).to_track_quat('-Z','Y')
    p=[rot.inverted()@(obj.matrix_world@v.co) for v in obj.data.vertices]
    a,b=[V([f(t) for t in zip(*p)]) for f in (min,max)]
    cam.data.type='ORTHO';cam.data.ortho_scale=max((b-a)[:2])*1.2
    cam.rotation_euler=rot.to_euler()
    cam.location=rot@((a+b)*.5)+view*50
    sc.render.filepath=str(root/r['preview'])
    bpy.ops.render.render(write_still=True)
if __name__=='__main__':
    ids=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    for r in pack['models']:
        if not ids or r['id'] in ids or r['group'] in ids:single(r)
