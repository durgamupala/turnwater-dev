cd /home/user/sol
(bash k4/go.sh a older older_3 cap,rifle,tash,beard & bash k4/go.sh b young young_2 cap,rifle,tash,beard & bash k4/go.sh c round round_2 slouch,rifle,beard & wait); python3 -c "
from PIL import Image
F=Image.new('RGB',(2100,1800))
for i,m in enumerate('abc'): F.paste(Image.open(f'/tmp/s4{m}.jpg'),(0,600*i))
F.save('/tmp/v.jpg')"
