# shapes.sh 'shape=k+..:turn:height:fov' ... -> /tmp/shapes.jpg
cd /home/user/gm; FILE=${FILE:-/tmp/maia.glb} node lab/woman/maiafig.cjs lab/woman/checks/shapes.js "$@" 2>&1 | grep '^\["data\|^\[' | tail -1 > /tmp/shapes.json; /tmp/bpyv/bin/python -c "
import json,base64,cv2,numpy as np
a=json.load(open('/tmp/shapes.json')); cv2.imwrite('/tmp/shapes.jpg',np.hstack([cv2.imdecode(np.frombuffer(base64.b64decode(x.split(',')[1]),'u1'),1) for x in a]))"
