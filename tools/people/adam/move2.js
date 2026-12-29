const { Apron } = await import('/src/inch/people/apron.ts'); const cut = await (await fetch('/foot/adam_apron.json')).json(); const A = new Apron(h.body.o, h.bones, cut); A.floor = 0; each.push((dt) => A.step(dt)); run(.4); const V = (x,y,z) => new T.Vector3(x,y,z);
shot(0, 4.2); shot(45, 4.2); shot(180, 4.2); const B = h.bones; shot(20, 2.2, V(0,1.25,0)); shot(100, 2.2, V(0,1.25,0));
h.go([[0, 4]]); run(1.0); shot(90, 4.2); run(.15); shot(135, 4.2); h.halt(); run(1.2);
h.move('talk'); run(2.2); shot(20, 2.6, V(h.pos.x,1.15,h.pos.z)); run(1.5); shot(20, 2.6, V(h.pos.x,1.15,h.pos.z)); run(1.5); shot(-50, 2.6, V(h.pos.x,1.15,h.pos.z)); run(2); shot(160, 2.6, V(h.pos.x,1.15,h.pos.z));
h.move('kneel'); run(2.4); shot(30, 3, V(h.pos.x,.6,h.pos.z)); shot(90, 3, V(h.pos.x,.6,h.pos.z)); shot(200, 3, V(h.pos.x,.6,h.pos.z));shot(-60, 3, V(h.pos.x,.6,h.pos.z));
