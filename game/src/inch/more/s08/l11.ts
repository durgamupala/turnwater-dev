import { OUTDOORS } from '../../places/light';
import type { More } from '../index';
import { said } from './said';
import { worn } from './cast';
/* what S11 brings along: its entry, places of the people, lines, words. The lines are numbered in the order they are spoken */
export const l11: Partial<More> = {
  scenes: { S11: { name: 'The iron fort', day: 12, hour: 'grey noon, then night', load: [], goal: null, begins: 'your cup walks across the table', ends: 'nobody at her place on the radio', next: 'S12', minutes: 9 } },
  spots: { S11: { you: { x: 200, z: 301.1, yaw: Math.PI }, maia: { x: 200.35, z: 298.95, yaw: 0 }, adam: { x: 2.4, z: 21, yaw: Math.PI } } },
  make: { S11: worn(['x_general', 'x_rosa', 'x_bear1', 'x_bear2', 'x_bear3', 'x_bear4', 'x_folk1', 'x_folk2', 'x_folk3', 'x_folk7', 'x_folk5', 'x_folk6'], () => import('../s11')) },
  ground: { S11: 'cobble' }, outdoors: { S11: OUTDOORS.S5! },
  lines: said({
    'S11.maia.1': { who: 'maia', en: 'Your cup is going for a walk.' },
    'S11.maia.2': { who: 'maia', en: 'I\u2019m holding it. It still wants to go.' },
    'S11.maia.3': { who: 'maia', en: 'Now the windows are doing it too.' },
    'S11.maia.4': { who: 'maia', en: 'Come and look!' },
    'S11.adam.1': { who: 'adam', en: 'It\u2019s higher than the church.' },
    'S11.you.1': { who: 'you', en: 'Then it\u2019s easy to hit.' },
    'S11.adam.2': { who: 'adam', en: 'Three hits. It hasn\u2019t noticed.' },
    'S11.adam.3': { who: 'adam', en: 'There\u2019s a ladder, on the right! Get inside!' },
    'S11.x_rosa.1': { who: 'x_rosa', en: 'Shut the door. You\u2019re letting the heat out.' },
    'S11.you.2': { who: 'you', en: 'Stop it!' },
    'S11.x_rosa.2': { who: 'x_rosa', en: 'I can\u2019t. He has to say so, and he\u2019s upstairs.' },
    'S11.x_rosa.3': { who: 'x_rosa', en: 'It takes four men. Those are only two hands.' },
    'S11.you.3': { who: 'you', en: 'Adam!', far: 60 },
    'S11.x_general.1': { who: 'x_general', en: 'Aah!', far: 60 },
    'S11.x_rosa.4': { who: 'x_rosa', en: 'He\u2019s gone.' },
    'S11.x_rosa.5': { who: 'x_rosa', en: 'Then I\u2019ve stopped.' },
    'S11.adam.4': { who: 'adam', en: 'What did we hit?' },
  }),
  words: `Throw three things at it|ارمِ عليه ثلاثة أشياء|朝它扔三样东西|Lánzale tres cosas|Lance-lui trois choses|Jogue três coisas nela|उस पर तीन चीज़ें फेंको|ওটার দিকে তিনটা জিনিস ছোড়ো|त्यावर तीन वस्तू फेक|దాని మీదకి మూడు వస్తువులు విసురు|அதன் மேல் மூன்று பொருள்களை எறி|એના પર ત્રણ વસ્તુ ફેંક
Stop it|أوقفه|让它停下|Párala|Arrête-la|Pare-a|इसे रोको|ওটা থামাও|त्याला थांबवा|దాన్ని ఆపు|அதை நிறுத்து|એને રોકો
Hold the cup|أمسك الكوب|抓住杯子|Sujeta la taza|Tiens la tasse|Segure a xícara|प्याला पकड़ो|কাপটা ধরো|कप धर|కప్పు పట్టుకో|கோப்பையைப் பிடி|કપ પકડો
See what it is|انظر ما هذا|去看看是什么|Mira qué es|Va voir ce que c’est|Veja o que é|देखो यह क्या है|দেখো ওটা কী|ते काय आहे ते बघ|అదేమిటో చూడు|அது என்னவென்று பார்|જુઓ એ શું છે
Get inside|ادخل إليه|钻进里面去|Entra en ella|Entre dedans|Entre nela|अंदर घुसो|ভিতরে ঢোকো|आत शिर|లోపలికి వెళ్ళు|உள்ளே போ|અંદર જાઓ
Pull the lever with both hands|اسحب الذراع بكلتا يديك|双手拉动拉杆|Tira de la palanca con las dos manos|Tire le levier à deux mains|Puxe a alavanca com as duas mãos|दोनों हाथों से लीवर खींचो|দুই হাতে লিভারটা টানো|दोन्ही हातांनी दांडा ओढ|రెండు చేతులతో లీవర్ లాగు|இரு கைகளாலும் நெம்புகோலை இழு|બંને હાથે હાથો ખેંચો
Up to the roof|إلى السطح|上顶上去|Sube al techo|Monte sur le toit|Suba ao telhado|छत पर चढ़ो|ছাদে ওঠো|छतावर जा|పైకప్పు మీదికి వెళ్ళు|கூரைக்கு ஏறு|છત પર ચઢો
Give his hand something to hold|أعطِ يده شيئًا تمسكه|让他的手有东西可拿|Dale algo que sujetar|Donne-lui quelque chose à tenir|Dê algo para a mão dele segurar|उसके हाथ को कुछ पकड़ा दो|তার হাতে ধরার মতো কিছু দাও|त्याच्या हाताला काहीतरी धरायला दे|అతని చేతికి పట్టుకోవడానికి ఏదైనా ఇవ్వు|அவன் கை பிடிக்க ஏதாவது கொடு|એના હાથને પકડવા કંઈક આપો
Shout for Adam|نادِ آدم|喊亚当|Llama a Adam|Appelle Adam|Grite pelo Adam|आदम को पुकारो|আদমকে ডাকো|अॅडमला हाक मार|ఆడమ్‌ను పిలువు|ஆடமைக் கூப்பிடு|આદમને બૂમ પાડો
Tell her about today|أخبرها عن يومك|跟她说说今天|Cuéntale lo de hoy|Raconte-lui ta journée|Conte a ela sobre hoje|उसे आज की बात बताओ|তাকে আজকের কথা বলো|तिला आजचं सांग|ఆమెకు ఈ రోజు గురించి చెప్పు|அவளிடம் இன்றைய நாளைச் சொல்|એને આજની વાત કહો
Where is she?|أين هي؟|她在哪儿？|¿Dónde está?|Où est-elle ?|Onde ela está?|वह कहाँ है?|সে কোথায়?|ती कुठे आहे?|ఆమె ఎక్కడ ఉంది?|அவள் எங்கே?|એ ક્યાં છે?`,
};
