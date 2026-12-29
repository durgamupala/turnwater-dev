import type { More } from '../index';
import { said } from './said';
import { worn } from './cast';
import { OUTDOORS } from '../../places/light';
/* what S12 brings along: its entry, places of the people, lines, words */
const day = OUTDOORS.S5!;
export const l12: Partial<More> = {
  scenes: { S12: { name: 'The losers', day: 14, hour: 'evening, rain', load: [], goal: 'Find them somewhere to sleep', begins: 'rain, Rosa and thirty people below the wall', ends: 'one lamp on the dark hill', next: 'S14', minutes: 7 } },
  spots: { S12: { you: { x: 0, z: 5.6, yaw: Math.PI }, maia: { x: -1.1, z: 5.9, yaw: Math.PI } } },
  make: { S12: worn(['x_l1', 'x_l2', 'x_l3', 'x_l4', 'x_l5', 'x_l6', 'x_l7', 'x_l8', 'x_folk1', 'x_folk2', 'x_folk3', 'x_folk4', 'x_folk5', 'x_folk6', 'x_rosa', 'leo', 'lina', 'x_landlady'], () => import('../s12')) },
  ground: { S12: 'cobble' }, outdoors: { S12: { ...day, env: 0.62, eye: 0.95, air: { ...day.air, haze: 0.011, from: 6 } } },
  names: { x_l1: 'A man', x_l2: 'A woman' },
  lines: said({
    'S12.x_rosa.11': { who: 'x_rosa', en: "There are thirty of us. We were inside the fort." }, 'S12.x_rosa.12': { who: 'x_rosa', en: "We lost, so there's no bread for us any more. We can't go home." },
    'S12.you.1': { who: 'you', en: "Thirty people. Only for tonight." }, 'S12.leo.1': { who: 'leo', en: "That's all the bread there is. Good night." }, 'S12.you.2': { who: 'you', en: "They've got nowhere to sleep." }, 'S12.lina.1': { who: 'lina', en: "My son's over there because of people like them." }, 'S12.you.3': { who: 'you', en: "Have you got a room?" }, 'S12.x_landlady.1': { who: 'x_landlady', en: "Full." }, 'S12.maia.1': { who: 'maia', en: "It isn't. I can see the beds." },
    'S12.maia.3': { who: 'maia', en: "The bakery. He owes us a Friday." }, 'S12.maia.4': { who: 'maia', en: "Lina will. Lina always does." }, 'S12.maia.5': { who: 'maia', en: "It starts here." },
    'S12.you.4': { who: 'you', en: "You said by Friday." }, 'S12.leo.2': { who: 'leo', en: "Give me that mattress." }, 'S12.maia.2': { who: 'maia', en: "Nobody ever shoots at the hill." }, 'S12.x_rosa.3': { who: 'x_rosa', en: "Then we'll sleep on the hill." },
    'S12.x_l2.1': { who: 'x_l2', en: "Is this from your baker? Tell him thank you." }, 'S12.x_rosa.4': { who: 'x_rosa', en: "You hold it. I'll knock in the pegs." }, 'S12.x_rosa.5': { who: 'x_rosa', en: "That'll do. Let go." }, 'S12.x_rosa.6': { who: 'x_rosa', en: "There's always a wind up here. You can't see it until it's got something." }, 'S12.x_rosa.7': { who: 'x_rosa', en: "That one's staying." },
    'S12.x_l1.1': { who: 'x_l1', en: "What happened here?" }, 'S12.you.5': { who: 'you', en: "A shell." }, 'S12.x_rosa.8': { who: 'x_rosa', en: "We'll build a wall and a gate. That's what we know." }, 'S12.x_rosa.9': { who: 'x_rosa', en: "Who's next?" }, 'S12.x_rosa.10': { who: 'x_rosa', en: "Somebody always loses." },
  }),
  words: `Find them somewhere to sleep|ابحث لهم عن مكان ينامون فيه|给他们找个睡觉的地方|Búscales un sitio para dormir|Trouve-leur un endroit où dormir|Encontre um lugar para eles dormirem|उनके सोने की जगह ढूँढो|ওদের ঘুমানোর জায়গা খুঁজে দাও|त्यांना झोपायला जागा शोधा|వాళ్ళు పడుకోవడానికి చోటు వెతుకు|அவர்கள் தூங்க ஓர் இடம் தேடு|એમને સૂવાની જગ્યા શોધી આપો
Lead them up to the hill|خذهم إلى أعلى التل|带他们上山|Llévalos a la colina|Emmène-les sur la colline|Leve-os até a colina|उन्हें पहाड़ी पर ले चलो|ওদের পাহাড়ে নিয়ে চলো|त्यांना टेकडीवर न्या|వాళ్ళని కొండ మీదకి తీసుకెళ్ళు|அவர்களை மலைக்கு அழைத்துச் செல்|એમને ટેકરી પર લઈ જાઓ
Hand out the bread|وزّع الخبز|分发面包|Reparte el pan|Distribue le pain|Distribua o pão|रोटी बाँटो|রুটি বিলি করো|पाव वाटा|రొట్టె పంచు|ரொட்டியைப் பகிர்ந்து கொடு|રોટલી વહેંચો
Hold the tent with both hands|أمسك الخيمة بكلتا يديك|双手扶住帐篷|Sujeta la tienda con las dos manos|Tiens la tente à deux mains|Segure a tenda com as duas mãos|तंबू को दोनों हाथों से पकड़ो|দুই হাতে তাঁবু ধরো|तंबू दोन्ही हातांनी धरा|గుడారాన్ని రెండు చేతులతో పట్టుకో|கூடாரத்தை இரு கைகளாலும் பிடி|તંબુ બંને હાથે પકડો
Let go|اتركها|放手|Suelta|Lâche|Solte|छोड़ दो|ছেড়ে দাও|सोडून द्या|వదిలేయ్|விட்டுவிடு|છોડી દો
Hold it until the last peg is in|أمسكها حتى يثبت آخر وتد|扶住，直到最后一根桩打好|Sujétala hasta la última estaca|Tiens-la jusqu'au dernier piquet|Segure até a última estaca|आख़िरी खूँटी लगने तक पकड़े रहो|শেষ খুঁটি পোঁতা পর্যন্ত ধরে রাখো|शेवटची खुंटी ठोकेपर्यंत धरून ठेवा|చివరి మేకు దిగేదాకా పట్టుకో|கடைசி முளை அடிக்கும் வரை பிடி|છેલ્લી ખીલી સુધી પકડી રાખો
Look at the broken gun|انظر إلى المدفع المحطم|看看那门坏掉的大炮|Mira el cañón roto|Regarde le canon cassé|Veja o canhão quebrado|टूटी तोप को देखो|ভাঙা কামানটা দেখো|मोडकी तोफ बघा|విరిగిన ఫిరంగిని చూడు|உடைந்த பீரங்கியைப் பார்|તૂટેલી તોપ જુઓ
Build the first street|ابنِ الشارع الأول|建造第一条街|Construye la primera calle|Construis la première rue|Construa a primeira rua|पहली गली बनाओ|প্রথম রাস্তা বানাও|पहिली गल्ली बांधा|మొదటి వీధి కట్టు|முதல் தெருவைக் கட்டு|પહેલી શેરી બનાવો
Who is next?|من التالي؟|下一个是谁？|¿Quién será el próximo?|À qui le tour ?|Quem é o próximo?|अगला कौन?|এরপর কে?|पुढचा कोण?|తర్వాత ఎవరు?|அடுத்தது யார்?|હવે કોણ?
A man|رجل|一个男人|Un hombre|Un homme|Um homem|एक आदमी|একজন লোক|एक माणूस|ఒక మనిషి|ஒரு மனிதர்|એક માણસ
A woman|امرأة|一个女人|Una mujer|Une femme|Uma mulher|एक औरत|একজন মহিলা|एक बाई|ఒక స్త్రీ|ஒரு பெண்|એક સ્ત્રી`,
};
