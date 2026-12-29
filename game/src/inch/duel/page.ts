// the battles as a page of their own, for tests: ?battle=B2 &seed= &manual
import { battles } from './mount.ts';
const q = new URLSearchParams(location.search); document.head.append(Object.assign(document.createElement('style'), { textContent: 'html,body{margin:0;height:100%;overflow:hidden;overscroll-behavior:none;touch-action:none}' }));
const b = battles(document.body, { manual: q.has('manual'), nowait: q.has('nowait'), seed: q.has('seed') ? +q.get('seed')! : undefined }); if (q.get('battle')) b.begin(q.get('battle')!);
(window as any).__duel = Object.defineProperties({ ready: true, robot(s: string) { b.robot = s ? { react: 0.42, miss: 0.22, plan: 0.55, think: 0.6 } : null; } }, Object.fromEntries(['step', 'begin', 'practice', 'press', 'drag', 'lift', 'look', 'm', 'state', 'lesson', 'guide', 'aim', 'mark'].map((k) => [k, { get: () => (b as any)[k] }])));
