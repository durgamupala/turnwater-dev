import sys; sys.path.insert(0,'/tmp/w10'); sys.path.insert(0,'/tmp/w11')
from pg import *; print(js(open('/tmp/w11/page.js').read())); 
if len(sys.argv)>2: js('__K.value='+sys.argv[2])
