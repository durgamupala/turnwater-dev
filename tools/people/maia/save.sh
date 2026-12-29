# save.sh "message": scripts to the branch, working files to the project files
set -e; cd /home/user/gm; D=tools/people/maia; mkdir -p $D/people $D/rc $D/node; cd /home/user/maia
cp *.py *.sh /home/user/gm/$D/; cp rc/*.py /home/user/gm/$D/rc/; cp build_maia.py plait.py child.py ex.py measure.py rig.py step0.py dress.py weave.py marks.py go.sh look.sh try.sh save.sh /home/user/gm/$D/; for f in mhead_fit.py mhead_tex.py boot_maia.py; do [ -f $f ] && cp $f /home/user/gm/$D/; done; cp people/maia.py /home/user/gm/$D/people/; cp rc/glb.py /home/user/gm/$D/rc/; cp node/build.mjs /home/user/gm/$D/node/; mkdir -p /home/user/gm/$D/bends; cp /home/user/bm/*.py /home/user/gm/$D/bends/ 2>/dev/null || true
cd /home/user/gm; git add -A $D game/src/foot/{skirt.ts,maia.ts,maia_net.json,woman.ts} lab/woman/maia.cjs lab/woman/maiafig.cjs lab/woman/checks/skirt.js lab/woman/checks/skirtwhen.js; git commit -q -m "$1

Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_018GYdxTSJi6LADSiHvYVFPD" || true; git push -q -u origin HEAD:refs/heads/claude/project-thread-7bqdz4; git log --oneline | head -1
W=/mnt/project-files/turnwater/people_kit/maia/work; mkdir -p $W; tar -czf /tmp/mw.tgz -C /home/user/maia ex_maia.npz dress.npz cloth lmk -C /tmp mhrm/suit2.npz mhrm/help.npz mhrm/shapes.npz; cp /tmp/mw.tgz $W/maia_inputs.tgz; cp /tmp/maia.glb $W/maia_now.glb; ls -la $W
