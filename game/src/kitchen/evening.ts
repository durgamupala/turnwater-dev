import { change, load, total } from '../town/save';
/* WHAT THE RADIO SAYS. An old woman's voice from a radio nobody remembers buying. She knows more than she tells: she warns, she never helps.
   A line that fits the day comes from what the save knows; the day moves on only when the player goes to sleep. */
type Line = ['THE RADIO' | 'PIA', string];
export function evening(): { lines: Line[]; keep(): void } {
  const s = load(), st = { day: 1, ...s.story } as { day: number; train?: 'down' | 'across'; brother?: string; rook?: string; evening?: number }, today = s.log.slice(-3), lost = today.filter((l) => !l.won).length, guns = today.reduce((a, l) => a + l.guns, 0); let L: Line[];
  if (st.day <= 1) L = [['PIA', 'Whose radio is that?'], ['THE RADIO', "Good. You're alive."], ['THE RADIO', 'Sleep. Tomorrow they bring a train.']];
  else if (st.day === 2 && st.train === 'down') L = [['THE RADIO', 'The train is down.'], ['THE RADIO', 'He told you it went another way. He is not lying.'], ['PIA', 'How does she know what he said?'], ['THE RADIO', 'The bridge is shut to them now. Tomorrow they come by the goat path.']];
  else if (st.day === 2 && st.train === 'across') L = [['THE RADIO', 'The train got over. You are both still breathing.'], ['THE RADIO', 'It is enough. It was enough the first time.'], ['PIA', 'What first time?'], ['THE RADIO', 'Riders tomorrow. By the goat path.']];
  else { const how: Line = lost >= 2 ? ['THE RADIO', 'A bad day. I have had worse ones, in that same chair.'] : guns ? ['THE RADIO', guns > 1 ? `${guns} of their cannons in your square. He will count them.` : 'One of their cannons in your square. He will count it.'] : ['THE RADIO', 'You held. They will write it down as weather.'];
    const after: Line[] = st.rook === 'free' ? [['THE RADIO', 'You let Rook go. Good. Look for the hut he marks.']] : st.brother ? [['THE RADIO', `Be kind to ${st.brother}. He still sets two plates.`]] : [['THE RADIO', 'Keep the lamp low tonight. They look for windows.']]; L = [how, ...after, ['PIA', 'She sounds like she misses us.'], ['THE RADIO', 'Sleep.']]; }
  return { lines: L, keep: () => void change((v) => { const old = { ...v.story, day: st.day }; v.story = { ...old, day: st.day + 1, radio: L.filter((l) => l[0] === 'THE RADIO').at(-1)![1], evening: total(v) } as typeof v.story; }) };
}
