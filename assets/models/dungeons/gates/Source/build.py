"""blender -b -t 2 -P Source/build.py. Blender 4.3.2."""
import bpy, os, random
from math import sin,cos,pi,exp,tau
from mathutils import Matrix
from pathlib import Path
root=Path(__file__).resolve().parents[1]
def clamp(x): return min(1,max(0,x))
def smooth(x):
    x=clamp(x)
    return x*x*(3-2*x)
def intensity(f):
    return smooth((f-97)/48)*smooth((289-f)/48)

def lin(hexstr):
    return tuple((int(hexstr[i:i+2],16)/255)**2.2 for i in range(0,6,2))+(1,)
def material(name,tint,texture=None,mask=False,strength=1):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    nodes=m.node_tree.nodes
    nodes.clear()
    def add(typ,x,y):
        n=nodes.new('ShaderNode'+typ)
        n.location=(x,y)
        return n
    link=m.node_tree.links.new
    out=add('OutputMaterial',640,0)
    em=add('Emission',190,0)
    em.inputs[0].default_value=lin(tint)
    em.inputs[1].default_value=strength
    if texture:
        img=add('TexImage',-340,0)
        img.image=bpy.data.images.load(str(root/'Textures'/(texture+'.png')),check_existing=True)
        img.extension='EXTEND'
        if not mask: link(img.outputs[0],em.inputs[0])
    if mask:
        tr=add('BsdfTransparent',190,130)
        factor=add('Math',-10,320)
        factor.operation='MULTIPLY'
        factor.use_clamp=True
        link(img.outputs[1],factor.inputs[0])
        factor.inputs[1].default_value=1
        if texture=='Shard':
            mix=add('MixShader',425,0)
            link(factor.outputs[0],mix.inputs[0])
            link(tr.outputs[0],mix.inputs[1])
            link(em.outputs[0],mix.inputs[2])
        else:
            mix=add('AddShader',425,0)
            power=add('Math',0,-180)
            power.operation='MULTIPLY'
            power.inputs[1].default_value=strength
            link(factor.outputs[0],power.inputs[0])
            link(power.outputs[0],em.inputs[1])
            link(tr.outputs[0],mix.inputs[0])
            link(em.outputs[0],mix.inputs[1])
        link(mix.outputs[0],out.inputs[0])
        m.surface_render_method='BLENDED'
    else: link(em.outputs[0],out.inputs[0])
    return m

def obj(name,verts,faces,uv,m,group):
    data=bpy.data.meshes.new(name)
    data.from_pydata(verts,[],faces)
    data.update()
    layer=data.uv_layers.new()
    for l in data.loops: layer.data[l.index].uv=uv[l.vertex_index]
    data.materials.append(m)
    o=bpy.data.objects.new(name,data)
    group.objects.link(o)
    return o
def xy(a,r,z): return (r*cos(a),r*sin(a),z)
def ring(name,radii,z,extent,m):
    v=[]; faces=[]; uv=[]
    n=96
    for j,r in enumerate(radii):
        for i in range(n):
            a=tau*i/n
            rr=r
            if name=='Crown':
                rr+=.018*sin(7*a)+.013*cos(13*a)+.007*sin(27*a)
            if name=='Heart' and j==len(radii)-1:
                rr+=.006*sin(7*a)+.004*cos(16*a)
            v.append(xy(a,rr*5,z(r)))
            uv.append((.5+.5*r*cos(a)/extent,.5+.5*r*sin(a)/extent))
            if j:
                k=j*n+i
                l=j*n+(i+1)%n
                faces.append((k-n,k,l,l-n))
    if name=='Heart':
        v.append((0,0,z(0)))
        uv.append((.5,.5))
        faces.extend((len(v)-1,i,(i+1)%n) for i in range(n))
    return obj(name,v,faces,uv,m,geo)

def ribbons(m):
    v=[]; faces=[]; uv=[]
    for j in range(3):
        for i in range(65):
            p=i/64
            r=.105+.03*j+(.98-.066*j)*p+.021*sin(j*4+11*p)
            a=j*tau/3+4.95*(1-p)+.14*sin(11*p+j)+.028*cos(34*p+2*j)
            w=(.009+.102*sin(p*pi)**.66)*(.8+.31*sin(29*p+j))
            for sign in [-1,1]:
                v.append(xy(a,(r+sign*w)*5,.13+.035*sin(7*p)))
                uv.append((p,.5+.5*sign))
            k=len(v)
            if i: faces.append((k-4,k-2,k-1,k-3))
    return obj('Spirals',v,faces,uv,m,geo)

def quadset(name,verts,m):
    return obj(name,verts,[(i,i+1,i+2,i+3) for i in range(0,len(verts),4)],[(0,0),(1,0),(1,1),(0,1)]*(len(verts)//4),m,fx)
def quad(v,x,y,z,a,w,h):
    for u,s in [(-w,-h),(w,-h),(w,h),(-w,h)]:
        v.append((x+u*cos(a)-s*sin(a),y+u*sin(a)+s*cos(a),z))
def bolt(v,x,y,a,length,count,width,rng):
    branch=None
    kink=rng.uniform(-.27,.27)
    for i in range(count):
        ang=a+rng.uniform(-1.08,1.08)+kink*i/count
        s=length/count*rng.uniform(.55,1.7)
        dx=s*cos(ang);dy=s*sin(ang)
        w=width*(1-i/count)**.66
        quad(v,x+.5*dx,y+.5*dy,.52,ang,s*.51+w*.5,w)
        x+=dx;y+=dy
        if i==count//3: branch=(x,y)
    if count>7:
        bolt(v,*branch,a+rng.choice([-1,1])*.86,length*.46,7,width*.65,rng)

def effects(f,u,angle):
    t=(f-1)/24
    rng=random.Random(281)
    sparks=[]; wisps=[]; debris=[]; arcs=[]
    for i in range(198):
        phase=rng.random()
        speed=rng.uniform(.23,.55)
        a=rng.random()*tau
        sz=rng.uniform(.017,.073)
        depth=rng.uniform(.26,.99)
        if i<148:
            p=(phase+t*speed)%1
            r=5.95-1.55*p-3.95*u*p
            a+=angle*(.45+speed)+p*(.69+u*1.8)
            w=sz*sin(pi*p)**.55*(1 if i<45 else u)
            quad(sparks,*xy(a,r,depth),a+1.57+.24*u,w*(1+u*2.1),w*.82)
        elif i<172:
            p=(phase*.21+t*1.25)%1
            r=4.4+2.9*p
            w=u*sz*(1-p)**2
            quad(sparks,*xy(a+angle,r,depth),a+angle-.52,w*5,w)
        elif i<186:
            p=(phase+t*.32)%1
            r=4.67+p*1.55
            a+=angle*.68
            w=sin(pi*p)*u
            for j in range(9):
                h=j/8-.5
                for sign in [-1,1]:
                    wisps.append(xy(a+h*w*.56,r+w*(h*.62+sign*.37),depth))
        else:
            p=(phase+t*.48)%1
            a+=angle*.85+p*1.7
            w=u*sz*1.15*sin(p*pi)**.52
            quad(debris,*xy(a,6.8-6.3*p,depth),a+t*5,w*1.43,w)
    for i in range(6):
        period=[5,6,8,7,5,9][i]
        step=(f+i*3)//period
        rng=random.Random(700*i+step)
        a=i*tau/6+rng.uniform(-.4,.4)
        life=((f+3*i)%period)/period
        w=.033*u*(1-life)**1.18*(rng.random()+.67)
        length=rng.uniform(2.1,4.35)
        turn=rng.uniform(-.95,.95)
        bolt(arcs,*xy(a,4.56,0)[:2],a+turn,length,17,w,random.Random(i*1000+step*5+int(life*2)))
    return sparks,wisps,debris,arcs

def setkey(o,prop,val,f):
    setattr(o,prop,val)
    o.keyframe_insert(prop,frame=f)
def strength(o,val,f,mask=False):
    n=o.data.materials[0].node_tree.nodes
    setkey(n['Math' if mask else 'Emission'].inputs[1],'default_value',val,f)
def deform(o,verts,f):
    key=o.shape_key_add(name='F%03d'%f,from_mix=False)
    keys=o.data.shape_keys
    keys.use_relative=False
    key.interpolation='KEY_LINEAR'
    key.data.foreach_set('co',[c for v in verts for c in v])
    setkey(keys,'eval_time',key.frame,f)

def animate():
    angle=0
    dyn=[]
    for f in range(1,290):
        t=(f-1)/24
        u=intensity(f)
        pulse=sin(t*3.14)+u*(.6*sin(12*t)+.44*sin(17*t))
        for o,rate,fast in [(heart,.48,3.14),(veil,-.26,-4.2),(crown,.32,4.4),(arms,-.42,-5.24)]:
            a=o.rotation_euler.z if f>1 else 0
            if f>1: a+=(rate+(fast-rate)*intensity(f-.5))/24
            setkey(o,'rotation_euler',(0,0,a),f)
        angle=heart.rotation_euler.z
        s=1+.006*pulse+u*.026*sin(t*10)
        setkey(heart,'scale',(s,s+u*.033*sin(t*8),1),f)
        setkey(crown,'scale',(s+.063*u*cos(12*t),s-.049*u*sin(11*t),1),f)
        strength(heart,1.02+.105*pulse+.079*u,f)
        strength(arms,.048+u*(.795+.14*pulse),f,True)
        strength(veil,.28+.37*u,f,True)
        strength(crown,.65+.26*u+.06*pulse,f,True)
        strength(floor,1.3+.23*pulse+.59*u,f)
        strength(air,1.05+.16*pulse+.48*u,f)
        for i,verts in enumerate(effects(f,u,angle)):
            if f==1 and i==1:
                faces=[(k,k+1,k+3,k+2) for k in range(0,len(verts),2) if k%18!=16]
                uv=[(k//2/8,k%2) for k in range(18)]*14
                dyn.append(obj('Mist',verts,faces,uv,fxm[i],fx))
            elif f==1: dyn.append(quadset(['Dust','Mist','Rubble','Discharge'][i],verts,fxm[i]))
            deform(dyn[i],verts,f)
    for action in bpy.data.actions:
        for curve in action.fcurves:
            for point in curve.keyframe_points: point.interpolation='LINEAR'

def stage():
    global floor,air
    uv=[(0,0),(1,0),(1,1),(0,1)]
    floor=obj('Rain', [(-15,-5.22,13),(15,-5.22,13),(15,-5.22,-13),(-15,-5.22,-13)],[(0,1,2,3)],uv,material('Asphalt','ffffff',color+'Ground'),studio)
    air=obj('Atmosphere',[(-18,-18,-6),(18,-18,-6),(18,18,-6),(-18,18,-6)],[(0,1,2,3)],uv,material('Haze','ffffff',color+'Air'),studio)
    cam=bpy.data.objects.new('Camera',bpy.data.cameras.new('Portrait'))
    studio.objects.link(cam)
    cam.location=(2.35,-1.92,23)
    cam.rotation_euler=(.062,.102,0)
    cam.data.lens=52
    scene.camera=cam
    scene.world=bpy.data.worlds.new('Night')
    scene.world.color=(.001,.002,.006)
    scene.render.engine='CYCLES'
    scene.cycles.samples=5
    scene.cycles.use_denoising=False
    scene.cycles.max_bounces=1
    scene.cycles.transparent_max_bounces=10
    scene.render.resolution_x=scene.render.resolution_y=640
    scene.render.resolution_percentage=100
    scene.render.fps=24
    scene.render.film_transparent=False
    scene.view_settings.view_transform='Standard'
    scene.use_nodes=True
    tree=scene.node_tree
    tree.nodes.clear()
    render=tree.nodes.new('CompositorNodeRLayers')
    render.location=(-400,0)
    glare=tree.nodes.new('CompositorNodeGlare')
    glare.glare_type='FOG_GLOW'
    glare.quality='HIGH'
    glare.size=8
    glare.threshold=.78
    out=tree.nodes.new('CompositorNodeComposite')
    out.location=(350,0)
    tree.links.new(render.outputs[0],glare.inputs[0])
    tree.links.new(glare.outputs[0],out.inputs[0])
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            area.spaces.active.region_3d.view_perspective='CAMERA'
            area.spaces.active.overlay.show_overlays=False
            area.spaces.active.shading.color_type='TEXTURE'
            area.spaces.active.shading.light='FLAT'

def group(name):
    c=bpy.data.collections.new(name)
    scene.collection.children.link(c)
    return c

def export():
    # Standard maps on FBX, restore authoring shaders for animation.
    saved={}
    for o in geo.objects:
        # Stand the plane upright in FBX Y-up coordinates. Bake the object basis.
        o.data.transform(Matrix.Rotation(pi/2,4,'X'))
        o.select_set(True)
        m=o.data.materials[0]
        saved[o]=m
        m2=bpy.data.materials.new(o.name+'Map')
        m2.use_nodes=True
        tree=m2.node_tree
        tex=tree.nodes.new('ShaderNodeTexImage')
        tex.image=m.node_tree.nodes['Image Texture'].image
        bsdf=tree.nodes.get('Principled BSDF')
        tree.links.new(tex.outputs[0],bsdf.inputs['Base Color'])
        if o!=heart: tree.links.new(tex.outputs[1],bsdf.inputs['Alpha'])
        o.data.materials[0]=m2
    bpy.ops.export_scene.fbx(filepath=str(root/'FBX'/(color+'Gate.fbx')),use_selection=True,axis_forward='-Z',axis_up='Y',bake_space_transform=True,apply_unit_scale=True,path_mode='RELATIVE',bake_anim=False,use_triangles=True)
    for o,m in saved.items():
        temp=o.data.materials[0]
        o.data.materials[0]=m
        bpy.data.materials.remove(temp)
        o.data.transform(Matrix.Rotation(-pi/2,4,'X'))
        o.select_set(False)

for color in ['Red','Blue']:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    scene=bpy.context.scene
    scene.name=color+' Gate'
    geo=group('01 | FBX')
    fx=group('02 | Transients')
    studio=group('03 | Preview only')
    red=color=='Red'
    edge,band,sheen,hot=('ff260b','ff9354','c956ff','ffa7fa') if red else ('299dff','8dffff','469fff','96eeff')
    heart=ring('Heart',[.22,.5,.79,1],lambda r:-.67*(1-r)**2,1,material('Throat','ffffff',color+'Vortex'))
    veil=ring('Veil',[.19,.84],lambda r:.035+.012*r,1,material('Eddy',sheen,'Veil',True,.68))
    crown=ring('Crown',[.74,1.28],lambda r:.074+.015*r,1.28,material('Rim',edge,'Crown',True,1.14))
    arms=ribbons(material('Ribbons',band,'Filament',True,1.85))
    export()
    fxm=[material('Dust',hot,'Mote',True,3.6),material('Vapor',edge,'Filament',True,.4),material('Stone','180e24','Shard',True),material('Arc',hot,strength=6)]
    stage()
    animate()
    for name,at in [('STABLE',1),('Opening',97),('UNSTABLE',145),('Cooling',241)]:
        scene.timeline_markers.new(name,frame=at)
    scene.frame_end=288
    scene.frame_set(168)
    for c in [geo,fx]:
        print(c.name,sum(len(o.data.loop_triangles) for o in c.objects),flush=True)
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(root/'Blender'/(color+'Gate.blend')),compress=True)
