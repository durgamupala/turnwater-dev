import sys,numpy as np; from PIL import Image
o,game,k=sys.argv[1],sys.argv[2],float(sys.argv[3]); a=np.load(o+'.a.npy')[...,None].clip(0,1); I=np.asarray(Image.open(o).convert('RGB')).astype('f4'); G=np.asarray(Image.open(game).convert('RGB').resize((a.shape[1],a.shape[0]),Image.LANCZOS)).astype('f4'); G=255*(1-(1-G/255)**k)
Image.fromarray((I*a+G*(1-a)).clip(0,255).astype('u1')).resize((780,1440),Image.LANCZOS).save(o)
