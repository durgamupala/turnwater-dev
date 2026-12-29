# views.sh : every view of her head, at rest, laughing, talking -> /tmp/V_rest.jpg V_laugh.jpg V_talk.jpg
cd "$(dirname "$(readlink -f "$0")")"; A="look:.9:0:.42:1.2 look:.9:-45:.42:1.2 look:.9:-90:.42:1.2 look:.9:-135:.42:1.2"; B="look:.9:180:.42:1.2 look:.9:135:.42:1.2 look:.9:90:.42:1.2 look:.9:45:.42:1.2"; export AIM=.06
one(){ FEEL=$2 bash look.sh v$1a 800 900 $A >/dev/null & FEEL=$2 bash look.sh v$1b 800 900 $B >/dev/null; wait; /tmp/mpv/bin/python /tmp/st.py /tmp/V_$1.jpg v$1a v$1b; }
one rest "" & one laugh joy & wait; one talk talk,.8
