#!/bin/bash
# v.sh PREFIX : reads js snippets separated by lines of --- ; one picture each, then a sheet
i=0; buf=""; F=""; fin(){ i=$((i+1)); curl -s "localhost:5302/eval?out=$P$i" -d "$buf"; F="$F /tmp/lab/out/c_art/w/$P$i.png"; buf=""; }; P=$1
while IFS= read -r l; do if [ "$l" = "---" ]; then fin; else buf="$buf
$l"; fi; done; fin
python3 -c "
import sys;from PIL import Image
f=sys.argv[2:];n=len(f);w,h=390,844;c=min(n,5);s=Image.new('RGB',(w*c,h*((n+c-1)//c)))
for i,p in enumerate(f): s.paste(Image.open(p).convert('RGB').resize((w,h),1),((i%c)*w,(i//c)*h))
s.save(sys.argv[1],quality=90)" /tmp/lab/out/c_art/w/$P.jpg $F
