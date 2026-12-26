# dev.py EXR GAME.png OUT.png exposure(or a) look : develops the light like film; what lies beyond the shapes comes from the game's picture
import bpy,sys,numpy as np
exr,game,out,ex,look=sys.argv[1:6]; bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene
def L(f):
    i=bpy.data.images.load(f); w,h=i.size; b=np.empty(w*h*4,'f4'); i.pixels.foreach_get(b); return i,b.reshape(h,w,4)
i,A=L(exr); h,w=A.shape[:2]; l=A[...,:3]@[.21,.72,.07]; k=A[...,3]>.5; g=np.exp(np.log(l[k]+1e-4).mean()); e=.14/g if ex=='a' else float(ex); print('gain',e)
B=A.copy(); B[...,:3]*=e; B[...,:3]*=np.array([float(x) for x in (sys.argv[6] if len(sys.argv)>6 else '1,1,1').split(',')]); B[...,3]=1; j=bpy.data.images.new('o',w,h,float_buffer=True); j.pixels.foreach_set(B.ravel()); S.view_settings.view_transform='AgX'; S.view_settings.look=look; S.render.image_settings.file_format='PNG'; S.render.image_settings.color_mode='RGB'; j.save_render(out,scene=S)
np.save(out+'.a.npy',A[::-1,:,3].astype('f2'))
