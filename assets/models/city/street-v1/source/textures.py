"""Build two shared finishes. All pixel coordinates in the atlas count from top left."""
from pathlib import Path
import json
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter as blur
root=Path(__file__).resolve().parents[1]
lib=root.parents[2]/'materials/props'
out=root/'textures'
rng=np.random.default_rng(3571)
def png(folder,key,a):
    Image.fromarray(np.uint8(np.clip(np.rint(a),0,255))).save(folder/(key+'.png'),optimize=True)
def write(name,color,height,rough):
    folder=out/name
    folder.mkdir(exist_ok=True)
    png(folder,'basecolor',color)
    x,y=[(np.roll(height,1,axis)-np.roll(height,-1,axis))*.5 for axis in (1,0)]
    n=np.dstack((x,-y,np.ones_like(x)))
    png(folder,'normal',127.5+127.5*n/np.linalg.norm(n,axis=2,keepdims=True))
    png(folder,'roughness',rough)
    png(folder,'orm',np.dstack((np.full_like(x,255),rough,np.zeros_like(x))))
    img=Image.open(folder/'basecolor.png').resize((90,90),Image.Resampling.LANCZOS)
    Image.fromarray(np.tile(np.array(img),(10,10,1))).save(folder/'repeat.jpg',quality=92)
def grain(name):
    return np.array(Image.open(lib/name/'basecolor.png')).mean(axis=2)
a=grain('mineral-cap-sheet')
# Remove the roofing lap at y=28 using a shifted sample with a cosine crossfade.
mask=np.clip((20-np.abs(np.arange(256)-28))/12,0,1)[:,None]
a=a*(1-mask)+np.roll(a,113,0)*mask
def noise(s):
    f=blur(rng.normal(size=a.shape),s,mode='wrap')
    return (f-f.mean())/f.std()
dust=noise(6)*2.4+noise(24)*1.7
aggregate=(a-a.mean())* .74+noise(.35)*3
fleck=np.maximum(0,noise(.52)-1.85)*37
write('street-asphalt',np.array([64,65,68])+(aggregate+dust+fleck)[:,:,None],(aggregate+fleck)* .006,218-aggregate*.48+dust)
# Signs and enamel trims. Supersample pictograms for use on small faces.
S=4
canvas=Image.new('RGB',(512*S,512*S),'#263039')
d=ImageDraw.Draw(canvas)
boxes={}
def rect(b,c,r=0):
    d.rounded_rectangle(tuple(int(i*S) for i in b),r*S,fill=c)
def dot(b,c):
    d.ellipse(tuple(int(i*S) for i in b),fill=c)
def poly(p,c):
    d.polygon([(x*S,y*S) for x,y in p],fill=c)
def line(p,c,w):
    d.line([(x*S,y*S) for x,y in p],fill=c,width=int(w*S),joint='curve')
def txt(x,y,s,size,c='#fcfcf2'):
    f=ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc',size*S,index=1)
    l,t,r,b=d.textbbox((0,0),s,font=f)
    d.text((x*S-(l+r)/2,y*S-(t+b)/2),s,c,f)
W='#f5f3e9';K='#16232c';B='#1154a0';G='#00766e';R='#d92c2b'
def panel(key,b,c):
    boxes[key]=b
    rect((b[0]-3,b[1]-3,b[2]+3,b[3]+3),c)
panel('street',[4,4,300,96],B)
rect((8,8,296,92),W,6);rect((10,10,294,90),B,5)
txt(148,36,'성 수 로',40);txt(148,72,'Seongsu-ro',22)
txt(40,36,'18',19);txt(263,36,'22',19)
for x,u in ((40,-1),(263,1)):
    line([(x-14*u,65),(x+14*u,65)],W,4)
    poly([(x+16*u,65),(x+4*u,55),(x+4*u,75)],W)
panel('limit',[310,4,506,200],W)
dot((312,6,504,198),R);dot((328,22,488,182),W);txt(408,100,'30',104,K)
panel('cross',[4,106,150,252],B)
poly([(77,111),(6,226),(148,226)],W)
for x in range(22,138,20):rect((x,214,x+12,222),B)
dot((70,142,84,156),K)
line([(54,183),(66,163),(80,164),(91,178),(103,178)],K,7)
line([(76,159),(71,183),(57,207)],K,10)
line([(72,181),(87,192),(95,208)],K,9)
txt(77,237,'횡단보도',20)
panel('stop',[158,106,302,302],G)
rect((162,110,298,298),W,7);rect((166,114,294,294),G,5)
rect((189,124,271,185),W,10);rect((197,134,263,161),G,5)
for x in (200,260):
    dot((x-5,167,x+5,177),G);rect((x-5,181,x+5,191),W,2)
txt(230,211,'성수역',28);txt(230,237,'Seongsu Stn.',15);rect((166,253,294,291),W)
txt(230,270,'04 - 219',21,K)
panel('routes',[312,210,506,334],W)
for i,(s,n,c) in enumerate([('서울숲','2014',G),('시청','302',B),('성수대교','2224',G)]):
    y=232+40*i
    rect((315,y-17,398,y+17),c,5);txt(356,y,n,24);txt(449,y,s,19,K)
for i,(key,c) in enumerate([('walk','#37ef9d'),('wait','#ff4239')]):
    x=40+76*i
    panel(key,[x-34,262,x+34,348],'#10191c')
    dot((x-7,269,x+7,283),c)
    line([(x,285),(x,310)],c,12)
    for u in [-1,1]:
        line([(x,288),(x+u*12,295),(x+u*(20 if not i else 12),309-4*u)],c,6)
        line([(x+u*3,308),(x+u*(16 if not i else 4),339)],c,8)
panel('danger',[162,310,302,350],'#ffb626')
txt(232,329,'⚠ 고압위험',23,K)
for i,(key,t,c) in enumerate([('trash','일반쓰레기',K),('reuse','재활용',G)]):
    panel(key,[4+i*152,358,148+i*152,398],c)
    txt(76+i*152,377,t,24)
panel('number',[312,342,506,398],B)
txt(409,370,'성수로  20',32)
colors=['#283035','#121a1f','#efebe1','#ebad24','#ec5125','#a72326','#108478','#4c6975','#fc4335','#24434a','#79d9e1','#adc0c1']
for i,(name,c) in enumerate(zip('coal black white gold orange red green slate lamp off cyan silver'.split(),colors)):
    x=i%6*85+5;y=i//6*52+408
    if name=='cyan':
        panel('leaf',[x,y,x+32,y+42],'#526537')
        panel('sage',[x+41,y,x+74,y+42],'#889253')
    else:panel(name,[x,y,x+74,y+42],c)
img=np.array(canvas.resize((512,512),Image.Resampling.LANCZOS),float)
patina=np.tile(grain('chipped-powder-coat'),(2,2))
patina-=patina.mean()
write('seoul-wayfinding',img*(1+patina[:,:,None]*.002),patina*.003,151-patina*.6)
(out/'atlas.json').write_text(json.dumps(boxes,indent=2))
