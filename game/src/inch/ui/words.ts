/* Every word that belongs to the screen, in twelve languages: buttons, goals, settings, loading, errors. What people say is the sound part's (lines.ts).
   Written from what the thing does, not from the English. English is the key; a word that is missing stays English and lab/inch_ui/check.cjs reports it.
   The choice is kept in localStorage 'tw.lang' as before; when it changes the window hears 'tw:lang'. */
export const NAMES = { en: 'English', ar: 'العربية', zh: '中文', es: 'Español', fr: 'Français', pt: 'Português', hi: 'हिन्दी', bn: 'বাংলা', mr: 'मराठी', te: 'తెలుగు', ta: 'தமிழ்', gu: 'ગુજરાતી' } as const;
export type Lang = keyof typeof NAMES;
/** the name of the game: a working title until its name check. It stands only here, the same in every language */
export const NAME = 'An Inch';
const ORDER: Lang[] = ['ar', 'zh', 'es', 'fr', 'pt', 'hi', 'bn', 'mr', 'te', 'ta', 'gu'];
/** English | ar | zh | es | fr | pt | hi | bn | mr | te | ta | gu */
const TABLE = `
HOLD|امسك|抓住|SUJETA|TIENS|SEGURE|पकड़ो|ধরো|पकडा|పట్టుకో|பிடி|પકડો
SEND|رجّع|送走|ENVÍA|ENVOIE|MANDE|भेजो|পাঠাও|पाठवा|పంపు|அனுப்பு|મોકલો
OPEN|افتح|打开|ABRE|OUVRE|ABRA|खोलो|খোলো|उघडा|తెరువు|திற|ખોલો
CLOSE|أغلق|关上|CIERRA|FERME|FECHE|बंद करो|বন্ধ করো|बंद करा|మూసెయ్|மூடு|બંધ કરો
TALK|تكلّم|说话|HABLA|PARLE|FALE|बात करो|কথা বলো|बोला|మాట్లాడు|பேசு|વાત કરો
TAKE|خذ|拿起|TOMA|PRENDS|PEGUE|ले लो|নাও|घ्या|తీసుకో|எடு|લઈ લો
PUT|ضع|放下|DEJA|POSE|PONHA|रखो|রাখো|ठेवा|పెట్టు|வை|મૂકો
EAT|كُل|吃|COME|MANGE|COMA|खाओ|খাও|खा|తిను|சாப்பிடு|ખાઓ
THROW|ارمِ|扔|LANZA|LANCE|JOGUE|फेंको|ছোঁড়ো|फेका|విసురు|எறி|ફેંકો
AGAIN|مرة ثانية|再来|OTRA VEZ|ENCORE|DE NOVO|फिर से|আবার|पुन्हा|మళ్ళీ|மறுபடி|ફરીથી
LIFT|ارفع|抬起|LEVANTA|SOULÈVE|LEVANTE|उठाओ|তোলো|उचला|ఎత్తు|தூக்கு|ઊંચકો
BURN|احرق|烧掉|QUEMA|BRÛLE|QUEIME|जला दो|পোড়াও|जाळा|కాల్చు|எரி|બાળો
WHISTLE|صفّر|吹口哨|SILBA|SIFFLE|ASSOBIE|सीटी बजाओ|শিস দাও|शिट्टी वाजवा|ఈల వేయి|விசில் அடி|સીટી વગાડો
RUN|اركض|跑|CORRE|COURS|CORRA|दौड़ो|দৌড়াও|पळा|పరుగెత్తు|ஓடு|દોડો
TURN|أدر|转动|GIRA|TOURNE|GIRE|घुमाओ|ঘোরাও|फिरवा|తిప్పు|திருப்பு|ફેરવો
DUCK|انخفض|蹲下|AGÁCHATE|BAISSE-TOI|ABAIXE|झुको|নিচু হও|खाली वाका|వంగు|குனி|નમી જાઓ
CLIMB|اصعد|爬上去|TREPA|GRIMPE|SUBA|चढ़ो|ওঠো|चढा|ఎక్కు|ஏறு|ચઢો
GIVE|أعطِ|递给|DA|DONNE|DÊ|दे दो|দাও|द्या|ఇవ్వు|கொடு|આપો
BUILD|ابنِ|建造|CONSTRUYE|CONSTRUIS|CONSTRUA|बनाओ|বানাও|बांधा|కట్టు|கட்டு|બાંધો
WAIT|انتظر|等着|ESPERA|ATTENDS|ESPERE|रुको|অপেক্ষা করো|थांबा|ఆగు|காத்திரு|રાહ જુઓ
ASK|اسأل|问|PREGUNTA|DEMANDE|PERGUNTE|पूछो|জিজ্ঞেস করো|विचारा|అడుగు|கேள்|પૂછો
JUMP|اقفز|跳|SALTA|SAUTE|PULE|कूदो|লাফ দাও|उडी मारा|దూకు|குதி|કૂદો
QUIET|بهدوء|轻点走|SIN RUIDO|SANS BRUIT|EM SILÊNCIO|चुपके से|চুপিচুপি|आवाज नको|చప్పుడు లేకుండా|சத்தமில்லாம|ચૂપચાપ
HIDE|اختبئ|躲起来|ESCÓNDETE|CACHE-TOI|ESCONDA-SE|छुपो|লুকাও|लपा|దాక్కో|ஒளிஞ்சுக்கோ|સંતાઈ જાઓ
BUY|اشترِ|买|COMPRA|ACHÈTE|COMPRE|खरीदो|কেনো|विकत घ्या|కొను|வாங்கு|ખરીદો
RIVER|إلى النهر|扔进河里|AL RÍO|À LA RIVIÈRE|NO RIO|नदी में|নদীতে|नदीत|నదిలోకి|ஆத்துக்கு|નદીમાં
DIG|احفر|挖|CAVA|CREUSE|CAVE|खोदो|খোঁড়ো|खणा|తవ్వు|தோண்டு|ખોદો
SIT|اجلس|坐下|SIÉNTATE|ASSIEDS-TOI|SENTE|बैठो|বসো|बसा|కూర్చో|உட்கார்|બેસો
HELP|ساعد|帮忙|AYUDA|AIDE|AJUDE|मदद करो|সাহায্য করো|मदत करा|సాయం చెయ్|உதவு|મદદ કરો
FIRE|أطلق|开炮|DISPARA|TIRE|DISPARE|दागो|দাগো|डागा|పేల్చు|சுடு|ફોડો
Go to the workshop|اذهب إلى الورشة|去工坊|Ve al taller|Va à l’atelier|Vá até a oficina|कारखाने तक जाओ|কারখানায় যাও|कारखान्यात जा|వర్క్‌షాప్‌కి వెళ్ళు|பட்டறைக்குப் போ|કારખાને જાઓ
Catch what they throw|أمسك ما يرمونه|接住他们扔来的球|Atrapa lo que te lanzan|Attrape ce qu’ils lancent|Pegue o que eles jogam|वे जो फेंकें, पकड़ो|ওরা যা ছোঁড়ে, ধরো|ते फेकतील ते पकडा|వాళ్ళు విసిరింది పట్టుకో|அவங்க எறியறதைப் பிடி|એ જે ફેંકે તે પકડો
Hold it with both hands|احملها بيديك الاثنتين|用两只手托住|Sujétala con las dos manos|Tiens-la à deux mains|Segure com as duas mãos|दोनों हाथों से थामो|দুই হাতে ধরে রাখো|दोन्ही हातांनी धरा|రెండు చేతులతో పట్టుకో|ரெண்டு கையாலயும் பிடி|બંને હાથે પકડી રાખો
Take him home|أوصله إلى بيته|送他回家|Llévalo a casa|Ramène-le chez lui|Leve-o para casa|उसे घर पहुँचाओ|ওকে বাড়ি নিয়ে যাও|त्याला घरी न्या|అతన్ని ఇంటికి తీసుకెళ్ళు|அவனை வீட்டுக்குக் கொண்டுபோ|એને ઘરે લઈ જાઓ
Read it|اقرأها|读一读|Léela|Lis-la|Leia|इसे पढ़ो|পড়ো|वाचा|చదువు|படி|વાંચો
Go to the front door|اذهب إلى باب البيت|去大门口|Ve a la puerta de casa|Va à la porte d’entrée|Vá até a porta da frente|सामने वाले दरवाज़े तक जाओ|সদর দরজায় যাও|पुढच्या दाराकडे जा|ముందు తలుపు దగ్గరికి వెళ్ళు|வாசல் கதவுக்குப் போ|આગળના બારણે જાઓ
Go out into the street|اخرج إلى الشارع|到街上去|Sal a la calle|Sors dans la rue|Saia para a rua|बाहर गली में जाओ|বাইরে রাস্তায় যাও|बाहेर रस्त्यावर जा|బయట వీధిలోకి వెళ్ళు|வெளியே தெருவுக்குப் போ|બહાર શેરીમાં જાઓ
Catch it: press when the ring turns white|أمسكها: اضغط حين تصير الدائرة بيضاء|接住它：圆圈变白时按下|Atrápala: pulsa cuando el círculo se ponga blanco|Attrape-la : appuie quand le cercle devient blanc|Pegue: aperte quando o círculo ficar branco|पकड़ो: घेरा सफ़ेद होते ही दबाओ|ধরো: গোলটা সাদা হলেই চাপো|पकडा: गोल पांढरा झाला की दाबा|పట్టుకో: వలయం తెల్లగా మారగానే నొక్కు|பிடி: வளையம் வெள்ளையானதும் அழுத்து|પકડો: ગોળ સફેદ થાય ત્યારે દબાવો
Send it back|أعدها إليهم|把它送回去|Devuélvela|Renvoie-la|Mande de volta|उसे वापस भेजो|ওটা ফেরত পাঠাও|तो परत पाठवा|దాన్ని తిరిగి పంపు|அதைத் திருப்பி அனுப்பு|એને પાછો મોકલો
Now one in each hand|والآن واحدة في كل يد|现在一手一个|Ahora una en cada mano|Maintenant, une dans chaque main|Agora uma em cada mão|अब दोनों हाथों में एक-एक|এবার দুই হাতে একটা করে|आता प्रत्येक हातात एक|ఇప్పుడు ఒక్కో చేతిలో ఒకటి|இப்போ ஒவ்வொரு கையிலும் ஒண்ணு|હવે દરેક હાથમાં એક
Keep both. Here comes a third|أبقِ الاثنتين. الثالثة قادمة|两个都别放，第三个来了|Aguanta las dos. Viene la tercera|Garde les deux. En voilà une troisième|Segure as duas. Lá vem a terceira|दोनों थामे रहो। तीसरी आ रही है|দুটোই ধরে রাখো। তিন নম্বরটা আসছে|दोन्ही धरून ठेवा. तिसरा येतोय|రెండూ పట్టుకునే ఉండు. మూడోది వస్తోంది|ரெண்டையும் விடாதே. மூணாவது வருது|બંને પકડી રાખો. ત્રીજો આવે છે
Send them away|أرسلها بعيدًا|把它们送走|Lánzalas lejos|Renvoie-les|Mande as duas embora|उन्हें दूर भेजो|ওগুলো দূরে পাঠাও|त्यांना दूर पाठवा|వాటిని దూరంగా పంపు|அதுங்களை அனுப்பிவிடு|એમને દૂર મોકલો
Too soft: hold it longer first|ضعيفة: احملها مدة أطول أولًا|太轻了：先多握一会儿|Muy floja: aguántala más antes|Trop mou : tiens-la plus longtemps d’abord|Fraca demais: segure mais tempo antes|बहुत धीमी: पहले थोड़ी देर और थामो|খুব আস্তে: আগে আরও একটু ধরে রাখো|फार हळू: आधी थोडा जास्त वेळ धरा|చాలా మెల్లగా: ముందు ఇంకాసేపు పట్టుకో|ரொம்ப மெதுவா: முதல்ல இன்னும் கொஞ்சம் பிடி|બહુ ધીમો: પહેલાં થોડી વધુ વાર પકડો
Lift your thumb to let go|ارفع إبهامك لتتركها|抬起拇指就松手|Levanta el pulgar para soltarla|Lève le pouce pour lâcher|Levante o polegar para soltar|छोड़ने के लिए अँगूठा उठाओ|ছাড়তে হলে বুড়ো আঙুল তোলো|सोडायला अंगठा उचला|వదలడానికి బొటనవేలు ఎత్తు|விட, கட்டை விரலை எடு|છોડવા અંગૂઠો ઉઠાવો
First to 3. Get one past them while they are busy|الفوز لمن يبلغ 3. مرّر واحدة وهم مشغولون|先得3分者赢。趁他们忙，送过去一个|Gana quien llegue a 3. Cuélales una mientras están ocupados|Le premier à 3 gagne. Passe-leur une balle pendant qu’ils sont occupés|Ganha quem fizer 3. Passe uma por eles enquanto estão ocupados|पहले 3 वाला जीतेगा। वे उलझे हों तब एक पार करो|আগে ৩ হলে জিত। ওরা ব্যস্ত থাকতে একটা পার করো|आधी 3 करणारा जिंकेल. ते गुंतलेले असताना एक पार करा|ముందు 3 చేసినవాళ్ళదే గెలుపు. వాళ్ళు పనిలో ఉండగా ఒకటి దాటించు|முதல்ல 3 எடுத்தா வெற்றி. அவங்க கவனிக்காதப்போ ஒண்ணைத் தாண்ட விடு|પહેલાં 3 કરે તે જીતે. એ રોકાયેલા હોય ત્યારે એક પાર કરો
Past Adam: your point|تجاوزت آدم: النقطة لك|越过亚当：你得分|Pasó a Adam: punto tuyo|Adam l’a manquée : point pour toi|Passou pelo Adam: ponto seu|एडम के पार: अंक तुम्हारा|অ্যাডামকে পেরিয়ে গেল: পয়েন্ট তোমার|ॲडमला चुकवलं: गुण तुमचा|ఆడమ్‌ను దాటింది: పాయింట్ నీదే|ஆடமைத் தாண்டியது: புள்ளி உனக்கு|એડમને પાર: પૉઇન્ટ તમારો
Past Theo: your point|تجاوزت ثيو: النقطة لك|越过西奥：你得分|Pasó a Theo: punto tuyo|Theo l’a manquée : point pour toi|Passou pelo Theo: ponto seu|थियो के पार: अंक तुम्हारा|থিওকে পেরিয়ে গেল: পয়েন্ট তোমার|थिओला चुकवलं: गुण तुमचा|థియోను దాటింది: పాయింట్ నీదే|தியோவைத் தாண்டியது: புள்ளி உனக்கு|થિયોને પાર: પૉઇન્ટ તમારો
You were hit: their point|أصابتك: النقطة لهما|你被打中了：他们得分|Te ha dado: punto suyo|Tu es touché : point pour eux|Acertou você: ponto deles|तुम्हें लगी: अंक उनका|তোমার গায়ে লাগল: পয়েন্ট ওদের|तुम्हाला लागला: गुण त्यांचा|నీకు తగిలింది: పాయింట్ వాళ్ళది|உன் மேல பட்டது: புள்ளி அவங்களுக்கு|તમને વાગ્યો: પૉઇન્ટ એમનો
You win the round|فزت بالجولة|这一轮你赢了|Ganas la ronda|Tu gagnes la manche|Você ganhou a rodada|यह दौर तुम जीते|এই দফা তুমি জিতলে|ही फेरी तुम्ही जिंकलात|ఈ రౌండ్ నీదే|இந்தச் சுற்று உனக்கே|આ દાવ તમે જીત્યા
They win the round|فازا بالجولة|这一轮他们赢了|Ellos ganan la ronda|Ils gagnent la manche|Eles ganharam a rodada|यह दौर वे जीते|এই দফা ওরা জিতল|ही फेरी ते जिंकले|ఈ రౌండ్ వాళ్ళది|இந்தச் சுற்று அவங்களுக்கு|આ દાવ એ જીત્યા
Set it down gently|أنزلها بهدوء|轻轻放下|Bájala con cuidado|Repose-la doucement|Abaixe com cuidado|धीरे से नीचे रखो|আস্তে নামাও|हळूच खाली ठेवा|నెమ్మదిగా దించు|மெதுவா கீழே இறக்கு|ધીમેથી નીચે મૂકો
You|أنت|你|Tú|Toi|Você|तुम|তুমি|तुम्ही|నువ్వు|நீ|તમે
Brothers|الأخوان|兄弟俩|Hermanos|Les frères|Irmãos|भाई|দুই ভাই|भाऊ|అన్నదమ్ములు|சகோதரர்கள்|ભાઈઓ
Maia|مايا|玛雅|Maia|Maia|Maia|माया|মায়া|माया|మాయా|மாயா|માયા
Adam|آدم|亚当|Adam|Adam|Adam|एडम|অ্যাডাম|ॲडम|ఆడమ్|ஆடம்|એડમ
Theo|ثيو|西奥|Theo|Theo|Theo|थियो|থিও|थिओ|థియో|தியோ|થિયો
Jonas|يوناس|约纳斯|Jonas|Jonas|Jonas|योनास|ইয়োনাস|योनास|యోనాస్|யோனாஸ்|યોનાસ
Leo|ليو|莱奥|Leo|Leo|Leo|लियो|লিও|लिओ|లియో|லியோ|લિયો
Lina|لينا|莉娜|Lina|Lina|Lina|लीना|লিনা|लीना|లీనా|லீனா|લીના
Mr Brandt|السيد براندت|布兰特先生|Señor Brandt|M. Brandt|Seu Brandt|ब्रांट जी|ব্রান্ট সাহেব|ब्रांट साहेब|బ్రాంట్ గారు|பிராண்ட் ஐயா|બ્રાન્ટભાઈ
The shell|القذيفة|炮弹|El proyectil|L’obus|O projétil|गोला|গোলা|तोफगोळा|ఫిరంగి గుండు|பீரங்கி குண்டு|તોપનો ગોળો
Belmar at war|بلمار في الحرب|贝尔马开战了|Belmar en guerra|Belmar en guerre|Belmar em guerra|जंग में बेलमार|যুদ্ধে বেলমার|युद्धात बेलमार|యుద్ధంలో బెల్మార్|போரில் பெல்மார்|યુદ્ધમાં બેલમાર
Three-ball|ثلاث كرات|三个球|Tres pelotas|Trois balles|Três bolas|तीन गेंदें|তিন বল|तीन चेंडू|మూడు బంతులు|மூணு பந்து|ત્રણ દડા
Up we go|إلى فوق|升起来|Hacia arriba|On s’envole|Lá vamos nós|ऊपर चले|উপরে চলি|चला वर|పైకి పోదాం|மேலே போவோம்|ચાલો ઉપર
Three shots|ثلاث طلقات|三声枪响|Tres disparos|Trois coups de feu|Três tiros|तीन गोलियाँ|তিনটে গুলি|तीन गोळ्या|మూడు తూటాలు|மூணு தோட்டா|ત્રણ ગોળી
Carrying Theo|حمل ثيو|抬着西奥|Llevando a Theo|Porter Theo|Carregando Theo|थियो को उठाकर|থিওকে নিয়ে|थिओला नेताना|థియోని మోస్తూ|தியோவைத் தூக்கி|થિયોને લઈને
The letter|الرسالة|信|La carta|La lettre|A carta|चिट्ठी|চিঠি|पत्र|ఉత్తరం|கடிதம்|પત્ર
You live in Belmar, a small town beside a gorge, with your little sister Maia.|تعيش في بلمار، بلدة صغيرة على حافة وادٍ عميق، مع أختك الصغيرة مايا.|你和妹妹玛雅住在贝尔马，峡谷边的一座小镇。|Vives en Belmar, un pueblo al borde de un barranco, con tu hermana pequeña Maia.|Tu vis à Belmar, une petite ville au bord d’une gorge, avec ta petite sœur Maia.|Você mora em Belmar, uma cidadezinha à beira de um desfiladeiro, com sua irmã mais nova, Maia.|तुम बेलमार में रहते हो, गहरी घाटी के किनारे एक छोटा शहर। साथ में है छोटी बहन माया।|তুমি থাকো বেলমারে, গভীর খাদের ধারে ছোট্ট এক শহরে। সঙ্গে থাকে ছোট বোন মায়া।|तुम्ही बेलमारमध्ये राहता, खोल दरीच्या काठावरचं छोटं गाव. सोबत आहे धाकटी बहीण माया.|నువ్వు లోతైన లోయ పక్కన ఉన్న చిన్న ఊరు బెల్మార్‌లో ఉంటావు. నీతో పాటు చెల్లి మాయా.|ஆழமான பள்ளத்தாக்கு ஓரத்துல இருக்கற சின்ன ஊர் பெல்மார். அங்க நீயும் தங்கச்சி மாயாவும் இருக்கீங்க.|તમે ઊંડી ખીણની ધારે આવેલા નાના ગામ બેલમારમાં રહો છો. સાથે છે નાની બહેન માયા.
Your two thumbs are your two hands.|إبهاماك هما يداك.|你的两个拇指，就是你的两只手。|Tus dos pulgares son tus dos manos.|Tes deux pouces sont tes deux mains.|Seus dois polegares são suas duas mãos.|तुम्हारे दो अँगूठे ही तुम्हारे दो हाथ हैं।|তোমার দুটো বুড়ো আঙুলই তোমার দুটো হাত।|तुमचे दोन अंगठे म्हणजेच तुमचे दोन हात.|నీ రెండు బొటనవేళ్ళే నీ రెండు చేతులు.|உன் ரெண்டு கட்டைவிரல்தான் உன் ரெண்டு கை.|તમારા બે અંગૂઠા એ જ તમારા બે હાથ.
Something flies at you: press and stay down. That hand holds it.|شيء يطير نحوك: اضغط ولا ترفع إصبعك. تلك اليد تمسكه.|有东西飞来：按住别松，那只手就抓住它。|Algo vuela hacia ti: pulsa y no sueltes. Esa mano lo sujeta.|Quelque chose vole vers toi : appuie et reste appuyé. Cette main le tient.|Algo voa na sua direção: aperte e não solte. Essa mão segura.|कुछ तुम्हारी ओर उड़ता आए: दबाओ और दबाए रखो। वह हाथ उसे थाम लेता है।|কিছু তোমার দিকে উড়ে এলে চেপে ধরে রাখো। ওই হাতটাই সেটা ধরে রাখে।|काही तुमच्याकडे उडत आलं की दाबा आणि दाबून ठेवा. तो हात ते धरतो.|ఏదైనా నీ వైపు ఎగిరొస్తే నొక్కి పట్టుకో. ఆ చెయ్యి దాన్ని ఆపుతుంది.|ஏதாவது உன்னை நோக்கிப் பறந்து வந்தா அழுத்திப் பிடி. அந்தக் கை அதைப் பிடிச்சுக்கும்.|કંઈક તમારી તરફ ઊડતું આવે તો દબાવો અને દબાવી રાખો. એ હાથ એને પકડી રાખે છે.
Lift your thumb, and it flies on.|ارفع إبهامك، فيكمل طيرانه.|松开拇指，它就接着飞。|Levanta el pulgar y sigue volando.|Lève le pouce, et ça repart.|Levante o polegar, e ele segue voando.|अँगूठा उठाओ, और वह आगे उड़ जाता है।|আঙুল তুললেই সেটা আবার উড়ে যায়।|अंगठा उचलला की ते पुढे उडतं.|వేలు తీస్తే అది మళ్ళీ ఎగిరిపోతుంది.|விரலை எடுத்தா அது மறுபடி பறந்து போயிடும்.|અંગૂઠો ઉપાડો, એટલે એ આગળ ઊડી જાય.
Hands empty: the left thumb walks, the right one looks round.|ويداك فارغتان: الإبهام الأيسر للمشي، والأيمن للنظر حولك.|两手空着时：左拇指走路，右拇指看四周。|Con las manos libres: el pulgar izquierdo camina, el derecho mira.|Les mains vides : le pouce gauche marche, le droit regarde.|De mãos livres: o polegar esquerdo anda, o direito olha em volta.|हाथ खाली हों तो बायाँ अँगूठा चलाता है, दायाँ इधर-उधर देखता है।|হাত খালি থাকলে বাঁ আঙুলে হাঁটো, ডান আঙুলে চারদিক দেখো।|हात रिकामे असतील तर डावा अंगठा चालतो, उजवा आजूबाजूला बघतो.|చేతులు ఖాళీగా ఉన్నప్పుడు ఎడమ వేలితో నడువు, కుడి వేలితో చుట్టూ చూడు.|கை காலியா இருந்தா இடது விரல் நடக்கும், வலது விரல் சுத்திப் பார்க்கும்.|હાથ ખાલી હોય ત્યારે ડાબો અંગૂઠો ચલાવે, જમણો આસપાસ જુએ.
Loading. The first time takes a little longer.|يتم التحميل. أول مرة تأخذ وقتاً أطول قليلاً.|正在加载。第一次会久一点。|Cargando. La primera vez tarda un poco más.|Chargement. La première fois, c’est un peu plus long.|Carregando. Na primeira vez demora um pouco mais.|लोड हो रहा है। पहली बार थोड़ा ज़्यादा समय लगता है।|লোড হচ্ছে। প্রথমবার একটু বেশি সময় লাগে।|लोड होतंय. पहिल्यांदा थोडा जास्त वेळ लागतो.|లోడ్ అవుతోంది. మొదటిసారి కొంచెం ఎక్కువ టైమ్ పడుతుంది.|லோட் ஆகுது. முதல் தடவை கொஞ்சம் நேரம் ஆகும்.|લોડ થાય છે. પહેલી વાર થોડી વધારે વાર લાગે છે.
Tap to begin|اكبس لتبدأ|点一下开始|Toca para empezar|Touche pour commencer|Toque para começar|शुरू करने के लिए दबाओ|শুরু করতে চাপো|सुरू करायला दाबा|మొదలుపెట్టడానికి నొక్కు|ஆரம்பிக்க தட்டு|શરૂ કરવા દબાવો
Paused|توقّف مؤقت|暂停|Pausa|Pause|Pausa|रुका हुआ|থেমে আছে|थांबलंय|ఆగింది|நிறுத்தியிருக்கு|અટકાવ્યું છે
Pause|إيقاف مؤقت|暂停|Pausar|Pause|Pausar|रोको|থামাও|थांबवा|ఆపు|நிறுத்து|અટકાવો
Go on|أكمل|继续|Seguir|Continuer|Continuar|आगे चलो|চালিয়ে যাও|पुढे चला|కొనసాగించు|தொடரு|આગળ વધો
Settings|الإعدادات|设置|Ajustes|Réglages|Ajustes|सेटिंग्स|সেটিংস|सेटिंग्ज|సెట్టింగ్స్|செட்டிங்ஸ்|સેટિંગ્સ
Start this part again|أعد هذا الجزء من أوله|这一段重新开始|Empezar esta parte de nuevo|Recommencer cette partie|Recomeçar esta parte|यह हिस्सा फिर से|এই অংশটা আবার শুরু|हा भाग पुन्हा सुरू करा|ఈ భాగం మళ్ళీ మొదటి నుంచి|இந்தப் பகுதியை மறுபடி ஆரம்பி|આ ભાગ ફરી શરૂ કરો
From the beginning|من البداية|从头开始|Desde el principio|Depuis le début|Do começo|शुरू से|একদম শুরু থেকে|अगदी सुरुवातीपासून|మొదటి నుంచి|ஆரம்பத்திலிருந்து|શરૂઆતથી
Choose a part|اختر جزءاً|选一段|Elegir una parte|Choisir une partie|Escolher uma parte|कोई हिस्सा चुनो|একটা অংশ বেছে নাও|एक भाग निवडा|ఒక భాగం ఎంచుకో|ஒரு பகுதியைத் தேர்ந்தெடு|એક ભાગ પસંદ કરો
Credits|فريق العمل|制作名单|Créditos|Crédits|Créditos|बनाने वाले|যারা বানিয়েছে|बनवणारे|తయారు చేసినవాళ్ళు|உருவாக்கியவங்க|બનાવનારા
Back|رجوع|返回|Volver|Retour|Voltar|वापस|ফিরে যাও|मागे|వెనక్కి|பின்னாடி|પાછા
Now|الآن|现在|Ahora|Maintenant|Agora|अभी|এখন|आत्ता|ఇప్పుడు|இப்போ|અત્યારે
Language|اللغة|语言|Idioma|Langue|Idioma|भाषा|ভাষা|भाषा|భాష|மொழி|ભાષા
Hold with one tap|الإمساك بلمسة واحدة|点一下就抓住|Sujetar con un toque|Tenir d’une touche|Segurar com um toque|एक बार दबाकर पकड़ना|এক চাপে ধরা|एकदा दाबून धरणं|ఒక్క నొక్కుతో పట్టుకోవడం|ஒரே தட்டில் பிடிக்க|એક વાર દબાવીને પકડવું
A tap closes the hand, another tap opens it.|لمسة تغلق اليد، ولمسة أخرى تفتحها.|点一下握住，再点一下松开。|Un toque cierra la mano, otro la abre.|Une touche ferme la main, une autre l’ouvre.|Um toque fecha a mão, outro abre.|एक बार दबाने से हाथ बंद, फिर दबाने से खुला।|একবার চাপলে হাত বন্ধ, আবার চাপলে খোলা।|एकदा दाबलं की हात मिटतो, पुन्हा दाबलं की उघडतो.|ఒకసారి నొక్కితే చెయ్యి మూసుకుంటుంది, మళ్ళీ నొక్కితే తెరుచుకుంటుంది.|ஒரு தட்டுல கை மூடும், இன்னொரு தட்டுல திறக்கும்.|એક વાર દબાવો તો હાથ બંધ, ફરી દબાવો તો ખૂલે.
Show the way|إظهار الطريق|显示路线|Mostrar el camino|Montrer le chemin|Mostrar o caminho|रास्ता दिखाओ|পথ দেখাও|वाट दाखवा|దారి చూపించు|வழி காட்டு|રસ્તો બતાવો
A thin line on the ground when you stand still.|خط رفيع على الأرض حين تقف مكانك.|你站着不动时，地上会出现一条细线。|Una línea fina en el suelo cuando te quedas quieto.|Une ligne fine au sol quand tu t’arrêtes.|Uma linha fina no chão quando você fica parado.|जब तुम रुके रहो, ज़मीन पर एक पतली रेखा।|তুমি দাঁড়িয়ে থাকলে মাটিতে একটা সরু দাগ।|तुम्ही थांबलात की जमिनीवर एक बारीक रेघ.|నువ్వు ఆగి ఉన్నప్పుడు నేల మీద ఒక సన్నని గీత.|நீ சும்மா நின்னா தரையில ஒரு மெல்லிய கோடு.|તમે ઊભા રહો ત્યારે જમીન પર એક પાતળી લીટી.
Music|الموسيقى|音乐|Música|Musique|Música|संगीत|গান-বাজনা|संगीत|సంగీతం|இசை|સંગીત
Sounds|الأصوات|声音|Sonidos|Sons|Sons|आवाज़ें|আওয়াজ|आवाज|శబ్దాలు|சத்தங்கள்|અવાજો
Voices|أصوات الكلام|人物声音|Voces|Voix|Vozes|लोगों की आवाज़|কথার আওয়াজ|बोलण्याचा आवाज|మాటల శబ్దం|பேச்சு சத்தம்|બોલવાનો અવાજ
Captions|الكلام المكتوب|字幕|Subtítulos|Sous-titres|Legendas|लिखे हुए बोल|লেখায় কথা|लिहिलेले संवाद|రాతలో మాటలు|எழுத்துல பேச்சு|લખેલા સંવાદ
Camera speed|سرعة الكاميرا|镜头速度|Velocidad de cámara|Vitesse de la caméra|Velocidade da câmera|कैमरे की रफ़्तार|ক্যামেরার গতি|कॅमेऱ्याचा वेग|కెమెరా వేగం|கேமரா வேகம்|કેમેરાની ઝડપ
Thumb up looks|الإبهام لأعلى ينظر|拇指上滑时看|Pulgar arriba mira|Pouce vers le haut|Polegar para cima olha|अँगूठा ऊपर तो नज़र|আঙুল উপরে তুললে দেখবে|अंगठा वर नेला की नजर|వేలు పైకి జరిపితే చూపు|விரல் மேலே போனா பார்வை|અંગૂઠો ઉપર કરો તો નજર
Up|لأعلى|上|Arriba|Haut|Cima|ऊपर|উপরে|वर|పైకి|மேலே|ઉપર
Down|لأسفل|下|Abajo|Bas|Baixo|नीचे|নিচে|खाली|కిందకి|கீழே|નીચે
Text and buttons|حجم الكلام والأزرار|文字和按钮大小|Texto y botones|Texte et boutons|Texto e botões|अक्षर और बटन|লেখা আর বোতাম|अक्षरं आणि बटणं|అక్షరాలు, బటన్లు|எழுத்தும் பட்டனும்|અક્ષર અને બટન
Shaking picture|اهتزاز الصورة|画面抖动|Imagen que tiembla|Image qui tremble|Imagem que treme|काँपती तस्वीर|ছবি কাঁপা|थरथरणारं चित्र|కదిలే తెర|படம் நடுங்குவது|ધ્રૂજતું ચિત્ર
On|نعم|开|Sí|Oui|Sim|चालू|চালু|चालू|ఆన్|ஆன்|ચાલુ
Off|لا|关|No|Non|Não|बंद|বন্ধ|बंद|ఆఫ్|ஆஃப்|બંધ
Less|أقل|减少|Menos|Moins|Menos|कम|কম|कमी|తక్కువ|குறை|ઓછું
More|أكثر|增加|Más|Plus|Mais|ज़्यादा|বেশি|जास्त|ఎక్కువ|அதிகம்|વધારે
A game by Wavecairn Games.|لعبة من Wavecairn Games.|Wavecairn Games 出品。|Un juego de Wavecairn Games.|Un jeu de Wavecairn Games.|Um jogo da Wavecairn Games.|Wavecairn Games का एक खेल।|Wavecairn Games-এর একটি খেলা।|Wavecairn Games चा एक खेळ.|Wavecairn Games వారి ఆట.|Wavecairn Games உருவாக்கிய விளையாட்டு.|Wavecairn Games ની એક રમત.
Try again|حاول مرة ثانية|再试一次|Intentar de nuevo|Réessayer|Tentar de novo|फिर से कोशिश करो|আবার চেষ্টা করো|पुन्हा प्रयत्न करा|మళ్ళీ ప్రయత్నించు|மறுபடி முயற்சி பண்ணு|ફરી પ્રયત્ન કરો
Your phone ran short of memory. Close other apps, then try again.|ذاكرة هاتفك امتلأت. أغلق التطبيقات الأخرى ثم حاول مرة ثانية.|手机内存不够了。请关掉其他应用，再试一次。|Tu teléfono se quedó sin memoria. Cierra otras apps e inténtalo de nuevo.|Ton téléphone manque de mémoire. Ferme les autres applis, puis réessaie.|Seu celular ficou sem memória. Feche outros apps e tente de novo.|फ़ोन की मेमोरी कम पड़ गई। बाकी ऐप बंद करके फिर कोशिश करो।|ফোনের মেমরি কম পড়েছে। অন্য অ্যাপ বন্ধ করে আবার চেষ্টা করো।|फोनची मेमरी कमी पडली. बाकीचे ॲप बंद करून पुन्हा प्रयत्न करा.|ఫోన్‌లో మెమరీ సరిపోలేదు. వేరే యాప్‌లు మూసేసి మళ్ళీ ప్రయత్నించు.|போன்ல மெமரி பத்தல. மத்த ஆப்களை மூடிட்டு மறுபடி முயற்சி பண்ணு.|ફોનની મેમરી ઓછી પડી. બીજી એપ બંધ કરીને ફરી પ્રયત્ન કરો.
Nothing has come in for a while. Check your connection.|لم يصل شيء منذ فترة. تأكد من الإنترنت عندك.|好一会儿没有收到数据了。请检查网络。|Hace rato que no llega nada. Revisa tu conexión.|Rien n’arrive depuis un moment. Vérifie ta connexion.|Faz um tempo que não chega nada. Veja sua conexão.|काफ़ी देर से कुछ नहीं आया। अपना इंटरनेट देख लो।|অনেকক্ষণ কিছু আসেনি। তোমার ইন্টারনেট দেখো।|बराच वेळ काहीच आलं नाही. तुमचं इंटरनेट बघा.|చాలాసేపటి నుంచి ఏమీ రాలేదు. నీ ఇంటర్నెట్ చూసుకో.|ரொம்ப நேரமா எதுவும் வரல. உன் இன்டர்நெட்டைப் பாரு.|ઘણી વારથી કંઈ આવ્યું નથી. તમારું ઇન્ટરનેટ જોઈ લો.
Something went wrong. Your place in the story is saved.|حدث خطأ ما. مكانك في القصة محفوظ.|出了点问题。你的进度已经保存。|Algo ha fallado. Tu punto en la historia está guardado.|Il y a eu un problème. Ta place dans l’histoire est gardée.|Algo deu errado. Seu ponto na história está salvo.|कुछ गड़बड़ हो गई। कहानी में तुम्हारी जगह सुरक्षित है।|কিছু একটা গোলমাল হয়েছে। গল্পে তুমি যেখানে ছিলে, তা রাখা আছে।|काहीतरी बिघडलं. गोष्टीतली तुमची जागा जपून ठेवली आहे.|ఏదో తప్పు జరిగింది. కథలో నువ్వు ఉన్న చోటు భద్రంగా ఉంది.|ஏதோ தப்பாயிடுச்சு. கதையில நீ இருந்த இடம் பத்திரமா இருக்கு.|કંઈક ગરબડ થઈ. વાર્તામાં તમારી જગ્યા સચવાયેલી છે.
The radio|الراديو|收音机|La radio|La radio|O rádio|रेडियो|রেডিও|रेडिओ|రేడియో|ரேடியோ|રેડિયો
Come back tomorrow. She has something to say every day.|ارجع غدًا. عندها كل يوم شيء تقوله.|明天再来。她每天都有话要说。|Vuelve mañana. Cada día tiene algo que decir.|Reviens demain. Elle a quelque chose à dire chaque jour.|Volte amanhã. Ela tem algo a dizer todo dia.|कल फिर आना। वह रोज़ कुछ कहती है।|কাল আবার এসো। ও রোজ কিছু বলে।|उद्या परत या. ती रोज काहीतरी सांगते.|రేపు మళ్ళీ రండి. ఆమె రోజూ ఏదో ఒకటి చెబుతుంది.|நாளை மறுபடி வா. அவள் தினமும் ஏதாவது சொல்வாள்.|કાલે પાછા આવજો. એ રોજ કંઈક કહે છે.
That was all for today.|هذا كل شيء اليوم.|今天就这些了。|Eso es todo por hoy.|C'est tout pour aujourd'hui.|Por hoje é só.|आज के लिए बस इतना।|আজ এটুকুই।|आजच्यापुरतं एवढंच.|ఈరోజుకి ఇంతే.|இன்றைக்கு இவ்வளவுதான்.|આજે બસ આટલું જ.
Three-ball|ثلاث كرات|三个球|Tres pelotas|Trois balles|Três bolas|तीन गेंदें|তিন বল|तीन चेंडू|మూడు బంతులు|மூன்று பந்துகள்|ત્રણ દડા
Adam's count: {n} in a row. He wants 41.|عدّ آدم: {n} على التوالي. يريد 41.|亚当数到：连续 {n} 次。他要 41 次。|La cuenta de Adam: {n} seguidas. Quiere 41.|Adam a compté : {n} d'affilée. Il en veut 41.|Adam contou: {n} seguidas. Ele quer 41.|एडम की गिनती: लगातार {n}। उसे 41 चाहिए।|অ্যাডামের গোনা: পরপর {n}। ও চায় 41।|ॲडमची मोजणी: सलग {n}. त्याला 41 हवेत.|ఆడమ్ లెక్క: వరుసగా {n}. అతనికి 41 కావాలి.|ஆடமின் கணக்கு: தொடர்ந்து {n}. அவனுக்கு 41 வேண்டும்.|ઍડમની ગણતરી: સળંગ {n}. એને 41 જોઈએ.
Win, and Theo tells his secret|اربح، فيخبرك ثيو بسرّه|赢了，西奥就说出他的秘密|Gana, y Theo cuenta su secreto|Gagne, et Theo dira son secret|Ganhe, e Theo conta o segredo|जीतो, तो थियो अपना राज़ बताएगा|জিতলে থিও তার গোপন কথা বলবে|जिंका, मग थिओ त्याचं गुपित सांगेल|గెలిస్తే థియో తన రహస్యం చెబుతాడు|ஜெயித்தால் தியோ தன் ரகசியத்தைச் சொல்வான்|જીતો, તો થિયો એનું રહસ્ય કહેશે
Next: The man with one hand. We're still building it.|التالي: الرجل ذو اليد الواحدة. ما زلنا نبنيه.|下一段：只用一只手的人。我们还在做。|Lo siguiente: El hombre de una mano. Aún lo estamos haciendo.|La suite : L'homme à une main. Nous y travaillons encore.|A seguir: O homem de uma mão. Ainda estamos fazendo.|आगे: एक हाथ वाला आदमी। हम अभी इसे बना रहे हैं।|এরপর: এক হাতের মানুষ। আমরা এখনও বানাচ্ছি।|पुढे: एका हाताचा माणूस. आम्ही अजून बनवतोय.|తర్వాత: ఒంటిచేతి మనిషి. ఇంకా తయారుచేస్తున్నాం.|அடுத்து: ஒற்றைக் கை மனிதர். இன்னும் செய்துகொண்டிருக்கிறோம்.|આગળ: એક હાથવાળો માણસ. અમે હજી બનાવીએ છીએ.
Take Theo home|خذ ثيو إلى البيت|送西奥回家|Lleva a Theo a casa|Ramène Theo chez lui|Leve Theo para casa|थियो को घर ले चलो|থিওকে বাড়ি নিয়ে চলো|थिओला घरी न्या|థియోను ఇంటికి తీసుకెళ్ళు|தியோவை வீட்டுக்குக் கொண்டு போ|થિયોને ઘરે લઈ જાઓ
Go outside with Maia|اخرج مع مايا|和玛雅一起出去|Sal con Maia|Sors avec Maia|Saia com Maia|माया के साथ बाहर जाओ|মায়ার সঙ্গে বাইরে যাও|मायासोबत बाहेर जा|మాయాతో బయటికి వెళ్ళు|மாயாவுடன் வெளியே போ|માયા સાથે બહાર જાઓ
Carry the planks to the wall|احمل الألواح إلى السور|把木板搬到城墙去|Lleva las tablas a la muralla|Porte les planches au rempart|Leve as tábuas até a muralha|तख़्ते दीवार तक ले चलो|তক্তাগুলো প্রাচীর পর্যন্ত নিয়ে চলো|फळ्या तटबंदीपर्यंत न्या|పలకలను కోట గోడ దగ్గరికి తీసుకెళ్ళు|பலகைகளை மதிலுக்குக் கொண்டு போ|પાટિયાં કોટની દીવાલ સુધી લઈ જાઓ
Theo is calling. Go to the workshop|ثيو ينادي. اذهب إلى الورشة|西奥在喊你。去工坊|Theo llama. Ve al taller|Theo appelle. Va à l'atelier|Theo está chamando. Vá à oficina|थियो बुला रहा है। कारख़ाने जाओ|থিও ডাকছে। কারখানায় যাও|थिओ हाक मारतोय. कार्यशाळेत जा|థియో పిలుస్తున్నాడు. వర్క్‌షాప్‌కు వెళ్ళు|தியோ கூப்பிடுகிறான். பட்டறைக்குப் போ|થિયો બોલાવે છે. વર્કશોપમાં જાઓ
Theo is dead. Carry him home|مات ثيو. احمله إلى البيت|西奥死了。送他回家|Theo ha muerto. Llévalo a casa|Theo est mort. Ramène-le chez lui|Theo morreu. Leve-o para casa|थियो मर गया। उसे घर ले चलो|থিও মারা গেছে। ওকে বাড়ি নিয়ে চলো|थिओ गेला. त्याला घरी न्या|థియో చనిపోయాడు. అతన్ని ఇంటికి తీసుకెళ్ళు|தியோ இறந்துவிட்டான். அவனை வீட்டுக்குக் கொண்டு போ|થિયો મરી ગયો. એને ઘરે લઈ જાઓ
Slide up to walk|اسحب للأعلى لتمشي|向上滑动行走|Desliza hacia arriba para andar|Glisse vers le haut pour marcher|Deslize para cima para andar|चलने के लिए ऊपर सरकाओ|হাঁটতে উপরে টানো|चालायला वर सरकवा|నడవడానికి పైకి జరుపు|நடக்க மேலே நகர்த்து|ચાલવા ઉપર સરકાવો
LIFT, THEN PRESS|ارفع ثم اضغط|先松开，再按|LEVANTA Y PULSA|LÈVE, PUIS APPUIE|SOLTE E APERTE|उठाओ, फिर दबाओ|তোলো, তারপর চাপো|उचला, मग दाबा|ఎత్తి, మళ్ళీ నొక్కు|எடுத்து, பிறகு அழுத்து|ઉઠાવો, પછી દબાવો
Look round|انظر حولك|转头看看|Mira alrededor|Regarde autour|Olhe em volta|इधर देखो|ঘুরে তাকাও|वळून बघा|తిరిగి చూడు|திரும்பிப் பார்|ફરીને જુઓ
KNOCK|اطرق|敲|TOCAR|FRAPPER|BATER|खटखटाओ|টোকা|टकटक|తట్టు|தட்டு|ટકોરો
`;
const T = new Map<string, string[]>(); for (const l of TABLE.trim().split('\n')) { const [en, ...x] = l.split('|'); T.set(en, x); }
/** all English words, for the check */ export const ALL = [...T.keys()]; export const LANGS = Object.keys(NAMES) as Lang[];
const isLang = (c: string | null | undefined): c is Lang => !!c && c in NAMES;
/** asked for in the address, else his own choice, else the first language of his phone that we have */
function first(): Lang { const a = new URLSearchParams(location.search).get('lang'); if (isLang(a)) return a; try { const c = localStorage.getItem('tw.lang'); if (isLang(c)) return c; } catch { /* private window */ } for (const l of navigator.languages ?? [navigator.language]) { const c = l.slice(0, 2).toLowerCase(); if (isLang(c)) return c; } return 'en'; }
let now: Lang = first();
/** more words, for later scenes: English|ar|zh|es|fr|pt|hi|bn|mr|te|ta|gu, one a line */ export const addWords = (table: string) => { for (const l of table.trim().split('\n')) { const [en, ...x] = l.split('|'); if (en && !T.has(en)) T.set(en, x); } };
/** these English words in the player's language */
export function tr(en: string, l: Lang = now) { if (l === 'en') return en; return T.get(en)?.[ORDER.indexOf(l)] ?? en; }
export const lang = () => now; const dress = () => { document.documentElement.lang = now; }; dress();
export function setLang(l: string, keep = true) { if (!isLang(l) || l === now) return; now = l; if (keep) try { localStorage.setItem('tw.lang', l); } catch { /* private window */ } dress(); document.querySelectorAll<HTMLElement>('[data-w]').forEach((e) => { e.textContent = tr(e.dataset.w!); }); document.querySelectorAll<HTMLElement>('[data-a]').forEach((e) => { e.setAttribute('aria-label', tr(e.dataset.a!)); }); dispatchEvent(new Event('tw:lang')); }
export const onLang = (f: () => void) => addEventListener('tw:lang', f);
/** words in a page: they change by themselves when the language does */
export const w = (en: string, tag = 'span', cls = '') => `<${tag} data-w="${en}"${cls ? ` class="${cls}"` : ''}>${tr(en)}</${tag}>`;
/** the same for what only a screen reader says */ export const aria = (en: string) => `data-a="${en}" aria-label="${tr(en)}"`;
/** puts words into an element that is there already */ export const say = (e: HTMLElement, en: string) => { if (e.dataset.w === en) return; e.dataset.w = en; e.textContent = en && tr(en); };
