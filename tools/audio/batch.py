import json,time,sys
from cs import search
qs=sys.argv[2:]
res={}
for q in qs:
    try: res[q]=search(q,50)
    except Exception as e: res[q]=str(e)
    time.sleep(1.5)
json.dump(res,open(sys.argv[1],'w'),indent=1)
