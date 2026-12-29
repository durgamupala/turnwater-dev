cd /home/user/turnwater-dev/game && npx vite build --config /tmp/vite.inch2.mjs 2>&1 | grep -i "built\|error"; ls /tmp/inch_dist2/inch.html
[ -f /tmp/srv2.pid ] && kill -0 $(cat /tmp/srv2.pid) 2>/dev/null || { (cd /tmp/inch_dist2; exec python3 -c "
import http.server,os
class H(http.server.SimpleHTTPRequestHandler):
    def __init__(s,*a,**k): super().__init__(*a,directory='/tmp/inch_dist2',**k)
    def log_message(s,*a): pass
http.server.ThreadingHTTPServer(('127.0.0.1',5231),H).serve_forever()") >/dev/null 2>&1 & echo $! > /tmp/srv2.pid; }
