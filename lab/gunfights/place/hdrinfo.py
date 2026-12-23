import numpy as np,math,glob,bpy
for f in sorted(glob.glob('hd/*.hdr')):
    i=bpy.data.images.load('/home/user/bk/'+f);w,h=i.size;a=np.empty(w*h*4,'f4');i.pixels.foreach_get(a);a=a.reshape(h,w,4)[...,:3];l=a.mean(-1);y,x=np.unravel_index(l.argmax(),l.shape);el=(y+.5)/h*180-90;u=(x+.5)/w
    # blender: u=atan2(y,-x)/2pi+.5
    t=(u-.5)*2*math.pi;d=(-math.cos(t),math.sin(t));az=math.degrees(math.atan2(d[0],-d[1]))
    sk=l[int(h*.52):];print(f,'el %.0f game-az %.0f max %.0f mean %.2f'%(el,az,l.max(),np.minimum(sk,5).mean()),'sunE',(np.maximum(a-5,0)*np.cos(np.linspace(-math.pi/2,math.pi/2,h))[:,None,None]).sum((0,1))*(2*math.pi/w)*(math.pi/h))
    from PIL import Image;Image.fromarray((np.clip(a[::-2,::2]*.6,0,1)**(1/2.2)*255).astype('u1')).save('/tmp/h_'+f[3:-4]+'.jpg')
