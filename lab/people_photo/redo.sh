(VOX=.0016 bv/bin/python bakedown.py cap.npz cp_lo.npz 1800 512 >l4 2>&1; grep -E "one skin|isl|rror" l4|grep -v k_=; bv/bin/python spots.py cap.npz cp_lo.npz|cut -c1-120;bv/bin/python dye.py cp_lo.npz .8 74 68 61)&
(VOX=.0015 EX=.006 bv/bin/python bakedown.py head.npz head_lo.npz 10000 2048 >l5 2>&1;grep -E "one skin|isl|rror" l5|grep -v k_=;bv/bin/python spots.py head.npz head_lo.npz .5|cut -c1-120; bv/bin/python faceproj.py head_lo.npz pics/head_front.png head_p.npz 2>&1 | tail -1; bv/bin/python headback.py head_p.npz head_q.npz)&
(VOX=.0016 bv/bin/python bakedown.py scarf.npz sc_lo.npz 2500 512 >l3 2>&1; bv/bin/python spots.py scarf.npz sc_lo.npz|cut -c1-120)&
wait 2>/dev/null; bv/bin/python pack.py hc.glb 1024 head_q.npz cp_lo.npz sc_lo.npz coat_lo.npz
AT=0,1.7,.05,.42 bv/bin/python look.py t_c.jpg hc.glb 0,60,180,240 1 2>&1 | tail -1
