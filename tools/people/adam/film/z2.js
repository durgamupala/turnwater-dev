run(.6); const V=(x,y,z)=>new T.Vector3(x,y,z); const P=(n)=>h.bones[n].getWorldPosition(V(0,0,0));
shot(-90,.4,P('hand_r')); shot(0,.4,P('hand_r')); shot(90,.4,P('hand_l')); shot(180,.4,P('hand_l')); h.move('talk'); run(3.7); shot(-30,.45,P('hand_r')); shot(60,.45,P('hand_r')); shot(150,.45,P('hand_r')); shot(-120,.45,P('hand_r'));
