cd /tmp/w5; . ./env.sh; export OIDN=/tmp/w5/oi/x/pyoidn/oidn/lib/libOpenImageDenoise.so.2.5.1; H=/home/user/turnwater-dev/tools/pipes/explore
TP=960 Q=130 QN=100 bash $H/pack.sh ltfb ph1b bakery /tmp/w5/pk /tmp/w5/out > p1.txt 2>&1; tail -1 p1.txt
(cd view; /tmp/ds/game/node_modules/.bin/rolldown -c rd.config.mjs >/dev/null 2>&1)
rm -rf bk2; mkdir -p bk2; for c in cz.json cc.json $H/bakery_cams.json; do DPR=2 timeout 280 node view/shoot.mjs $c bk2 780 585 '{"in":5,"out":1.25}' >/dev/null & done; wait; cd bk2; montage bake.jpg bake2.jpg room.jpg shop.jpg shop2.jpg stairs.jpg loft2.jpg bedc.jpg street.jpg -tile 3x -geometry 780x+4+4 ../a.jpg
