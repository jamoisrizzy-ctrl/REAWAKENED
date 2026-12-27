def studio():
    global camera,studioCol
    studioCol=bpy.data.collections.new('Studio');scene.collection.children.link(studioCol)
    cm=bpy.data.cameras.new('Product');camera=bpy.data.objects.new('Product',cm);studioCol.objects.link(camera);scene.camera=camera
    world=bpy.data.worlds.new('Softbox')
    scene.world=world;world.use_nodes=True
    node=world.node_tree.nodes.new('ShaderNodeTexEnvironment')
    node.image=bpy.data.images.load(bpy.utils.resource_path('SYSTEM')+'/datafiles/studiolights/world/studio.exr')
    world.node_tree.links.new(node.outputs[0],world.node_tree.nodes['Background'].inputs[0])
    world.node_tree.nodes['Background'].inputs[1].default_value=.57
    material('Cyclorama','9fa9b4',.0,.67)
    m=bpy.data.meshes.new('Floor');m.from_pydata([(-200,-200,-.001),(200,-200,-.001),(200,200,-.001),(-200,200,-.001)],[],[(0,1,2,3)])
    m.materials.append(mats['Cyclorama']);g=bpy.data.objects.new('Ground',m);studioCol.objects.link(g)
    for j,(pos,scale,power) in enumerate([((-4,3,7),5,840),((2,-5,4),3,950),((5,1,4),5,490),((-7,-2,3),3,520)]):
        lamp=bpy.data.lights.new('Strip','AREA')
        lamp.shape='RECTANGLE';lamp.size=scale;lamp.size_y=1.74;lamp.energy=power
        ob=bpy.data.objects.new('Strip',lamp);studioCol.objects.link(ob)
        ob.location=pos;ob.rotation_euler=(-V(pos)).to_track_quat('-Z','Y').to_euler()
    scene.render.engine='CYCLES'
    scene.cycles.sample_clamp_indirect=2;scene.cycles.max_bounces=3;scene.cycles.samples=int(os.getenv('SAMPLES','4'));scene.cycles.use_denoising=False
    scene.render.resolution_percentage=100
    scene.view_settings.view_transform='AgX'
    scene.view_settings.look='AgX - Medium High Contrast'
def render(name,i,rear=False):
    if not scene.camera:studio()
    scene.render.resolution_x=int(os.getenv('RES','780'));scene.render.resolution_y=round(scene.render.resolution_x*.625)
    size=carplan[i][0] if i<7 else [11,9,5.25,5.15,5.28,5.28,2.13,2.25][i-7]
    h=(carplan[i][2] if i<7 else [3.2,3,2.56,2,2.03,2.03,1.43,1.53][i-7])
    camera.data.lens=57
    aim=V((0,0,h*.47))
    camera.location=aim+V((-1.37 if not rear else 1,1.35 if not rear else -1.35,.485)).normalized()*size*(2.39 if i>=13 else 1.96)
    camera.rotation_euler=(aim-camera.location).to_track_quat('-Z','Y').to_euler()
    scene.render.filepath=root+'/Previews/'+name+('_rear' if rear else '')+'.png'
    bpy.ops.render.render(write_still=True)
