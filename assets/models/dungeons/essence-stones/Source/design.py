"""Geometry and atlas in the coordinate system of the supplied 998 x 686 frame."""
import json
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
S = .98
# Coordinates run from the center out along each ridge, then across the face.
# Transpose the two short spokes to use the right hand strip of the atlas.
tiles = dict(Angular=(9.5,9.5,False), Simple=(9.5,102.5,False),
             Notched=(9.5,171.5,False), Long=(9.5,226.5,False),
             Short=(181.5,9.5,True), Cardinal=(220.5,9.5,True))
# (distance down ridge, transverse distance, radius in reference pixels)
marks = dict(Simple=[(0,0,4.5)],Notched=[(0,0,4.2),(59.5,0,3.3)],
    Angular=[(0,0,4.6),(58.5,0,3.35),(0,46,3.45),(33.5,33.5,2.4)],
    Long=[(0,0,4.55),(67,0,3.8),(103,0,3.65),(127,0,2.1)],
    Short=[(0,0,4.55),(61.5,0,3.95),(101,0,2.15)],
    Cardinal=[(0,0,4.55),(67,0,2.65)])

def atlas():
    # Smooth pearl body color, hairline specular breaks, and painted inset relief.
    k = 6
    y,x = (np.indices((256*k,256*k),dtype=np.float32)+.5)/k
    def gauss(d,w): return np.exp(-(d/w)**2)
    def wave(u,v):
        return (np.sin(.085*u+.071*v)+.55*np.sin(.13*u-.23*v)
                +.29*np.sin(.38*u+.29*v)+.21*np.sin(.55*u-.51*v))
    def rgb(a): return a[...,None]
    tint = np.array([1.6,.4,-2.3],np.float32)
    base = np.array([230.,229.8,230.],np.float32)
    out=base+rgb(wave(x,y))*2.2+rgb(np.sin(.09*x+.027*y))*tint
    for key,(a,b,swap) in tiles.items():
        u,v=((y-b)/S,(x-a)/S) if swap else ((x-a)/S,(y-b)/S)
        w=np.abs(v)
        if key=='Angular': mask=(x<173)&(y<96)
        elif key=='Simple': mask=(x<173)&(y>=96)&(y<166)
        elif key=='Notched': mask=(x<173)&(y>=166)&(y<223)
        elif key=='Long': mask=(x<173)&(y>=223)
        elif key=='Short': mask=(x>=173)&(x<215)&(y<135)
        else: mask=(x>=215)&(y<148)
        length=dict(Long=156,Short=118,Cardinal=133).get(key,157)
        star=key in ('Long','Short','Cardinal')
        light=wave(u,v)*2.7 + np.sin(.057*u+.008*v)*2.4
        light+=(31*gauss(w,1.32)+9*gauss(w,6))*np.clip((u-6)/5,0,1)+6*gauss(u-length,18)
        if star:
            light-=43*gauss(u-81,17)*np.clip(w/14,0,1)
            light-=19*gauss(u-72,25)*gauss(w-26,8)
            light+=8*gauss(u-104,9)*gauss(w-15,12)
            if key=='Long':
                light+=14*gauss(u-103+1.25*w,2.4)*gauss(w-15,12)
            if key=='Short':
                # Curved bevel rising from the inner dot to the shoulders.
                fold=w-(.71*(u-61)+.004*(u-72)**2)
                light+= (19*gauss(fold+2.3,3)-49*gauss(fold,.99)-15*gauss(fold-3,5))*gauss(u-77,17)
                light+=10*gauss(u-115+.26*w,1.6)
        if key=='Angular':
            light+=15*gauss(u,1.2)+12*gauss(u-w,1.5)
            light-=6*gauss(u+w-88,13)*gauss(u-33,17)
        c=base+rgb(light)+rgb(np.sin(.076*u-.069*v))*tint
        for h,j,r in marks[key]:
            d=np.hypot(u-h,v-j)/r
            center=h==j==0
            c+=rgb(-49*gauss(d-1.13,.19)+32*gauss(d-1.39,.18))
            if center:
                c+=rgb(-55*gauss(d-1.71,.145)+33*gauss(d-1.96,.18))
            ruby=(np.array([91.,4.,13.])+rgb(gauss(d,.73))*[118,10,9]
                  +rgb(gauss(d-.86,.12))*[15,6,3]
                  +rgb(gauss(np.hypot((u-h)/r+.35,(v-j)/r),.19))*[135,115,95])
            if center: # symmetric highlight across shared center sectors
                ruby=np.array([83.,2.,9.])+rgb(gauss(d,.76))*[129,15,11]+rgb(gauss(d,.23))*[45,55,40]
            c=np.where(rgb(d<=1),ruby,c)
        out[mask]=c[mask]
    data=np.clip(out,0,255).reshape(256,k,256,k,3).mean((1,3))
    Image.fromarray(np.rint(data).astype('uint8')).save(ROOT/'Textures/Essence.png')

def area(a,b,c):
    return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])

def mix(a,b,t):
    return tuple((1-t)*p+t*q for p,q in zip(a,b))

class Stone:
    def __init__(self,name,center,depth,targets):
        self.name=name
        self.c=(*center,depth)
        self.verts=[]
        self.faces=[]
        self.uvs=[]
        self.groups=[]
        self.targets=[center]+targets
        self.serial=0

    def side(self,key,tip,far,sign=1):
        self.serial+=1
        self.key=key
        self.sign=sign
        self.tip=tip
        self.far=far
        self.mapping={self.c:(0,0),tip:(far,0)}

    def uv(self,p):
        if p in self.mapping: return self.mapping[p]
        dx,dy=np.subtract(p[:2],self.c[:2])
        tx,ty=np.subtract(self.tip[:2],self.c[:2])
        n=np.hypot(tx,ty)
        return ((tx*dx+ty*dy)*self.far/n**2,abs(dx*ty-dy*tx)/n)

    def vertex(self,p,back):
        x,y,z=p
        v=(x,y,-.78*z if back else z)
        if v not in self.verts: self.verts.append(v)
        return self.verts.index(v)

    def tri(self,a,b,c):
        assert abs(area(a,b,c))>.05, (self.name,a,b,c)
        # Clockwise image coordinates are clockwise in Blender front view.
        if area(a,b,c)>0: b,c=c,b
        uv=[self.uv(p) for p in (a,b,c)]
        assert area(*uv)*self.sign<0,(self.serial,a,b,c)
        ox,oy,flip=tiles[self.key]
        for back in [False,True]:
            pts=(a,c,b) if back else (a,b,c)
            inds=[self.vertex(p,back) for p in pts]
            self.faces.append(inds)
            self.groups.append(self.serial*(-1 if back else 1))
            if not back:
                tex=[(ox+S*(v if flip else u),oy+S*(u if flip else v)) for u,v in uv]
            else:
                # Stack the unmarked reverse facets on the pearl swatch, at
                # the same density. Align the longest edge along the swatch.
                vs=np.array([self.verts[i] for i in inds])
                i=max(range(3),key=lambda j: np.linalg.norm(vs[j]-vs[j-2]))
                ab=vs[i-2]-vs[i]
                n=np.linalg.norm(ab)
                ac=vs[i-1]-vs[i]
                u=np.dot(ac,ab)/n
                v=np.linalg.norm(np.cross(ac,ab))/n
                assert n<101 and v<76, (self.name,n,v,pts)
                tex=[None]*3
                tex[i]=(177,151)
                tex[i-2]=(177,151+S*n)
                tex[i-1]=(177+S*v,151+S*u)
            assert all(0<x<256 and 0<y<256 for x,y in tex),tex
            self.uvs.append(tex)

    def strip(self,spine,edge,steps):
        # Walk two rails from the center to the shared tip. Each step adds
        # a triangle to the spine (+) or to the boundary (-).
        i=j=0
        for s in steps:
            p,q=spine[i],edge[j]
            if s=='+':
                i+=1
                self.tri(p,q,spine[i])
            else:
                j+=1
                self.tri(p,q,edge[j])
        assert i+1==len(spine) and j+1==len(edge),(i,j,spine,edge)
        self.tri(spine[i],edge[j],self.tip)

    def finish(self):
        edges={}
        for f in self.faces:
            for i,j in zip(f,f[1:]+f[:1]):
                assert (i,j) not in edges, (self.verts[i],self.verts[j])
                edges[i,j]=True
        assert all((j,i) in edges for i,j in edges)
        assert len(self.verts)*2-4==len(self.faces)
        print(self.name,len(self.faces),'triangles',len(self.targets),'marks')
        return dict(name=self.name,points=self.verts,center=self.c[:2],faces=self.faces,
                    groups=self.groups,uv=self.uvs,dots=self.targets)

def blade(notched=False):
    if notched:
        m=Stone('Notched',(274.5,506.8),25,[(316,464.5),(232.6,548.5)])
        tips=[(387,393.5,0),(164,616.5,0)]
        edges=[
        [(309.5,539.5),(310.7,529),(313.5,520.5),(318.2,514),(325,508.5),(333,505),(342,502.8),(366.5,449.5)],
        [(241,470.5),(251,469.4),(259.5,466.8),(266.8,462.5),(272.8,455.7),(276.1,447.5),(277.8,438.2),(329,415)],
        [(241,470.5),(240,480),(237.4,488.7),(233,496),(226,502),(218.7,505.3),(208,507.7),(184,560.5)],
        [(309.5,539.5),(300,540.6),(291,543.1),(284.1,547.6),(278.8,554.2),(275.2,561.7),(273,571.5),(221,594.5)]]
    else:
        m=Stone('Simple',(749.5,506.2),29,[])
        tips=[(858.5,616,0),(637,394,0)]
        edges=[[(705,547),(778,584)],[(790,461),(827.2,535.2)],
               [(790,461),(717,425)],[(705,547),(667.8,473.6)]]
    for i,path in enumerate(edges):
        tip=tips[i//2]
        m.side(m.name,tip,157,(-1)**i)
        edge=[(*p,0) for p in path]
        m.mapping[edge[0]]=(0,49 if notched else 60)
        if notched:
            p=(*m.targets[1+i//2],19.5)
            q=(*mix(m.c,tip,.63)[:2],12.1)
            m.mapping[p]=(59.5,0)
            m.mapping[q]=(99,0)
            # Round off the highest-curvature part of each notch.
            for idx in (4,3):
                a,b=edge[idx-1],edge[idx]
                t=mix(a,b,.5)
                edge.insert(idx,(t[0]+(-.26 if i in (0,3) else .26),t[1]+(-.26 if i in (0,3) else .26),0))
            m.strip([m.c,p,q],edge,'--+------+-')
        else:
            p=(*mix(m.c,tip,.46)[:2],17.7)
            m.mapping[p]=(72.22,0)
            m.strip([m.c,p],edge,'+-')
    return m.finish()

def angular():
    # Four small arrows alternate with two long and two clipped lobes.
    # Each pocket is an undercut, so it needs support on both sides.
    peaks=[(789.2,129.7,22),(780.2,202.8,19.5),(706.4,212.1,22),(715.4,138.1,19.5)]
    arrows=[(794.5,169.8,18),(747.7,216.6,18),(701.4,170.2,18),(748.4,123.1,18)]
    m=Stone('Angular',(747.5,171),30,[p[:2] for p in peaks+arrows])
    tips=[(858.7,58.7,0),(807.3,228.1,0),(638,280.2,0),(689.5,111.5,0)]
    ends=[(840,168.5,0),(747.5,261.3,0),(656.5,170.9,0),(749.5,77.2,0)]
    # Going from each large tip to its clockwise, then counterclockwise, neighbor.
    paths=[
    [(804,144),(842,110),(823.6,155.4),(817,154),(813,157.3),(814.8,162.1),(819.1,163.1),(823.2,160.4)],
    [(774,115),(808,75.4),(763.6,94.7),(763.1,101.2),(759.5,105.8),(755.2,104.6),(754.1,100.5),(757.5,94.4)],
    [(773,223),(786,235),(764.5,240.8),(759.6,235.7),(754.5,235.9),(753.8,240.9),(757.2,246.5)],
    [(801,194),(814.4,206),(819.8,185.2),(815.2,181.5),(814.1,176.4),(818.9,174.7),(824,178.5)],
    [(692,196),(655,229),(673.6,184.4),(679.1,184.7),(684.2,182.1),(683.8,177.5),(680,175.6),(673.2,178.8)],
    [(721,225),(689.4,263),(734.8,245.2),(734.1,238.8),(736.8,234.5),(741.1,234.3),(743.2,238.8),(739.7,245.8)],
    [(724,116),(710,104.4),(733.3,98.1),(738.1,102.7),(742.8,103.4),(743.6,99.2),(740,93.7)],
    [(695,146),(683,131.7),(677.4,152.8),(682,157.6),(682.7,162.8),(678,164.3),(672.7,160.4)]]
    for i,path in enumerate(paths):
        j=i//2
        k=(j-i%2)%4
        tip=tips[j]
        q=ends[k]
        r=(*mix(m.c,q,[67,63,63,64][k]/92)[:2],8)
        p=peaks[j]
        h=arrows[k]
        b=(*path[0],10.7)
        outer=[(*a,0) for a in path[1:]]
        split=3
        cut=outer[split]
        m.side('Angular',tip,157 if j%2==0 else 83,(-1)**(i+j))
        for point in [*outer,b,r,q]:
            u,v=m.uv(point)
            if j%2: u,v=v,u
            m.mapping[point]=(u,v)
        m.mapping[tip]=(157,0) if j%2==0 else (0,83)
        m.mapping[p]=(58.5,0) if j%2==0 else (0,46)
        m.mapping[h]=(33.5,33.5)
        m.mapping[q]=(65,65)
        m.mapping[r]=([47.5,44,44.5,46][k],)*2
        m.tri(m.c,p,h)
        m.tri(p,h,b)
        m.tri(h,b,r)
        m.tri(b,r,cut)
        m.tri(p,tip,outer[0])
        m.tri(p,outer[0],b)
        for u,v in zip(outer[:split],outer[1:split+1]): m.tri(b,u,v)
        for u,v in zip(outer[split:],outer[split+1:]+[q]): m.tri(r,u,v)
    return m.finish()

def star():
    tips=[(275.5,36.5),(359.5,86),(408.5,169.2),(385.8,279.4),
          (275.6,300.8),(192.5,251.3),(143,169),(165.5,59)]
    roots=[(300.6,97.6),(348.3,146),(347.6,191),(300.5,239.8),
           (251.4,241.4),(202.4,191.1),(204.6,145.5),(251.8,98.5)]
    dots=[(276.4,103),(343.6,170),(276.6,236.5),(209.6,169.6),
          (320,127),(348.5,97.2),(324.5,218.3),(349.4,242.7),(366.2,259.3),
          (233.5,213),(203.6,241.5),(228.7,122.2),(203.5,96.8),(186,79.7)]
    m=Stone('Star',(277.3,170.4),32,dots)
    paths=[
        [(295.8,95.4),(291.8,91.1),(289.2,85),(289.1,77),(291.5,70.5),(296.5,63.8)],
        [(256.3,96.3),(260,92.2),(262,86.8),(262,80.5),(259.7,73),(254.1,64.1)],
        [(347.2,139.4),(348.3,133.2),(351.4,128.5),(356,125),(362.5,123.3),(361.9,103)],
        [(307.4,98),(313.4,96.5),(318,93),(320.8,87.8),(321.4,82.2),(341.2,82.5)],
        [(351.2,186.8),(355.5,184.1),(361.1,183),(367.5,183.9),(373.3,186.5),(380.1,189.9)],
        [(351.3,151.2),(355.8,154.5),(361.4,155.9),(368.4,155.3),(374.3,152.6),(381.3,148)],
        [(306.7,237.8),(312.6,238.5),(317.4,241.2),(320.8,246.7),(322.1,253.6),(321.5,263.7)],
        [(345.2,198.2),(346.4,204.6),(350.9,210.7),(356.3,213.9),(362.1,215.1),(370.6,215.4)],
        [(257.2,243.9),(260.9,247.6),(262.5,253.6),(261.8,260),(259.4,266.5),(254.2,274)],
        [(295.1,243.3),(291.4,247.7),(289.8,253.9),(290.1,260.7),(292.5,267.1),(296.1,273.3)],
        [(204.2,197.5),(203.2,204),(199.2,209.2),(194,212.7),(188.7,214.2),(189.3,233)],
        [(245.1,240.2),(239.1,241.7),(234.5,245.1),(231,249.9),(229.7,255.4),(210.8,254.9)],
        [(201.5,150.5),(196.8,154),(191.5,155.1),(185.6,154.8),(179.5,152.5),(170.9,148)],
        [(199.4,186.7),(195.1,183.5),(189.1,182),(182.7,182.4),(176.7,185.4),(170.5,189.8)],
        [(245.8,99.5),(239.9,98.4),(234.8,95.6),(230.7,90.6),(229.2,84),(229.5,73.8)],
        [(205.9,139.7),(204.8,133.1),(201.3,127.5),(195.7,124),(189.4,122.3),(180.6,122.8)]]
    for i,path in enumerate(paths):
        j=i//2
        tip=(*tips[j],0)
        root=roots[(j-i%2)%8]
        edge=[(*p,0) for p in [root]+path]
        key=['Cardinal','Short','Cardinal','Long'][j%4]
        far=dict(Cardinal=133,Short=117,Long=156)[key]
        m.side(key,tip,far,(-1)**i)
        # Fit the projected ridge through the two inlay centers. Hold the
        # terminal point fixed while adjusting the intermediate stations.
        a=marks[key][1][0]
        if key=='Cardinal':
            first=dots[j//2]
            outer=mix(first,tip,(83-a)/(far-a))
        else:
            index={1:4,3:6,5:9,7:11}[j]
            first=dots[index]
            b=marks[key][2][0]
            outer=mix(tip,dots[index+1],(far-83)/(far-b))
        inner=mix(outer,first,(83-43)/(83-a))
        p=(*inner,22.5)
        q=(*outer,14.5 if key=='Long' else 13)
        m.mapping[p]=(43,0)
        m.mapping[q]=(83,0)
        for point in edge:
            u,v=m.uv(point)
            m.mapping[point]=(u,v*(.94 if key!="Long" else .88-.12*min(v/34,1)))
        m.strip([m.c,p,q],edge,'+--+----')
    return m.finish()

if __name__=='__main__':
    import sys
    models=[blade(),blade(True),angular(),star()]
    Path(sys.argv[1]).write_text(json.dumps(models))
    atlas()
