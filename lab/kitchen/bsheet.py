import sys;sys.path.insert(0,'/tmp/lab/kitchen');from grade import *
n=sys.argv[1];K=[int(x) for x in sys.argv[2].split(',')];I=[img(grade(rd(f'{B}{n}_{k+1:03d}.exr')[0],win=(.20,.70,.235,.56))) for k in K];w,h=I[0].size;c=min(4,len(I));z=1920/c/w;W,H=int(w*z),int(h*z);s=Image.new('RGB',(W*c,H*((len(I)+c-1)//c)))
for i,x in enumerate(I): s.paste(x.resize((W,H),3),(i%c*W,i//c*H))
s.save('/tmp/lab/kitchen/y.png')
