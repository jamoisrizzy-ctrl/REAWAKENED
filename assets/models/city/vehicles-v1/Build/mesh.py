import bpy,bmesh,os,math,json,sys
from math import pi,sin,cos,sqrt
from mathutils import Vector as V, Matrix
bpy.ops.wm.read_factory_settings(use_empty=True)
root=os.getcwd()
scene=bpy.context.scene
scene.unit_settings.system='METRIC'
bpy.context.preferences.filepaths.save_version=0
uv=json.load(open('Build/uv.json'))
atlas=bpy.data.images.load(root+'/Textures/Metro512.png')
atlas.pack()
mats={};palette={}
def material(key,h,m=0,r=.36,glow=0):
    col=tuple(((int(h[i:i+2],16)/255+.055)/1.055)**2.4 for i in (0,2,4))+(1,)
    a=bpy.data.materials.new('RW · '+key)
    a.use_nodes=True
    a.diffuse_color=col
    p=a.node_tree.nodes.get('Principled BSDF')
    for name,val in [('Base Color',col),('Metallic',m),('Roughness',r),('Emission Color',col),('Emission Strength',glow)]:
        p.inputs[name].default_value=val
    if key=='Metro512':
        t=a.node_tree.nodes.new('ShaderNodeTexImage');t.image=atlas;t.location=(-600,300)
        a.node_tree.links.new(t.outputs[0],p.inputs[0])
    mats[key]=a
    a.use_fake_user=True
    if key not in ('Metro512','Cyclorama'):palette[key]=[h,m,r]
T='Tire';K='ABS';B='Obsidian';G='Smoked glass';C='Brightwork';A='Alloy';I='Cabin';D='LED';R='Ruby';O='Amber';F='Metro512';U='Cobalt';Y='Caution';W='Porcelain'
for row in [(T,'191a1e',0,.67),(K,'242932',.12,.41),(B,'0b1018',.23,.22),(G,'152833',.48,.12),(C,'d4dbe3',.87,.19),(A,'878f9a',.68,.29),(I,'37383c',0,.68),(D,'e3f9ff',.22,.15,.86),(R,'c30f24',.25,.19,.18),(O,'ff8625',.25,.22,.32),(F,'ffffff'),(U,'14509e',.32,.25),(Y,'ffbd18',.25,.28),(W,'eeeef0',.25,.25),('Flare','e8243c',.1,.18,.6),('Beacon','1362fc',.1,.18,.6),('Seoul orange','f47b24',.28,.24),('Tidal','4c7882',.5,.23),('Nocturne','202942',.49,.21),('Sage','818b70',.37,.27),('Glacier','abb5c4',.49,.24),('Ganseon','1957b7',.17,.3),('Jiseon','55aa39',.17,.31),('Harbor','123661',.37,.26),('Crimson','bd2733',.34,.23),('Sun','ffca2e',.23,.25)]:
    material(*row)
sides=(-1,1)
X=(1,0,0);AX=(0,1,0);Z=(0,0,1)
def start():
    global vs,fs,ms,uvs
    vs=[];fs=[];ms=[];uvs={}
def verts(ps):
    i=len(vs);vs.extend(ps);return list(range(i,len(vs)))
def face(ids,m,coords=None):
    if coords:uvs[len(fs)]=coords
    fs.append(ids);ms.append(m)
def poly(ps,m,coords=None):face(verts(ps),m,coords)
def decal(ps,key,flip=False,us=(0,1)):
    x,y,w,h=uv[key];u,v=us
    if flip:u,v=1-u,1-v
    poly(ps,F,[((x+i*w)/512,1-(y+j*h)/512) for i,j in [(u,1),(v,1),(v,0),(u,0)]])
def bridge(a,b,m,closed=True):
    for j in range(len(a) if closed else len(a)-1):
        k=(j+1)%len(a)
        face([a[j],a[k],b[k],b[j]],m if type(m)==str else m[j])
def loft(rings,m,cap=True,closed=True):
    first=last=verts(rings[0])
    for row in rings[1:]:
        nxt=verts(row);bridge(last,nxt,m,closed);last=nxt
    if cap:
        face(first[::-1],m if type(m)==str else m[0]);face(last,m if type(m)==str else m[0])
def slab(ps,vec,m):
    loft([ps,[V(p)+V(vec) for p in ps]],m)
def box(c,size,m,b=0,rot=0):
    x,y,z=[i*.5 for i in size]
    b=min(b,x*.94,y*.94,z*.94) if not low else 0
    def ring(x,y,z,t):
        q=[(-x,-y),(x,-y),(x,y),(-x,y)] if not t else [(-x+t,-y),(x-t,-y),(x,-y+t),(x,y-t),(x-t,y),(-x+t,y),(-x,y-t),(-x,-y+t)]
        return [(c[0]+a*cos(rot)+z*sin(rot),c[1]+d,c[2]+z*cos(rot)-a*sin(rot)) for a,d in q]
    if b:loft([ring(x-b*.84,y-b*.84,-z,b*.24),ring(x,y,-z+b,b),ring(x,y,z-b,b),ring(x-b*.84,y-b*.84,z,b*.24)],m)
    else:loft([ring(x,y,-z,0),ring(x,y,z,0)],m)
def cyl(c,rad,len1,m,axis=AX,n=12,r2=None):
    if low:n=min(n,8)
    d=V(axis).normalized();a=d.orthogonal().normalized();b=d.cross(a)
    loft([[V(c)+d*h+r*(a*cos(j*2*pi/n)+b*sin(j*2*pi/n)) for j in range(n)] for h,r in [(-len1/2,rad),(len1/2,r2 or rad)]],m)
def rod(p,q,r,m,n=6):
    if low:n=4
    a,b=V(p),V(q);cyl((a+b)/2,r,(a-b).length,m,b-a,n)
def path(points,r,m,n=4,loop=False):
    if low:n=3
    ps=list(map(V,points));rows=[];u=None
    for j,p in enumerate(ps):
        d=(ps[(j+1)%len(ps) if loop else min(j+1,len(ps)-1)]-ps[j-1 if j or loop else 0]).normalized()
        if u is None:u=d.orthogonal().normalized()
        v=d.cross(u).normalized();u=v.cross(d)
        ring=verts([p+r*(cos(i*2*pi/n)*u+sin(i*2*pi/n)*v) for i in range(n)])
        if j:bridge(last,ring,m)
        else:first=ring
        last=ring
    if loop:bridge(last,first,m)
    else:face(first[::-1],m);face(last,m)
def obj(name,data,loc=(0,0,0),parent=None):
    o=bpy.data.objects.new(name,data);col.objects.link(o);o.parent=parent;o.location=loc;return o
def finish(name,loc=(0,0,0),parent=None,angle=.76):
    if not fs:return
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(vs,[],fs)
    ml=list(dict.fromkeys(ms))
    for a in ml:mesh.materials.append(mats[a])
    for p,m in zip(mesh.polygons,ms):p.material_index=ml.index(m)
    if uvs:
        layer=mesh.uv_layers.new()
        for i,coords in uvs.items():
            for j,xy in zip(mesh.polygons[i].loop_indices,coords):layer.data[j].uv=xy
    bm=bmesh.new();bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    for e in bm.edges:e.smooth=e.is_manifold and e.calc_face_angle(3.14)<angle
    for f in bm.faces:f.smooth=True
    bm.to_mesh(mesh);bm.free();mesh.update()
    o=obj(name,mesh,loc,parent if parent else car)
    start();return o
def interp(x,pts):
    for (a,b),(c,d) in zip(pts,pts[1:]):
        if x<=c:return b+(d-b)*max(0,(x-a)/(c-a))
    return pts[-1][1]
wheeldata={}
def wheel(x,y,r,width,style=0):
    # Build local outboard face at +Y. Opposite side instances turn around Z.
    s=1 if y>=0 else -1;key=(r,width,style,low)
    nm=code+' · '+('Front' if x<0 else 'Rear')+(' R' if s==1 else ' L') if y else code+' · '+('Front' if x<0 else 'Rear')
    if key in wheeldata:o=obj(nm,wheeldata[key],(x,y,r),car)
    else:
        n=(12 if low else 20);w=width*.5
        heavy=style==8;bike=style==9
        k=.57 if heavy else (.71 if bike else .665 if style in (0,2,6) else .715)
        def lathe(profile,m):
            rings=[]
            for j in range(n):
                a=2*pi*j/n
                ring=verts([(r*u*cos(a),v*w,r*u*sin(a)) for u,v in profile])
                if j:bridge(last,ring,m)
                else:first=ring
                last=ring
            bridge(last,first,m)
        if low:
            lathe([(k,-.92),(1,-.79),(1,.79),(k,.92)],T)
            for sign in (sides if bike else (1,)):
                poly([(r*k*cos(i*pi/6),sign*.925*w,r*k*sin(i*pi/6)) for i in range(12)],K)
                rim=verts([(r*k*cos(i*pi/6),sign*(.925*w+.006),r*k*sin(i*pi/6)) for i in range(12)])
                center=verts([(0,sign*1.06*w,0)])[0]
                for j in range(0,12,2):face([center,rim[j],rim[j+1]],A)
            o=finish(nm,(x,y,r),angle=.72)
            wheeldata[key]=o.data
            if s<0:o.rotation_euler.z=pi
            return
        else:
            half=[(k,1),(.81,1.02),(.93,.91),(.99,.69),(1,.41)]
            if bike:half=[(k,.78),(.81,1),(.91,.87),(.98,.5),(1,.2)]
            lathe([(u,-v) for u,v in half]+half[::-1],T)
        if not bike:cyl((0,0,0),r*k,1.6*w,K,AX,n)
        n=20
        lathe([(k,-.91),(k,1.01),(k-.055,1.01),(k-.075,-.91)],A if heavy else C)
        for sign in (sides if bike else (1,)):
            def hub(h,u,t,m,n=12):cyl((0,w*h*sign,0),r*u,t*w,m,AX,n)
            if not low:
                hub(.814 if not bike else .73,.455,.03,A,12)
                hub(.85 if not bike else .78,.28,.06,K,8)
            if heavy:
                hub(.91,.51,.19,A,16)
                if not low:
                    for i in range(8):cyl((r*.395*cos(pi*i/4),sign*w*1.014,r*.395*sin(pi*i/4)),r*.065,.008,K,AX,5)
            elif not bike or sign==1:
                count=[5,7,5,6,5,6,5,8,8,5][style]
                for j in range(count):
                    a=2*pi*j/count
                    def sp(u,v):return (r*u*cos(a+v),w*(.92 if not bike else -.32),r*u*sin(a+v))
                    twist=.15 if style in (1,4,5,9) else 0
                    pts=[sp(.13,-.39),sp(k-.036,-.14+twist),sp(k-.036,.14+twist),sp(.13,.39)]
                    slab(pts,(0,w*(.13 if not bike else .64),0),A if bike else C)
                    if not low and style in (0,2,3,5,7):
                        poly([(u,w*1.06,v) for u,_,v in (sp(.24,0),sp(k-.06,-.065+twist),sp(k-.06,.065+twist))],K)
            hub(.99,.215,.21,A if heavy else K,8)
            if not low:
                hub(1.1,.098,.04,C,8)
                for j in range(5):cyl((r*.161*cos(2*pi*j/5),w*1.107*sign,r*.161*sin(2*pi*j/5)),r*.026,.008,C,AX,4)
        o=finish(nm,(x,y,r),angle=.88)
        wheeldata[key]=o.data
    if s<0:o.rotation_euler.z=pi
def round_ends(a,w,amount=.134):
    for o in col.objects:
        if not o.data or 'Cabin' in o.name:continue
        bm=bmesh.new();bm.from_mesh(o.data)
        for side in sides:
            for y in ((.56,) if low else (.32,.56,.745)):
                elements=[e for e in bm.edges if min(abs(v.co.x) for v in e.verts)>a-.38 and e.verts[0].co.y*side!=y and e.verts[1].co.y*side!=y]
                selected=list(set(f for e in elements for f in e.link_faces if all(abs(v.co.x)>a-.38 for v in f.verts)))
                elements=list(set(e for f in selected for e in f.edges))
                bmesh.ops.bisect_plane(bm,geom=elements+selected,dist=.00001,plane_co=(0,y*side,0),plane_no=AX)
        for v in bm.verts:
            x,y,z=v.co
            u=min(1,max(0,(abs(x)-a+.49)/.49))
            t=abs(y)/w
            v.co.x-=math.copysign(u*u*(3-2*u)*(amount*(.41*t*t+.59*t**5)+max(0,.36-z)*.207),x)
        bm.to_mesh(o.data);bm.free();o.data.update()
