cd /home/user/w/town; while pgrep -f "town/airbake.py" >/dev/null; do sleep 2; done; nice python3 ../../turnwater-dev/tools/inch/town/moon.py moon > moon.log 2>&1
