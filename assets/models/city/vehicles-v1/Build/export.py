"""Build standalone, indexed GLB 2.0 assets from Blender loop triangles.
Blender +Y is starboard. Rotate axes cyclically to point down -Z in game."""
import struct,hashlib
def xyz(v):return [v[1],v[2],v[0]]
def export(i,lev,name):
    glb='GLB/LOD%d/%s.glb'%(lev,name)
    blob=bytearray()
    views=[];acc=[];nodes=[dict(name=car.name,children=[])];meshes=[];images=[]
    def view(buf,target=None):
        off=len(blob);blob.extend(buf);blob.extend(bytes((-len(blob))%4))
        entry=dict(buffer=0,byteOffset=off,byteLength=len(buf))
        if target:entry['target']=target
        views.append(entry)
        return len(views)-1
    def accessor(data,fmt,dimensions,bounds=False):
        rank={'SCALAR':1,'VEC3':3,'VEC2':2}[dimensions]
        count=len(data)
        flat=[v for row in data for v in row] if rank>1 else data
        typ=5126 if fmt=='f' else 5123
        idx=view(struct.pack('<%d%s'%(len(flat),fmt),*flat),34963 if rank==1 else 34962)
        e=dict(bufferView=idx,componentType=typ,count=count,type=dimensions)
        if dimensions=='VEC2':e['normalized']=True
        if bounds:
            e['min']=list(map(min,zip(*data)));e['max']=list(map(max,zip(*data)))
        acc.append(e)
        return len(acc)-1
    for tex in ['Metro512','Metro512_ORM']:
        images.append(dict(bufferView=view(open('Textures/'+tex+'.png','rb').read()),mimeType='image/png',name=tex))
    def addmesh(parts,label):
        vertsmap={};pos=[];norm=[];tex=[];indices=[]
        for ob in parts:
            m=ob.data;m.calc_loop_triangles()
            coords=[xyz(v.co) for v in m.vertices]
            normals=[xyz(n.vector) for n in m.corner_normals]
            tiles=[]
            for a in m.materials:
                key=a.name.split(' · ')[-1]
                if key==F:tiles.append(None)
                else:
                    slot=list(palette).index(key)
                    tiles.append(((272+32*(slot%8))/512,(442+20*(slot//8))/512))
            uvmap=m.uv_layers.active
            for tri in m.loop_triangles:
                if tri.area<1e-10:continue
                tile=tiles[tri.material_index]
                for j,k in zip(tri.loops,tri.vertices):
                    uv=tile or (uvmap.data[j].uv[0],1-uvmap.data[j].uv[1])
                    q=tuple(round(v*65535) for v in uv)
                    n=normals[j];p=coords[k]
                    if sum(v*v for v in n)<.99:n=xyz(tri.normal)
                    key=(*p,*(round(v,5) for v in n),*q)
                    if key not in vertsmap:
                        vertsmap[key]=len(pos);pos.append(p);norm.append(n);tex.append(q)
                    indices.append(vertsmap[key])
        attr=dict(POSITION=accessor(pos,'f','VEC3',True),NORMAL=accessor(norm,'f','VEC3'),TEXCOORD_0=accessor(tex,'H','VEC2'))
        meshes.append(dict(name=label,primitives=[dict(attributes=attr,indices=accessor(indices,'H','SCALAR'),material=0)]))
        return len(meshes)-1
    def node(n):
        nodes[0]['children'].append(len(nodes));nodes.append(n)
    addons=[ob for ob in col.objects if ob.data and 'Cabin' not in ob.name]
    stationary=[ob for ob in addons if ob.location.length<1e-5]
    node(dict(name='Body',mesh=addmesh(stationary,name+'_Body')))
    cache={}
    for ob in addons:
        if ob in stationary:continue
        if ob.data not in cache:cache[ob.data]=addmesh([ob],name+'_Wheel_'+str(len(cache)))
        n=dict(name='Wheel_'+ob.name.split(' · ')[1].replace(' ','_'),mesh=cache[ob.data],translation=xyz(ob.location))
        if ob.rotation_euler.z>3:n['rotation']=[0,1,0,0]
        node(n)
    mat=dict(name='RW_Metro512',doubleSided=True,pbrMetallicRoughness=dict(baseColorTexture=dict(index=0),metallicRoughnessTexture=dict(index=1)))
    spec=dict(asset=dict(version='2.0',generator='REAWAKENED V1 • Blender '+bpy.app.version_string),scene=0,scenes=[dict(nodes=[0])],nodes=nodes,meshes=meshes,bufferViews=views,buffers=[dict(byteLength=len(blob))],accessors=acc,images=images,textures=[dict(source=j) for j in (0,1)],materials=[mat])
    meta=json.dumps(spec,separators=(',',':')).encode()
    meta+=b' '*((-len(meta))%4)
    with open(glb,'wb') as f:
        f.write(struct.pack('<4sIIII',b'glTF',2,28+len(meta)+len(blob),len(meta),0x4e4f534a));f.write(meta)
        f.write(struct.pack('<I4s',len(blob),b'BIN\0'));f.write(blob)
def arrange(sc,dist):
    for a in bpy.context.screen.areas:
        if a.type!='VIEW_3D':continue
        sp=a.spaces.active;sp.overlay.show_overlays=False
        sp.shading.color_type='MATERIAL';sp.shading.show_cavity=True;sp.shading.cavity_type='WORLD'
        sp.shading.studio_light='paint.sl'
        sp.region_3d.view_distance=dist
        sp.region_3d.view_location=(0,0,1)
        sp.region_3d.view_rotation=V((.84,-1.42,-.867)).to_track_quat('-Z','Y')
def package(lev):
    scene.name='00  •  REAWAKENED    /    Fleet    •    LOD%d'%lev
    scene.world=bpy.data.worlds.new('Soft gray');scene.world.color=(.31,.32,.37)
    atlas.filepath='//../Textures/Metro512.png'
    doc=bpy.data.texts.new('READ ME')
    doc.write('REAWAKENED   /   Vehicle Pack V1\n\nSwitch scenes for editable vehicles at origin. The overview uses collection instances.\nMetres, Z up, nose -X. Move the root. Linked wheels rotate about Y.\nMetro512 is packed. Full-detail cabins are design proxies behind opaque glazing.\nUse the supplied GLBs for the consolidated material and wheel pivots.\n')
    for i in range(15):
        name=build(i,lev)
        export(i,lev,name)
        car['forward']='-X';car['detail_level']=lev;car['paint']=fleet[i][1]
        car['units']='m'
        sc=bpy.data.scenes.new(name)
        sc.collection.children.link(col);scene.collection.children.unlink(col)
        sc.unit_settings.system='METRIC';sc.world=scene.world
        col.instance_offset=(0,0,0)
        col.asset_mark()
        col.asset_data.description='REAWAKENED V1 • '+name+' • LOD'+str(lev)
        # Fleet overview — longest vehicles in the far lane
        row,colno=divmod([0,1,2,3,5,6,7,10,11,8,9,12,4,13,14][i],5)
        e=bpy.data.objects.new(name+' Overview',None)
        scene.collection.objects.link(e);e.instance_type='COLLECTION';e.instance_collection=col
        e.location=((row-1)*8.62,(colno-2)*3.75,0)
        e.rotation_euler.z=.15
    arrange(scene,29)
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=root+'/Source/REAWAKENED_V1_LOD%d.blend'%lev,compress=True)
package(int(os.environ['PACKAGE']))
