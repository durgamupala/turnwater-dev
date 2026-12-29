cd /tmp/rosa; R=/home/user/help/rosa; ln -sfn /home/user/adam/node/node_modules kit/node_modules; export PATH=/tmp/rosa/v/bin:$PATH KIT=/tmp/rosa/kit SRC=/tmp/rosa
[ "$1" = fig ] || v/bin/python -W ignore build.py; node /home/user/adam/node/rosa_glb.mjs /tmp/rosa /tmp/rosa/rosa.glb
OUT=$R/game/public/inch/town node $R/lab/inch_town/figure.cjs rosa; BIG=1 OUT=/tmp/rosa/out node $R/lab/inch_town/figure.cjs rosab
node /home/user/adam/node/rosa_fine.mjs /tmp/rosa $R/game/public/foot/rosa.glb
