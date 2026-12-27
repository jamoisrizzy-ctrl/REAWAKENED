"""Linked duplicate example. Existing Seoul buildings are presentation context only."""
import sys,os,json,math,bpy
from pathlib import Path
from mathutils import Matrix,Vector as V
sys.path.insert(0,str(Path(__file__).resolve().parent))
from render import pack,root,init
w=int(os.environ.get('WIDTH','1920'))
sc,cam=init(w,int(w*.625),int(os.environ.get('SAMPLES','24')))
sc.cycles.use_denoising=False
sc.cycles.max_bounces=1
sc.cycles.diffuse_bounces=1
sc.world.color=(.46,.63,.91)
sun=bpy.data.objects['Key']
sun.rotation_euler=V((-.45,1,-1.65)).to_track_quat('-Z','Y').to_euler()
sun.data.energy=6.1;sun.data.angle=.07
cam.location=(-2.25,-17.6,4.65)
cam.rotation_euler=(V((1.85,-1.65,1.91))-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.lens=29
sc.unit_settings.system='METRIC'
cache={};mats={}
def load(p):
    with bpy.data.libraries.load(str(p)) as (src,dst):dst.objects=src.objects
    for o in dst.objects:
        if o.type!='MESH':continue
        for j,m in enumerate(o.data.materials):
            key=m.name.split('.')[0]
            if key in mats:o.data.materials[j]=mats[key]
            else:mats[key]=m
    return dst.objects
def put(k,x,y,z=0,az=0):
    if k not in cache:
        p=root/next(r['source'] for r in pack['models'] if r['id']==k)
        cache[k]=load(p)[0]
    o=cache[k].copy()
    sc.collection.objects.link(o)
    o.location=(x,y,z);o.rotation_euler.z=math.radians(az)
    return o
put('RD07',0,0)
for j in range(4):
    angle=j*90
    def loc(key,x,y,z=0,a=0):
        i,h=x,y
        for _ in range(j):i,h=-h,i
        put(key,i,h,z,angle+a)
    def prop(k,x,y,a=0):loc('PR%02d'%k,x,y,.15,a)
    loc('SW05',6,-6,0,90)
    for t in range(7):
        y=-10-8*t
        loc('RD01',0,y)
        for i in (-1,1):
            loc('SW03' if not t else 'SW01',5*i,y,0,90*i)
        if t:
            loc('MK01',0,y)
            for i in (-1,1):loc('MK02',3.65*i,y)
        if t%2==0 and t:
            prop(3,4.59,y, -90)
            prop(15,-4.59,y+3,90)
    loc('MK04',0,-10)
    loc('MK05',1.92,-12.54)
    loc('MK06' if j%2==0 else 'MK07',1.95,-16.1)
    loc('MK10',1.9,-21)
    loc('MK08',1.93,-28)
    if j%2==0:prop(1,4.64,-7.55)
    else:prop(5,4.55,-7.32)
    prop(2,-4.48,-7.31,90)
    for i in (-1,1):
        for y in (-11.2,-8.8):prop(9,i*4.34,y)
    prop(11,-4.38,-13.14,90)
    prop(11,-4.38,-15.54,90)
    prop(17,4.73,-13.04,-90)
    if j==2:prop(3,-4.56,-12.15,90)
    prop(13,-4.58,-17.74)
    loc('PR18',3.792,-8.5,0,90)
    loc('PR19',-1.16,-6.42)
    if j in (0,2):prop(4,4.49,-15.34)
    if j==1:
        prop(7,-5.15,-15.14,90);prop(6,-4.52,-12.38,90)
        prop(16,-4.68,-18.07,90)
    elif j==2:
        prop(8,-5.37,-13.47,90)
        prop(14,5.31,-17.82,-90)
    else:
        prop(14,-5.36,-19.8,90)
        if j:prop(20,5.384,-6.9,15)
        else:prop(17,5.45,-7.49,-90)
# Move the shelter and bench away from guardrail runs.
for o in list(sc.objects):
    if o.name.startswith('PR11') and (o.location.y>4 and o.location.x>10 or o.location.x>4 and o.location.y>10):
        bpy.data.objects.remove(o,do_unlink=True)
bpy.context.view_layer.update()
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        sp=area.spaces.active;sp.overlay.show_overlays=False
        sp.shading.color_type='TEXTURE';sp.region_3d.view_perspective='CAMERA'
bpy.context.preferences.filepaths.save_version=0
sc.render.filepath='//previews/intersection.png'
bpy.ops.wm.save_as_mainfile(filepath=str(root/'Intersection.blend'),compress=True)
# Place original building exteriors along the four blocks, outside the distribution scene.
base=root.parents[2]/'buildings/mixed-use'
def building(i,x,y,a):
    p=next(base.glob('MX%02d*/*.blend'%i))
    w,h=json.loads((p.parent/'asset.json').read_text())['parcel_m']
    trans=Matrix.Translation(V((x,y,.147))) @ Matrix.Rotation(math.radians(a),4,'Z') @ Matrix.Translation(V((w/2,h/2,0)))
    for obj in load(p):
        if obj.type!='MESH':continue
        sc.collection.objects.link(obj)
        obj.matrix_world=trans@obj.matrix_basis
    return w
for x,y,a,seq in [(6,6,0,[3,4,1,6]),(-6,6,90,[2,9,5,1,8,6]),(6,18.4,90,[7,3,6,9,1]),(-6,-6,180,[5,6,1])]:
    if (x,y)==(6,18.4):
        # East side of northbound road, storefronts face west (+90 would face east).
        for i in seq:
            p=next(base.glob('MX%02d*/asset.json'%i))
            width=json.loads(p.read_text())['parcel_m'][0]
            y+=width+.18;building(i,x,y,-90)
        continue
    for i in seq:
        width=building(i,x,y,a)+.18
        x+=width*math.cos(math.radians(a));y+=width*math.sin(math.radians(a))
building(5,-8,62,0)
# Backfill corners and the far horizon below the walk.
bpy.ops.mesh.primitive_plane_add(size=600,location=(0,0,-.142))
bpy.context.object.data.materials.append(mats['weathered-gray-concrete'])
sc.render.filepath=str(root/'previews/intersection.png')
bpy.ops.render.render(write_still=True)
