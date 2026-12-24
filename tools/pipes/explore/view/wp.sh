cd /tmp/w5; . ./env.sh; export OIDN=/tmp/w5/oi/x/pyoidn/oidn/lib/libOpenImageDenoise.so.2.5.1; H=/home/user/turnwater-dev/tools/pipes/explore
TP=1024 TN=1024 TC=3072 Q=150 QN=130 bash $H/pack.sh ltf3 ph2d workshop /tmp/w5/pk2 /tmp/w5/out2 > p2.txt 2>&1; tail -1 p2.txt
rm -rf ws1; Q='n=workshop&d=out2/' DPR=2 timeout 290 node view/shoot.mjs ws_cams3.json ws1 780 585 '{"in":5,"out":1.25}' | grep -v "GPU\|PCF"; cd ws1; montage *.jpg -tile 5x -geometry 500x+3+3 ../ws1m.jpg
