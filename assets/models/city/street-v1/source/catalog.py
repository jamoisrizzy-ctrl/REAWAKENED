"""Generate the inventory, printable sheet and relative-link offline catalog."""
import csv,json
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
root=Path(__file__).resolve().parents[1]
data=json.loads((root/'manifest.json').read_text())
items=data['models']
with (root/'counts.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f)
    w.writerow(['ID','Model','Triangles','Slots','Materials','X studs','Y studs','Z studs','Placement','File'])
    for r in items:
        w.writerow([r['id'],r['name'],r['triangles'],len(r['byMaterial']),' | '.join(r['byMaterial']),*r['size_studs'],r['placement'],r['file']])
def font(n,bold=True):
    return ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-'+('Bold' if bold else 'Regular')+'.ttc',n,index=1)
ink='#122128';green='#0b6965';gold='#ffc649';gray='#576770';faint='#e6ebed'
sheet=Image.new('RGB',(2000,3458),faint)
d=ImageDraw.Draw(sheet)
def label(x,y,s,n=20,color=ink,b=True,anchor='lm'):
    d.text((x,y),s,font=font(n,b),fill=color,anchor=anchor)
d.rectangle((0,0,1999,185),fill=ink)
d.rectangle((48,41,64,143),fill=gold)
label(92,58,'REAWAKENED     /     서울     •     환경 에셋',24,gold)
label(89,116,'Street Pack V1',56,'white')
label(1948,73,'45   MODELS      /      11,113   TRIANGLES',28,'white',True,'rm')
label(1948,124,'08  ROADS      07  SIDEWALKS      10  MARKINGS      20  PROPS',22,'#bad1d6',False,'rm')
for i,r in enumerate(items):
    x=44+i%5*385;y=213+i//5*356
    img=Image.open(root/r['preview']).convert('RGB')
    d.rectangle((x,y,x+370,y+340),fill='white')
    d.rectangle((x,y,x+370,y+266),fill=img.getpixel((0,0)))
    img=img.resize((267,267),Image.Resampling.LANCZOS)
    # Extend the studio sweep using the unoccupied margins.
    sheet.paste(img.crop((0,0,1,267)).resize((52,267)),(x,y))
    sheet.paste(img.crop((266,0,267,267)).resize((52,267)),(x+319,y))
    sheet.paste(img,(x+52,y))
    d.rectangle((x+12,y+12,x+87,y+47),fill=ink)
    label(x+50,y+28,r['id'],18,'white',True,'mm')
    label(x+15,y+288,r['name'].replace('_',' '),21)
    label(x+15,y+318,str(r['triangles'])+' tris     /     '+str(len(r['byMaterial']))+' mat',16,gray,False)
    label(x+355,y+319,' × '.join(f'{b-a:.2f}' for a,b in zip(*r['bounds_m']))+' m',15,green,False,'rm')
label(46,3430,'Dimensions in Blender XYZ   /   Views framed independently',20,gray,False)
label(1950,3430,'1 STUD = 0.28 M',19,green,True,'rm')
sheet.save(root/'previews/catalog.jpg',quality=95,subsampling=0)
html="""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>REAWAKENED • Street Pack V1</title><style>
*{box-sizing:border-box}body{margin:auto;background:#eff2f3;color:#14262b;font:16px/1.45 system-ui}header{padding:32px 5%;background:#14262b;color:white}header a,header b{color:#ffcd51}
h1{margin:8px 0 14px}a{color:#006963;font-weight:650;text-underline-offset:4px;margin-right:14px}
main{width:90%;margin:32px auto}section{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(290px,100%),1fr));gap:16px}
article{background:white;padding:18px;display:flex;flex-direction:column}article img{width:100%;aspect-ratio:1;object-fit:cover}h3{margin:13px 0 5px}small{color:#52646a}p{flex:auto}details{margin:12px 0}summary{cursor:pointer}
</style><header><b>REAWAKENED　/　서울</b><h1>Street Pack V1</h1>
<nav><a href="#RD">Roads</a><a href="#SW">Sidewalks</a><a href="#MK">Markings</a><a href="#PR">Props</a><a href="manifest.json">Materials</a><a href="README.md">Import notes</a></nav></header><main>
<a href="previews/intersection.png"><img style="width:100%;max-height:76vh;object-fit:cover" alt="Intersection example" src="previews/intersection.png"></a>
<p>Each model is framed independently. Measurements use Blender XYZ in meters. <a href="Intersection.blend">Open street layout</a></p>"""
for code,title in [('RD','Roads'),('SW','Sidewalks'),('MK','Markings'),('PR','Props')]:
    html+=f'<h2 id="{code}">{title}</h2><section>'
    for r in items:
        if r['group']!=code:continue
        name=r['name'].replace('_',' ')
        dims=' × '.join(f'{b-a:.3f}' for a,b in zip(*r['bounds_m']))
        maps=''.join(f'<li>{m} ({n})</li>' for m,n in r['byMaterial'].items())
        html+=f"""<article><a href="{r['preview']}" style="margin:0"><img loading="lazy" alt="{name}" src="{r['preview']}"></a>
        <h3>{r['id']}　{name}</h3><small>{dims} m　/　{r['triangles']} tris</small><p>{r['placement']}</p>
        <details><summary>Triangles by material</summary><ul>{maps}</ul></details>
        <div><a href="{r['file']}" download>GLB</a><a href="{r['source']}" download>Blender</a></div></article>"""
    html+='</section>'
(root/'index.html').write_text(html+'</main></html>')
