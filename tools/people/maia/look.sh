# look.sh NAME W H SHOT... : one still for each 'move:second:turn:distance:height', side by side (one page for all of them)
n=$1; W=$2; H=$3; shift 3; rm -rf /tmp/L_$n; cd /home/user/gm; a=(); for s in "$@"; do IFS=: read m t g d y <<<"$s"; a+=("$m:$t:$(python3 -c "print($t+1)"):$g:$g:$d:$y"); done
FILE=${FILE:-/tmp/maia.glb} node lab/woman/maia.cjs /tmp/L_$n $W $H 1 0/1 "${a[@]}" 2>&1 | grep -v "GL Driver\|GPU stall" | cut -c1-300 | tail -6; /tmp/bpyv/bin/python - $n <<'P'
import cv2,sys,glob; a=[cv2.imread(f) for f in sorted(glob.glob(f'/tmp/L_{sys.argv[1]}/*.jpg'))]; cv2.imwrite(f'/tmp/L_{sys.argv[1]}.jpg',cv2.hconcat(a),[1,92]); print(len(a))
P
