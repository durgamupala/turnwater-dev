#!/bin/bash
# project every landed portrait onto its fig_shell body -> /tmp/tr/F/<id>_face_bl.glb (skips done)
mkdir -p /tmp/tr/F; cd /tmp/tr/F
for grp in A B; do
  ids=$( [ $grp = A ] && echo "t_elder t_man1 t_man2 t_man3 t_man4 t_man5 t_man6 t_woman1 t_woman2" || echo "t_woman3 t_woman4 t_woman5 t_woman6 t_teen1 t_teen2 t_child1 t_child2 t_child3")
  for id in $ids; do
    [ -s ${id}_face_bl.glb ] && continue
    gh api -H "Accept: application/vnd.github.raw" "repos/durgamupala/agole/contents/pipes/trh7/results/tribe${grp}_heads/people/$id/headimg_0.png?ref=claude/project-thread-hukg42" > ${id}_portrait.png 2>/dev/null
    python3 -c "from PIL import Image;import sys;Image.open(sys.argv[1]).verify()" ${id}_portrait.png 2>/dev/null || { rm -f ${id}_portrait.png; continue; }
    /tmp/blw /home/user/turnwater-dev/tools/pipes/tribe/project_face.py -- /mnt/project-files/turnwater/tribe/hair/${id}_fig_shell.glb ${id}_portrait.png ${id}_face_bl.glb ${id}_face.json 2>&1 | grep -E "^PROJECT" | cut -c1-120 | sed "s/^/$id /"
  done
done
