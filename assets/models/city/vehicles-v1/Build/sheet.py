from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import json
data=json.load(open('Optimization.json'))
rows=data['assets']
blue='#86d8ed'
white='#f6f8fa';muted='#a6b2bf';black='#101419'
width=2080; margin=56; gap=24
tw=(width-margin*2-gap*2)//3; th=round(tw*.625)
height=242+5*(th+92)+86
im=Image.new('RGB',(width,height),black)
d=ImageDraw.Draw(im)
def font(name,size):
    if name=='Mono':return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf',size)
    if name=='KR':return ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc',size,index=1)
    return ImageFont.truetype('/usr/share/fonts/truetype/open-sans/OpenSans-'+name+'.ttf',size)
def label(x,y,txt,size,face='Bold',color=white,anchor='ls'):
    d.text((x,y),txt,font=font(face,size),fill=color,anchor=anchor)
label(margin,68,'SEOUL   /   서울     +     CITY TRAFFIC',26,'KR',blue)
label(width-margin,68,'15 MODELS      /      02 LEVELS OF DETAIL',23,'Mono',muted,'rs')
label(margin-4,178,'REAWAKENED',106,'ExtraBold')
label(width-margin,174,'Vehicle Pack   V1',65,'Regular',white,'rs')
for i,row in enumerate(rows[:15]):
    j,k=divmod(i,3);x=margin+k*(tw+gap);y=227+j*(th+92)
    name=row['id']
    pic=Image.open('Previews/'+name+'.png').convert('RGB').resize((tw,th),Image.Resampling.LANCZOS)
    im.paste(pic,(x,y))
    label(x,y+th+44,name[:2],23,'Mono',blue)
    label(x+50,y+th+45,name[3:].replace('_',' '),30,'Bold')
    label(x+tw,y+th+43,f"{row['triangles']:,}  /  {rows[15+i]['triangles']:,}",22,'Mono',muted,'rs')
y=height-109
d.line((margin,y,width-margin,y),fill='#39414a',width=2)
label(margin,y+58,'TRIANGLES     /     LOD0  •  LOD1',23,'Mono',blue)
label(width-margin,y+58,'BLENDER  4.3     +     GLB  2.0      /      SHARED  512²  PBR',23,'Mono',muted,'rs')
im.save('Fleet.jpg',quality=94,subsampling=0)
