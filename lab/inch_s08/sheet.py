import sys,glob
from PIL import Image
f=[k for d in sys.argv[2:] for k in sorted(glob.glob(d+'/S*.jpg'))];n=7;r=(len(f)+n-1)//n
s=Image.new('RGB',(n*286,r*612))
for i,k in enumerate(f): s.paste(Image.open(k).resize((280,606)),((i%n)*286,(i//n)*612))
s.save(sys.argv[1],quality=80)
