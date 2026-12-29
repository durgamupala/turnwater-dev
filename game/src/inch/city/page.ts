// the city as a page of its own, for tests: ?night ?day=18 &seed= &manual
import { hill } from './mount.ts';
const q = new URLSearchParams(location.search); document.head.append(Object.assign(document.createElement('style'), { textContent: 'html,body{margin:0;height:100%;overflow:hidden;overscroll-behavior:none;touch-action:none}' }));
const b = hill(document.body, { manual: q.has('manual'), seed: q.has('seed') ? +q.get('seed')! : undefined, day: q.has('day') ? +q.get('day')! : undefined }); if (q.has('night')) b.try();
(window as any).__city = Object.assign(b, { ready: true });
