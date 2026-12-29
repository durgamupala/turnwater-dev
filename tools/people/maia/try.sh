# try.sh NAME MAC TX
cd /home/user/maia; MAC="$2" TX="$3" /tmp/bpyv/bin/python child.py /tmp/c$1.blend > /tmp/c$1.log 2>&1; /tmp/bpyv/bin/python ex.py /tmp/c$1.blend /tmp/c$1.npz >> /tmp/c$1.log 2>&1; /tmp/bpyv/bin/python measure.py /tmp/c$1.npz > /tmp/c$1.txt 2>&1
