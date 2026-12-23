/* every part of the battle kit in one of its states: kit.html?s=play | now | warn | end | lost */
import { battleKit, GLYPH } from '../ui/battlekit';
const s = new URLSearchParams(location.search).get('s') ?? 'play', k = battleKit(document.body);
k.lines(104, 120, s === 'play' ? 131 : 78, 150, 45); k.clock(s === 'warn' ? 8 : 41); k.goal('Break their line: get it to <b>45</b>'); k.icon(GLYPH.pause, 'Pause', () => undefined);
const w = [k.weapon({ art: 'ui/kit/rifle.webp', name: 'RIFLES', note: 'hit their line', zoom: 104 }), k.weapon({ art: 'ui/kit/mg.webp', name: 'MACHINE GUN', note: 'mow down crowds', zoom: 90 }), k.weapon({ art: 'ui/kit/gun.webp', name: 'CANNON', note: s === 'play' ? 'after 2 shots' : 'smash their gun', zoom: 88 })];
w[0].set(1); w[1].set(0.45, 3.3); if (s === 'play') { w[2].lock(true); w[0].hint(true); } else w[2].set(1);
if (s === 'play') k.ring().show(250, 420, 0.4, false, 'TAP WHEN THE RINGS MEET');
if (s === 'now') { k.ring().show(250, 420, 0.96, true, 'TAP NOW'); }
if (s === 'warn') { k.warn('rider').show(66, 420, 'RIDERS: SHOOT', -90, 0.6); k.warn('shell').show(270, 380, 'SHELL: TAP IT', null, 0.35); k.say('12 DOWN', 'Machine gun', 'gold', 99); }
if (s === 'end') { k.live(false); k.end({ won: true, title: 'VICTORY', sub: 'Their line broke with 9 seconds left', starNote: 'Third star: keep 90 men standing', stars: 2, prize: { art: 'ui/kit/gun.webp', over: 'CAPTURED', name: 'THEIR CANNON', note: 'It fires beside yours next battle' }, rows: [['Enemies down', '109', 'skull'], ['Volleys sent back', '6', 'back'], ['Your men standing', '88 of 120', 'man']], next: 'NEXT BATTLE', other: 'BACK TO TOWN', onNext: () => undefined }); }
if (s === 'lost') { k.live(false); k.end({ won: false, title: 'THEY HELD', sub: 'Their line stood at 61. You needed 45.', stars: 0, prize: { art: 'ui/kit/guns4.webp', over: 'HELP IS COMING', name: 'TOWN GUNS', note: 'Four guns fire for you next battle' }, rows: [['Enemies down', '89', 'skull'], ['Volleys sent back', '3', 'back'], ['Your men standing', '41 of 120', 'man']], next: 'TRY AGAIN', other: 'BACK TO TOWN', onNext: () => undefined }); }
Object.assign(window, { __ready: 1 });
