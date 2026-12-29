const { Apron } = await import('/src/inch/people/apron.ts'); const cut = await (await fetch('/foot/adam_apron.json')).json(); const A = new Apron(h.body.o, h.bones, cut); A.floor = 0; each.push((dt) => A.step(dt)); run(.6); const V = (y,z=0) => new T.Vector3(h.pos.x,y,h.pos.z+z);
h.move('kneel'); run(2.6); shot(30,3.4,V(.65)); shot(100,3.4,V(.65)); shot(-60,3.4,V(.65)); h.move('stand'); run(3);
h.move('sit'); run(3.2); shot(30,3.4,V(.7)); shot(95,3.4,V(.7)); shot(-150,3.4,V(.7)); h.move('stand'); run(3);
h.move('laugh'); run(2.5); shot(15,2.2,V(1.35)); run(1.5); shot(-50,2.2,V(1.35)); h.move('point'); run(2.2); shot(35,3.6,V(.9)); h.move('throw',{once:true}); run(.55); shot(60,3.8,V(.95)); run(.3); shot(20,3.8,V(.95)); run(1.6); h.move('cut'); run(3); shot(20,3,V(1.1));
