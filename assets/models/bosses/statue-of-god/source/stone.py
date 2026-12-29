"""Generate periodic stone channels. Run with Python, Pillow, scipy and numpy."""
import numpy as np
from scipy.ndimage import map_coordinates,gaussian_filter
from PIL import Image
from pathlib import Path
out=Path(__file__).resolve().parents[1]/'textures'
rng=np.random.default_rng(3375)
y,x=np.indices((512,512))/512
def field(n,y=y,x=x):
 return map_coordinates(rng.normal(size=(n,n)),(y*n,x*n),mode='grid-wrap')
def save(n,a):Image.fromarray(np.uint8(np.clip(a,0,255))).save(out/(n+'.png'))
def blur(a,s):return gaussian_filter(a,s,mode='wrap')
dust=field(6)*.5+field(15)*.45+field(39)*.27+field(80)*.18
grain=field(160)*.55+field(440)*.7
warp=field(5)*.02+field(18)*.004+field(60)*.0018+grain*.0006
coords=(y+warp,x+warp*.6)
d=np.sort([np.hypot((coords[0]-v+.5)%1-.5,(coords[1]-u+.5)%1-.5) for v,u in rng.random((17,2))],axis=0)
fissure=np.exp(-((d[1]-d[0])/.0038)**2)*np.clip(field(5)*.9-.12,0,1)
pits=np.clip(-grain-dust*.5-1.08,0,2)
vein=np.exp(-abs(field(5,*coords)+dust*.2)*8)
ore=field(4)+.6*dust
tone=155+11*dust+6*grain-14*pits-51*fissure+6*vein+ore*5
save('Stone_Color',np.stack([tone-9+4*ore,tone,tone+4-3*ore],-1))
save('Stone_Roughness',201-8*ore+11*grain+20*fissure)
h=blur(dust*.78+grain*.10-pits*.28-fissure*1.6+vein*.16,.55)
s,t=[(np.roll(h,-1,i)-np.roll(h,1,i))*.75 for i in [1,0]]
n=np.stack([-s,t,np.ones_like(h)],-1)
save('Stone_Normal',127.5+127.5*n/np.linalg.norm(n,axis=-1,keepdims=True))
