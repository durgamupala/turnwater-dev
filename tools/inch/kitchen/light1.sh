# light1.sh BAKEDIR hour ws wl PX : light picture into the game
P=/home/user/turnwater-dev/tools/inch/kitchen; G=/home/user/turnwater-dev/game/public/inch/kitchen; cd /home/user/w
python3 $P/lightpic.py $1 $2 $G/light_$2.png $3 $4 && LD_LIBRARY_PATH=ktx/lib ktx/bin/ktx create --format R8G8B8A8_UNORM --assign-tf linear --encode uastc --uastc-quality 2 --zstd 18 $G/light_$2.png $G/light_$2.ktx2 && rm $G/light_$2.png
python3 $P/amb.py u.blend $1 $2 $3 $4 $G 2>&1 | grep mean
