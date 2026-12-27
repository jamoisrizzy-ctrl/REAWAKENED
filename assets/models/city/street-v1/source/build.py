"""Blender 4.3.2. Meter space, road +Y, prop fronts -Y. Run from README."""
import bpy, json, math, os, sys, struct, hashlib
from pathlib import Path
from math import sin,cos,pi,hypot
from mathutils import Vector as V
from collections import Counter
from functools import lru_cache
root=Path(__file__).resolve().parents[1]
lib=root.parents[2]/'materials'
atlas=json.loads((root/'textures/atlas.json').read_text())
library={}
for pack in ('props','city'):
    for data in json.loads((lib/pack/'manifest.json').read_text())['materials']:
        library[data['slug']]=(pack,data)
A='street-asphalt'
S='seoul-wayfinding'
C='weathered-gray-concrete'
D='dark-stained-concrete'
T='tactile-warning-tile'
Z='galvanized-steel'
E='chipped-powder-coat'
H='hazard-stripe-paint'
F='iron-trench-grate'
B='brushed-stainless'
O='oak-batten-door'
G='rain-marked-glass'
L='dark-metal-cladding'
W='worn-white-painted-concrete'
Y=W+'_FFCA29'
materials={}
def info(key):
    if key in materials:return materials[key]
    slug,_,tint=key.partition('_')
    if slug in library:
        pack,data=library[slug]
        r=data.get('tileMillimeters',0)*.001 or round(data['studsPerTile']*.28,5)
        folder=lib/pack
        paths={**data['maps'],**data['roblox']}
        m=data['baseMaterial']
        origin='assets/materials/'+pack+'/'+slug
    else:
        assert slug in (A,S)
        folder=root/'textures'/slug
        paths={k:k.lower()+'.png' for k in ('baseColor','normal','roughness','orm')}
        r=1.6 if slug==A else None
        m='Asphalt' if slug==A else 'SmoothPlastic'
        origin='source/textures.py'
    paths={k:os.path.relpath(folder/v,root) if v else None for k,v in paths.items()}
    size=512 if slug==S else 256
    rec=dict(slug=slug,source=origin,maps=paths,tint=tint or 'FFFFFF',baseMaterial=m,
             resolution=size,repeat_m=r,texelsPerMeter=round(size/r,3) if r else None,
             studsPerTile=round(r/.28,5) if r else None,models=[])
    materials[key]=rec
    return rec
def linear(key):
    tint=info(key)['tint']
    return [round(((int(tint[j:j+2],16)/255+.055)/1.055)**2.4,6) for j in (0,2,4)]+[1.]
def shader(key):
    if key in bpy.data.materials:return bpy.data.materials[key]
    mat=bpy.data.materials.new(key);mat.use_nodes=True
    mat.use_backface_culling=True
    nt=mat.node_tree
    bs=nt.nodes['Principled BSDF']
    for j,(k,slot) in enumerate(zip(('baseColor','normal','roughness','metalness'),('Base Color','Normal','Roughness','Metallic'))):
        p=info(key)['maps'].get(k)
        if not p:continue
        tex=nt.nodes.new('ShaderNodeTexImage')
        tex.location=(-790,230-j*310)
        tex.image=bpy.data.images.load(str((root/p).resolve()),check_existing=True)
        if j:tex.image.colorspace_settings.name='Non-Color'
        out=tex.outputs[0]
        if j==0 and '_' in key:
            mix=nt.nodes.new('ShaderNodeMixRGB');mix.blend_type='MULTIPLY'
            mix.location=(-435,235);mix.inputs[0].default_value=1
            mix.inputs[2].default_value=linear(key)
            nt.links.new(out,mix.inputs[1]);out=mix.outputs[0]
        if j==1:
            node=nt.nodes.new('ShaderNodeNormalMap');node.location=(-440,-108)
            nt.links.new(out,node.inputs['Color']);out=node.outputs[0]
        nt.links.new(out,bs.inputs[slot])
    return mat
def proj(p):
    n=(p[1]-p[0]).cross(p[2]-p[0]).normalized()
    if abs(n.z)>.99999:
        return [(v.x,v.y if n.z>0 else -v.y) for v in p]
    u=V((-n.y,n.x,0)).normalized()
    w=n.cross(u)
    return [(v.dot(u),v.dot(w)) for v in p]
def face(k,verts,uv=None):
    p=[V(v) for v in verts]
    if uv is None:uv=proj(p)
    if k==O:uv=[(-v,u) for u,v in uv]
    if k in atlas:
        x,y,u,v=atlas[k]
        if k in trims:
            a,b=zip(*uv)
            scale=min(150,(u-x-10)/(max(a)-min(a)+1e-9),(v-y-10)/(max(b)-min(b)+1e-9))
            uv=[((x+u+(2*i-max(a)-min(a))*scale)/1024,1-(y+v-(2*j-max(b)-min(b))*scale)/1024) for i,j in uv]
        else:
            uv=[((x+i*(u-x))/512,1-(v-j*(v-y))/512) for i,j in uv]
        k=S
    else:
        r=info(k)['repeat_m']
        uv=[(i/r,j/r) for i,j in uv]
    faces.append((k,p,uv))
trims=set('coal black white gold orange red green slate lamp off leaf sage silver'.split())
def decal(key,x,y,z,w,h):
    face(key,[(x-w/2,y,z-h/2),(x+w/2,y,z-h/2),(x+w/2,y,z+h/2),(x-w/2,y,z+h/2)],[(0,0),(1,0),(1,1),(0,1)])
def pairs(p):return zip(p,p[1:]+p[:1])
def lateral(k,a,b):
    for (i,j),(l,h) in zip(pairs(a),pairs(b)):
        face(k,[i,j,h,l])
def extrude(k,p,z0,z1,cut=0,cap=None):
    a=[(x,y,z0) for x,y in p];b=[(x,y,z1) for x,y in p]
    face(k,a[::-1])
    if cut:
        x0=sum(x for x,y in p)/len(p);y0=sum(y for x,y in p)/len(p)
        t=[(x,y,z1-cut) for x,y in p]
        b=[(x-math.copysign(cut,x-x0),y-math.copysign(cut,y-y0),z1) for x,y in p]
        lateral(k,a,t);lateral(k,t,b)
    else:lateral(k,a,b)
    face(cap or k,b)
def quad(x,y,w,d):
    return [(x+i*w*.5,y+j*d*.5) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))]
def box(k,x,y,z,w,d,h,c=0,cap=None):
    extrude(k,quad(x,y,w,d),z-h/2,z+h/2,c,cap)
def flat(k,x,y,z,w,d,off=(0,0)):
    p=quad(x,y,w,d)
    face(k,[(i,j,z) for i,j in p],[(i+off[0],j+off[1]) for i,j in p])
def beam(k,start,end,w,d):
    a,b=V(start),V(end);t=(b-a).normalized()
    u=V((0,1,0)).cross(t)
    if u.length<.001:u=V((1,0,0))
    u.normalize();v=t.cross(u)
    x,y=[[o+u*i+v*j for i,j in quad(0,0,w,d)] for o in (a,b)]
    lateral(k,x,y);face(k,x[::-1]);face(k,y)
def ring(k,start,end,r,s=None,n=12,cap=None,base=True):
    a,b=V(start),V(end);t=(b-a).normalized()
    u=V((0,0,1)).cross(t)
    if u.length<.001:u=V((1,0,0))
    u.normalize();v=t.cross(u)
    if s is None:s=r
    angle=[2*pi*i/n for i in range(n)]
    def pts(z):return [(z*cos(q),z*sin(q)) for q in angle]
    l,h=[[o+u*i+v*j for i,j in pts(size)] for o,size in ((a,r),(b,s))]
    if base:face(k,l[::-1],[(x,-y) for x,y in pts(r)][::-1])
    length=(b-a).length
    for i in range(n):
        j=(i+1)%n
        m=2*sin(pi/n)
        x=i*m*(r+s)/2
        face(k,[l[i],l[j],h[j],h[i]],[(x,0),(x+r*m,0),(x+(r+s)*m/2,length),(x+(r-s)*m/2,length)])
    if cap is not False:
        uv=pts(s)
        if cap in atlas and cap not in trims:uv=[(.5+x/(2*s),.5+y/(2*s)) for x,y in uv]
        face(cap or k,h,uv)
def cyl(k,x,y,z0,z1,r,s=None,n=12,cap=None,base=True):
    ring(k,(x,y,z0),(x,y,z1),r,s,n,cap,base)
def polar(r,a):return (r*cos(a),r*sin(a))
def arc(k,a,b,z0,z1,n=16,edge=0):
    # Quarter annulus, true radius at both ends. IDs match corresponding sidewalk pieces.
    for i in range(n):
        u,v=i*pi/2/n,(i+1)*pi/2/n
        p=[(*polar(r,t),z1) for r,t in [(a,u),(b,u),(b,v),(a,v)]]
        if a==0:p.pop()
        face(k,p)
        if z0==z1:continue
        q=[(x,y,z0) for x,y,z in p]
        face(k,q[::-1])
        for j in range(len(p)):
            if j==0 and i>0 or j==2 and i<n-1:continue
            l=(j+1)%len(p)
            face(k,[q[j],q[l],p[l],p[j]])
def roads():
    for name,w,h in [('Local_8m',8,8),('Local_4m',8,4),('Alley',4,8),('Boulevard',16,8)]:
        box(A,0,0,-.07,w,h,.14)
        finish(name,f'Width {w} m. Ends at Y ±{h/2:g}.')
    extrude(A,[(-4,-4),(4,-4),(2,4),(-2,4)],-.14,0)
    finish('Narrowing','8 m at Y −4 to 4 m at Y +4.')
    for tee in (True,False):
        points=[]
        for i in range(4):
            if tee and i>=2:
                points.append([(-6,-4),(6,-4)][i-2]);continue
            for j in range(9):
                a=j*pi/16
                x=6-2*sin(a);y=6-2*cos(a)
                for _ in range(i):x,y=-y,x
                points.append((x,y))
        extrude(A,points,-.14,0)
        finish('T_Junction' if tee else 'Crossroads','8 m ports at X ±6, Y +6'+(' only. Back at Y −4.' if tee else ' and −6.')+' Curb radius 2 m.')
    arc(A,4,12,-.14,0)
    finish('Quarter_Turn','Arc center pivot. First quadrant. Port centers (8,0), (0,8).')
def walk(length,ramp=False,stripe=False):
    xs=[i-length/2 for i in range(length+1)]
    for l,r in zip(xs,xs[1:]):
        def slope(x,y):
            rate=min(1,max(0,abs(x)-1)) if ramp else 1
            return .15-.145*(1-rate)*(1-y)/2
        # Joint chamfers and separate curb stones, including the transitions of the drop kerb.
        for j,(s,e,key) in enumerate([(-1,-.8,C),(-.8,.1,C),(.1,1,C)]):
            p=[(l,s),(r,s),(r,e),(l,e)]
            a=[(x,y,-.14) for x,y in p]
            b=[(x,y,slope(x,y)-.006) for x,y in p]
            c=[(x,y,slope(x,y)) for x,y in [(l+.005,s+.005),(r-.005,s+.005),(r-.005,e-.005),(l+.005,e-.005)]]
            face(key,a[::-1])
            for t in range(4):
                u=(t+1)%4
                if (t==0 and j==0) or (t==2 and j==2) or (t==1 and r==length/2) or (t==3 and l==-length/2):
                    face(key,[a[t],a[u],b[u],b[t]])
                face(key,[b[t],b[u],c[u],c[t]])
            if ramp and 1<abs(l+.5)<2:
                face(key,c[:3]);face(key,[c[i] for i in (0,2,3)])
            else:face(key,c)
    if stripe:
        flat(T,0,-.35,.154,length,.3,(length/2,.5))
    if ramp:
        p=quad(0,-.47,1.8,.6)
        face(T,[(x,y,slope(x,y)+.006) for x,y in p],[(x+.9,y+.77) for x,y in p])
def sidewalks():
    for name,n,r,t in [('Promenade',8,0,0),('Infill',4,0,0),('Dropped_Curb',8,1,0),('Warning_Edge',8,0,1)]:
        walk(n,r,t)
        finish(name,f'{n} m along X. Road edge Y −1. Top 0.15 m.'+(' Lowered center, align to crossing.' if r else ''))
    for name,a,b,inner in [('Junction_Fillet',0,2,0),('Inside_Bend',2,4,0),('Outside_Bend',12,14,1)]:
        # Match road tessellation, lower mortar strips divide curb from walk.
        n=8 if not a else 16
        c=a+.2 if inner else b-.2
        arc(C,a,c-.007,-.14,.15,n)
        arc(D,c-.007,c+.007,-.14,.144,n)
        arc(C,c+.007,b,-.14,.15,n)
        finish(name,f'First quadrant radii {a}–{b} m. '+('Pivot at (±6,±6), facing intersection.' if not a else 'Same center as road bend.'))
def markings():
    for i in (-1,1):flat(Y,.13*i,0,.006,.12,8)
    finish('Double_Yellow','8 m along Y, centerline.')
    flat(W,0,0,.006,.15,8);finish('Edge_Line','8 m along Y.')
    for y in (-2,2):flat(W,0,y,.006,.13,2)
    finish('Lane_Dashes','4 m cadence along Y. Two repeats.')
    for i in range(10):flat(W,(i-4.5)*.76,0,.006,.39,3)
    finish('Zebra_Crossing','Across X, 8 m street.')
    flat(W,0,0,.006,3.65,.44);finish('Stop_Bar','Across one 4 m lane.')
    for left in (False,True):
        p=[(-.12,-2),(.12,-2),(.12,.68),(.66,.45),(0,2),(-.66,.45),(-.12,.68)]
        if left:p=[(-.12,-2),(.12,-2),(.12,.55),(-.13,.8),(-.63,.8),(-.45,1.3),(-1.6,.68),(-.45,.06),(-.63,.56),(-.12,.56)]
        face(W,[(x,y,.006) for x,y in p])
        finish('Left_Turn' if left else 'Through','Lane center. Approach from −Y.')
    p=[(0,-2),(.78,0),(0,2),(-.78,0)]
    for a,b in pairs(p):face(W,[(*a,.006),(*b,.006),(b[0]*.78,b[1]*.78,.006),(a[0]*.78,a[1]*.78,.006)])
    finish('Crosswalk_Advance','Warning diamond, lane center.')
    for r in (7.87,8.13):arc(Y,r-.06,r+.06,.006,.006)
    finish('Bend_Yellow','Same center as road bend.')
    for i,x in enumerate((-.62,.62)):
        for y in ([-1.32,0,1.32] if not i else [-1.32,1.32]):flat(W,x,y,.006,1,.22)
        if not i:
            for y in (-.66,.66):flat(W,x+.39,y,.006,.22,1.1)
        else:
            for dx in (-.39,.39):flat(W,x+dx,0,.006,.22,2.42)
    finish('Speed_30','30 km/h. Read from −Y.')
# Serialize Blender loop triangles directly so every GLB embeds the original PNG bytes.
def export(obj,path):
    m=obj.data
    m.calc_loop_triangles()
    uv=m.uv_layers.active.data
    binary=bytearray()
    doc=dict(asset=dict(version='2.0',generator='REAWAKENED / Blender '+bpy.app.version_string),
        scene=0,scenes=[dict(nodes=[0])],nodes=[dict(name=obj.name,mesh=0)],
        meshes=[dict(name=obj.name,primitives=[])],materials=[],images=[],textures=[],accessors=[],bufferViews=[])
    def view(data):
        binary.extend(b'\0'*(-len(binary)%4))
        doc['bufferViews'].append(dict(buffer=0,byteOffset=len(binary),byteLength=len(data)))
        binary.extend(data)
        return len(doc['bufferViews'])-1
    def acc(rows,typ,idx=False):
        fmt='<' + ('H' if idx else 'f')*len(rows[0])
        rec=dict(bufferView=view(b''.join(struct.pack(fmt,*row) for row in rows)),
                 componentType=5123 if idx else 5126,type=typ,count=len(rows))
        if typ=='VEC3':
            rec.update(min=list(map(min,zip(*rows))),max=list(map(max,zip(*rows))))
        doc['accessors'].append(rec)
        return len(doc['accessors'])-1
    used={}
    def image(k,channel):
        f=info(k)['maps'][channel]
        if f not in used:
            used[f]=len(doc['images'])
            doc['images'].append(dict(name=info(k)['slug']+'_'+channel,mimeType='image/png',bufferView=view((root/f).read_bytes())))
            doc['textures'].append(dict(source=used[f]))
        return dict(index=used[f])
    counts={}
    for j,mat in enumerate(m.materials):
        k=mat.name
        orm=image(k,'orm')
        doc['materials'].append(dict(name=k,pbrMetallicRoughness=dict(baseColorFactor=linear(k),
                baseColorTexture=image(k,'baseColor'),metallicRoughnessTexture=orm),normalTexture=image(k,'normal'),occlusionTexture=orm))
        ids={};indices=[]
        for tri in m.loop_triangles:
            if tri.material_index!=j:continue
            for i in tri.loops:
                l=m.loops[i]
                x,y,z=m.vertices[l.vertex_index].co
                a,b,c=m.polygons[tri.polygon_index].normal
                u,v=uv[i].uv
                row=((x,z,-y),(a,c,-b),(u,1-v))
                indices.append((ids.setdefault(row,len(ids)),))
        p,n,t=zip(*ids.keys())
        doc['meshes'][0]['primitives'].append(dict(material=j,indices=acc(indices,'SCALAR',True),
            attributes=dict(POSITION=acc(p,'VEC3'),NORMAL=acc(n,'VEC3'),TEXCOORD_0=acc(t,'VEC2'))))
        counts[k]=len(indices)//3
    doc['buffers']=[dict(byteLength=len(binary))]
    header=json.dumps(doc,separators=(',',':')).encode()
    header+=b' '*(-len(header)%4);binary+=b'\0'*(-len(binary)%4)
    path.write_bytes(struct.pack('<4sIII4s',b'glTF',2,28+len(header)+len(binary),len(header),b'JSON')+header+struct.pack('<I4s',len(binary),b'BIN\0')+binary)
    return counts
def frame(obj):
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            sp=area.spaces.active;rv=sp.region_3d
            rv.view_rotation=V((-.5,1,-(.95 if group!='PR' else .42))).to_track_quat('-Z','Y')
            rv.view_location=sum((V(v) for v in obj.bound_box),V())/8
            rv.view_distance=max(obj.dimensions)*1.65
            sp.shading.color_type='TEXTURE'
            sp.overlay.show_overlays=False
def finish(name,notes):
    code=f'{group}{1+sum(r["group"]==group for r in records):02}'
    stem=code+'_'+name
    if not target or code in target:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        sc=bpy.context.scene
        sc.unit_settings.system='METRIC'
        verts={};polys=[];uv=[];slots={}
        for k,p,t in faces:
            polys.append([verts.setdefault(tuple(x),len(verts)) for x in p])
            uv.extend(t);slots.setdefault(k,len(slots))
        m=bpy.data.meshes.new(stem)
        m.from_pydata(list(verts),[],polys);m.update()
        uvmap=m.uv_layers.new(name='UVMap')
        for l,u in zip(uvmap.data,uv):l.uv=u
        for k in slots:
            m.materials.append(shader(k))
            info(k)['models'].append(code)
        for poly,(k,_,_) in zip(m.polygons,faces):poly.material_index=slots[k]
        assert not m.validate(verbose=True),stem
        obj=bpy.data.objects.new(stem,m)
        sc.collection.objects.link(obj)
        bpy.context.view_layer.objects.active=obj
        obj.select_set(True);obj['placement']=notes
        bpy.context.view_layer.update()
        frame(obj)
        file='models/'+stem+'.glb'
        counts=export(obj,root/file)
        src='blender/'+stem+'.blend'
        for img in bpy.data.images:
            if img.filepath:img.filepath='//'+os.path.relpath(img.filepath,root/'blender')
        bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(root/src),compress=True,relative_remap=False)
        bounds=[[round(v,6) for v in obj.bound_box[i]] for i in [0,6]]
        rec=dict(id=code,group=group,name=name,file=file,source=src,preview='previews/'+stem+'.png',
            placement=notes,bounds_m=bounds,size_studs=[round(v/.28,5) for v in obj.dimensions],
            triangles=sum(counts.values()),byMaterial=counts,sha256=hashlib.sha256((root/file).read_bytes()).hexdigest())
        print(stem,counts,flush=True)
    else:rec=existing[code]
    records.append(rec)
    faces.clear()
def run():
    global group,faces,records,target,existing
    faces=[];records=[]
    target=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    output=root/'manifest.json'
    if target:existing={r['id']:r for r in json.loads(output.read_text())['models']}
    for group,func in [('RD',roads),('SW',sidewalks),('MK',markings),('PR',props)]:
        func()
        assert not faces
    for mat in materials.values():mat['models']=[]
    for r in records:
        for k in r['byMaterial']:info(k)['models'].append(r['id'])
    data=dict(pack='REAWAKENED / Street Pack V1',metersPerStud=.28,units='meters',bounds='Blender XYZ',atlas='textures/atlas.json',
        materialChannels='baseColor sRGB; normal +Y, roughness, metalness linear. ORM red AO, green roughness, blue metalness.',
        materials=materials,models=records)
    output.write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n')
def mast(h,r=.064,k=Z):
    cyl(k,0,0,0,.045,r*2.1,n=12)
    cyl(k,0,0,.045,.32,r*1.45,r*1.28,base=False)
    cyl('coal',0,0,.32,.365,r*1.29,base=False)
    cyl(k,0,0,.365,h,r,r*.76,base=False)
    cyl(k,0,0,h,h+.028,r*.9,r*.69,base=False)
def signals():
    mast(6.18,.12)
    ring(Z,(0,0,6.01),(-5.1,0,6.01),.094,.064)
    for z in (5.42,6.01):cyl('coal',0,0,z-.073,z+.073,.134)
    ring(Z,(0,0,5.42),(-1.57,0,6.01),.054,n=8)
    for x in (-4.75,-3.62,-2.43,-1.18):
        box('coal',x,0,5.83,.066,.096,.46)
    box('black',-4.18,0,5.38,1.73,.28,.52,.038)
    for i in range(4):
        x=-4.81+i*.42
        ring('coal',(x,-.139,5.38),(x,-.197,5.38),.193,.18,16,'lamp' if i==0 else 'off')
        # Shallow louver with a curved brow over each lens
        for j in range(8):
            a,b=pi*j/8,pi*(j+1)/8
            p=[(x+.188*cos(t),y,5.38+.188*sin(t)) for t,y in ((a,-.16),(b,-.16),(b,-.245-.14*sin(b)),(a,-.245-.14*sin(a)))]
            face('coal',p);face('black',[(x,y,z-.002) for x,y,z in p[::-1]])
    box('coal',-1.8,0,5.42,2.12,.095,.674)
    decal('street',-1.8,-.049,5.42,2.1,.65)
    box('coal',0,-.113,1.3,.164,.105,.28,.014)
    finish('Signal_Gantry','Right post. Arm extends 5.1 m to −X. Fixed red lens.')
    mast(3.08,.068)
    for z in (2.22,2.94):box(Z,0,-.069,z,.095,.19,.056)
    box('coal',0,-.199,2.58,.39,.2,.84,.02)
    for z,icon in [(2.38,'walk'),(2.78,'wait')]:
        box('black',0,-.307,z,.337,.03,.37)
        if icon=='wait':decal(icon,0,-.324,z,.274,.35)
        else:box('off',0,-.326,z,.275,.011,.349)
        box('coal',0,-.391,z+.185,.364,.2,.025)
    box('gold',0,-.088,1.05,.148,.11,.246,.023)
    ring('black',(0,-.14,1.06),(0,-.17,1.06),.054,cap='silver')
    finish('Pedestrian_Signal','Static red pedestrian aspect. Push button at 1.06 m.')
    mast(6.85,.098)
    ring(Z,(0,0,6.78),(0,-.51,7.22),.078,.064)
    ring(Z,(0,-.49,7.21),(0,-1.72,7.39),.066,.045)
    box('slate',0,-1.92,7.4,.37,.89,.143,.061)
    box('coal',0,-1.92,7.321,.35,.87,.038)
    box('white',0,-1.96,7.292,.266,.684,.032)
    for i in range(5):box('coal',0,-1.7-i*.09,7.473,.23,.021,.036)
    decal('number',0,-.096,1.85,.156,.045)
    finish('LED_Lantern','Street ahead at −Y. LED underside 7.276 m. Unlit.')
    mast(2.91,.047)
    ring(Z,(0,-.03,2.56),(0,-.09,2.56),.363,n=32,cap='limit')
    finish('Speed_Sign','30 km/h, faces −Y.')
    mast(2.9,.047)
    box(Z,0,-.064,2.54,.72,.05,.72)
    decal('cross',0,-.091,2.54,.714,.714)
    finish('Crossing_Sign','횡단보도, faces −Y.')
def bench(x,y,z,w):
    for i in (-1,1):
        a=x+i*(w/2-.194)
        box('coal',a,y,z+.225,.079,.12,.41)
        box('coal',a,y,z+.036,.106,.49,.072,.014)
        box('coal',a,y,z+.393,.098,.513,.069)
        beam('coal',(a,y+.19,z+.378),(a,y+.293,z+.86),.065,.052)
        box('coal',a,y-.155,z+.52,.044,.045,.267)
        box('coal',a,y+.05,z+.661,.055,.446,.042,.008)
    for i in range(5):
        box(O,x,y+(i-2)*.098,z+.445,w,.087,.046,.006)
    for i in range(3):
        box(O,x,y+.201+i*.022,z+.607+i*.109,w,.05,.096,.005)
def transit():
    mast(2.89,.06)
    box('green',0,-.09,2.46,.648,.104,.87,.024)
    decal('stop',0,-.144,2.46,.627,.851)
    box('coal',0,-.092,1.692,.589,.124,.441,.018)
    decal('routes',0,-.156,1.692,.55,.35)
    box('gold',0,-.093,1.465,.582,.116,.02)
    finish('Bus_Stop','Seongsu Station. Front route card faces −Y.')
    # Backed rain screens, with a clear front and a short return at each end.
    for x in (-1.9,0,1.9):
        box('coal',x,.585,1.23,.105,.108,2.46)
        box('slate',x,.585,.045,.183,.187,.09,.012)
        beam('coal',(x,.585,2.10),(x,-.417,2.434),.076,.082)
        box('coal',x,0,2.42,.113,1.48,.09)
    for x in (-1.9,1.9):
        box('coal',x,-.198,1.22,.073,.081,2.44)
        box(G,x,.195,1.274,.037,.71,2.07)
        for z in (.227,2.31):box('coal',x,.19,z,.068,.795,.062)
        for z in (1.12,1.195):box('green',x,.19,z,.04,.712,.042)
    for x in (-.95,.95):
        box(G,x,.587,1.274,1.795,.04,2.07)
        for z in (1.12,1.195):box('green',x,.587,z,1.79,.048,.042)
    for z in (.227,2.31):box('coal',0,.585,z,3.84,.07,.066)
    box('slate',0,0,2.52,4.19,1.56,.158,.05)
    box('green',0,-.788,2.486,4.203,.078,.186)
    box('white',0,-.836,2.48,4.197,.021,.027)
    box('white',0,-.406,2.424,3.54,.175,.041)
    box('coal',1.26,.514,1.637,.867,.113,.657,.023)
    decal('routes',1.26,.455,1.64,.8,.516)
    box('green',1.26,.518,1.019,.871,.103,.097)
    for i in (-1,1):box('slate',1.26+i*.375,.465,1.2,.042,.054,.31)
    box('green',-1.367,-.833,2.349,.426,.062,.573)
    decal('stop',-1.367,-.866,2.349,.409,.555)
    bench(-.515,.129,0,2.32)
    finish('Bus_Shelter','4.2 m shelter. Opaque backed glazing. Place on a widened walk.')
    bench(0,0,0,1.78)
    finish('Park_Bench','1.78 m seat. Front −Y.')
def safety():
    cyl('coal',0,0,0,.05,.128,.109,16)
    for a,b,k in [(.05,.62,'coal'),(.62,.69,'gold'),(.69,.72,'coal'),(.72,.79,'gold'),(.79,.84,'coal')]:
        cyl(k,0,0,a,b,.082,n=16,base=False,cap=False)
    cyl('silver',0,0,.84,.864,.083,.07,16,base=False)
    finish('Bollard','Reflective bands, 0.864 m high.')
    box('coal',0,0,.026,.396,.396,.052,.015)
    cyl('orange',0,0,.05,.091,.169,.145,16)
    for a,b,k in [(.09,.304,'orange'),(.304,.399,'white'),(.399,.51,'orange'),(.51,.605,'white'),(.605,.739,'orange')]:
        cyl(k,0,0,a,b,.157-.166*a,.157-.166*b,16,'black' if b>.73 else False,False)
    finish('Cone','0.74 m traffic cone.')
    for x in (-1.132,1.132):
        box('coal',x,0,.56,.1,.101,1.12,.019)
        box('coal',x,0,.046,.136,.16,.092,.01)
        box('gold',x,0,.969,.105,.106,.061)
    for z in (.215,.937):box('slate',0,0,z,2.20,.067,.074)
    ring(B,(-1.2,0,1.093),(1.2,0,1.093),.042,n=10)
    for i in range(-7,8):box('coal',i*.141,0,.576,.027,.046,.653)
    box('slate',0,-.04,.565,.453,.047,.196,.012)
    decal('number',0,-.066,.565,.423,.126)
    finish('Guardrail','2.4 m along X. Repeat end to end.')
    p=[(-.304,0),(.304,0),(.304,.122),(.14,.37),(.092,.872),(-.092,.872),(-.14,.37),(-.304,.122)]
    a,b=[[(x,y,z) for y,z in p] for x in (-1,1)]
    lateral(C,a,b);face(C,a[::-1]);face(C,b)
    for x in (-.767,.767):
        for v in (1,-1):
            q=[(x+i,v*(.141-.048*j),.37+.502*j) for i,j in ((-.117,0),(.117,0),(.117,1),(-.117,1))]
            face(H,q if v<0 else q[::-1])
    finish('Median_Barrier','2 m along X. Diagonal hazard strips on both sides.')
def utilities():
    cyl('red',0,0,0,.067,.177,n=16)
    cyl('red',0,0,.067,.574,.112,n=16,base=False)
    for i in range(8):
        cyl('coal',.147*cos(i*pi/4),.147*sin(i*pi/4),.067,.091,.015,n=6,base=False)
    for q in (0,pi):
        def pos(r):return (r*cos(q),r*sin(q),.395)
        ring('red',pos(.07),pos(.18),.076)
        ring('silver',pos(.18),pos(.204),.073)
        ring('red',pos(.204),pos(.238),.071,.062,8)
        ring('coal',pos(.238),pos(.256),.032,n=6)
    for a,b,r,s,k in [(.538,.575,.133,.133,'white'),(.575,.607,.145,.145,'red'),(.607,.68,.13,.079,'red'),(.68,.704,.07,.07,'red'),(.704,.745,.033,.033,'silver')]:
        cyl(k,0,0,a,b,r,s,16,base=False)
    finish('Hydrant','Twin side couplings.')
    box(C,0,0,.091,1.36,.61,.182,.023)
    box(E,0,0,.917,1.246,.536,1.47,.019)
    box('slate',0,0,1.67,1.31,.594,.074,.024)
    for x in (-.304,.304):
        box('coal',x,-.271,.915,.59,.03,1.368)
        box(E,x,-.29,.915,.575,.024,1.35)
        box('coal',x*.247,-.328,.92,.034,.056,.162)
        for z in (.44,1.43):box('slate',x*1.9,-.291,z,.034,.046,.101)
        for i in range(6):box('slate',x,-.315,.32+.044*i,.433,.034,.018)
    decal('danger',-.307,-.304,1.197,.396,.113)
    decal('number',.313,-.304,1.41,.278,.08)
    finish('Power_Cabinet','Double doors open toward −Y. Includes plinth.')
    cyl(C,0,0,0,9.28,.174,.095,12)
    cyl(H,0,0,.23,1.45,.176,.166,12)
    for z in (.211,1.46,3.25,5.15,6.82,7.99,8.92):
        cyl('coal',0,0,z-.033,z+.033,.19-z*.008, n=8)
    for z,w in ((8,1.57),(8.93,2.34)):
        box('slate',0,-.149,z,w,.104,.088)
        for x in (-w*.418,0,w*.418):
            cyl('coal',x,-.15,z,z+.239,.036,n=8)
            for i in range(3):cyl('white',x,-.15,z+.073+.048*i,z+.108+.048*i,.068,.045,8,base=False)
        for x in (-1,1):
            beam('slate',(0,-.1,z-.445),(x*w*.354,-.149,z),.038,.036)
    box('slate',.21,0,5.104,.22,.279,.639,.03)
    box('coal',.233,-.149,5.1,.152,.032,.434)
    for i in range(3):
        ring('black',(.18+.045*i,0,4.8),(.18+.045*i,0,3.34),.016,n=6)
        ring('black',(.18+.045*i,0,3.34),(.12,0,3.25),.016,n=6)
    decal('number',0,-.163,2.22,.211,.061)
    finish('Utility_Pole','9.28 m pole, crossarms on X. Place wires separately.')
    for x,k,t in [(-.256,'slate','trash'),(.256,'green','reuse')]:
        box(k,x,0,.483,.494,.502,.895,.031)
        box('coal',x,0,.08,.466,.47,.16)
        box('coal',x,-.256,.756,.393,.036,.176,.014)
        box(k,x,-.273,.693,.389,.023,.032)
        box('silver',x,-.273,.855,.414,.071,.034,.012)
        decal(t,x,-.253,.538,.415,.116)
        for i in (-1,1):box('coal',x+i*.201,-.256,.251,.026,.019,.067)
    finish('Sorting_Bins','General waste left, recycling right.')
    box(D,0,0,.057,1.225,.5,.114,.019)
    box(C,0,0,.316,1.338,.613,.45,.019)
    box(D,0,0,.54,1.228,.517,.026)
    # Folded blades in three clusters. The narrow strips share the wayfinding texture.
    for i in range(3):
        x=(i-1)*.397
        for j in range(19):
            a=j*2.4+i*3.15;u,v=cos(a),sin(a)
            r=.076+.175*j/19;h=.442-.237*j/19+.045*sin(j*34+i)
            p=V((x+.09*u,.074*v,.54))
            mid=p+V((r*u*.37,r*v*.37,h*.805))
            tip=p+V((r*u,r*v,h))
            d=V((-.034*v,.034*u,0))
            q=[p-d*.42,p+d*.42,mid+d,tip,mid-d]
            leaf='sage' if j%4==0 else 'leaf'
            face(leaf,q);face(leaf,[v+V((0,0,-.002)) for v in q[::-1]])
    finish('Grass_Planter','Low precast trough. Two-sided blade geometry.')
    box('coal',0,0,.008,.672,.365,.016,.007)
    flat(F,0,0,.018,.6,.3,(0,.15))
    for x in (-.314,.314):
        for y in (-.138,.138):cyl('silver',x,y,.016,.02,.009,n=6,base=False)
    finish('Gutter_Drain','Apply directly at road elevation. Long axis X.')
    cyl('coal',0,0,0,.014,.357,n=32)
    cyl('black',0,0,.014,.018,.331,n=32,base=False)
    cyl('slate',0,0,.018,.021,.322,n=32,base=False,cap='raised-tread-plate')
    cyl('coal',0,0,.021,.026,.113,n=16,base=False)
    for i in range(6):
        a=i*pi/3
        cyl('black',.275*cos(a),.275*sin(a),.021,.026,.019,n=8,base=False)
    for i in range(3):box('silver',0,(i-1)*.034,.027,.138,.012,.002)
    finish('Manhole','Apply directly at road elevation.')
    cyl('orange',0,0,0,2.55,.048)
    cyl('coal',0,0,0,.051,.117)
    for z in (.53,.89):cyl('white',0,0,z,z+.218,.05)
    ring('orange',(0,0,2.458),(0,-.137,2.458),.182,.388,32,False)
    ring('orange',(0,-.137,2.458),(0,-.192,2.458),.388,n=32,base=False)
    ring('black',(0,-.192,2.458),(0,-.20,2.458),.365,n=32,base=False)
    for j in range(3):
        r=.35-j*.11
        ring(B,(0,-.2-.081*(1-(r/.35)**2),2.458),(0,-.2-.081*(1-((r-.11)/.35)**2),2.458),r,r-.11,24,False if j<2 else B,False)
    for j in range(12):
        a,b=pi*j/12,pi*(j+1)/12
        p=[(.391*cos(t),y,2.458+.391*sin(t)) for t,y in ((a,-.163),(b,-.163),(b,-.204-.124*sin(b)),(a,-.204-.124*sin(a)))]
        face('orange',p);face('orange',[(x,y,z-.002) for x,y,z in p[::-1]])
    finish('Convex_Mirror','Orange safety mirror with stainless approximation. No live reflections.')
def props():
    signals();transit();safety();utilities()
run()
