import glob,sys
from PIL import Image
f=sorted(glob.glob(sys.argv[1])); n=int(sys.argv[3]) if len(sys.argv)>3 else 5; m=[Image.open(q) for q in f]; w,h=m[0].size; k=min(1,2000/(w*n))
w,h=int(w*k),int(h*k); s=Image.new('RGB',(w*n,h*((len(m)+n-1)//n))); [s.paste(q.resize((w,h)),((i%n)*w,(i//n)*h)) for i,q in enumerate(m)]; s.save(sys.argv[2],quality=82)
