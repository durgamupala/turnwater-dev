const { Apron } = await import('/src/inch/people/apron.ts'); const cut = await (await fetch('/foot/adam_apron.json')).json(); const A = new Apron(h.body.o, h.bones, cut); A.floor = 0; each.push((dt) => A.step(dt)); run(.6); const V = (x,y,z) => new T.Vector3(x,y,z);
shot(0,4.3,V(0,.9,0)); shot(45,4.3,V(0,.9,0)); shot(90,4.3,V(0,.9,0)); shot(180,4.3,V(0,.9,0)); shot(-90,4.3,V(0,.9,0));
h.go([[0,4]]); run(1.0); shot(70,4.3,V(h.pos.x,.9,h.pos.z)); run(.25); shot(120,4.3,V(h.pos.x,.9,h.pos.z)); run(.25); shot(20,4.3,V(h.pos.x,.9,h.pos.z)); h.halt(); run(1.2);
h.move('talk'); run(2.2); shot(20,2.7,V(h.pos.x,1.2,h.pos.z)); run(1.5); shot(-40,2.7,V(h.pos.x,1.2,h.pos.z));
