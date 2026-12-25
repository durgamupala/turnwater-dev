# go.sh OUT mood "cams" [flags]
cd /tmp/w5/hs; rm -rf $1; IFS=';' read -ra C <<< "$3"; n=${#C[@]}; h=$(( (n+1)/2 )); a=$(IFS=';'; echo "${C[*]:0:h}"); b=$(IFS=';'; echo "${C[*]:h}")
for x in "$a" "$b"; do [ -n "$x" ] && timeout 115 node st.cjs $1 "${4:-&deep&deep2}" $2 "$x" 2>&1 | cut -c1-200 & done; wait; cd ..; python3 sh2.py hs/$1.jpg ${COL:-4} 480 $(for c in "${C[@]}"; do echo hs/$1/${c%%:*}.jpg; done)
