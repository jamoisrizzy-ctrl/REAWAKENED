"""Build the source and export files, then inspect and light the imported FBXs."""
import bpy
import bmesh
import json, math, sys
from mathutils import Vector
from pathlib import Path

root=Path(__file__).resolve().parents[1]
work=Path(sys.argv[sys.argv.index('--')+1]).resolve()
data=json.loads((work/'input.json').read_text())
unit=.28/200 # 200 frame pixels per stud
texture=root/'Textures/Essence.png'
locations=[(.86,0,-.83),(-.86,0,-.83),(.86,0,.83),(-.86,0,.83)]
names=['Essence_'+item['name'] for item in data]
limits=[50,100,200,300]
def xyz(p,center):
    return Vector(((p[0]-center[0])*unit,-p[2]*unit,(center[1]-p[1])*unit))
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
def group(name):
    col=bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    return col
def studio():
    s=bpy.context.scene
    s.render.engine='CYCLES'
    s.cycles.samples=32
    s.cycles.max_bounces=2
    s.cycles.use_denoising=False
    s.render.resolution_x=1600
    s.render.resolution_y=1600
    s.render.resolution_percentage=100
    s.render.film_transparent=True
    s.render.image_settings.file_format='PNG'
    s.render.image_settings.color_mode='RGBA'
    s.view_settings.view_transform='Standard'
    s.world=bpy.data.worlds.new('Pearl studio')
    s.world.use_nodes=True
    bg=s.world.node_tree.nodes['Background']
    bg.inputs[0].default_value=(.98,.978,1,1)
    bg.inputs[1].default_value=.555
    rig=group('Studio | excluded from FBX')
    def aim(o,pos):
        o.location=pos
        o.rotation_euler=Vector(pos).to_track_quat('Z','Y').to_euler()
        rig.objects.link(o)
        o.hide_set(True)
    for name,pos,level,col in [('Warm key',(-2.6,-4,4.7),1.55,(1,.979,.945)),
                               ('Softbox',(4,-2,1),.67,(.86,.92,1)),
                               ('Edge',(1,2,3),2.15,(.78,.89,1))]:
        sun=bpy.data.lights.new(name,'SUN')
        sun.energy=level
        sun.color=col
        sun.angle=.22
        aim(bpy.data.objects.new(name,sun),pos)
    cam=bpy.data.cameras.new('Orthographic')
    s.camera=bpy.data.objects.new('Front',cam)
    cam.type='ORTHO'
    cam.ortho_scale=1.03
    aim(s.camera,(0,-3,0))
    return s

def make_material():
    m=bpy.data.materials.new('Essence | Pearl')
    m.use_nodes=True
    nodes=m.node_tree.nodes
    bs=nodes.get('Principled BSDF')
    bs.inputs['Roughness'].default_value=.39
    bs.inputs['Specular IOR Level'].default_value=.27
    node=nodes.new('ShaderNodeTexImage')
    node.location=(-560,230)
    node.image=bpy.data.images.load(str(texture))
    m.node_tree.links.new(node.outputs['Color'],bs.inputs['Base Color'])
    return m,node.image

def create(item,name,col,mat):
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata([xyz(p,item['center']) for p in item['points']],[],item['faces'])
    mesh.update()
    assert not mesh.validate()
    ob=bpy.data.objects.new(name,mesh)
    col.objects.link(ob)
    mesh.materials.append(mat)
    uv=mesh.uv_layers.new(name='Atlas')
    # Keep each blade's crest sharp. Soften only the facets within a half blade.
    avg={}
    for f,g,coords in zip(mesh.polygons,item['groups'],item['uv']):
        f.use_smooth=True
        for i,l in enumerate(f.loop_indices):
            u,v=coords[i]
            uv.data[l].uv=(u/256,1-v/256)
            key=(g,mesh.loops[l].vertex_index)
            avg[key]=avg.get(key,Vector())+f.normal*math.sqrt(f.area)
    normals=[]
    weight={'Simple':.27,'Notched':.64,'Angular':.56,'Star':.56}[item['name']]
    for f,g in zip(mesh.polygons,item['groups']):
        for i in f.vertices:
            normals.append(f.normal.lerp(avg[g,i].normalized(),weight).normalized())
    mesh.normals_split_custom_set(normals)
    return ob

def build():
    reset()
    col=group('Essence stones')
    mat,img=make_material()
    for item,name,loc in zip(data,names,locations):
        ob=create(item,name,col,mat)
        bpy.context.view_layer.objects.active=ob
        ob.select_set(True)
        bpy.ops.export_scene.fbx(filepath=str(root/'FBX'/(name+'.fbx')),use_selection=True,
            axis_forward='-Z',axis_up='Y',bake_space_transform=True,apply_unit_scale=True,
            apply_scale_options='FBX_SCALE_NONE',bake_anim=False,use_triangles=True,
            object_types={'MESH'},mesh_smooth_type='OFF',path_mode='RELATIVE',
            use_custom_props=False,add_leaf_bones=False)
        ob.location=Vector(loc)*.28
        ob.select_set(False)
    img.pack()
    img.filepath='//../Textures/Essence.png'
    s=studio()
    s.render.film_transparent=False
    world=s.world.node_tree
    mix=world.nodes.new('ShaderNodeMixShader')
    rays=world.nodes.new('ShaderNodeLightPath')
    backdrop=world.nodes.new('ShaderNodeBackground')
    backdrop.inputs[0].default_value=(.004,.012,.037,1)
    world.links.new(rays.outputs['Is Camera Ray'],mix.inputs[0])
    world.links.new(world.nodes['Background'].outputs[0],mix.inputs[1])
    world.links.new(backdrop.outputs[0],mix.inputs[2])
    world.links.new(mix.outputs[0],world.nodes['World Output'].inputs[0])
    rays.location=(-560,430)
    backdrop.location=(-260,-230)
    mix.location=(80,200)
    world.nodes['World Output'].location=(310,200)
    # Show the shared texture in Solid mode immediately when the file opens.
    for screen in bpy.data.screens:
        for a in screen.areas:
            if a.type!='VIEW_3D': continue
            v=a.spaces.active
            v.overlay.show_overlays=False
            v.shading.color_type='TEXTURE'
            v.shading.light='STUDIO'
            v.region_3d.view_rotation=s.camera.rotation_euler.to_quaternion()
            v.region_3d.view_distance=1.56
            v.region_3d.view_perspective='ORTHO'
    bpy.context.view_layer.objects.active=None
    bpy.ops.wm.save_as_mainfile(filepath=str(root/'Blender/EssenceStones.blend'),compress=True,relative_remap=False)

def validate(o,item,limit):
    me=o.data
    bm=bmesh.new()
    bm.from_mesh(me)
    assert all(e.is_manifold and e.is_contiguous for e in bm.edges)
    assert all(v.is_manifold for v in bm.verts)
    assert bm.calc_volume(signed=True)>0
    bm.free()
    assert len(me.polygons)==len(item['faces'])<=limit
    assert all(len(p.vertices)==3 and p.area>1e-10 for p in me.polygons)
    assert len(me.materials)==1 and len(me.uv_layers)==1 and me.has_custom_normals
    tex=next(n.image for n in me.materials[0].node_tree.nodes if n.type=='TEX_IMAGE')
    assert tuple(tex.size)==(256,256) and Path(bpy.path.abspath(tex.filepath)).name=='Essence.png'
    src=[xyz(p,item['center']) for p in item['points']]
    assert len(me.vertices)==len(src)
    # Compare all face corners, including their UVs, independent of FBX ordering.
    def key(pos,uv):
        return tuple(round(x*100000) for x in pos)+tuple(round(x*1000) for x in uv)
    ref=sorted(key(src[i],(u,256-v)) for f,coords in zip(item['faces'],item['uv']) for i,(u,v) in zip(f,coords))
    actual=sorted(key(o.matrix_world@me.vertices[l.vertex_index].co,me.uv_layers[0].data[l.index].uv*256) for l in me.loops)
    assert len(actual)==len(ref)
    assert all(abs(a-b)<=1 for r,t in zip(ref,actual) for a,b in zip(r,t)),o.name
    print('Verified',o.name,len(me.polygons),[round(x/.28,4) for x in o.dimensions],flush=True)

def inspect():
    bpy.ops.wm.open_mainfile(filepath=str(root/'Blender/EssenceStones.blend'))
    assert len([o for o in bpy.context.scene.objects if o.type=='MESH'])==4
    assert bpy.data.images['Essence.png'].packed_file
    assert len({bpy.data.objects[n].active_material for n in names})==1
    reset()
    s=studio()
    obs=[]
    for name,item,lim in zip(names,data,limits):
        bpy.ops.import_scene.fbx(filepath=str(root/'FBX'/(name+'.fbx')),use_image_search=False)
        o=bpy.context.selected_objects[0]
        assert len(bpy.context.selected_objects)==1
        validate(o,item,lim)
        o.hide_render=True
        obs.append(o)
    s.camera.data.ortho_scale=unit*336
    s.render.resolution_x=s.render.resolution_y=int(sys.argv[-1])
    (work/"raw").mkdir(exist_ok=True)
    for angle,pos in [('Front',(0,-3,0)),('ThreeQuarter',(2.6,-3,1.35)),('Side',(3,0,0)),('Back',(0,3,0))]:
        s.camera.location=pos
        s.camera.rotation_euler=Vector(pos).to_track_quat('Z','Y').to_euler()
        for ob in obs:
            ob.hide_render=False
            s.render.filepath=str(work/'raw'/f'{ob.name}_{angle}.png')
            bpy.ops.render.render(write_still=True)
            ob.hide_render=True

build()
inspect()
