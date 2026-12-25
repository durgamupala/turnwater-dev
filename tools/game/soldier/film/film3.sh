# film3.sh a|b|c : one man from his blend to the game's files
set -e; cd /home/user/sol; m=$1; mkdir -p out_$m
[ "$2" = bake ] || v/bin/python k3/sdress.py s1$m.blend s2$m.blend > out_$m/dress.log 2>&1
v/bin/python k3/sbake.py ${B:-s2}$m.blend out_$m 2048 $m > out_$m/bake.log 2>&1
G=/home/user/turnwater-dev; python3 $G/tools/game/soldier/film/fitfilm.py $G/game/public/next/army.bin out_$m $G/game/public/next/film_$m.bin | tail -4
v/bin/python -c "
from PIL import Image
Image.open('out_$m/film.png').resize((1024,1024),Image.LANCZOS).save('$G/game/public/next/film_$m.webp',quality=86,exact=True,alpha_quality=80)
Image.open('out_$m/film_n.png').resize((1024,1024),Image.LANCZOS).save('$G/game/public/next/film_${m}_n.webp',quality=82)"
ls -la $G/game/public/next/film_$m*
