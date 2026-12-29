"""Check front-view silhouettes and red inlays, then make the preview plates."""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage
from outlines import outlines

work=Path(sys.argv[1])
models=json.loads((work/'input.json').read_text())
dest=Path(__file__).resolve().parents[1]/'Previews'
order=[3,2,1,0]
labels=['Elongated diamond','Notched blade','Angular stone','Eight-pointed star']
titles=['Front','Three-quarter','Side','Back']
white='#f2f5fb'
blue='#9cbbd5'
cyan='#8bd4ed'
hair='#32506b'
font_dir=Path('/usr/share/fonts/truetype')
def font(size,face):
    files={'regular':'open-sans/OpenSans-Regular.ttf',
           'bold':'open-sans/OpenSans-Semibold.ttf',
           'mono':'dejavu/DejaVuSansMono.ttf'}
    return ImageFont.truetype(str(font_dir/files[face]),size)

def read(i,view):
    f=work/'raw'/('Essence_'+models[i]['name']+'_'+view+'.png')
    return Image.open(f).convert('RGBA')

def silhouette(i,size):
    center=models[i]['center']
    shape=outlines[models[i]['name']]
    points=[shape[0]]
    for curve in shape[1:]:
        anchors=np.vstack([points[-1],np.array(curve).reshape(-1,2)])
        for f in np.linspace(.025,1,40):
            line=anchors
            while len(line)>1:
                line=line[:-1]*(1-f)+line[1:]*f
            points.append(line[0])
    coords=(np.array(points)-center+168)*(size/336)
    mask=Image.new('L',(size,size))
    ImageDraw.Draw(mask).polygon([tuple(p) for p in coords],255)
    return mask

def check(i):
    front=read(i,'Front')
    a=np.asarray(front,dtype=np.float32)
    s=front.width/336
    w=(a[:,:,0]-a[:,:,1])*(a[:,:,3]>128)
    lab,n=ndimage.label(w>50)
    target=np.array(models[i]['dots'])
    assert n==len(target)
    points=np.array(ndimage.center_of_mass(w,lab,range(1,n+1)))[:,::-1]
    points=(points+.5)/s-168+models[i]['center']
    diff=np.linalg.norm(target[:,None]-points[None,:],axis=2)
    assert len(set(diff.argmin(axis=1)))==n
    deviation=diff.min(axis=1).max()
    assert deviation<.8, deviation
    ground=np.asarray(silhouette(i,front.width*2).resize(front.size))>127
    actual=a[:,:,3]>127
    overlap=(ground & actual).sum()/(ground | actual).sum()
    assert overlap>.965, overlap
    print(f"{models[i]['name']}: {n} inlays, max offset {deviation:.2f} px, outline IoU {overlap:.2%}")

def plate(w,h,caption,number):
    # Illumination behind the models stays on the presentation sheet.
    y,x=np.mgrid[:h,:w].astype('float32')
    v=np.exp(-((x-w*.42)/(.54*w))**2-((y-h*.36)/(.65*h))**2)
    rgb=np.array([5,14,30])+v[...,None]*np.array([12,23,38])
    img=Image.fromarray(np.uint8(rgb))
    d=ImageDraw.Draw(img)
    def line(x,y,a,b,c=hair):
        d.line((x,y,a,b),c,width=1)
    def label(x,y,value,size=22,col=white,face='regular',anchor='lm'):
        d.text((x,y),value,font=font(size,face),fill=col,anchor=anchor)
    d.polygon([(68,25),(78,40),(68,55),(58,40)],fill='#e7edf5')
    d.ellipse((65,37,71,43),fill='#b21d2e')
    label(94,40,'R E A W A K E N E D',18,cyan,'bold')
    label(56,94,'Essence stones',47,white,'bold')
    label(w-60,41,number,19,blue,'mono','rm')
    label(w-60,94,caption,34,white,'regular','rm')
    line(60,147,w-60,147)
    return img,line,label

def place(canvas,stone,x,y,size):
    item=stone.resize((size,size),Image.Resampling.LANCZOS)
    canvas.paste(item,(x-size//2,y-size//2),item)

def sheet(num,view):
    img,line,label=plate(1600,1700,titles[num],f'{num+1:02} / 04')
    line(800,186,800,1632)
    line(60,904,1540,904)
    for j,i in enumerate(order):
        x=430+740*(j%2)
        y=480+746*(j//2)
        place(img,read(i,view),x,y,690)
        label(x-300,y+342,f'0{i+1}',21,cyan,'mono')
        label(x-247,y+342,labels[i],27,white,'bold')
        label(x+300,y+342,f'{len(models[i]["faces"])} TRI',20,blue,'mono','rm')
    img.save(dest/(view+'.png'))

def trace(i):
    size=1344
    model=models[i]
    result=Image.new('RGBA',(size,size))
    result.paste('#c4d8e8',(0,0,size,size),silhouette(i,size))
    draw=ImageDraw.Draw(result)
    radii=[[4.5],[4.2,3.3,3.3],[4.6]+[3.4]*4+[2.4]*4,
           [4.55]+[2.65]*4+[3.95,2.15,3.8,3.65,2.1,3.95,2.15,3.8,3.65,2.1]][i]
    for xy,r in zip(model['dots'],radii):
        x,y=(np.array(xy)-model['center']+168)*4
        r*=4
        draw.ellipse((x-r,y-r,x+r,y+r),fill='#aa1226')
    return result

def comparison():
    img,line,label=plate(2000,1300,'Silhouette comparison','FRONT  /  ORTHOGRAPHIC')
    line(1000,180,1000,1248)
    line(60,711,1940,711)
    for j,i in enumerate(order):
        x=530+940*(j%2)
        y=435+555*(j//2)
        label(x-434,y-240,f'0{i+1}',20,cyan,'mono')
        label(x-384,y-240,labels[i],26,white,'bold')
        count=len(models[i]['dots'])
        label(x+432,y-240,f'{count} INLAY'+('S' if count>1 else ''),19,blue,'mono','rm')
        place(img,trace(i),x-224,y,448)
        place(img,read(i,'Front'),x+224,y,448)
        label(x-224,y+226,'Reference trace',22,blue,'regular','mm')
        label(x+224,y+226,'FBX render',22,white,'regular','mm')
    img.save(dest/'Comparison.png')

if __name__=='__main__':
    for i in range(4): check(i)
    comparison()
    for k,name in enumerate(('Front','ThreeQuarter','Side','Back')):
        sheet(k,name)
