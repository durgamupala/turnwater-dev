# snap.sh PORT OUT SHOTS [w h n] 
curl -s -G "http://127.0.0.1:$1/" --data-urlencode "out=$2" --data-urlencode "s=$3" -d "w=${4:-400}" -d "h=${5:-600}" ${6:+-d n=$6}; echo
