import os
for file in ['mesh','cars','utility','bike','studio']:
    if os.path.exists('Build/'+file+'.py'):exec(compile(open('Build/'+file+'.py').read(),file+'.py','exec'))
fleet=[('Haneul','Tidal'),('Seoul_Taxi','Seoul orange'),('Patrol',W),('Chairman','Nocturne'),('Duri','Sun'),('Baekdu','Sage'),('Summit',W),('Ganseon_271','Ganseon'),('Jiseon_7212','Jiseon'),('Dawn_Box','Harbor'),('Bongo_Flatbed',W),('Shuttle','Glacier'),('Parcel_Van',W),('Quick_Delivery','Crimson'),('Mirae_GT','Tidal')]
def build(i,level):
    global code,col,car,low
    low=level==1
    name='%02d_%s'%(i+1,fleet[i][0])
    code='RW%02d.%d'%(i+1,level)
    col=bpy.data.collections.new(name+' · LOD'+str(level))
    scene.collection.children.link(col)
    car=obj(name+'_LOD'+str(level),None)
    car.empty_display_size=.25
    start()
    (auto if i<7 else utility if i<13 else bike)(i,fleet[i][1])
    tris=sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in col.objects if o.data)
    print('COUNT',name,level,tris,flush=True)
    return name
if os.getenv("PAL"):json.dump(palette,open("Build/palette.json","w"),indent=2)
if os.getenv('TEST'):
    for i in map(int,os.environ['TEST'].split(',')):
        name=build(i,int(os.getenv('L','0')))
        render(name,i,bool(os.getenv("REAR")))
        col.hide_render=True
if os.getenv('COUNT'):
    for lev in range(2):
        for idx in range(15):
            build(idx,lev)
            if idx==0:print([(o.name,sum(len(p.vertices)-2 for p in o.data.polygons)) for o in col.objects if o.data])
if 'PACKAGE' in os.environ:exec(compile(open('Build/export.py').read(),'export.py','exec'))
