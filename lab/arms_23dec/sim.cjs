// Model of the wider loops (one session, first week, back after a week), using the rules the code has today:
// dawn kind by date (worldsave.ts dawnKind), streak breaks after a missed day, one site built per night from what you caught,
// town help in battle (battery / armoured train / biplanes), round list in firefight.ts. Win chances come from the bot runs.
const hash = (s) => { let h = 2166136261; for (let i = 0; i < s.length; i++) h = Math.imul(h ^ s.charCodeAt(i), 16777619); return h >>> 0; };
const key = (d) => `${d.getFullYear()}-${d.getMonth() + 1}-${d.getDate()}`, kind = (k) => 1 + (hash(k) % 3); const kindFor = (d, date, seen) => { if (!FIX) return d === 0 ? 0 : kind(key(date)); if (d === 0) return 0; if (d === 6) return 8; const fresh = [1, 2, 3, 4, 5, 6, 7].filter((x) => !seen.has(x)); return fresh.length ? fresh[0] : 1 + (hash(key(date)) % 7); };
const FIX = process.argv[3] === 'fixed';
const KIND = FIX ? ['FIRST LIGHT', 'RIDERS', 'TWO GUNS', 'THE HILL', 'ARMOURED TRAIN', 'BIPLANES', 'SIEGE', 'NIGHT RAID', 'BOSS'] : ['FIRST LIGHT', 'RIDERS', 'TWO GUNS', 'THE HILL'];
const SITES = ['battery', 'armoured', 'jets2', 'foundry', 'barracks', 'mast', 'watch']; // what the town can build; first three fight beside you
const WIN = JSON.parse(process.argv[2] || '{"0.15":0.25,"0.4":0.5,"0.6":0.75,"0.9":0.97}');
const pwin = (sk, help) => { const ks = Object.keys(WIN).map(Number).sort((a, b) => a - b); let p = WIN[ks[0]]; for (let i = 0; i < ks.length; i++) if (sk >= ks[i]) { const a = ks[i], b = ks[i + 1]; p = b === undefined ? WIN[a] : WIN[a] + (WIN[b] - WIN[a]) * (sk - a) / (b - a); } return Math.min(0.99, p + help * 0.06); };
let s = 7; const R = () => { s = (s * 16807) % 2147483647; return (s - 1) / 2147483646; };
const TYPES = {
  newcomer: { sk: 0.3, grow: 0.02, cap: 0.75, plays: (d) => true },
  expert: { sk: 0.9, grow: 0, cap: 0.9, plays: (d) => true },
  losesOften: { sk: 0.12, grow: 0.008, cap: 0.4, plays: (d) => true },
  weekends: { sk: 0.4, grow: 0.02, cap: 0.75, plays: (d) => [5, 6].includes(new Date(2026, 11, 24 + d).getDay()) || d === 0 },
  backAfterWeek: { sk: 0.4, grow: 0.02, cap: 0.75, plays: (d) => d < 3 || d >= 10 },
};
const out = {};
for (const [name, T] of Object.entries(TYPES)) { const rows = []; let runs = 200, agg = { nothingNew: 0, lostRun3: 0, backWinIn2: 0, backTries: 0, battles: 0, wins: 0, streakMax: 0 };
  for (let r = 0; r < runs; r++) { let sk = T.sk, built = [], seenK = new Set(), streak = 0, lastDay = -9, heldDay = -9, heldDays = [], loseRun = 0, round = 1, backDone = false, maxStreak = 0;
    for (let d = 0; d < 14; d++) { if (!T.plays(d)) continue; const date = new Date(2026, 11, 24 + d), k = kindFor(d, date, seenK); const news = [];
      if (!seenK.has(k)) { seenK.add(k); news.push('new enemy: ' + KIND[k]); }
      if (heldDay !== d - 1) streak = 0; const help = built.filter((x) => ['battery', 'armoured', 'jets2'].includes(x)).length;
      // session: today's dawn, then skirmishes until two losses or three battles
      let won = 0, lost = 0, first = true, tries = 0;
      while (won + lost < 3 && lost < 2) { const ok = R() < pwin(sk, (FIX ? help * 0.2 + (loseRun >= 2 ? 6 : 0) : help) + (first ? 0.8 : 0) - (FIX && k === 8 ? 1.5 : 0)); tries++; agg.battles++; if (ok) { won++; agg.wins++; loseRun = 0; } else { lost++; loseRun++; if (loseRun >= 3) agg.lostRun3++; } sk = Math.min(T.cap, sk + T.grow); if (first && ok) { streak++; heldDay = d; heldDays.push(d); maxStreak = Math.max(maxStreak, streak); } if (name === 'backAfterWeek' && d === 10 && !backDone) { if (ok && tries <= 2) { agg.backWinIn2++; backDone = true; } } first = false; }
      if (name === 'backAfterWeek' && d === 10) agg.backTries++;
      if (won) { const next = SITES.find((x) => !built.includes(x)) ?? (FIX ? 'invention ' + (built.length + 1) : undefined); if (next) { built.push(next); news.push('town builds ' + next); } else news.push('(nothing left to build)'); round++; }
      if (!news.filter((x) => !x.startsWith('(')).length) agg.nothingNew++;
      if (r === 0) rows.push(`day ${d + 1} ${KIND[k].padEnd(11)} won ${won} lost ${lost} streak ${streak} | ${news.join(', ') || 'NOTHING NEW'}`);
      lastDay = d; }
    agg.streakMax += maxStreak; agg.week = (agg.week || 0) + (heldDays.filter((x) => x < 7).length >= 4 ? 1 : 0); }
  out[name] = { winRate: +(agg.wins / agg.battles).toFixed(2), daysNothingNewPerPlayer: +(agg.nothingNew / runs).toFixed(1), threeLossesInARow: +(agg.lostRun3 / runs).toFixed(1), avgBestStreak: +(agg.streakMax / runs).toFixed(1), weeklyGoal4of7: +(agg.week / runs).toFixed(2), ...(name === 'backAfterWeek' ? { backWinsWithin2Tries: +(agg.backWinIn2 / agg.backTries).toFixed(2) } : {}) };
  console.log(`\n== ${name}`, JSON.stringify(out[name])); for (const x of rows) console.log('  ' + x);
}
console.log('\ndawn kinds next 14 days:', Array.from({ length: 14 }, (_, d) => KIND[kind(key(new Date(2026, 11, 24 + d)))]).join(', '));
