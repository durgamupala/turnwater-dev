import { OUTDOORS } from '../../places/light';
import type { More } from '../index';
import { said } from './said';
import { worn } from './cast';
/* what S8 brings along: its entry, places of the people, lines, words. The lines are numbered in the order they are spoken */
export const l8: Partial<More> = {
  scenes: { S8: { name: 'The man with one hand', day: 5, hour: 'early, mist', load: ['bridge'], like: 'S7', goal: null, begins: 'steps in the mist', ends: 'why was it a fist?', next: 'S9', minutes: 6 } },
  spots: { S8: { you: { x: -40.4, z: 101.5, yaw: 0 }, adam: { x: -41.5, z: 101.8, yaw: 0 }, maia: { x: -39.5, z: 101, yaw: 0 } } },
  make: { S8: worn(['x_general', 'x_guard1', 'x_guard2'], () => import('../s8')) }, walked: { S8: [-44, -36, -9, 110] }, ground: { S8: 'cobble' }, outdoors: { S8: { ...OUTDOORS.S7!, air: { ...OUTDOORS.S7!.air, haze: 0.03 } } },
  lines: said({
    'S8.adam.1': { who: 'adam', en: 'One man.' }, 'S8.maia.1': { who: 'maia', en: 'Is he lost?' }, 'S8.guard.1': { who: 'x_guard1', en: 'Halt! Fire!', far: 9 },
    'S8.adam.2': { who: 'adam', en: 'Forty-one.' }, 'S8.adam.3': { who: 'adam', en: 'Halden\u2019s General himself.' }, 'S8.maia.2': { who: 'maia', en: 'Who makes all their shells?' }, 'S8.adam.4': { who: 'adam', en: 'Victor. Ours too.' },
    'S8.general.1': { who: 'x_general', en: 'It\u2019s about my...', far: 9 }, 'S8.general.2': { who: 'x_general', en: 'Please.', far: 9 }, 'S8.general.4': { who: 'x_general', en: 'Please.', far: 9 }, 'S8.adam.5': { who: 'adam', en: 'Run!' },
    'S8.maia.3': { who: 'maia', en: 'He stands still when his hand is full!' }, 'S8.adam.6': { who: 'adam', en: 'He\u2019s put them in a row!', far: 40 }, 'S8.general.3': { who: 'x_general', en: 'One moment, please.' }, 'S8.maia.4': { who: 'maia', en: 'Round by the lane, quick!' },
    'S8.adam.7': { who: 'adam', en: 'The wall! Maia!', far: 60 }, 'S8.maia.5': { who: 'maia', en: 'He held it up. For me.' },
    'S8.maia.6': { who: 'maia', en: 'He only used one hand.' }, 'S8.you.1': { who: 'you', en: 'Perhaps the other one\u2019s hurt.' }, 'S8.maia.7': { who: 'maia', en: 'Then why was it a fist?' }, 'S8.maia.8': { who: 'maia', en: 'This door!' },
  }),
  names: { x_guard1: 'A guard', x_guard2: 'A guard' },
  words: `Get home alive|عد إلى البيت حيًا|活着回家|Llega vivo a casa|Rentre vivant|Chegue vivo em casa|ज़िंदा घर पहुँचो|বেঁচে বাড়ি ফেরো|जिवंत घरी पोहोच|ప్రాణాలతో ఇంటికి చేరు|உயிரோடு வீடு சேர்|જીવતો ઘરે પહોંચ
Hold the gate|أمسك البوابة|抓住大门|Sujeta la puerta|Retiens la grille|Segure o portão|फाटक पकड़ो|ফটকটা ধরো|फाटक धर|గేటును పట్టుకో|வாயிற்கதவைப் பிடி|દરવાજો પકડો
Throw the cart at him|ارمِ العربة عليه|把车朝他扔过去|Lánzale el carro|Lance la charrette sur lui|Jogue a carroça nele|गाड़ी उस पर फेंको|গাড়িটা ওর দিকে ছোড়ো|गाडी त्याच्यावर फेक|బండిని అతనిపైకి విసురు|வண்டியை அவன் மீது எறி|ગાડું એના પર ફેંકો
Throw it at him|ارمها عليه|朝他扔过去|Lánzaselo|Lance-le sur lui|Jogue nele|उस पर फेंको|ওর দিকে ছোড়ো|त्याच्यावर फेक|అతనిపైకి విసురు|அவன் மீது எறி|એના પર ફેંકો
He caught up. Throw things to slow him|لحق بك. ارمِ أشياء لتبطئه|他追上你了。扔东西拖住他|Te alcanzó. Lánzale cosas para frenarlo|Il t’a rattrapé. Lance des choses pour le ralentir|Ele te alcançou. Jogue coisas para atrasá-lo|उसने पकड़ लिया। चीज़ें फेंककर उसे धीमा करो|সে ধরে ফেলেছে। জিনিস ছুড়ে ওকে থামাও|त्याने गाठलं. वस्तू फेकून त्याला अडव|అతను అందుకున్నాడు. వస్తువులు విసిరి ఆపు|அவன் பிடித்துவிட்டான். பொருட்களை எறிந்து தாமதப்படுத்து|એ પહોંચી ગયો. વસ્તુઓ ફેંકીને એને ધીમો પાડો
Get her out|أخرجها|把她拉出来|Sácala de ahí|Sors-la de là|Tire ela dali|उसे बाहर निकालो|ওকে বের করো|तिला बाहेर काढ|ఆమెను బయటకు లాగు|அவளை வெளியே இழு|એને બહાર કાઢો
Hold the door shut|أبقِ الباب مغلقًا|把门顶住|Mantén la puerta cerrada|Tiens la porte fermée|Segure a porta fechada|दरवाज़ा बंद रखो|দরজা চেপে ধরো|दार घट्ट धर|తలుపు మూసి పట్టుకో|கதவை மூடிப் பிடி|બારણું બંધ પકડી રાખો
Why was it a fist?|لماذا كانت قبضة؟|为什么是握着拳头？|¿Por qué era un puño?|Pourquoi était-ce un poing ?|Por que era um punho fechado?|वह मुट्ठी क्यों थी?|ওটা মুঠো ছিল কেন?|ती मूठ का होती?|అది పిడికిలి ఎందుకు?|அது ஏன் முஷ்டியாக இருந்தது?|એ મુઠ્ઠી કેમ હતી?`,
};
