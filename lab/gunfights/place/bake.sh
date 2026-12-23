# bake.sh name final|test extra...  : one place, with and without its sun, packed for the game
cd /home/user/bk; n=$1; q=$2; shift 2; if [ $q = final ]; then S="h=2048 spp=48"; else S="h=1024 spp=40"; fi
v/bin/python st.py o=$n fov=42 asp=.55 $S sky=1 "$@" > /tmp/st_$n.log 2>&1 || tail -5 /tmp/st_$n.log; v/bin/python pack.py $n /home/user/turnwater-dev/game/public/next/plate $n
