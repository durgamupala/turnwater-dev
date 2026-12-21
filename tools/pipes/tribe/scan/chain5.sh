# chain5.sh NAME WD [CAPRGB]: dress -> smooth -> merge scan hair (a2) -> nape cap colour -> curl/tone -> far idle+walk + eight; zoom sheet
N=$1; W=$2; CAP=${3:-0.16,0.15,0.14}; R=/home/user/el; cd $R
[ -s e/${N}_s.glb ] || XENV="${XENV:-DRESS_SHOE_RGB=72,58,44 DRESS_SHOE_OVER_MM=3 DRESS_BELT_GAP_MM=6 DRESS_BELT_HMAX_MM=36}" LEGG=hide_leggings_bl WD=$W KNEE=0.65 SEASE=3.0 UNDER= ./dress.sh ${N}_d | grep DRESS_DONE
[ -s e/${N}_s.glb ] || COAT_GLOBAL_SMOOTH=6 ./blw coatsmooth.py -- e/${N}_d.glb e/${N}_s.glb 2>&1 | grep SMOOTH
[ -s e/${N}_m.glb ] || for i in 1 2 3 4 5; do ./blw merge_hair.py -- e/${N}_s.glb ${SHELL:-hairp3/elder_fig_scanhair_a2.glb} - e/${N}_m.glb > r/${N}_merge.log 2>&1; grep -q MERGE_DONE r/${N}_merge.log && break; done
./blw capcol.py -- e/${N}_m.glb e/${N}_c.glb $CAP > r/${N}_cap.log 2>&1
HAND_TONE=0.86,0.74,0.66 ./blw curl.py -- e/${N}_c.glb e/$N.glb X 30,22,12 12 2>&1 | grep CURL
rm -f e/${N}_d.glb e/${N}_c.glb
export MOTION=/home/user/turnwater-dev/tools/pipes/tribe/motion/mocap_fit.glb NOFINGERS=1; T=/home/user/turnwater-dev/tools/pipes/tribe
./blw $T/far.py -- e/$N.glb r/${N}_far.jpg Idle_Talk 0.3 > /dev/null 2>&1
./blw $T/far.py -- e/$N.glb r/${N}_farW.jpg Walk_Loop 0.3 > /dev/null 2>&1
./blw $T/eight.py -- e/$N.glb r/${N}_8.jpg Idle_Talk 0.3 > /dev/null 2>&1
rm -rf r/*.parts
python3 -c "
from PIL import Image
a=Image.open('r/${N}_farW.jpg').crop((880,80,1320,200)); c=Image.open('r/${N}_far.jpg').crop((880,80,1320,200)); f=Image.open('r/${N}_8.jpg').crop((0,576,2880,1296)).resize((1320,330))
s=Image.new('RGB',(1320,1050)); s.paste(a.resize((1320,360)),(0,0)); s.paste(c.resize((1320,360)),(0,360)); s.paste(f,(0,720)); s.save('r/${N}_nape.jpg')"
ls r/${N}_*
