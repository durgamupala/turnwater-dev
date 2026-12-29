import type { More } from '../index';
import { said } from './said';
/* what S13 brings along: its entry, places of the people, lines, words. It is told inside S14: the page goes S14 (first half), S13, S14 (second half) */
export const l13: Partial<More> = {
  scenes: { S13: { name: "Seven o'clock", day: 7, hour: 'night, told on day 16', load: [], goal: 'Get there before Adam does', begins: 'the dark road, somebody counts his steps', ends: 'a second cup on the window sill', next: 'S14', minutes: 4 } },
  spots: { S13: { you: { x: -40, z: 72, yaw: Math.PI }, adam: { x: -40.4, z: 63, yaw: Math.PI }, jonas: { x: -49.6, z: 24, yaw: Math.PI / 2 } } },
  make: { S13: () => import('../s13') }, ground: { S13: 'cobble' },
  lines: said({
    'S13.you.1': { who: 'you', en: "The rifle was gone from the workshop wall." }, 'S13.adam.1': { who: 'adam', en: "Two hundred and four. Two hundred and five.", far: 9 }, 'S13.adam.2': { who: 'adam', en: "Two hundred and thirty-one. Two hundred and thirty-two.", far: 9 }, 'S13.adam.3': { who: 'adam', en: "Two hundred and fifty-three.", far: 9 },
    'S13.adam.4': { who: 'adam', en: "And tomorrow night?" }, 'S13.jonas.1': { who: 'jonas', en: "I'd be angry too. I've got a little brother. I'd like to write to him first, if that's all right." }, 'S13.adam.7': { who: 'adam', en: "I had a brother, too." }, 'S13.adam.5': { who: 'adam', en: "The workshop's a mess." }, 'S13.adam.6': { who: 'adam', en: "Seven o'clock. Bring a broom." },
  }),
  words: `Get there before Adam does|اِسبق آدم إلى هناك|赶在亚当之前到达|Llega antes que Adam|Arrive avant Adam|Chegue antes do Adam|एडम से पहले पहुँचो|অ্যাডামের আগে পৌঁছাও|अॅडमच्या आधी पोहोचा|ఆడమ్ కంటే ముందే చేరుకో|ஆடமுக்கு முன் அங்கே போ|એડમ પહેલાં પહોંચો
Go into the station|ادخل المحطة|走进车站|Entra en la estación|Entre dans la gare|Entre na estação|स्टेशन के अंदर जाओ|স্টেশনের ভেতরে যাও|स्टेशनात जा|స్టేషన్ లోపలికి వెళ్ళు|நிலையத்துக்குள் போ|સ્ટેશનમાં જાઓ
Give it back|أعدها إليه|还给他|Devuélvelo|Rends-le|Devolva|वापस दे दो|ফিরিয়ে দাও|परत द्या|తిరిగి ఇచ్చేయ్|திருப்பிக் கொடு|પાછું આપો
Take both thumbs away and wait|ارفع إبهاميك وانتظر|拿开两个拇指，等着|Quita los dos pulgares y espera|Lève les deux pouces et attends|Tire os dois polegares e espere|दोनों अँगूठे हटाओ और रुको|দুই বুড়ো আঙুল সরাও আর অপেক্ষা করো|दोन्ही अंगठे काढा आणि थांबा|రెండు బొటనవేళ్ళూ తీసి వేచి ఉండు|இரு கட்டைவிரல்களையும் எடுத்துவிட்டுக் காத்திரு|બંને અંગૂઠા હટાવો અને રાહ જુઓ
Wait|انتظر|等着|Espera|Attends|Espere|रुको|অপেক্ষা করো|थांबा|వేచి ఉండు|காத்திரு|રાહ જુઓ`,
};
