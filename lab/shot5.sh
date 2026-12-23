#!/bin/bash
# shot5.sh NAME FLAGS t0 step : five full pictures and a strip
curl -s "localhost:5302/reset?t=$3&flags=$2&out=${1}1" -d "cine.dpr=2;cine.fit();return 1";for i in 2 3 4 5; do curl -s "localhost:5302/eval?out=${1}$i" -d "go($4);return s.bodies.slice(0,2).map(b=>b.how)"; done
python3 -c "
from PIL import Image
s=Image.new('RGB',(5*390,844))
for i in range(5): s.paste(Image.open(f'/tmp/lab/out/c_art/w/$1{i+1}.png').convert('RGB').resize((390,844),1),(i*390,0))
s.save('/tmp/lab/out/c_art/w/$1.jpg',quality=90)"
