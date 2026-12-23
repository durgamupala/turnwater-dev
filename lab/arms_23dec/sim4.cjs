// Wider-loop model v2. node sim2.cjs [today|fixed] [runs]
// Win chances come from the arms-battle bot runs (sloppy .5, new 1.0 on round 1; harder later rounds lower).
const MODE = process.argv[2] || 'fixed', RUNS = +(process.argv[3] || 400), FIX = MODE === 'fixed';
let seed = 11; const R = () => { seed = (seed * 16807) % 2147483647; return (seed - 1) / 2147483646; };
const WIN = [[0.12, 0.2], [0.3, 0.5], [0.5, 0.72], [0.7, 0.88], [0.9, 0.97]];
const base = (sk) => { if (sk <= WIN[0][0]) return WIN[0][1]; for (let i = 1; i < WIN.length; i++) if (sk <= WIN[i][0]) { const [a, pa] = WIN[i - 1], [b, pb] = WIN[i]; return pa + (pb - pa) * (sk - a) / (b - a); } return WIN.at(-1)[1]; };
const clamp = (x) => Math.max(0.03, Math.min(0.99, x));
// content
const KINDS = FIX ? ['FIRST LIGHT', 'RIDERS', 'TWO GUNS', 'THE HILL', 'ARMOURED TRAIN', 'GLIDER SCOUTS', 'SIEGE', 'NIGHT RAID', 'FOG LINE'] : ['FIRST LIGHT', 'RIDERS', 'TWO GUNS', 'THE HILL'];
const SITES = ['battery', 'armoured', 'biplanes', 'foundry', 'barracks', 'mast', 'watch']; const HELP = ['battery', 'armoured', 'biplanes'];
const LEVELS = FIX ? 3 : 1; // fixed: each site can be raised twice more
const PLACES = FIX ? 6 : 1, PER_PLACE = 3; // campaign places, 3 wins each
// reliable invention groups from the forecast, in order; day = first appearance at the chosen world speed; n = items in the group
const INV = [['gliders and balloons', 5, 4], ['wind and water mills', 12, 3], ['sailing boats', 19, 3], ['medicine', 26, 3], ['cells and wire messages', 34, 4], ['cold makers', 43, 2], ['current makers and motor carts', 52, 4], ['voices without wire', 62, 3], ['electric light', 72, 3], ['reckoning machines', 83, 3], ['far-seers', 95, 2]];
// weapon steps: each arrives with the invention group that makes it possible (guns themselves stay authored)
const STEPS = [['spotter balloon: cannon sees past the smoke', 5, 'cannon'], ['breech-loaders from mill-cut parts: rifles reload faster', 12, 'rifles'], ['field medics: wounded men stand up again', 26, 'line'], ['wire to the guns: cannon fires on call', 34, 'cannon'], ['motor-driven machine gun, belt-fed', 52, 'mg'], ['motor carts tow the guns forward', 55, 'cannon'], ['wireless spotters: shells find the thickest stretch', 62, 'cannon'], ['searchlights for night battles', 72, 'mg'], ['gun-laying reckoner: first shell on target', 83, 'cannon'], ['far-seer sights: rifles reach their gun crew', 95, 'rifles']];
const WSTEP = +(process.env.WSTEP ?? 0), WENEMY = +(process.env.WENEMY ?? 0), WSKILL = +(process.env.WSKILL ?? 0), FALLBACK = +(process.env.FALLBACK ?? 0), TOWNHELP = +(process.env.TOWNHELP ?? 0), MEDIC = +(process.env.MEDIC ?? 0);
const invItems = []; if (FIX) for (const [g, d, n] of INV) for (let i = 0; i < n; i++) invItems.push({ g, day: d + i * 3, first: i === 0 });
const TYPES = {
  beginner: { sk: 0.3, grow: 0.012, cap: 0.8, plays: (d) => d === 0 || R() < 0.9 },
  expert: { sk: 0.9, grow: 0, cap: 0.9, plays: (d) => d === 0 || R() < 0.9 },
  repeatedLoser: { sk: 0.1, grow: 0.004, cap: 0.4, plays: (d) => d === 0 || R() < 0.85 },
  weekend: { sk: 0.4, grow: 0.012, cap: 0.8, plays: (d) => d === 0 || [0, 6].includes(new Date(2026, 11, 26 + d).getDay()) }, // day 0 = Sat 26 Dec
  backAfterWeek: { sk: 0.35, grow: 0.012, cap: 0.8, plays: (d) => d < 5 || d >= 12 },
};
const HOLD = +(process.env.HOLD ?? 0), ERAS = +(process.env.ERAS ?? 0), RAIDS = +(process.env.RAIDS ?? 0), GOAL = +(process.env.GOAL ?? 3);
const DAYS = +(process.env.DAYS || 98);
const res = {};
for (const [name, T] of Object.entries(TYPES)) {
  const A = { holds: 0, defeats: 0, s1: { battles: 0, wins: 0, firstWin: 0, news: 0 }, w1: { b: 0, w: 0, empty: 0, playDays: 0, lose3: 0 }, m: [[0, 0], [0, 0], [0, 0]], emptyDays: 0, playDays: 0, lastBig: 0, weeksMet: 0, weeksActive: 0, bestWeekRun: 0, dailyBest: 0, back: { won2: 0, n: 0, news: 0 }, expertHigh: 0, helpGap: [] };
  for (let r = 0; r < RUNS; r++) {
    const bigWeeks = new Set(), playWeeks = new Set(); let nonWin = 0, sk = T.sk, built = {}, seen = new Set(), place = 0, placeWins = 0, loseRun = 0, invSeen = 0, streak = 0, heldYesterday = -9, best = 0, owed = 0, weekWins = 0, weekRun = 0, bestRun = 0, lastPlay = -1, recent = [], lastBig = 0;
    for (let d = 0; d < DAYS; d++) {
      if (d % 7 === 2 && d > 2) { if (weekWins || owed) { A.weeksActive++; if (weekWins >= GOAL) { A.weeksMet++; weekRun++; } else weekRun = 0; bestRun = Math.max(bestRun, weekRun); } weekWins = 0; owed = 0; }
      if (FIX) owed = Math.min(Math.max(3, GOAL), owed + 1); // each day's dawn waits for you until the week ends (up to 3)
      if (!T.plays(d)) continue;
      const away = lastPlay >= 0 ? d - lastPlay - 1 : 0; lastPlay = d;
      const news = []; if (FIX && ERAS && d >= 90) { const e = d - 90; if (e === 0) news.push('BIG new era'); if (e % 2 === 0 && e / 2 < 6) news.push('BIG era enemy ' + e / 2); if (e % 7 === 3 && e / 7 < 6) news.push('BIG era place'); if (e % 10 === 5 && R() < 0.55) news.push('BIG era invention'); else if (e % 4 === 1) news.push('era invention item'); }
      if (FIX && RAIDS && d >= +(process.env.RAID_DAY ?? 28)) { if (R() < RAIDS) news.push('BIG you were raided: revenge'); if (R() < 0.5) news.push('raid a new town'); }
      // big = new enemy, new place, first of an invention group; small = build, item
      // while away: inventions arrive and (fixed) people build by themselves
      while (invSeen < invItems.length && invItems[invSeen].day <= d) { news.push(invItems[invSeen].first ? 'BIG invention ' + invItems[invSeen].g : 'invention item'); invSeen++; }
      const steps = WSTEP ? STEPS.filter((x) => x[1] <= d).length : 0; if (WSTEP) for (const x of STEPS) if (x[1] === d || (x[1] < d && x[1] > d - away - 1)) news.push('BIG weapon step ' + x[0]);
      const medics = MEDIC && d >= 26;
      if (FIX && away >= 3) { const s = SITES.find((x) => (built[x] || 0) < LEVELS); if (s) { built[s] = (built[s] || 0) + 1; news.push('people built ' + s); } }
      const dawns = FIX ? owed : 1; let won = 0, held = 0, lost = 0, n = 0, firstOfDay = true;
      const help = HELP.reduce((a, x) => a + (built[x] || 0), 0);
      while (n < (FIX ? Math.max(3, dawns + 1) : 3) && lost < 2) {
        const isDawn = n < dawns; let kindI;
        if (isDawn) { const fresh = KINDS.findIndex((_, i) => !seen.has(i)); kindI = FIX ? (fresh >= 0 && R() < 0.8 ? fresh : Math.floor(R() * KINDS.length)) : (d === 0 ? 0 : Math.floor(R() * KINDS.length)); if (!seen.has(kindI)) { seen.add(kindI); news.push('BIG enemy ' + KINDS[kindI]); } }
        // difficulty: later places harder; enemy grows with your town in fixed mode; adaptive band from recent results
        let p = firstOfDay && d === 0 ? 0.92 : base(sk);
        if (FIX) { p -= place * 0.03; p += help * 0.05 - help * 0.045; const rw = recent.slice(-8); const rate = rw.length >= 5 ? rw.reduce((a, b) => a + b, 0) / rw.length : 0.7; p -= (rate - 0.7) * 0.5; if (loseRun >= 2 || (process.env.MN && nonWin >= 2)) p += +(process.env.MERCY || 0.25); if (away >= 5 && firstOfDay) p += 0.25; p += steps * (WSTEP * (1 - WSKILL + WSKILL * 2 * sk) - WENEMY); if (TOWNHELP && nonWin >= 1) p += TOWNHELP; }
        else p += help * 0.06;
        const ok = R() < clamp(p); n++; nonWin = ok ? 0 : nonWin + 1; recent.push(ok ? 1 : 0);
        if (ok) { won++; loseRun = 0; if (isDawn && FIX) { owed--; weekWins++; } } else if (FIX && (HOLD || FALLBACK) && R() < Math.min(0.9, (FALLBACK || HOLD) * (1 - sk) + (medics ? 0.1 : 0))) { held++; loseRun = 0; A.holds++; if (isDawn) { owed--; weekWins++; } } else { lost++; loseRun++; A.defeats++; if (d < 7 && loseRun === 3) A.w1.lose3++; }
        if (!FIX && isDawn) { if (ok) { streak = heldYesterday === d - 1 ? streak + 1 : 1; heldYesterday = d; best = Math.max(best, streak); } }
        if (!FIX && ok) weekWins++;
        if (FIX && ok) { placeWins++; if (placeWins >= PER_PLACE && place < PLACES - 1 && d >= (place + 1) * 7) { place++; placeWins = 0; news.push('BIG new place ' + (place + 1)); } }
        if (name === 'expert' && d >= 28 && d < 98) A.expertHigh += ok ? 1 : 0;
        if (d === 0) { A.s1.battles++; A.s1.wins += ok; if (n === 1) A.s1.firstWin += ok; }
        if (d < 7) { A.w1.b++; A.w1.w += ok; A.w1.nd = (A.w1.nd || 0) + (ok || loseRun === 0 ? 1 : 0); }
        const mi = Math.min(5, Math.floor(d / 30)); A.m[mi] ||= [0, 0, 0, 0]; A.m[mi][2] += (!ok && loseRun === 0) ? 1 : 0; if (true) { A.m[mi][0]++; A.m[mi][1] += ok; }
        if (name === 'backAfterWeek' && d >= 12 && away >= 5 && n <= 2 && ok && !won_back(r)) { A.back.won2++; mark_back(r); }
        sk = Math.min(T.cap, sk + T.grow); firstOfDay = false;
      }
      if (name === 'backAfterWeek' && away >= 5) { A.back.n++; A.back.news += news.length; }
      if (FIX && d % 7 === 1) news.push('BIG weekly boss'); if (FIX && d % 3 === 0) news.push('rival camp builds something new');
      if (won) { const s = [...SITES, ...invItems.slice(0, invSeen).filter((x) => x.first).map((x) => 'site:' + x.g)].find((x) => (built[x] || 0) < LEVELS); if (s) { built[s] = (built[s] || 0) + 1; news.push('build ' + s + ' ' + built[s]); } }
      A.playDays++; if (d < 7) A.w1.playDays++; if (d === 0) A.s1.news += news.length;
      const mo = Math.min(5, Math.floor(d / 30)); A.pm ||= [[0,0],[0,0],[0,0],[0,0],[0,0],[0,0]]; A.pm[mo][0]++; if (!news.length) A.pm[mo][1]++;
      if (!news.length) { A.emptyDays++; if (d < 7) A.w1.empty++; }
      if (news.some((x) => x.startsWith('BIG'))) { lastBig = d; bigWeeks.add(Math.floor((d + 5) / 7)); } playWeeks.add(Math.floor((d + 5) / 7));
    }
    A.lastBig += lastBig; A.bigW = (A.bigW || 0) + bigWeeks.size; A.playW = (A.playW || 0) + playWeeks.size; A.bestWeekRun += bestRun; A.dailyBest += best;
  }
  const f = (a, b) => +(b ? a / b : 0).toFixed(2);
  res[name] = {
    firstSession: { battles: f(A.s1.battles, RUNS), firstBattleWon: f(A.s1.firstWin, RUNS), newThings: f(A.s1.news, RUNS) },
    firstWeek: { winRate: f(A.w1.w, A.w1.b), notDefeated: f(A.w1.nd || 0, A.w1.b), emptyDaysShare: f(A.w1.empty, A.w1.playDays), threeLossesInARow: f(A.w1.lose3, RUNS) },
    months4to6: A.pm ? { emptyShare: f(A.pm[3][1] + A.pm[4][1] + A.pm[5][1], A.pm[3][0] + A.pm[4][0] + A.pm[5][0]), win: f((A.m[3]?.[1]||0)+(A.m[4]?.[1]||0)+(A.m[5]?.[1]||0), (A.m[3]?.[0]||0)+(A.m[4]?.[0]||0)+(A.m[5]?.[0]||0)) } : null, holdShare: f(A.holds, A.holds + A.defeats), months: { win1: f(A.m[0][1], A.m[0][0]), win2: f(A.m[1][1], A.m[1][0]), win3: f(A.m[2][1], A.m[2][0]), emptyDaysShare: f(A.emptyDays, A.playDays), lastBigNewDay: f(A.lastBig, RUNS), weeksWithBigNew: f(A.bigW, A.playW) },
    weekly: FIX ? { goal3DawnsMet: f(A.weeksMet, A.weeksActive), bestRunOfWeeks: f(A.bestWeekRun, RUNS) } : { bestDailyStreak: f(A.dailyBest, RUNS) },
    ...(name === 'backAfterWeek' ? { back: { winsWithin2: f(A.back.won2, RUNS), newsOnReturn: f(A.back.news, A.back.n) } } : {}),
  };
}
function lostToday(lost, run) { return run >= 1; }
function won_back(r) { return (won_back.s ||= new Set()).has(r); } function mark_back(r) { won_back.s.add(r); }
console.log(JSON.stringify({ mode: MODE, runs: RUNS, ...res }, null, 1));
