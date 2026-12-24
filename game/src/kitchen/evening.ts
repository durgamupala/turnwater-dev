import { KEY_PLACES, load, sleep, total } from '../town/save';
/* WHAT THE RADIO SAYS. An old woman's voice from a radio nobody remembers buying. She knows more than she tells: she warns, she never helps.
   One evening for each of the first seven days, fitted to what the save knows. Sleeping here is the only thing in the game that moves the day on. */
type Line = ['THE RADIO' | 'PIA', string];
const R = (text: string): Line => ['THE RADIO', text], P = (text: string): Line => ['PIA', text];
interface Told { day: number; train?: 'down' | 'across'; brother?: string; rook?: string; radio?: string; evening?: number; beats?: string[]; tove?: { n?: number } }
export function evening(): { lines: Line[]; /** the page Pia fills tonight: kitchen/page_<this>.webp (lab/kitchen/nights.py) */ page: string; keep(): void } {
  const s = load(), st: Told = { day: 1, ...(s.story as Partial<Told> | undefined) }, fought = Math.max(0, total(s) - (s.story?.evening ?? 0)), today = fought ? s.log.slice(-Math.min(3, fought)) : [], did = (m: string) => !!st.beats?.includes(m), lost = today.filter((l) => !l.won).length, guns = today.reduce((a, l) => a + l.guns, 0);
  /* who stayed away from a fight hears that the soldiers fought it, never of things he did not see */ const how = !fought ? R('A quiet day. He is counting.') : lost >= 2 ? R('A bad day. I have had worse ones, in that same chair.') : guns > 1 ? R(`${guns} of their cannons in your square. He will count them.`) : guns ? R('One of their cannons in your square. He will count it.') : R('You held. They will write it down as weather.');
  const baked = !!(s.story as { bakery?: string[] } | undefined)?.bakery?.length, dead = st.brother === 'Corin' ? 'Tam' : st.brother === 'Tam' ? 'Corin' : '';
  /** her door opens tomorrow only for who has helped her and Bram: the same rule as houseCalls */ const key = (st.tove?.n ?? 0) >= KEY_PLACES && !!st.beats?.includes('hands');
  const day: Record<number, Line[]> = {
    1: [P('That radio never worked before.'), R("Good. You're alive."), R('Sleep. Tomorrow they bring a train.')],
    2: [...(st.train === 'across' ? [R('The train got over. You are both still breathing.'), R('It is enough. It was enough the first time.'), P('What first time?')] : st.train === 'down' ? [R('The train is down.'), R('He told you it went another way. He was not lying.'), P('How does she know what he said?')] : [R('The soldiers stopped the train at the bridge.'), P('All its lights were on.')]), R('Tomorrow they come for this radio. Do not open the door.')],
    3: [...(dead ? [R(`Write ${dead}'s name down, Pia. Tonight. Press hard.`), R(`And be kind to ${st.brother}. He will set two plates.`)] : did('door') ? [how] : [P('They came for the radio. The soldiers sent them away.'), R('Take them some soup.')]), ...(st.rook === 'free' ? [R('You let Rook go. He will remember who opened the door.')] : st.rook ? [R('Give Rook some soup. Hungry men lie.')] : []), R('Sleep. Tomorrow it is all of them.')],
    4: [did('osk') ? R('Osk ran. He will tell them there were more of you.') : R('The soldiers held the mill today. Without its roof.'), ...(baked ? [P('Bram smells of flour now.'), R('Good. Let him not know why.')] : [P('Can we get bread from Bram in the morning?'), R('...'), R('Go early.')])],
    5: [P('Nobody remembers the bakery.'), R('You do.'), P('Not even Bram.'), R('Write down the things you love, Pia. In pen.')],
    6: [...(did('camp') ? [P('The note in the hut. It is about you.'), R('The voice comes in through their clock tower. Tomorrow.')] : [P('Where have they all gone?'), R('He is getting something ready. It is for our clock tower. Tomorrow.')]), P('Are you in the clock tower?'), R('No, love. It is only where you hear me best.')],
    7: [R('The tower is still there. So am I.'), ...(st.beats?.includes('landship') ? [P('He left a door open.'), R('He wants you to follow him. Not yet.')] : st.beats?.includes('tower') ? [P('His ship is still in our street.'), R('Then sleep in your boots.')] : [R('Sleep in your boots tonight.')]), ...(key ? [R('Tomorrow, take the old woman her key.')] : [])],
  };
  const lines = day[Math.max(1, st.day)] ?? [how, st.brother ? R(`Is ${st.brother} still setting two plates? Let him.`) : R('Keep the lamp low tonight. They look for windows.'), P('She sounds like she misses us.'), R('Sleep.')];
  const last = lines.filter((l) => l[0] === 'THE RADIO' && l[1] !== '...').at(-1)![1];
  const day_ = Math.max(1, st.day), page = day_ > 7 ? '8' : /* the paper with her name on it lies in the hut */ day_ === 6 && !did('camp') ? '8' : day_ === 3 && !dead ? '3b' : String(day_);
  return { lines, page, keep: () => void sleep(last) };
}
