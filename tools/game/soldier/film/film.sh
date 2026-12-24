set -e; cd /home/user/sol; v/bin/python kit/sdress.py s1.blend s2.blend 2>&1 | grep -E "Error|line " || true
v/bin/python kit/sbake.py s2.blend out 2048 2>&1 | grep -E "Error|line |^[012] " || true
G=/home/user/turnwater-dev; python3 $G/tools/game/soldier/film/fitfilm.py $(find $G/game/public -name army.bin|head -1) out $G/game/public/next/film_a.bin | tail -4
v/bin/python -c "
from PIL import Image
Image.open('out/film.png').resize((1024,1024),Image.LANCZOS).save('$G/game/public/next/film_a.webp',quality=88)"
cp kit/{sbuild,sdress,sbake,mpfbload}.py $G/tools/game/soldier/film/
