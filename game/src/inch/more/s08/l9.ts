import { OUTDOORS } from '../../places/light';
import type { More } from '../index';
import { said } from './said';
/* what S9 brings along. It is played three times, with an evening (S10) after each battle */
export const l9: Partial<More> = {
  scenes: { S9: { name: 'Three places', day: 6, hour: 'evening, one lamp', load: [], goal: null, begins: 'before the drawing of the town', ends: 'one more piece on the wall', next: 'S10', minutes: 3.5 } },
  spots: { S9: { you: { x: 0.35, z: 0.9, yaw: 0 }, adam: { x: -1.05, z: 2.05, yaw: -0.5 }, jonas: { x: 1.45, z: 2.2, yaw: -2.5 } } }, make: { S9: () => import('../s9') }, walked: { S9: [-2.7, 2.7, -2.7, 2.4] }, ground: { S9: 'boards' }, outdoors: { S9: { ...OUTDOORS.S5!, env: 0.5 } }, 
  lines: said({
    'S9.adam.1': { who: 'adam', en: 'Three places. They come to all of them, and we\u2019ve only got one of you.' }, 'S9.you.1': { who: 'you', en: 'What does he want?' }, 'S9.adam.2': { who: 'adam', en: 'Two places left.' }, 'S9.adam.3': { who: 'adam', en: 'One left. The last one.' },
    'S9.adam.go_mill': { who: 'adam', en: 'The mill, then. Watch the wheel, it takes whatever lies in its way.' }, 'S9.adam.go_station': { who: 'adam', en: 'The station. What you send on the rails comes round again.' }, 'S9.adam.go_bridge': { who: 'adam', en: 'The bridge. There\u2019s one lamp, and no moon.' },
    'S9.adam.lost': { who: 'adam', en: 'We couldn\u2019t hold it. One more street has burnt.' },
    'S9.adam.mill1': { who: 'adam', en: 'This was in the sergeant\u2019s pocket. It\u2019s wet.' }, 'S9.adam.mill2': { who: 'adam', en: '\u201CAlive. Above all, don\u2019t hurt the hands.\u201D' }, 'S9.you.mill': { who: 'you', en: 'Whose hands?' },
    'S9.jonas.1': { who: 'jonas', en: 'They only told us to bring you alive.' }, 'S9.jonas.2': { who: 'jonas', en: 'Nobody told us why.' }, 'S9.jonas.3': { who: 'jonas', en: 'We thought you were a weapon.' }, 'S9.adam.station': { who: 'adam', en: 'Who told you that?' },
    'S9.adam.bridge1': { who: 'adam', en: 'From the tower you can see it. The burnt streets lie in a ring.' }, 'S9.you.bridge': { who: 'you', en: 'And in the middle?' }, 'S9.adam.bridge2': { who: 'adam', en: 'Your house. Without a scratch. Nobody shoots that badly.' },
    'S9.you.last': { who: 'you', en: 'He wants me to fight for him. What else?' },
  }),
  words: `Choose where to stand|اختر أين تقف|选择守在哪里|Elige dónde plantarte|Choisis où tenir|Escolha onde ficar|चुनो कहाँ डटना है|কোথায় দাঁড়াবে বেছে নাও|कुठे उभं राहायचं ते निवड|ఎక్కడ నిలబడాలో ఎంచుకో|எங்கே நிற்பது என்று தேர்ந்தெடு|ક્યાં ઊભા રહેવું તે પસંદ કર
The mill|الطاحونة|磨坊|El molino|Le moulin|O moinho|चक्की|কল|गिरणी|మర|ஆலை|ઘંટી
The station|المحطة|车站|La estación|La gare|A estação|स्टेशन|স্টেশন|स्टेशन|స్టేషన్|நிலையம்|સ્ટેશન
The bridge, at night|الجسر ليلًا|夜里的桥|El puente, de noche|Le pont, la nuit|A ponte, à noite|रात में पुल|রাতের সেতু|रात्रीचा पूल|రాత్రి వంతెన|இரவில் பாலம்|રાતે પુલ
What does he want?|ماذا يريد؟|他想要什么？|¿Qué quiere?|Que veut-il ?|O que ele quer?|वह क्या चाहता है?|সে কী চায়?|त्याला काय हवंय?|అతనికి ఏం కావాలి?|அவனுக்கு என்ன வேண்டும்?|એને શું જોઈએ છે?`,
};
