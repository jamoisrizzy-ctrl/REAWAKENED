from PIL import Image,ImageFont,ImageDraw
import json
im=Image.new('RGB',(512,512),'#182332')
d=ImageDraw.Draw(im)
uv={}
font='/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
def tile(key,x,y,w,h,bg,fg,txt,margin=6):
    uv[key]=[x+2,y+2,w-4,h-4]
    d.rectangle((x,y,x+w-1,y+h-1),fill=bg)
    if txt:
        img=Image.new('RGB',(1400,160),bg)
        a=ImageDraw.Draw(img)
        f=ImageFont.truetype(font,100,index=1)
        b=a.textbbox((0,0),txt,font=f)
        a.text((0,0),txt,font=f,fill=fg)
        im.paste(img.crop(b).resize((w-2*margin,h-2*margin),Image.Resampling.LANCZOS),(x+margin,y+margin))
white='#f0f3f5';blue='#13549a';ink='#10161d';yellow='#ffbb16'
tile('plate',0,0,192,48,white,ink,'  132가  8246',8)
d.rectangle((0,0,14,47),fill=blue)
tile('hire',192,0,192,48,yellow,ink,'서울 72바 3612',8)
tile('taxi',384,0,128,48,yellow,ink,'TAXI')
tile('police',0,48,256,64,blue,white,'경찰  POLICE',12)
tile('express',256,48,256,64,'#123661',white,'한강    EXPRESS',11)
tile('cab',0,112,192,64,'#f47b24',white,'서울택시',12)
tile('post',192,112,192,64,'#bd2733',white,'바로배달',12)
tile('bike',384,112,128,64,white,ink,'서울  0517',11)
for i,(route,txt) in enumerate([('271','상암동  ▶  종로  ▶  면목동'),('7212','은평  ▶  광화문  ▶  옥수동')]):
    y=176+i*64
    tile('line'+str(i),0,y,512,64,ink,white,'')
    for x,w,t,c in [(0,121,route,'#ffc643'),(122,390,txt,'#b1fa89')]:
        tile('num'+str(i) if not x else 'dest'+str(i),x,y,w,64,ink,c,t,10 if not x else 15)
    for j in range(0,512,3):d.line((j,y,j,y+63),'#272f29')
    for j in range(y,y+64,3):d.line((0,j,511,j),'#272f29')
tile('bus0',0,304,256,64,'#1957b7',white,'간선   271',12)
tile('bus1',256,304,256,64,'#55aa39',white,'지선   7212',12)
tile('freight',0,368,320,64,'#123661',yellow,'새벽배송   24 H',12)
tile('city',320,368,192,64,white,blue,'서울  SEOUL',12)
tile('grill',0,432,256,80,'#080c10',white,'')
for i in range(8):
 for j in range(22):
    x=12*j+(i%2)*6;y=432+i*10
    d.line([(x-6,y+5),(x,y+1),(x+6,y+5)],fill='#38414a',width=2)
    d.line([(x-6,y+5),(x,y+9),(x+6,y+5)],fill='#1b2429',width=1)
tile('stripe',256,432,256,40,'#ffc62d',white,'')
for j in range(10):
 x=256+32*j
 d.polygon([(x,471),(x+15,432),(x+31,432),(x+16,471)],fill='#bf222b')
tile('check',256,472,256,40,yellow,ink,'')
for j in range(13):d.rectangle((256+j*20,472+j%2*20,275+j*20,491+j%2*20),fill=ink)
# swatches occupy a protected 256 x 80 rectangle
uv['grill']=[3,436,122,72]
uv['stripe']=[259,435,122,34]
uv['check']=[259,475,122,34]
im.paste(im.crop((256,432,384,512)),(128,432))
uv['stripe'][0]=131
uv['check'][0]=131
mr=Image.new('RGB',(512,512),(255,106,0))
a=ImageDraw.Draw(mr)
if __import__('os').path.exists('Build/palette.json'):
    for i,(name,(rgb,metal,rough)) in enumerate(json.load(open('Build/palette.json')).items()):
        x=256+(i%8)*32;y=432+i//8*20
        assert y<512
        rect=(x,y,x+31,y+19)
        d.rectangle(rect,fill='#'+rgb);a.rectangle(rect,fill=(255,round(255*rough),round(255*metal)))
im.save('Textures/Metro512.png',optimize=True)
mr.save('Textures/Metro512_ORM.png',optimize=True)
for idx,channel in [(1,'Roughness'),(2,'Metalness')]:
    mr.split()[idx].save('Textures/Metro512_'+channel+'.png',optimize=True)
json.dump(uv,open('Build/uv.json','w'))
