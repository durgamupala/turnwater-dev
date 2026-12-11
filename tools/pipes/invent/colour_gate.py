# moved to qa/colour_gate.py (shared gate for every pipeline, owner 11 Dec: "good check for all like this")
import os, runpy, sys
sys.argv[0] = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'qa', 'colour_gate.py')
runpy.run_path(sys.argv[0], run_name='__main__')
