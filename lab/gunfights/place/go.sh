n=$1; shift; cd /home/user/bk; v/bin/python st.py o=$n "$@" > /tmp/st_$n.log 2>&1 || tail -5 /tmp/st_$n.log; grep -i "error" /tmp/st_$n.log; v/bin/python view.py $n $V
