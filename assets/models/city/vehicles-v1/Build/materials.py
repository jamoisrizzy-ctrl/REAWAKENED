"""A small appendable Blender material library, including the combined in-game shader."""
exec(open('Build/mesh.py').read())
material('Metro512 Game PBR','ffffff')
a=mats['Metro512 Game PBR']
p=a.node_tree.nodes.get('Principled BSDF')
atlas.filepath='//../Textures/Metro512.png'
def texture(im,loc):
    n=a.node_tree.nodes.new('ShaderNodeTexImage');n.image=im;n.location=loc
    return n.outputs['Color']
a.node_tree.links.new(texture(atlas,(-680,396)),p.inputs['Base Color'])
orm=bpy.data.images.load(root+'/Textures/Metro512_ORM.png')
orm.colorspace_settings.name='Non-Color'
orm.pack()
orm.filepath='//../Textures/Metro512_ORM.png'
sep=a.node_tree.nodes.new('ShaderNodeSeparateColor');sep.location=(-430,-72)
a.node_tree.links.new(texture(orm,(-812,-98)),sep.inputs[0])
a.node_tree.links.new(sep.outputs[1],p.inputs['Roughness'])
a.node_tree.links.new(sep.outputs[2],p.inputs['Metallic'])
for k,mat in mats.items():
    mat.asset_mark()
    mat.asset_data.description='REAWAKENED  /  '+k
    mat.asset_data.tags.new('Vehicle V1')
bpy.ops.wm.save_as_mainfile(filepath=root+'/Source/Metro_Materials.blend',compress=True)
bpy.ops.wm.open_mainfile(filepath=root+'/Source/Metro_Materials.blend')
assert len([m for m in bpy.data.materials if m.asset_data])==27
assert all(i.packed_file for i in bpy.data.images if i.name.startswith('Metro'))
