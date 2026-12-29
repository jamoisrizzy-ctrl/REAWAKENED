sc.world=bpy.data.worlds.new('Vault');sc.world.use_nodes=True
sc.world.node_tree.nodes.get('Background').inputs[0].default_value=(.024,.033,.061,1)
sc.render.engine='CYCLES'
sc.cycles.samples=12;sc.cycles.use_denoising=False;sc.cycles.max_bounces=1
sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
cam=bpy.data.objects.new('Camera',bpy.data.cameras.new('Portrait'));sc.collection.objects.link(cam);sc.camera=cam
lights=[]
def look(o,p):o.rotation_euler=(V(p)-o.location).to_track_quat('-Z','Y').to_euler()
def shot(n,pos,target,size,w,h,cin=False,ortho=False):
 for o in lights:bpy.data.objects.remove(o,do_unlink=True)
 lights.clear()
 for vec,power,rgb,scale in [((-.81,-.52,.85),11,(.48,.71,1) if cin else (.94,.97,1),.36),((.45,-.7,.03),1.74,(.26,.52,1) if cin else (.6,.74,1),.4),((.55,.38,.48),24,(.38,.68,1) if cin else (1,.87,.71),.35),((-.6,.52,.28),9,(.22,.4,1),.35)]:
  a=bpy.data.lights.new('Area','AREA');a.energy=power*size**2;a.color=rgb;a.shape='DISK';a.size=scale*size
  o=bpy.data.objects.new('Light',a);sc.collection.objects.link(o);o.location=V(target)+V(vec)*size;look(o,target);lights.append(o)
 cam.location=pos;look(cam,target)
 cam.data.type='ORTHO' if ortho else 'PERSP';cam.data.ortho_scale=size
 cam.data.lens=36*(V(pos)-V(target)).length/size
 sc.render.resolution_x=w;sc.render.resolution_y=h
 sc.render.filepath=str(D/'renders'/(n+'.png'))
 bpy.ops.render.render(write_still=True)
if 'face' in sys.argv:
 for g in [0,1]:
  smile.value=g
  shot('test'+str(g),(0,-18,57),(0,-2.4,57),6.6,590,590)
 sys.exit(0)
