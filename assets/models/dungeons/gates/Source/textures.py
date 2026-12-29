"""Deterministic brush fields. Run with Python + numpy, scipy, Pillow."""
from pathlib import Path
import numpy as np
from scipy.ndimage import map_coordinates
from PIL import Image

out = Path(__file__).resolve().parents[1] / 'Textures'
out.mkdir(exist_ok=True)
rng = np.random.default_rng(712)
def grid(n):
    v = (np.arange(n)+.5)*2/n-1
    return np.meshgrid(v,-v)

def noise(x,y,f):
    s = rng.normal(size=(384,384))
    return map_coordinates(s, (x*f+150,y*f+150),order=3,mode='wrap')
def g(x,w):
    return np.exp(-(x/w)**2)
def sat(a):
    return np.clip(a,0,1)
def save(name,rgb,a=None):
    if a is not None:
        rgb = np.dstack([rgb,sat(a)])
    Image.fromarray(np.uint8(255*sat(rgb)+.5)).save(out/(name+'.png'))

def field(n):
    x,y = grid(n)
    r = np.hypot(x,y)
    a = np.arctan2(y,x)
    # Curl in warped Cartesian space keeps the pole seamless.
    d = noise(x,y,4)*.012+noise(x,y,11)*.004+noise(x,y,25)*.002
    u = r+d*sat(2*r)
    t = a+3.5*u+.8*np.log(u+.04)+noise(x,y,4)*.064
    def sw(f,k=1):
        p = t*k
        return noise(np.cos(p)*u,np.sin(p)*u,f)
    cloud = sw(4)*.55+sw(8)*.32+sw(16)*.21+sw(32)*.135+sw(67)*.09+sw(130)*.05
    bristle = sw(14)*.40+sw(30)*.3+sw(60)*.18+sw(105)*.13
    return x,y,r,a,u,t,cloud,bristle

x,y,r,a,u,t,c,b = field(512)
for red in (True,False):
    if red:
        stops = [(0,'ffffff'),(.085,'fffaff'),(.112,'ffb2fc'),(.165,'fe478a'),(.29,'fa064f'),(.42,'dc003c'),(.54,'840531'),(.67,'270629'),(.78,'480327'),(.87,'9b041c'),(.927,'ed1808'),(.96,'8f000d'),(1,'290217')]
        peak = [1,.13,.055]
    else:
        stops = [(0,'ffffff'),(.206,'fdfdff'),(.295,'bcedff'),(.39,'63e9ff'),(.54,'18bef9'),(.64,'167ee1'),(.72,'112f87'),(.8,'184eae'),(.91,'2f9afc'),(.946,'55cbff'),(1,'0a2369')]
        peak = [.18,.78,1]
    h,col = zip(*stops)
    cols = np.array([list(bytes.fromhex(i)) for i in col])/255
    p = u + (.037*c+.011*b+.03*np.sin(3*t))*sat(5*r)*sat((1-r)*14)
    rgb = np.stack([np.interp(p,h,v) for v in cols.T],axis=-1)
    sweep = np.maximum(0,np.sin(4*t+.9*c)+b*.5)**3
    power = 1 + sat(5*r)*(.23*c+.09*b+.035*noise(x,y,211)+.08*np.sin(3*t))
    rgb *= power[...,None]
    rgb += (sat(sweep*.17+.24*np.maximum(c,0)**2)*sat(5*r)*sat(12*(1-r)))[...,None]*peak
    # Broken, high-value brush edges in the throat.
    for i in range(13):
        rad = .092+i*.067
        k = rng.uniform(0,6.28)
        arc = g(p-rad-.017*np.sin(3*t+k),rng.uniform(.002,.014))*sat(np.cos(a*2+k)+b*.5)
        rgb += arc[...,None]*([1,.34,.35] if red else [.61,.87,1])*.52
    rgb = rgb*(1-g(r,.105 if red else .239)[...,None])+g(r,.105 if red else .239)[...,None]*1.17
    save(('Red' if red else 'Blue')+'Vortex',rgb)

x,y,r,a,u,t,c,b = field(256)
v = u+.036*c+.018*b
white=np.ones((*r.shape,3))
save('Crown',white, (1.02*g(v-.737,.046)+.34*g(v-.76,.095)+.14*g(v-.83,.125))*sat(.75+c*.45+b*.5)*sat((1-r)*12)*sat((r-.57)*14))
save('Veil',white,(.33*g(v-.55,.16)+.25*g(v-.32,.1))*sat(c+.38+b)*sat((r-.18)*16)*sat((.83-r)*15))
# Longitudinal feather and fine filaments, shared by spiral ribbons and wisps.
d = y+noise(x,y,3)*.044+.09*np.sin(7*x)
n = noise(x,7*d,6)*.4+noise(x,d*12,13)*.31
save('Filament',white, sat(4*(1-abs(x)))*sat(6*(1-abs(y)))*(.53*g(d,.53)+.8*g(d,.13)+.5*g(d+.45,.05)+.37*g(d-.62,.036))*sat(.79+n))
save('Mote',white, .95*g(r,.26)+.5*g(r,.53)+.25*g(r,.075))
save('Shard',white, sat((.81-abs(x+.28*y)-abs(y-.15*x)*.79+noise(x,y,5)*.062)*25))

# Presentation only, packed into Blender. Wet ground and scattered backlight.
for color,hue in [('Red',[1,.016,.06]),('Blue',[.055,.46,1])]:
    dust=noise(x,y,5)+.55*noise(x,y,11)+.34*noise(x,y,22)+.23*noise(x,y,45)
    fog=.42*g(r,.54)+.21*g(r,.31)
    save(color+'Air',white*[.012,.019,.052]+hue*(fog*sat(.77+.12*dust))[...,None])
    rough=noise(x,6*y,17)*.4+noise(x,6*y,31)*.32+noise(x,4*y,64)*.27
    wet= .65*g(x,.28)*g(y,.5)+.31*g(x,.093)*g(y,.81)
    ground=(wet*(.68+.22*dust+.47*rough)+.06*g(y,.38))*sat(2.3-abs(y)*2.9)
    save(color+'Ground',white*[.015,.021,.044]+hue*ground[...,None]+sat(ground-.73)[...,None]*.66)
