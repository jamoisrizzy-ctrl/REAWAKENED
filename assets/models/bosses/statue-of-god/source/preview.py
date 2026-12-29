"""Silent clay review. Run from Review.blend. Only changes render-time settings."""
import bpy
from mathutils import Vector
from pathlib import Path
s=bpy.context.scene
s.render.engine='BLENDER_WORKBENCH'
s.render.resolution_x=640
s.render.resolution_y=720
s.render.resolution_percentage=100
s.render.image_settings.file_format='FFMPEG'
s.render.ffmpeg.format='MPEG4'
s.render.ffmpeg.codec='H264'
s.render.ffmpeg.constant_rate_factor='HIGH'
s.render.ffmpeg.audio_codec='NONE'
s.render.filepath=str(Path(__file__).resolve().parents[1]/'renders'/'Motion.mp4')
s.display.render_aa='FXAA'
s.display.shading.color_type='MATERIAL'
s.display.shading.show_cavity=True
s.display.shading.cavity_type='SCREEN'
s.display.shading.background_type='WORLD'
s.world.color=(.009,.019,.04)
s.view_settings.view_transform='Standard'
s.view_settings.look='None'
# One shot per NLA strip. Change camera only at a cut.
def cut(scene,*args):
    t=scene.frame_current
    cam=scene.camera
    scene.objects['StoneThrone'].hide_render=t>=207
    for end,eye,target,width in [
        (98,(14,-80,14),(0,7,26),65),
        (207,(67,-80,33),(0,5,32),74),
        (296,(14,-27,55),(0,0,56),21),
        (369,(0,-19,57),(0,-2,57),8.2),
        (434,(64,-98,31),(0,0,32),72),
        (497,(55,-94,17),(0,-3,29),73),
        (558,(33,-101,31),(0,-3,32),75),
        (637,(-13,-51,46),(0,0,51),35)]:
        if t<end:break
    cam.location=eye
    cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.lens=36*(Vector(eye)-Vector(target)).length/width
bpy.app.handlers.frame_change_pre.append(cut)
s.frame_step=2
s.render.fps=12
bpy.ops.render.render(animation=True)
