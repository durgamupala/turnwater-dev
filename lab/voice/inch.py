"""the sayings move to An Inch: its people, its places, its buttons (deeds.ts) and its own words for them (ui/words.ts, all twelve languages)"""
import re, subprocess, json
L = ['en','ar','zh','es','fr','pt','hi','bn','mr','te','ta','gu']
NEW = '''
hold
en hold it | catch it | stop it | hold it with your hand | hold it with both hands | don't let go | grab it out of the air | both hands
ar امسكها | مسكها | وقفها | امسكها بايدك | امسكها بايديك التنتين | لا تتركها | لقطها | بايديك
zh 抓住它 | 接住 | 挡住它 | 用手抓住 | 两只手抓住 | 别松手 | 抓紧了 | 两只手
es sujétala | atrápala | agárrala fuerte | párala con la mano | con las dos manos | no la sueltes | aguántala | aguanta
fr tiens-la | attrape-la | retiens-la | arrête-la avec ta main | à deux mains | ne lâche pas | tiens bon | les deux mains
pt segura | agarra ela | segura firme | para ela com a mão | com as duas mãos | não solta | aguenta aí | segura isso
hi पकड़ लो इसे | थामो | थाम ले | हाथ से रोको | दोनों हाथों से पकड़ो | छोड़ना मत | पकड़े रहो | रोको इसे
bn ধরে রাখো | ধরে ফেলো | ওটাকে আটকাও | হাত দিয়ে আটকাও | দুই হাতে ধরো | ছেড়ো না | শক্ত করে ধরো | দুই হাতে
mr धरून ठेव | पकड त्याला | अडव त्याला | हाताने अडव | दोन्ही हातांनी धर | सोडू नको | घट्ट धर | झेल
te పట్టుకో దాన్ని | గట్టిగా పట్టుకో | ఆపు దాన్ని | చేత్తో ఆపు | రెండు చేతులతో పట్టుకో | వదలకు | పట్టుకునే ఉండు | రెండు చేతులు
ta அதைப் பிடி | கெட்டியா பிடி | தடுத்து நிறுத்து | கையால தடு | ரெண்டு கையாலயும் பிடி | விடாதே | பிடிச்சுக்கோ | ரெண்டு கையால
gu પકડી રાખ | પકડી લે | રોક એને | હાથથી રોક | બંને હાથે પકડ | છોડતો નહીં | કસીને પકડ | ઝીલી લે
send
en send it back | throw it back at them | back at you | return it | let it fly | send them away
ar رجعها | رجعها الهم | ردها عليهم | خليها تطير | ابعتها لعندهم
zh 送回去 | 还给他们 | 弹回去 | 打回去 | 扔回去 | 让它飞回去
es devuélvela | devuélveselo | mándala de vuelta | regrésala | que se la queden
fr renvoie-la | renvoie-leur | retour à l'envoyeur | laisse-la repartir | rends-leur
pt devolve | manda de volta | joga de volta neles | devolve pra eles
hi वापस भेजो | वापस मारो | उन्हीं को लौटा दे | लौटा दो उनको
bn ফেরত পাঠাও | ফিরিয়ে দাও | ওদেরকেই ফেরত দাও | ওদের দিকে ছুড়ে দাও
mr परत पाठव | परत मार | त्यांनाच परत दे | परत फेक त्यांच्याकडे
te తిరిగి పంపు | వెనక్కి కొట్టు | వాళ్ళకే తిరిగి ఇచ్చెయ్ | వెనక్కి పంపు
ta திருப்பி அனுப்பு | திருப்பி அடி | அவங்களுக்கே திருப்பிக் கொடு | திருப்பி விடு
gu પાછી મોકલ | પાછી માર | એમને જ પાછી દે | પાછી ફેંક એમની તરફ
lift
en lift it | lift him up | pick him up | carry him | carry it
ar ارفعه | شيله معك | احمله على كتفك | ارفعها لفوق
zh 抬起来 | 把他抬起来 | 背着他 | 抱起来 | 扛着他
es levántalo | cárgalo | llévalo en brazos | álzalo
fr soulève-le | porte-le | porte-le dans tes bras | soulève ça
pt levanta ele | carrega ele | leva ele no colo | ergue isso
hi उसे उठाओ ऊपर | उसे कंधे पर उठा | उसे ढोओ | गोद में उठा लो
bn ওকে কোলে তোলো | ওকে কাঁধে নাও | ওকে বয়ে নিয়ে চলো | ওটা উঁচু করো
mr त्याला उचलून घे | त्याला खांद्यावर घे | वर उचल | त्याला वाहून ने
te అతన్ని ఎత్తు | అతన్ని ఎత్తుకో | భుజం మీద వేసుకో | పైకి ఎత్తు | మోసుకెళ్ళు
ta அவனைத் தூக்கு | தூக்கிக்கோ | தோள்ல தூக்கு | மேல தூக்கு | சுமந்துட்டுப் போ
gu એને ઊંચકી લે | ખભે ઊંચક | એને ઊંચકીને ચાલ | ઉપર ઊંચક
burn
en burn it | burn the letter | throw it in the fire | set fire to it
ar احرقها | احرق الرسالة | ارميها بالنار
zh 烧了它 | 把信烧掉 | 扔进火里
es quémala | quema la carta | échala al fuego
fr brûle-la | brûle la lettre | jette-la au feu
pt queima isso | queima a carta | joga no fogo
hi इसे जला दो | चिट्ठी जला दो | आग में डाल दो
bn পুড়িয়ে ফেলো | চিঠিটা পোড়াও | আগুনে ফেলে দাও
mr जाळून टाक | पत्र जाळ | आगीत टाक
te దాన్ని కాల్చెయ్యి | ఉత్తరం కాల్చు | మంటలో వెయ్
ta எரிச்சிடு | கடிதத்தை எரி | நெருப்புல போடு
gu બાળી નાખ | ચિઠ્ઠી બાળ | આગમાં નાખ
read
en read it | read the letter | what does it say | open the letter
ar اقرأها | اقرأ الرسالة | شو مكتوب فيها
zh 读一读 | 读信 | 上面写了什么 | 念给我听
es léela | lee la carta | qué dice la carta
fr lis-la | lis la lettre | qu'est-ce qui est écrit
pt lê isso | lê a carta | o que tá escrito
hi पढ़ो | चिट्ठी पढ़ो | इसमें क्या लिखा है
bn পড়ো ওটা | চিঠিটা পড়ো | কী লেখা আছে
mr वाच | पत्र वाच | काय लिहिलंय
te చదువు | ఉత్తరం చదువు | ఏం రాసుంది
ta படி அதை | கடிதத்தைப் படி | என்ன எழுதியிருக்கு
gu વાંચ | ચિઠ્ઠી વાંચ | શું લખ્યું છે
whistle
en whistle | give a whistle | whistle for them | show me the path
ar صفر | صفرلهم | اعمل صفرة
zh 吹口哨 | 吹个口哨 | 吹一声
es silba | pega un silbido | chifla
fr siffle | siffle un coup | donne un coup de sifflet
pt assobia | dá um assobio | assovia aí
hi सीटी बजा | सीटी मार | सीटी बजाओ ज़रा
bn শিস দাও | শিস বাজাও | একটা শিস দে
mr शिट्टी वाजव | शिट्टी मार | शीळ घाल
te ఈల వెయ్ | ఈల కొట్టు | విజిల్ వెయ్
ta விசில் அடி | விசில் போடு | சீட்டி அடி
gu સીટી વગાડ | સીટી માર | વ્હિસલ વગાડ
turn
en turn the knob | tune the radio | turn the radio | find the voice | turn it slowly
ar دور الراديو | لف المفتاح | دور على الصوت
zh 转旋钮 | 调收音机 | 找那个声音
es gira la perilla | mueve la radio | busca la voz | sintoniza la radio
fr tourne le bouton | règle la radio | cherche la voix
pt gira o botão | sintoniza o rádio | procura a voz
hi रेडियो घुमाओ | बटन घुमाओ | आवाज़ ढूँढो
bn রেডিও ঘোরাও | নবটা ঘোরাও | গলাটা খোঁজো
mr रेडिओ फिरव | बटण फिरव | तो आवाज शोध
te రేడియో తిప్పు | బటన్ తిప్పు | ఆ గొంతు వెతుకు
ta ரேடியோவைத் திருப்பு | பட்டனைத் திருப்பு | அந்தக் குரலைத் தேடு
gu રેડિયો ફેરવ | બટન ફેરવ | એ અવાજ શોધ
build
en build it | build a house | put up a wall | build here | build something
ar ابني | ابني بيت | عمر هون | ابني حيط
zh 盖房子 | 在这里建 | 造一堵墙 | 建起来
es construye | construye una casa | levanta un muro | hazlo aquí
fr construis | construis une maison | monte un mur | bâtis ici
pt constrói | constrói uma casa | levanta um muro | faz aqui
hi घर बनाओ | यहाँ बनाओ | दीवार खड़ी करो
bn বাড়ি বানাও | এখানে বানাও | দেয়াল তোলো
mr घर बांध | इथे बांध | भिंत उभार
te ఇల్లు కట్టు | ఇక్కడ కట్టు | గోడ కట్టు
ta வீடு கட்டு | இங்கே கட்டு | சுவர் எழுப்பு
gu ઘર બાંધ | અહીં બાંધ | દીવાલ ચણ
buy
en buy it | buy the flour | I'll take it how much | get some flour | how much is it
ar اشتري | اشتري طحين | بكم هاد | قديش حقه
zh 买 | 买面粉 | 多少钱 | 我要买这个
es cómpralo | compra harina | cuánto cuesta | cuánto es
fr achète-le | achète de la farine | c'est combien | combien ça coûte
pt compra | compra farinha | quanto custa | quanto é
hi ख़रीद लो | आटा ख़रीदो | कितने का है | मोल लो
bn কিনে নাও | আটা কেনো | দাম কত | কত দাম
mr विकत घे | पीठ विकत घे | कितीला आहे | किंमत काय
te కొనుక్కో | పిండి కొను | ఎంత | ధర ఎంత
ta வாங்கு அதை | மாவு வாங்கு | எவ்வளவு | விலை என்ன
gu ખરીદી લે | લોટ ખરીદ | કેટલાનું છે | ભાવ શું છે
river
en to the river | throw it in the river | into the water | take it to the water
ar عالنهر | ارميها بالنهر | بالمي | خذها عالنهر
zh 扔到河里 | 去河边 | 丢进水里
es al río | tírala al río | al agua
fr à la rivière | jette-la dans la rivière | dans l'eau
pt pro rio | joga no rio | na água
hi नदी में फेंको | नदी की तरफ़ | पानी में डालो
bn নদীতে ফেলো | নদীর দিকে | জলে ফেলে দাও
mr नदीत टाक | नदीकडे ने | पाण्यात टाक
te నదిలో వెయ్ | నది దగ్గరికి | నీళ్ళలో పడెయ్
ta ஆத்துல போடு | ஆத்துக்குப் போ | தண்ணியில போடு
gu નદીમાં નાખ | નદી તરફ | પાણીમાં નાખ
dig
en dig | dig here | dig a hole | keep digging | take the spade
ar احفر هون | احفر حفرة | خذ المجرفة
zh 挖坑 | 在这里挖 | 挖土 | 拿铲子
es cava aquí | cava un hoyo | excava | toma la pala
fr creuse ici | creuse un trou | prends la pelle
pt cava aqui | cava um buraco | pega a pá
hi यहाँ खोदो | गड्ढा खोदो | फावड़ा उठाओ
bn এখানে খোঁড়ো | গর্ত করো | কোদাল নাও
mr इथे खण | खड्डा खण | फावडं घे
te ఇక్కడ తవ్వు | గొయ్యి తవ్వు | పార తీసుకో
ta இங்கே தோண்டு | குழி தோண்டு | மண்வெட்டியை எடு
gu અહીં ખોદ | ખાડો ખોદ | પાવડો લે
climb
en climb up | climb the ladder | up the ladder | climb onto the roof
ar اطلع عالسلم | تسلق | اطلع لفوق | اطلع عالسطح
zh 爬上去 | 爬梯子 | 爬到屋顶上 | 往上爬
es sube la escalera | trepa | súbete ahí | sube al techo
fr grimpe à l'échelle | monte là-haut | escalade | monte sur le toit
pt sobe a escada | escala | sobe lá em cima | sobe no telhado
hi सीढ़ी चढ़ो | ऊपर चढ़ो | छत पर चढ़ | चढ़ जा
bn মই বেয়ে ওঠো | ওপরে ওঠো | ছাদে ওঠো | চড়ো
mr शिडी चढ | वर चढ | छतावर चढ
te నిచ్చెన ఎక్కు | పైకి ఎక్కు | పైకప్పు ఎక్కు
ta ஏணியில ஏறு | மேல ஏறு | கூரை மேல ஏறு
gu સીડી ચડ | ઉપર ચડ | છાપરે ચડ
jump
en jump | jump over | leap | jump across | hop over
ar نط | نط من فوق | اقفز لهناك
zh 跳 | 跳过去 | 跳起来 | 快跳
es salta | brinca | salta por encima | pégate un salto
fr saute | saute par-dessus | saute de l'autre côté
pt pula | salta | pula por cima | dá um pulo
hi कूद जाओ | छलाँग मारो | फाँद जा | उस पार कूद
bn লাফাও | লাফ দে | টপকে যাও
mr उडी मार | उडी घे | उडी मारून जा
te దూకేయ్ | గెంతు | అటు దూకు
ta குதிச்சிடு | தாண்டு | தாண்டிக் குதி
gu કૂદી જા | કૂદકો માર | ઠેકી જા
fire
en fire | shoot | fire the gun | shoot now
ar اضرب نار | اطلق النار | قوص
zh 开火 | 开枪 | 射击 | 快开炮
es fuego | dispara ya | tira ya | abre fuego
fr feu | tire maintenant | ouvre le feu
pt fogo | atira | mete bala | atira agora
hi गोली चलाओ | फायर | तोप दागो | गोली मार
bn গুলি চালাও | গুলি করো | ফায়ার করো
mr गोळी झाड | फायर कर | तोफ डाग
te కాల్చెయ్ | ఫైర్ చెయ్ | షూట్ చెయ్ | గుళ్ళు పేల్చు
ta சுட்டுடு | ஷூட் பண்ணு | சுடு டா
gu ગોળી ચલાવ | ફાયર કર | તોપ ફોડ
work
en go to the workshop | to the workshop | where's the workshop | go to work
ar روح عالورشة | وين الورشة | عالمشغل
zh 去工坊 | 工坊在哪儿 | 去作坊
es ve al taller | al taller | dónde está el taller
fr va à l'atelier | à l'atelier | où est l'atelier
pt vai pra oficina | pra oficina | cadê a oficina
hi कारख़ाने चलो | वर्कशॉप चलो | कारख़ाना कहाँ है
bn কারখানায় চলো | ওয়ার্কশপে যাও | কারখানা কোথায়
mr कारखान्यात चल | वर्कशॉपला जा | कारखाना कुठे आहे
te వర్క్‌షాప్‌కి పద | వర్క్‌షాప్ ఎక్కడ | కార్ఖానాకి వెళ్ళు
ta பட்டறைக்குப் போகலாம் | பட்டறை எங்கே | வொர்க்ஷாப் போ
gu કારખાને ચાલ | વર્કશોપ જા | કારખાનું ક્યાં છે
'''
WHO = {'maia': dict(en='Maia', ar='مايا', zh='玛雅', es='Maia', fr='Maia', pt='Maia', hi='माया', bn='মায়া', mr='माया', te='మాయా', ta='மாயா', gu='માયા'), 'adam': dict(en='Adam', ar='آدم', zh='亚当', es='Adam', fr='Adam', pt='Adam', hi='एडम', bn='অ্যাডাম', mr='ॲडम', te='ఆడమ్', ta='ஆடம்', gu='એડમ'),
  'theo': dict(en='Theo', ar='ثيو', zh='西奥', es='Theo', fr='Theo', pt='Theo', hi='थियो', bn='থিও', mr='थिओ', te='థియో', ta='தியோ', gu='થિયો'), 'jonas': dict(en='Jonas', ar='يوناس', zh='约纳斯', es='Jonas', fr='Jonas', pt='Jonas', hi='जोनास', bn='জোনাস', mr='जोनास', te='జోనాస్', ta='ஜோனாஸ்', gu='જોનાસ')}
WITH = {'en': ['{}', 'talk to {}', 'go to {}', 'where is {}'], 'ar': ['{}', 'احكي مع {}', 'روح لعند {}', 'وين {}'], 'zh': ['{}', '跟{}说话', '去找{}', '{}在哪儿'], 'es': ['{}', 'habla con {}', 've con {}', 'dónde está {}'], 'fr': ['{}', 'parle à {}', 'va voir {}', 'où est {}'], 'pt': ['{}', 'fala com {}', 'vai até {}', 'cadê {}'],
  'hi': ['{}', '{} से बात करो', '{} के पास जाओ', '{} कहाँ है'], 'bn': ['{}', '{}র সাথে কথা বলো', '{}র কাছে যাও', '{} কোথায়'], 'mr': ['{}', '{}शी बोल', '{}कडे जा', '{} कुठे आहे'], 'te': ['{}', '{}తో మాట్లాడు', '{} దగ్గరికి వెళ్ళు', '{} ఎక్కడ'], 'ta': ['{}', '{}கிட்ட பேசு', '{}கிட்ட போ', '{} எங்கே'], 'gu': ['{}', '{} સાથે વાત કર', '{} પાસે જા', '{} ક્યાં છે']}
KEY = dict(HOLD='hold', SEND='send', OPEN='open', CLOSE='close', TALK='talk', TAKE='take', PUT='drop', EAT='eat', THROW='throw', AGAIN='again', LIFT='lift', BURN='burn', WHISTLE='whistle', RUN='run', TURN='turn', DUCK='duck', CLIMB='climb', GIVE='give', BUILD='build', ASK='talk', JUMP='jump', QUIET='slow', HIDE='duck', BUY='buy', RIVER='river', DIG='dig', SIT='sit', HELP='help', FIRE='fire')
words = subprocess.run(['git', '-C', '/home/user/turnwater-dev', 'show', 'origin/claude/project-thread-4nf1ii:game/src/inch/ui/words.ts'], capture_output=True, text=True, check=True).stdout
BUT = {r.split('|')[0]: r.split('|') for r in words.split('\n') if r.split('|')[0] in KEY and r.count('|') == 11}
new = {}; act = None
for r in NEW.strip().split('\n'):
    if ' ' not in r: act = r; new[act] = {}
    else: l, p = r.split(' ', 1); new[act][l] = [x.strip() for x in p.split('|')]
assert all(len(v) == 12 for v in new.values()), {k: len(v) for k, v in new.items()}
SIS = {}
for i, l in enumerate(L):
    o = {}
    for r in open(f'say/{l}.txt', encoding='utf8'): a, p = r.rstrip('\n').split(': ', 1); o[a] = [x.strip() for x in p.split('|')]
    sis = [x for x in o.get('pia', []) if not any(n in x for n in ('Pia', 'بيا', '皮娅', 'पिया', 'পিয়া', 'పియా', 'பியா', 'પિયા'))]
    for k in ('catch', 'reload', 'hit', 'kick', 'shoot', 'pia'): o.pop(k, None)
    for a in new: o[a] = new[a][l]
    for w, n in WHO.items(): o[w] = [t.format(n[l]) for t in WITH[l]] + (sis if w == 'maia' else [])
    for b, r in BUT.items():
        w = r[L.index(l)]; w = w.lower() if l in ('en', 'es', 'fr', 'pt') else w
        if w not in sum(o.values(), []): o[KEY[b]].append(w)
    open(f'say/{l}.txt', 'w', encoding='utf8').write(''.join(f'{a}: ' + ' | '.join(p) + '\n' for a, p in o.items()))
print(len(BUT), 'buttons', len(o), 'acts', sum(len(r.split('|')) for l in L for r in open(f'say/{l}.txt')))
