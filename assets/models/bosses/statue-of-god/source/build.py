"""blender -b -t 3 -P source/build.py -- export render"""
import bpy, bmesh, sys, os, math, json
from mathutils import Vector as V, Matrix, Euler
from math import cos,sin,pi,exp,sqrt,radians,atan2
from pathlib import Path
D=Path(__file__).resolve().parents[1]
os.chdir(D)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.render.fps=24
sc.unit_settings.system='NONE'
def plain(name,c,rough=.8,em=0):
 m=bpy.data.materials.new(name); m.use_nodes=True
 b=m.node_tree.nodes.get('Principled BSDF')
 b.inputs['Base Color'].default_value=(*c,1)
 b.inputs['Roughness'].default_value=rough
 if em:
  b.inputs['Emission Color'].default_value=(*c,1)
  b.inputs['Emission Strength'].default_value=em
 m.diffuse_color=(*c,1)
 return m
stone=plain('Temple • basalt',(.32,.35,.4))
tree=stone.node_tree; bs=tree.nodes.get('Principled BSDF')
for j,(suffix,key) in enumerate(zip(['Color','Roughness','Normal'],['Base Color','Roughness','Normal'])):
 a=tree.nodes.new('ShaderNodeTexImage');a.location=(-740,280-340*j)
 a.image=bpy.data.images.load(str(D/'textures'/('Stone_'+suffix+'.png')))
 if j:a.image.colorspace_settings.name='Non-Color'
 pin=a.outputs[0]
 if j==2:
  norm=tree.nodes.new('ShaderNodeNormalMap');norm.location=(-370,-320)
  tree.links.new(pin,norm.inputs[1]);pin=norm.outputs[0]
 tree.links.new(pin,bs.inputs[key])
dark=plain('Cavities',(.002,.0025,.005))
enamel=plain('Carved ivory',(.68,.72,.74),.49)
iris=plain('Cold fire',(.64,.84,1),.22,8)
cut=plain('Incisions',(.052,.063,.08))
def active(o):
 bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o
def clamp(t):return min(1,max(0,t))
def mix(a,b,t):return a+(b-a)*t
def weight(a,b,t):
 t=clamp(t)
 return {a:1-t,b:t}
def sp(x,k):return math.copysign(abs(x)**k,x)
T=2*pi
class Mesh:
 def __init__(self,name,bone=None):
  self.name=name;self.b=bone;self.p=[];self.q=[];self.w=[];self.f=[];self.m=[];self.s=[]
 def v(self,p,w=None,q=None):
  self.p.append(tuple(p));self.q.append(tuple(q if q is not None else p));self.w.append(w or self.b)
  return len(self.p)-1
 def face(self,f,m=stone,s=True):
  self.f.append(list(f));self.m.append(m);self.s.append(s)
 def strip(self,r,t,m=stone,s=True,loop=True):
  for i in range(0 if loop else 1,len(r)):
   self.face([r[i-1],r[i],t[i],t[i-1]],m,s)
 def loft(self,rows,m=stone,s=True,caps=True):
  for i in range(1,len(rows)):self.strip(rows[i-1],rows[i],m,s)
  if caps:
   for r in [rows[0][::-1],rows[-1]]:self.face(r,m,False)
 def oval(self,profiles,n=16,m=stone,s=True,power=1,warp=None,caps=True):
  rows=[]
  for j,(x,y,z,a,b,*bone) in enumerate(profiles):
   row=[]
   for i in range(n):
    t=T*i/n; p=(x+a*sp(sin(t),power),y-b*sp(cos(t),power),z)
    if warp:p=warp(p,t,j)
    row.append(self.v(p,bone[0] if bone else None))
   rows.append(row)
  self.loft(rows,m,s,caps)
 def pipe(self,path,n=8,m=stone,s=True,alt=None):
  def sample(path,i):
   p=path[i];k=(V(path[min(i+1,len(path)-1)][:3])-V(path[max(0,i-1)][:3])).normalized()
   u=k.cross(V((0,1,0)) if abs(k.y)<.98 else V((1,0,0))).normalized()
   v=k.cross(u)
   return [V(p[:3])+p[3]*(u*cos(j*T/n)+v*sin(j*T/n)) for j in range(n)]
  rows=[]
  for i,p in enumerate(path):
   r=sample(path,i);q=sample(alt,i) if alt else r
   rows.append([self.v(a,p[4] if len(p)>4 else None,b) for a,b in zip(r,q)])
  self.loft(rows,m,s)
 def finish(self,rig=None,scale=12):
  data=bpy.data.meshes.new(self.name)
  data.from_pydata(self.p,[],self.f);data.update()
  mats=list(dict.fromkeys(self.m))
  for m in mats:data.materials.append(m)
  for f,m,s in zip(data.polygons,self.m,self.s):
   f.material_index=mats.index(m);f.use_smooth=s
  bm=bmesh.new();bm.from_mesh(data);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(data);bm.free()
  data.update()
  uv=data.uv_layers.new(name='StoneUV')
  for f in data.polygons:
   a=max(range(3),key=lambda i:abs(f.normal[i]))
   u,v=[(1,2),(0,2),(0,1)][a]
   for i in f.loop_indices:
    p=data.vertices[data.loops[i].vertex_index].co
    uv.data[i].uv=(p[u]/scale,p[v]/scale)
  o=bpy.data.objects.new(self.name,data);sc.collection.objects.link(o)
  if rig:
   for i,w in enumerate(self.w):
    for k,t in (w if isinstance(w,dict) else {w:1}).items():
     if t>0:(o.vertex_groups.get(k) or o.vertex_groups.new(name=k)).add([i],t,'REPLACE')
   o.parent=rig;o.modifiers.new('Skin','ARMATURE').object=rig
  if self.p!=self.q:
   o.shape_key_add(name='Basis');key=o.shape_key_add(name='SinisterSmile')
   for p,q in zip(key.data,self.q):p.co=q
  print('TRIS',o.name,sum(len(f.vertices)-2 for f in data.polygons),flush=True)
  return o
bones={}
def bone(n,a,b,parent=None):bones[n]=(a,b,parent)
bone('Root',(0,0,0),(0,0,5))
bone('Hips',(0,0,31),(0,0,35),'Root')
bone('Spine',(0,0,35),(0,0,42),'Hips')
bone('Chest',(0,0,42),(0,0,50),'Spine')
bone('Neck',(0,0,50),(0,0,54),'Chest')
bone('Head',(0,0,54),(0,0,61),'Neck')
sides=[(-1,'.R'),(1,'.L')]
for d,l in sides:
 def limb(n,a,b,parent):
  def loc(p):return (d*p[0],*p[1:])
  bone(n+l,loc(a),loc(b),parent if parent in ('Chest','Hips') else parent+l)
 limb('Thigh',(4.7,0,31),(4.7,0,16),'Hips')
 limb('Shin',(4.7,0,16),(4.7,0,2),'Thigh')
 limb('Foot',(4.7,0,2),(4.7,-6,1),'Shin')
 limb('Clavicle',(1,0,49),(9,0,49),'Chest')
 limb('Arm',(9,0,49),(11.7,0,39),'Clavicle')
 limb('Forearm',(11.7,0,39),(13.2,0,29.5),'Arm')
 limb('Hand',(13.2,0,29.5),(13.4,0,26.45),'Forearm')
 limb('Fingers',(13.4,0,26.45),(13.45,0,24),'Hand')
ad=bpy.data.armatures.new('TempleSentinel')
rig=bpy.data.objects.new('StatueOfGod',ad);sc.collection.objects.link(rig)
active(rig);bpy.ops.object.mode_set(mode='EDIT')
for n,(a,b,p) in bones.items():
 e=ad.edit_bones.new(n);e.head=a;e.tail=b
 if p:e.parent=ad.edit_bones[p]
bpy.ops.object.mode_set(mode='OBJECT')
ad.display_type='STICK'

# Continuous mask. Column spacing changes with expression to preserve lip topology.
face=Mesh('Visage','Head')
face.pipe([(-.42,-2.37,55.79,.008),(-.26,-2.438,55.77,.037),(0,-2.476,55.75,.045),(.26,-2.438,55.77,.037),(.42,-2.37,55.79,.008)],6,cut,alt=[(x,-2,54.63,.004) for x in [-.4,-.2,0,.2,.4]])
def gauss(t):return exp(-t*t)
def depth(x):return -2.38+.102*x*x+.014*x**4
def skin(x,z,g):
 a=abs(x)
 socket=.38*gauss((a-1.13)/.73)*gauss((z-58)/.415)
 ridge=-.35*gauss((z-58.52-.13*a)/.25)*gauss((a-1.03)/1.18)
 bridge=-.55*gauss(x/.245)*gauss((z-57.43)/.82)
 cheek=-.25*gauss((a-1.62)/.62)*gauss((z-57.16-.12*g)/.48)
 fold=g*(.26*gauss((a-1.96+.96*(z-56.45))/.14)-.15*gauss((a-2.12+.94*(z-56.45))/.18))*gauss((z-56.95)/.58)
 return depth(x)+socket+ridge+bridge+cheek+fold
def profile(i,g):
 t=i/16;a=abs(t);s=1 if t>=0 else -1
 x=t*2.36
 rows=[]
 def row(x,z,y=None):rows.append((x,skin(x,z,g) if y==None else y,z))
 for z,w,y in [(60.82,.69,.56),(60.36,.92,.18),(59.6,1,.04),(59.04,1,0),(58.76,1,0),(58.53,1,0),(58.33,1,0),(58.10,1,0),(57.88,1,0),(57.68,1,0),(57.47,1,0),(57.2,1,0),(57.01,1,0)]:
  row(w*x,z,skin(w*x,z,g)+y)
 u=min(1,abs(i)/12);h=clamp((abs(i)-12)/4)
 xx=s*(mix(.86,2.015,g)*u+h*mix(1.08,.32,g))
 peak=gauss((u-.26)/.17)
 top=mix(56.08+.15*(1-u)+.069*peak,56.32+.13*peak-.285*gauss((u-.75)/.22)+.16*u**6,g)
 bottom=mix(56.08+.023*(1-u*u),54.86+.27*u**2+1.335*u**4,g)
 if u==1:bottom=top-.009
 fullness=(1-u**2)**.6
 y=depth(xx)-g*.17*u**4
 row(mix(x,xx,.39),56.82+.09*g*u)
 row(mix(x,xx,.78),mix(56.79,top,.53),mix(depth(x),y,.75)-.09*fullness)
 row(xx,top+.095,y-.15*fullness-.055*g)
 row(xx,top,y-.12*fullness-.02*g)
 row(xx,top-.008,y+.46*fullness)
 row(xx,bottom+.005,y+.46*fullness)
 row(xx,bottom,y-.105*fullness)
 row(xx,bottom-.135,y-.24*fullness)
 row(xx*.984,bottom-.23,y-.079*fullness)
 for k,z,w,dy in [(.28,55.62,.76,.145),(.5,55.37,.66,-.085),(.79,55.08,.55,-.09),(1,54.84,.47,.06),(1,54.57,.29,.39)]:
  width_at_grin={55.62:.86,55.37:.756,55.08:.615,54.84:.52,54.57:.31}[z]
  X=mix(xx,x*mix(w,width_at_grin,g),k)
  Z=mix(z,mix(bottom-.23,53.96+.73*a**2,k),g)
  if w==.36:Z-=g*.26
  row(X,Z,depth(X)+dy+.42*k*a*a)
 return rows
cols=[[profile(i,g) for i in range(-16,17)] for g in [0,1]]
rows=[]
for j in range(len(cols[0][0])):
 r=[face.v(p[j],q=q[j]) for p,q in zip(*cols)]
 if j:
  for i in range(32):
   face.face([rows[-1][i],rows[-1][i+1],r[i+1],r[i]],dark if 17<=j<=19 and 4<=i<28 else stone)
 rows.append(r)
# Cranial return
backs=[]
for r in rows:
 line=[r[-1]]
 for i in range(1,10):
  def back(p):
   x,y,z=p;t=pi*i/10
   return x*cos(t),y+(2.05-y)*sin(t),z
  line.append(face.v(back(face.p[r[-1]]),q=back(face.q[r[-1]])))
 line.append(r[0]);backs.append(line)
 if len(backs)>1:face.strip(backs[-2],line,loop=False)
for i in [0,-1]:face.face(rows[i]+backs[i][1:-1])
# Separate bridge, alae and nostrils
face.oval([(0,-2.32,56.79,.08,.12),(0,-2.54,56.875,.29,.37),(0,-2.57,56.98,.42,.54),(0,-2.61,57.115,.389,.59),(0,-2.54,57.31,.23,.56),(0,-2.47,57.87,.19,.4),(0,-2.4,58.46,.33,.22)],12,power=.85)
for d,l in sides:
 face.oval([(d*.224,-2.882,56.87,.039,.03),(d*.234,-2.955,56.96,.102,.096),(d*.206,-3.026,57.088,.058,.044),(d*.193,-3.04,57.136,.014,.018)],8,dark)
 # Carved orbits and lids
 def orbit(i,k,g):
  t=T*i/24;u=cos(t)
  x=1.113+(.73+.013*g)*u*k
  z=58+(.32+.018*g)*sin(t)*k*(.78+.22*abs(sin(t)))+(.065-.06*g)*u+.088*sin(t)**2-.042*cos(t)**2
  y=depth(x)+.14-.23*(k-.82)-.13*max(0,sin(t))*k-.09*g
  return d*x,y,z
 rings=[]
 for j,k in enumerate([.035,.56,.93,1,1.09,1.22,1.39]):
  def point(i,g):
   x,y,z=orbit(i,k,g)
   if j<4:y=depth(x)+.032-.14*(1-k*k)-.08*g
   if j==4:y-=.048
   if j==5:y-=.043
   if j==6:y=skin(x,z,g)+.09
   return (x,y,z)
  r=[face.v(point(i,0),q=point(i,1)) for i in range(24)]
  if j:face.strip(rings[-1],r,dark if j<=3 else stone)
  else:face.face(r,dark)
  rings.append(r)
 # Cheek incisions from lower lids
 line=[(1.4,57.8),(1.445,57.59),(1.51,57.43),(1.555,57.14),(1.61,56.94),(1.65,56.81)]
 def scar(g):
  pts=[]
  for i,(x,z) in enumerate(line):
   x+=g*i*.037;z+=g*.08
   pts.append((d*x,skin(x,z,g)-.02,z,[.022,.028,.021,.017,.016,.004][i]))
  return pts
 face.pipe(scar(0),5,cut,alt=scar(1))
 eye=Mesh('Eye'+l,'Head')
 loops=[]
 for i in range(20):
  t=i*T/20;row=[]
  for j in range(6):
   r=.081+.032*cos(T*j/6)
   x=d*(1.11+r*cos(t));z=58+r*sin(t)
   row.append(eye.v((x,depth(x)-.218+.032*sin(T*j/6),z)))
  loops.append(row)
 eye.loft(loops+[loops[0]],iris,caps=False)
 eye.finish(rig)
 # Tension lines open from the alae as the cheeks rise.
 for spec in [[(.45,57.17,.012),(.62,57.11,.045),(.98,57.02,.035),(1.34,56.85,.029),(1.75,56.6,.01)],[(.36,57.85,.005),(.54,57.63,.037),(.78,57.51,.025),(1.16,57.38,.004)],[(.04,58.22,.004),(.19,58.32,.025),(.26,58.45,.007)]]:
  p=[(d*x,skin(x,z,0)+.102,z,r*.2) for x,z,r in spec]
  q=[(d*x,skin(x,z,1)-.025,z,r) for x,z,r in spec]
  face.pipe(p,5,cut,alt=q)
# Two curved rows with independently modeled incisal edges
for top in [True,False]:
 for i in range(16):
  u=(i-7.5)/8; a=abs(u)
  rings=[]
  for k,(t,w) in enumerate([(0,.42),(.161,1),(.67,1),(1,.22)]):
   row=[]
   for j in range(6):
    def tooth(g):
     x=1.71*sin(1.26*u)+w*.137*cos(u*1.26)*sp(sin(j*T/6),.66)
     z=55.60+.375*a*a+.018*sin(i*4.1)+(1 if top else -1)*(.004+t*(.528+.042*cos(i*3))*(1-.37*a))
     y=depth(x)+.075-.112*sp(cos(j*T/6),.63)+a*a*.045
     return (mix(x*.454,x,g),mix(-1.70+.17*x*x,y,g),mix(56.17+(z-55.54)*.12,z,g))
    row.append(face.v(tooth(0),q=tooth(1)))
   rings.append(row)
  face.loft(rings,enamel)
mask=face.finish(rig,6)
smile=mask.data.shape_keys.key_blocks[1]
exec((D/'source/studio.py').read_text())
# Veil, star points and raised diadem
head=Mesh('Crown_and_veil','Head')
head.oval([(0,.33,51.4,5.7,3.49,'Chest'),(0,.5,52.45,4.63,3.13,weight('Neck','Chest',.55)),(0,.4,53.58,3.35,2.85,'Neck'),(0,.61,55.1,2.86,2.45),(0,.49,58.5,2.76,2.26),(0,.21,60,2.91,2.72),(0,.15,60.94,2.52,2.61)],24)
for d,l in sides:
 head.oval([(d*6,.23,51,1.96,1.46,'Chest'),(d*4.34,-.11,52.2,1.67,1.75,weight('Chest','Neck',.5)),(d*3.05,-.61,53.41,1.04,1.54,'Neck'),(d*2.54,-.74,55,.745,1.46),(d*2.5,-.68,57.9,.61,1.29),(d*2.2,-.58,59.44,.7,1.37),(d*1.75,-.41,60.28,.86,1.35)],12,power=.72)
 head.pipe([(d*6.84,-1.01,51.26,.27,'Chest'),(d*4,-1.91,52.12,.26,'Neck'),(d*2.68,-2.03,53.34,.22,'Neck'),(d*2.4,-2,55.5,.2),(d*2.35,-1.92,58.63,.21),(d*1.8,-2,59.8,.21)],7)
 head.pipe([(d*2.68,0,59.65,.31),(d*4.07,0,59.83,.24),(d*9.82,0,60.75,.025)],7,s=False)
# Circular nimbus
for height,radius,thick in [(59.67,3.82,.14)]:
 rings=[]
 for i in range(32):
  t=T*i/32
  rings.append([head.v((sin(t)*(radius+thick*cos(a*pi/3)),-cos(t)*(radius+thick*cos(a*pi/3)),height+thick*sin(a*pi/3))) for a in range(6)])
 head.loft(rings+[rings[0]],caps=False)
# pointed brow in relief
for d,l in sides:
 path=[(0,-3.13,58.49),(.75,-2.97,59.50),(1.56,-2.65,59.29),(2.25,-1.85,59.05),(2.85,-.9,58.67)]
 head.loft([[head.v((d*x,y+u,z+v)) for u,v in [(0,0),(-.12,.145),(0,.32),(.55,.35),(.51,0)]] for x,y,z in path],s=False)
head.oval([(0,0,59.06,2.89,2.73),(0,0,59.64,3,2.85),(0,0,61.4,3.04,2.92)],24,warp=lambda p,t,j:(*p[:2],p[2]-.54*max(0,cos(6*t))*(j==0)))
for i in range(6):
 a=i*T/6
 rings=[]
 for spread,h,r in [(.53,60.24,2.87),(.415,61.35,3),(.20,62.73,3.15),(.011,65 if i in [0,3] else 64.7,3.47)]:
  rings.append([head.v((sin(a+spread*k)*(r+m),-cos(a+spread*k)*(r+m),h)) for k,m in [(-1,0),(0,.16),(1,0),(0,-.25)]])
 head.loft(rings,s=False)
head.finish(rig)
# layered fan, throat and broad chevron
mantle=Mesh('Gorget','Chest')
mantle.oval([(0,0,47,11.94,6.39),(0,0,47.24,12.05,6.45),(0,0,48.9,11.45,6.14),(0,0,50.26,8.25,5.77),(0,0,51.48,6.34,4.49),(0,0,52.29,3.87,3.69)],32,power=.88,warp=lambda p,t,i:(*p[:2],p[2]-max(0,1-i/4)*3.52*(1-abs(sin(t)))**1.32))
for i in range(24):
 a=i*T/24
 rings=[]
 for z,x,y,sag in [(52.45,3.77,3.75,0),(51.14,7,5.23,.18),(50.65,8.57,5.8,.36),(49.66,10.7,6.15,.77),(48.65,11.62,6.75,2.05)]:
  ring=[]
  for f,r in [(-.47,-.31),(-.47,.155),(-.42,.24),(.42,.24),(.47,.155),(.47,-.31)]:
   t=a+f*T/24
   ring.append(mantle.v(((x+r)*sp(sin(t),.89),-(y+r)*sp(cos(t),.89),z-sag*(1-abs(sin(t)))**1.3)))
  rings.append(ring)
 mantle.loft(rings,s=False)
 if cos(a)>-.01:
  pts=[]
  for ring in rings:
   u,v,z=mantle.p[ring[1]];pts.append((u,v,z,.042))
  mantle.pipe(pts,4,cut)
mantle.finish(rig)
robe=Mesh('Vestments','Spine')
def fold(p,t,j):
 x,y,z=p;v=.65*cos(t*8+sin(z*.5+t*2))+.29*cos(15*t+z*.3)
 a=[.3,.56,.4,.67,1,.94,.68,.71,.54,.45,.2][j]
 if cos(t)>0:
  v+=.85*gauss((abs(x)-3.4)/1.43)-.82*gauss((abs(x)-2.21)/.58)
  if j in [3,5,7]:v-=.48
  if j in [4,6]:v+=.31
 return (x+1.12*v*a*sin(t),y-1.1*v*a*cos(t),z+a*(.84*sin(3*t+z*.24)+.6*sin(5*t+1)))
robe.oval([(0,0,31.8,7.96,5.29,'Hips'),(0,0,32.8,9.04,6.01,'Hips'),(0,0,34,9.11,6.04,weight('Hips','Spine',.4)),(0,0,35,9.6,6.64),(0,0,36,9.69,6.85),(0,0,37.39,8.91,5.93),(0,0,38.13,8.7,5.86),(0,0,39.42,8.63,5.55,weight('Chest','Spine',.62)),(0,0,42.36,8.92,5.77,'Chest'),(0,0,46.1,9.91,5.9,'Chest'),(0,0,49.72,8.95,4.85,'Chest')],36,warp=fold)
robe.oval([(0,0,z,a,b,'Hips') for z,a,b in [(31.78,9.61,6.63),(32,9.77,6.84),(32.54,9.22,6.47),(32.67,9.61,6.79),(33.42,9.2,6.38),(33.54,9.54,6.79),(34.26,9.11,6.48)]],32,warp=lambda p,t,i:(*p[:2],p[2]+.31*sin(2*t+i*.41)))
# Relief pleats; a single continuous hem blending across the two legs
skirt=[]
for z,a,b in [(.81,12.64,7.01),(1.07,12.65,7.1),(2,12.52,7.04),(6,12.09,6.77),(10,11.64,6.6),(13.6,11.26,6.35),(16,11.04,6.21),(18.5,10.87,6.16),(22,10.46,6.23),(26,10.09,6.28),(29,9.62,6.21),(31,9.36,6.17),(33,9.1,6.08)]:
 row=[]
 for i in range(56):
  t=T*i/56;u=sin(t);v=cos(t)
  r=.72*cos(10*t+.67*sin(z*.19+2*t))+.39*cos(16*t-.037*z)+.23*cos(5*t+z*.066)
  pleat=clamp((33-z)/5)
  r*=pleat
  x=sp(u,mix(1,.83,pleat))*(a+r);y=-sp(v,mix(1,.84,pleat))*(b+r)
  if v>0:
   y+=pleat*(1.03*gauss(x/1.68)+.52*gauss((abs(x)-4.3)/.57))
   y-=pleat*.74*gauss((abs(x)-6.31)/1.12)
  x-=math.copysign(max(0,abs(x)-11.82)*clamp((y+3.2)/3),x)
  w=clamp(.5+x/9)
  # Widen the transition on the inside of a seated bend.
  if z<2.1:
   weights={'Foot.L':w,'Foot.R':1-w}
  elif z<=23:
   f=clamp(.5+(z-16)/(8.5+max(0,y)*1.82))
   weights={'Shin.L':w*(1-f),'Shin.R':(1-w)*(1-f),'Thigh.L':w*f,'Thigh.R':(1-w)*f}
  else:
   f=clamp((z-26)/7)
   weights={'Thigh.L':w*(1-f),'Thigh.R':(1-w)*(1-f),'Hips':f}
  row.append(robe.v((x,y,z+.4*sin(t*6+z*.16)+.18*cos(t*3)),weights))
 skirt.append(row)
robe.loft(skirt,caps=False)
robe.face(skirt[0][::-1],stone,False)
robe.finish(rig)
for d,l in sides:
 limbMesh=Mesh('Sleeve'+l,'Arm'+l)
 A,B,H,F,P='Arm'+l,'Forearm'+l,'Hand'+l,'Fingers'+l,'Foot'+l
 def sleeve(p,t,j):
  x,y,z=p;f=sin(5*t+z*.46)*.23+.16*cos(8*t+z*.27)
  return (x+sin(t)*f,y-cos(t)*f,z+(1+sin(t)*d)*[0,.2,.25,.35,.54,.42,.4,.62,.38,.26,.18,-.13,-.46,-2.53,-2.59,-2.49,-.96][j]+.32*cos(t*3))
 limbMesh.oval([(x*d,0,z,a,b,bone) for x,z,a,b,bone in [(8.64,49.98,1.81,2.69,weight('Chest',A,.5)),(9.04,48,3.17,4.15,A),(9.95,45.21,3.42,4.26,A),(10.84,42,3.64,4.58,A),(11.35,39.67,3.74,4.88,weight(A,B,.3)),(11.37,39.33,3.64,4.74,weight(A,B,.46)),(11.61,38.98,3.04,4.12,weight(A,B,.55)),(11.74,38.55,3.12,4.23,weight(A,B,.66)),(11.78,37.78,3.61,4.64,weight(A,B,.77)),(11.94,36.71,3.53,4.52,B),(12.21,35.56,3.22,4.23,B),(12.46,34,3.41,4.69,B),(12.88,31.74,3.79,5.07,B),(13.18,30.55,4.11,5.39,B),(13.18,30.29,4.14,5.44,B),(13.18,30.32,3.83,5.07,B),(13.13,32.72,2.55,3.82,B)]],20,warp=sleeve)
 limbMesh.oval([(12.56*d,0,34.13,2.04,2.52,B),(13.18*d,0,30,1.47,1.58,B),(13.24*d,0,29.18,1.36,1.34,H)],12)
 limbMesh.finish(rig)
 hand=Mesh('Hand'+l,H)
 hand.oval([(d*x,y,z,a,b,w) for x,y,z,a,b,w in [(13.17,0,30.25,1.32,1.47,B),(13.21,0,29.53,1.38,1.25,weight(B,H,.52)),(13.26,.04,28.92,1.56,.98,H),(13.29,.09,27.56,1.94,1.01,H),(13.29,.09,26.64,1.98,.87,H),(13.29,0,26.23,1.8,.61,weight(H,F,.4))]],12,power=.79)
 for j in range(4):
  base=13.28+(j-1.5)*.939;z=26.68-[0,.13,.06,-.14][j];length=[2.84,3.13,2.94,2.44][j]
  hand.oval([(d*(base-.05*t+(j-1.5)*.05*t),y,z-length*t,r,r*1.2,w) for t,y,r,w in [(0,0,.52,H),(.15,.027,.48,weight(H,F,.73)),(.39,.16,.464,F),(.49,.215,.467,F),(.72,.46,.411,F),(.8,.58,.41,F),(.963,.96,.35,F),(1,1.11,.23,F)]],8,power=.8)
  hand.pipe([(d*base,-.64,z,.27,H),(d*base,-.81,z+.49,.28,H),(d*mix(base,13.2,.46),-.91,28.77,.111,H)],6)
 hand.pipe([(d*12.38,.04,28.46,.75),(d*11.6,.48,27.97,.682),(d*11.08,.9,27.2,.55),(d*10.95,1.26,26.66,.545),(d*11.05,1.63,26.03,.445),(d*11.23,1.78,25.86,.33)],9)
 hand.finish(rig)
 foot=Mesh('Foot'+l,P)
 foot.oval([(4.7*d,y,z,a,b) for y,z,a,b in [(-2.59,0,2.53,5.52),(-2.59,.33,2.67,5.74),(-2.47,1.19,2.61,5.72),(-1.72,1.94,2.43,4.66),(-.46,3.08,1.89,3.04),(0,4.84,1.96,2.52)]],14,power=.78)
 for j in range(5):
  k=[-2,-.79,.31,1.29,2.18][j]
  r=[.71,.601,.55,.5,.436][j]
  foot.oval([(d*(4.7+k),-7.64+.19*j+o,z*r,a*r,b*r) for z,o,a,b in [(0,0,.85,1.89),(.46,0,1,2.22),(1.54,.13,.98,2.21),(2.07,.38,.73,1.68),(2.34,.64,.39,1.07)]],8)
 foot.finish(rig)
# Back slab and solid rails, front edge facing -Y. Local origin below seat center.
th=Mesh('StoneThrone')
def ashlar(x,y,z,w,d,h,c):
 rows=[]
 for level,k in [(z,c),(z+c,0),(z+h-c,0),(z+h,c)]:
  a=w/2-k;b=d/2-k;rad=1.6*c-k
  rows.append([th.v((x+i,y+j,level)) for i,j in [(a-rad,-b),(a,-b+rad),(a,b-rad),(a-rad,b),(-a+rad,b),(-a,b-rad),(-a,-b+rad),(-a+rad,-b)]])
 th.loft(rows,s=False)
ashlar(0,6.5,0,33.94,18.7,1.16,.22)
ashlar(0,6.5,1.16,33,18,9.24,.28)
ashlar(0,13.34,10.4,32.92,4.34,47.9,.31)
for d,l in sides:
 ashlar(d*14.36,-.25,0,4.26,22.82,23.08,.27)
throne=th.finish()
throne.location=(0,11.66,0)
statue=[o for o in sc.objects if o.parent==rig]
print('TOTAL',sum(len(f.vertices)-2 for o in statue for f in o.data.polygons),flush=True)

# Motion controls use parent-space rotations expressed around rest-world axes.
def pose(sit=0,turn=0,nod=0,lean=0,twist=0,roll=0,step=0,stomp=0,sweep=0,charge=0,drop=0,sway=0,breath=0,reach=0,walk=None,attack=0):
 q={}
 for k in globals().get("gathers",{}).values():k.value=clamp(1.6*sit)
 def rot(name,x=0,y=0,z=0):q[name]=Euler(tuple(map(radians,(x,y,z))),'XYZ').to_quaternion()
 rot('Spine',lean*.54,roll*.38,twist*.4)
 rot('Chest',lean*.46+breath,roll*.62,twist*.6)
 rot('Head',nod*.7-lean*.6,0,turn*.73-twist*.5)
 rot('Neck',nod*.3-lean*.2,0,turn*.27-twist*.15)
 a=pi*.5*sit
 translation=V((sway,15*sin(a),15*cos(a)-15-drop))
 if walk!=None:
  translation.x=1.06*sin(T*walk)
  translation.z=-1.37-.50*cos(T*2*walk)
  step=cos(T*walk)
 for d,l in sides:
  flex=max(0,d*step)
  lift=stomp if d==1 else 0
  thigh=-90*sit-19*step*d-51*lift
  shin=90*sit+9*flex+38*lift
  if walk!=None:
   phase=(walk+(0 if d>0 else .5))%1
   # Solve each 15/14 stud chain for a planted support and a high swing.
   u=(phase-.5)*2
   y=17*phase-4.25 if phase<.5 else 4.25-8.5*(u-sin(T*u)/T)
   h=0 if phase<.5 else 3.75*sin(pi*u)**2
   down=math.hypot(29+translation.z-h,translation.x)
   shin=math.degrees(math.acos(max(-1,min(1,(down**2+y*y-421)/420))))
   thigh=math.degrees(atan2(y,down)-atan2(14*sin(radians(shin)),15+14*cos(radians(shin))))
  q['Thigh'+l]=Euler((radians(thigh),-d*radians(3.6*sit+3*lift),0),'YXZ').to_quaternion()
  q['Shin'+l]=q['Thigh'+l].inverted()@Euler((radians(thigh+shin),0,0)).to_quaternion()
  rot('Foot'+l,-thigh-shin)
  if walk!=None:
   lean_leg=Euler((0,atan2(translation.x,29+translation.z-h),0)).to_quaternion()
   q['Thigh'+l]=lean_leg@q['Thigh'+l]
   q['Foot'+l]=q['Foot'+l]@lean_leg.inverted()
  swing=sweep if d==-1 else 0
  rot('Clavicle'+l,0,-d*(3*charge+7*abs(swing)),-d*5*reach)
  rot('Arm'+l,-20*sit+14*d*step-13*charge-24*reach-78*attack*(d==-1),-d*(5*charge+12*reach+14*attack*(d==-1)),swing*69)
  rot('Forearm'+l,-70*sit-9*charge-14*reach-8*attack*(d==-1))
  rot('Hand'+l,1*sit-7*charge,0,0)
  rot('Fingers'+l,62*sit+18*charge+13*attack*(d==-1))
 for p in rig.pose.bones:
  p.rotation_mode='QUATERNION'
  r=p.bone.matrix_local.to_quaternion()
  p.rotation_quaternion=r.inverted()@q.get(p.name,Euler().to_quaternion())@r
  p.location=r.inverted()@translation if p.name=='Root' else (0,0,0)
 bpy.context.view_layer.update()
# Press the fabric around the seat in posed space, then invert linear skinning.
pose(sit=1)
gathers={}
for o in statue:
 if not o.name.startswith(('Sleeve','Vestments')):continue
 o.shape_key_add(name='Basis')
 key=o.shape_key_add(name='Drape');gathers[o.name]=key
 bonespace=[rig.pose.bones[g.name].matrix@ad.bones[g.name].matrix_local.inverted() for g in o.vertex_groups]
 for vert,dst in zip(o.data.vertices,key.data):
  mat=sum((bonespace[g.group]*g.weight for g in vert.groups),Matrix.Identity(4)*0)
  p=mat@vert.co
  x,y,z=p
  if o.name.startswith('Sleeve'):
   if z<26.5:
    p.z=max(23.095,22.26+4.24*exp((z-26.5)/4.24))
    p.x+=(1 if x>0 else -1)*.27*(26.5-z)
   if vert.index<340 and vert.co.z<34.6:
    t=clamp((34.6-vert.co.z)/2.8)
    p.y+=max(0,3.4-y)*.70*t
    p.x=mix(p.x,math.copysign(13,x),.24*t)
    p.z-=max(0,p.z-25.4)*.36*t
  elif vert.index>=len(robe.p)-len(skirt)*56:
   if z<15:
    p.y=min(y,4.8+max(0,z-10.6)*2.9)
    p.x-=math.copysign(max(0,abs(x)-11.7)*clamp((y+3)/2.75),x)
   if y>7.5 and z<15 and vert.co.z>16:
    p.y=y;p.z=max(10.49+(z-9)*.032,z)
   if y<9 and z>14:
    p.z-=3.45*gauss(x/4.8)*clamp((z-14)/6)*clamp((9-y)/5)
    p.y+=1.51*gauss(x/4.8)*clamp((z-14)/6)
  if o.name=='Vestments' and p.y>-.5 and abs(p.x)>12.04:p.x=math.copysign(12.04,p.x)
  dst.co=mat.inverted_safe()@p
pose()
if 'check' in sys.argv:
 sc.cycles.samples=6
 for i,(campos,targ,dim) in enumerate([((22,-88,38),(0,0,32),74),((0,-94,24),(0,8,28),68),((95,0,21),(0,8,26),68),((0,-21,57),(0,-2,57),9)]):
  pose(sit=int(i in [1,2]));smile.value=float(i in [0,3])
  throne.hide_render=i not in [1,2]
  shot('pose'+str(i),campos,targ,dim,560,640,ortho=i==2)
 sys.exit(0)
# All times are integer samples at 24 fps. The gait is in-place.
clips={
 'SeatedIdle':(96,[(0,dict(sit=1)),(48,dict(sit=1,nod=1.3,breath=-.15)),(96,dict(sit=1))]),
 'HeadTurn':(88,[(0,{}),(12,dict(nod=3)),(57,dict(turn=48,nod=5,twist=6)),(72,dict(turn=45,nod=7,twist=6)),(88,dict(turn=45,nod=7,twist=6))]),
 'SinisterSmile':(72,[(0,{}),(14,dict(nod=3)),(31,dict(nod=5,grin=.27)),(45,dict(nod=4,grin=.91)),(57,dict(nod=-2,grin=1)),(72,dict(nod=-1,grin=1))]),
 'Rise':(108,[(0,dict(sit=1)),(13,dict(sit=1,nod=7)),(28,dict(sit=.951,nod=9,lean=11,reach=.48)),(44,dict(sit=.77,lean=19,reach=.52)),(68,dict(sit=.29,lean=15,reach=.46)),(91,dict(lean=-2,reach=.13)),(108,{})]),
 'HeavyWalk':(64,None),
 'Stomp':(62,[(0,{}),(14,dict(roll=-6,nod=11,stomp=.22,charge=.5)),(29,dict(roll=-6,stomp=1,reach=.8,nod=13,twist=-12)),(34,dict(roll=-4,stomp=.92,reach=.6,nod=11)),(40,dict(lean=13,twist=9,nod=16)),(45,dict(lean=7,nod=9)),(62,{})]),
 'Sweep':(60,[(0,{}),(17,dict(twist=-28,sweep=-.72,attack=.79,roll=5,turn=18)),(24,dict(twist=-24,sweep=-.77,attack=1,turn=19)),(34,dict(twist=18,sweep=.44,attack=1,lean=7,turn=-9)),(40,dict(twist=30,sweep=.62,attack=.8,lean=5,turn=-15)),(60,{})]),
 'EyeBeamCharge':(78,[(0,{}),(18,dict(nod=13,lean=5,charge=.55)),(50,dict(nod=-14,lean=-4,charge=1,grin=.76)),(61,dict(nod=8,lean=3,charge=1,grin=1)),(78,dict(nod=8,lean=3,charge=1,grin=1))])
}
def sample(name,t):
 last,keys=clips[name]
 if not keys:
  return dict(walk=t/last,twist=-6*cos(T*t/last),nod=4+1.48*sin(2*T*t/last),roll=2*sin(T*t/last),grin=1)
 for (i,u),(j,v) in zip(keys,keys[1:]):
  if i<=t<=j:
   f=(t-i)/(j-i);f=f*f*(3-2*f)
   return {k:mix(u.get(k,0),v.get(k,0),f) for k in u.keys()|v.keys()}
def perform(name,t):
 kw=sample(name,t)
 smile.value=kw.pop('grin',0)
 pose(**kw)
def verify():
 results={}
 for name,(last,_) in clips.items():
  low=0;worst=0;count=0
  for frame in range(last+1):
   perform(name,frame)
   dg=bpy.context.evaluated_depsgraph_get()
   for o in statue:
    test=name in ('SeatedIdle','Rise')
    if not test and not o.name.startswith(('Foot','Vestments')):continue
    pts=o.evaluated_get(dg).data.vertices
    low=min(low,min(p.co.z for p in pts))
    if not test:continue
    for pt in pts:
     x,y,z=pt.co;x=abs(x)
     depth=max(min(x-12.23,16.49-x,y,23.08-z),min(16.46-x,y-22.83,58.3-z),min(16.5-x,y-9.16,10.4-z))
     if depth>.001:
      count+=1
      if depth>worst:
       worst=depth;print('contact',name,frame,o.name,tuple(round(v,3) for v in pt.co),round(depth,3))
  print('QA',name,low,worst,count,flush=True)
  results[name]=(low,worst,count)
 return results
if 'verify' in sys.argv:
 verify()
 sys.exit(0)
if 'motion' in sys.argv:
 sc.cycles.samples=4
 for i,(name,t) in enumerate([('Rise',44),('Stomp',29),('HeavyWalk',16),('Sweep',32),('HeadTurn',62),('HeavyWalk',0)]):
  perform(name,t);throne.hide_render=i!=0
  shot('move'+str(i),(45,-88,27),(0,1,30),79,460,500,ortho=True)
 sys.exit(0)
if 'render' in sys.argv:
 sc.cycles.samples=16
 sc.cycles.max_bounces=2
 throne.hide_render=True
 for n,v in [('Neutral',0),('Smile',1)]:
  pose();smile.value=v
  shot(n,(0,-19,57.04),(0,-2.25,57.04),8.1,936,1024)
 for n,pos in [('Front',(0,-115,32.5)),('ThreeQuarter',(64,-96,38)),('Side',(115,0,32.5)),('Rear',(0,115,32.5))]:
  smile.value=0
  shot(n,pos,(0,0,32.5),70,720,1080,ortho=True)
 throne.hide_render=False
 perform('SeatedIdle',0)
 shot('SeatedSide',(121,-14,31),(0,8,29),65,820,990,ortho=True)
 for o in statue:o.hide_render=True
 shot('Throne',(52,-92,50),(0,14,29.1),66,746,942,ortho=True)
 for o in statue:o.hide_render=False
 sys.exit(0)
if 'cinema' in sys.argv or 'chair' in sys.argv:
 sc.world.node_tree.nodes.get('Background').inputs[0].default_value=(.002,.006,.02,1)
 sc.cycles.samples=20;sc.cycles.max_bounces=2
 bpy.ops.mesh.primitive_plane_add(size=900,location=(0,0,-.025))
 floor=bpy.context.object;floor.data.materials.append(plain('Stage',(.028,.045,.075),.4))
 def blue(pos,power,r,c):
  a=bpy.data.lights.new('Brazier','POINT');a.energy=power;a.color=c;a.shadow_soft_size=r
  o=bpy.data.objects.new('Source',a);sc.collection.objects.link(o);o.location=pos
 for d in [-1,1]:
  blue((d*19,3,41),8400,3,(.12,.43,1))
  blue((d*13,-13,4),1430,5,(.19,.37,.88))
 perform('SeatedIdle',0)
 blue((-4,6,53),2480,2,(.24,.53,1))
 shot('Cinematic_Throne',(5,-68,10),(0,7,24.25),65,1080,1320,True)
 if 'chair' in sys.argv:sys.exit(0)
 throne.hide_render=True
 pose(nod=5);smile.value=1
 iris.node_tree.nodes.get('Principled BSDF').inputs['Emission Color'].default_value=(1,.021,.04,1)
 iris.node_tree.nodes.get('Principled BSDF').inputs['Emission Strength'].default_value=20
 for d in [-1,1]:blue((d*1.09,-2.9,57.74),3,.19,(1,.016,.036))
 blue((0,-5,54.5),75,1.7,(.084,.5,1))
 shot('Cinematic_Grin',(1.2,-14,55.1),(0,-2.28,56.83),9.4,1420,994,True)
 sys.exit(0)
if 'export' in sys.argv:
 exec((D/'source/package.py').read_text())
