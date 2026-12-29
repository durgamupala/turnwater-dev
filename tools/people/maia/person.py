# person.py : the settings of the person being built (people/NAME.py, chosen with PERSON=NAME). A setting can be tried out from the command line: IRIS=2 bash bare.sh
import os,sys,importlib.util
NAME=os.environ.get('PERSON','woman'); _p=os.path.join(os.path.dirname(os.path.abspath(__file__)),'people',NAME+'.py'); _s=importlib.util.spec_from_file_location('person_'+NAME,_p); _m=importlib.util.module_from_spec(_s); _s.loader.exec_module(_m)
for _k,_v in vars(_m).items():
    if _k.isupper() or _k.replace('_','').isupper():
        if _k in os.environ and isinstance(_v,(int,float)): _v=type(_v)(float(os.environ[_k]))
        globals()[_k]=_v
