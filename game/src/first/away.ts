import type * as THREE from 'three';
/* Things of a place that a mission doesn't want are taken out of the picture altogether and put back where they were. (Unseen in few.ts only hides; lite.ts decides anew for every picture which weight of a thing is drawn and shows it again.) */
export class Away { private was: { o: THREE.Object3D; to: THREE.Object3D }[] = [];
  constructor(private root: THREE.Object3D, private gone: RegExp) {}
  on() { const walk = (o: THREE.Object3D) => { for (const c of [...o.children]) if (c.name && this.gone.test(c.name)) { this.was.push({ o: c, to: o }); o.remove(c); } else walk(c); }; walk(this.root); }
  off() { for (const q of this.was) if (!q.o.parent) q.to.add(q.o); this.was = []; }
  names() { return this.was.map((q) => q.o.name); } }
