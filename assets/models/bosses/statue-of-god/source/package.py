import mathutils
sc.frame_start=0;sc.frame_end=108
pose();smile.value=0
def select(items):
 active(items[0])
 for o in items:o.select_set(True)
def glb(name,items,anim=False):
 select(items)
 bpy.ops.export_scene.gltf(filepath=str(D/'exports'/(name+'.glb')),export_format='GLB',use_selection=True,export_animations=anim,export_animation_mode='NLA_TRACKS',export_frame_range=False,export_anim_slide_to_zero=True,export_morph=True,export_skins=True,export_rest_position_armature=True,export_force_sampling=True,export_optimize_animation_size=True)
def fbx(name,items,anim=False):
 select(items)
 bpy.ops.export_scene.fbx(filepath=str(D/(name+'.fbx')),use_selection=True,add_leaf_bones=False,bake_anim=anim,bake_anim_use_all_actions=False,bake_anim_use_nla_strips=False,bake_anim_simplify_factor=0,use_mesh_modifiers=False,use_triangles=not anim,path_mode='RELATIVE',apply_unit_scale=False)
def save(name):
 bpy.context.preferences.filepaths.save_version=0
 bpy.ops.wm.save_as_mainfile(filepath=str(D/(name+'.blend')),compress=True,copy=True,relative_remap=True)
def tris(obs):return sum(len(f.vertices)-2 for o in obs for f in o.data.polygons)
def lod(src,k):
 o=src.copy();o.data=src.data.copy();o.name=src.name+'_LOD'+str(k)
 sc.collection.objects.link(o);active(o)
 o.modifiers.clear()
 sk=o.data.shape_keys
 if sk:
  delta=[a.co-b.co for a,b in zip(sk.key_blocks[1].data,sk.key_blocks[0].data)]
  o.shape_key_clear()
  vec=o.data.attributes.new('Offset','FLOAT_VECTOR','POINT')
  for a,b in zip(vec.data,delta):a.vector=b
 mod=o.modifiers.new('Reduce','DECIMATE')
 mod.ratio=([.80,.51] if src==mask else [.53,.245])[k-1]
 if src.name.startswith('Eye'):mod.ratio=[.50,.25][k-1]
 if src==throne:mod.ratio=[.54,.21][k-1]
 mod.use_collapse_triangulate=True
 bpy.ops.object.modifier_apply(modifier=mod.name)
 if sk:
  o.shape_key_add(name='Basis')
  target=o.shape_key_add(name=src.data.shape_keys.key_blocks[1].name)
  vec=o.data.attributes['Offset']
  assert any(a.vector.length>.05 for a in vec.data)
  for a,b in zip(target.data,vec.data):a.co+=b.vector
  o.data.attributes.remove(vec)
 if o.vertex_groups:
  for p in o.data.vertices:
   weights=sorted([(g.weight,g.group) for g in p.groups if g.weight>0],reverse=True)
   assert weights
   total=sum(w for w,j in weights[:4])
   for i,(w,j) in enumerate(weights):
    if i<4:o.vertex_groups[j].add([p.index],w/total,'REPLACE')
    else:o.vertex_groups[j].remove([p.index])
  o.modifiers.new('Skin','ARMATURE').object=rig
 return o
def discard(items):
 for o in items:bpy.data.objects.remove(o,do_unlink=True)
place=throne.location.copy();throne.location=(0,0,0)
glb('StoneThrone',[throne]);fbx('exports/StoneThrone',[throne])
for k in [1,2]:
 low=lod(throne,k);glb('StoneThrone_LOD'+str(k),[low]);discard([low])
throne.location=place
fbx('exports/StatueOfGod',[rig]+statue)
for k in [1,2]:
 low=[lod(o,k) for o in statue]
 print('LOD',k,tris(low),flush=True)
 glb('StatueOfGod_LOD'+str(k),[rig]+low)
 discard(low)

# One compatible NLA track per take on the rig and affected key data.
actors=[rig,mask.data.shape_keys]+[k.id_data for k in gathers.values()]
takes={}
for name,(last,_) in clips.items():
 sc.frame_end=last
 actions=[]
 for i,o in enumerate(actors):
  ac=bpy.data.actions.new(name if i==0 else name+'.'+str(i))
  ac.use_fake_user=True;o.animation_data_create().action=ac;actions.append(ac)
 takes[name]=actions
 for t in range(last+1):
  perform(name,t)
  for p in rig.pose.bones:
   p.keyframe_insert(data_path='rotation_quaternion',frame=t,group=p.name)
   if p.name=='Root':p.keyframe_insert(data_path='location',frame=t,group=p.name)
  for k in [smile,*gathers.values()]:k.keyframe_insert(data_path='value',frame=t)
 for ac in actions:
  for fc in ac.fcurves:
   for key in fc.keyframe_points:key.interpolation='LINEAR'
 sc.frame_set(0)
 fbx('animations/'+name,[rig]+statue,True)
 for o in actors:o.animation_data.action=None
 pose();smile.value=0
sc.frame_end=108;sc.frame_set(0)
for name,actions in takes.items():
 for o,ac in zip(actors,actions):
  tr=o.animation_data.nla_tracks.new();tr.name=name;tr.mute=True
  st=tr.strips.new(name,0,ac);st.extrapolation='NOTHING'
glb('StatueOfGod',[rig]+statue,True)
# Assemble continuous, labeled review timeline for the review scene.
start=1
takes={name:takes[name] for name in ["SeatedIdle","Rise","HeadTurn","SinisterSmile","HeavyWalk","Stomp","Sweep","EyeBeamCharge"]}
for o in actors:
 for tr in list(o.animation_data.nla_tracks):o.animation_data.nla_tracks.remove(tr)
 o.animation_data.nla_tracks.new().name='Performance'
for name,actions in takes.items():
 for o,ac in zip(actors,actions):
  st=o.animation_data.nla_tracks[0].strips.new(name,start,ac);st.extrapolation='NOTHING';st.name=name
 sc.timeline_markers.new(name,frame=start)
 start+=clips[name][0]+1
sc.frame_start=1;sc.frame_end=start-1
sc.frame_set(1)
# The chair has no rig or animation. Preview visibility can be changed from Outliner.
select([rig]);rig.hide_render=True
for area in bpy.context.screen.areas:
 if area.type=='VIEW_3D':
  space=area.spaces.active;space.region_3d.view_distance=96;space.region_3d.view_location=(0,6,28)
  space.region_3d.view_rotation=Euler((1.45,0,.26)).to_quaternion();space.overlay.show_relationship_lines=False
  space.shading.color_type='MATERIAL';space.clip_end=5000
cam.location=(39,-108,35);look(cam,(0,5,30));cam.data.lens=56
sc.render.resolution_x=840;sc.render.resolution_y=1000
for v in [(-34,-37,69),(36,-28,26),(26,23,62)]:
 a=bpy.data.lights.new('Area','AREA');a.energy=31000;a.size=26
 o=bpy.data.objects.new('Studio',a);sc.collection.objects.link(o);o.location=v;look(o,(0,0,32));o.hide_set(True)
cam.hide_set(True)
for a in bpy.data.images:
 if a.source=='FILE':a.pack()
sc.frame_set(1)
sc.render.filepath="//renders/"
throne["alignment"]="Origin at (0,11.66,0) for seated idle and rise. Hide for solo motions."
for area in bpy.context.screen.areas:
 if area.type=="VIEW_3D":area.spaces.active.overlay.show_extras=False
save("Review")
throne.hide_set(True);throne.hide_render=True
bpy.context.view_layer.objects.active=rig
sc.collection.objects.unlink(throne)
save('StatueOfGod')
sc.collection.objects.link(throne)
throne.hide_set(False);throne.hide_render=False
discard(statue+[rig]);throne.location=(0,0,0);active(throne)
sc.timeline_markers.clear();sc.frame_start=1;sc.frame_end=1
for a in bpy.data.actions:a.use_fake_user=False
bpy.ops.outliner.orphans_purge(do_recursive=True)
save('StoneThrone')
