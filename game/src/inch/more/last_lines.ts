import type { Line } from '../lines';
import type { Who } from '../map';
/* What is said from S29 to the end, from whole_game/final/inch.md. Under each scene: who|words. The lines are numbered for each speaker by themselves: S29.adam.1, S29.adam.2.
   (+) before the words = not in the story text, needed for the play; the story thread decides whether it stays. */
const TEXT = `
S29
maia|You held up a mountain. You could lift a kitchen.
adam|Nine hours. Eight, if Maia sings.
adam|(+)There. It's hissing there. And there.
adam|(+)That's all of them. I counted twice.
maia|Just up.
maia|(+)Look. There's ice in the kettle.
maia|(+)The soup's flying! Leave it. That one's mine.
adam|(+)We're leaning. Pull it straight.
adam|(+)It's black outside. And it's noon.
S29b
cards1|How are things at home?
cards2|No ship for five weeks. Is it a strike?
you|There's a war.
cards1|Well, whose turn is it?
leg|(+)Careful! I'm coming over!
leg|(+)Thank you. I'm lighter than I look up here.
doctor|(+)One cup's for my husband. He isn't here. I do it every morning.
you|(+)It's about Nora. She's got a piece of iron in her. An inch from her heart.
you|It was my shell.
doctor|How deep is it?
doctor|How long has he been holding it?
you|(+)Thirty-five days.
doctor|(+)My bag. The black one. Quickly.
doctor|I'll think about you later.
S29c
adam|(+)Now it wants to fall. Don't let it.
adam|(+)Too fast! The walls are getting hot!
adam|(+)Too slow. We haven't got the air for that.
adam|Their bottles didn't fit ours. This is the last one.
maia|(+)The candle's gone blue.
doctor|(+)Don't talk. Breathe slowly.
adam|(+)Ten minutes left in the bottle. Open the door.
general|I put her in the safest place there was.
doctor|I know, Samuel. You would.
nora|Mama. I've lost a tooth.
doctor|Show me.
doctor|(+)And now the other thing. Give him a rest. Take it.
you|(+)I've got it.
S30
mother|My son was in that camp. Why should I get out of bed for his child? Or for you?
you|(+)She's called Nora. There's a piece of my shell in her. He's been holding it still for thirty-seven days.
you|(+)And the forty at the river. That was me.
jonas|Well, somebody take the other end. She's nine.
mother|(+)Lift with your knees, boy.
nora|(+)Who lives in that one?
you|(+)Rosa. She built the iron fort. Now she wants a window.
nora|(+)It smells of soup.
doctor|Here. Here's the best light.
nurse|So it was for you.
nora|Is the train late?
nurse|A bit.
S30b
general|The war is over, Victor.
victor|I'm sorry to hear that.
general|(+)What is in the drawer?
victor|Twenty-six letters. One every day. I did the sum. On one side there was a child. On the other side there were forty thousand people who eat from this war.
victor|I'd do it again. Which would you have chosen?
general|The child.
victor|You see. That's why I didn't ask you.
victor|(+)Mind the step.
victor|(+)Tonight. All of them. Take the hill.
S31
cook|(+)Eat first. Shoot afterwards. Take that round.
cook|Sit down. You're letting the soup get cold.
adam|That was Theo's. He was in the middle of a sentence.
general|I sent them. I knew that people would die. Every night I put them all on one side, and her on the other. Every night I chose her.
adam|And now?
general|Now I know their names.
general|(+)That was one of mine.
maia|I know. And forty were ours.
jonas|If somebody put up a kite now, half of them out there would go home.
you|Why not tonight?
doctor|Because lamps throw shadows, and I've only got an inch. I need the sun in that window. Until then you hold in turns. There's no second try.
nora|And whose fault was it? All of it?
general|Mine.
you|Mine.
nora|Well, one of you must be wrong.
nora|You're doing it wrong. Papa looks bored when he does it.
nora|Ow.
maia|What will you do first when you're better?
nora|Get up. And you?
maia|The sea. You can come. Somebody has to lift us over the waves.
you|I've got two hands.
rosa|(+)Next to him? I'd rather stand.
rosa|(+)Hm. He eats like anybody else.
S32
general|I didn't tell you all of it. I've never told anybody why I fired.
nora|Five more minutes.
nora|(+)Papa. The milk.
nora|(+)That's the wrong hole.
nora|(+)My other glove's gone.
nora|(+)Papa. You're holding it.
nora|Do horses have dreams?
general|(+)Of running, I should think.
nora|Why have you got hair in your ears?
general|(+)So that you ask me something on the way up.
nora|(+)Higher! It's pulling, Papa! Hold it!
nora|Will you be home for tea?
general|Of course.
general|You stay here. Whatever happens.
general|(+)One shot. High over the roofs, into the empty marsh. Then they'll go home.
general|(+)It won't go any further. That's high enough.
general|I thought I'd killed somebody. I stood there and I thought: who lives there?
general|And then it came back.
S33
rosa|(+)Hold the gate! We'll bolt it!
rosa|(+)Bolted! Now the ladders!
adam|(+)Ladders, both sides! Whistle for the train!
rosa|(+)They're all up the hill! Leave the gate!
adam|(+)It's the fort. Run!
S33b
adam|(+)There are people under there! Hold the wall!
rosa|(+)My window. It's all right. Somebody give me that rope.
adam|(+)Both sides now! Both hands!
adam|(+)Behind the house! The cook!
cook|Mind the step.
adam|(+)You haven't got a third hand. Nobody has.
adam|(+)Get to Nora. He's falling asleep on his feet. Run!
S33c
nurse|(+)He's been awake for three days. Quickly.
you|I've got it.
general|(+)Then I'll go down. I haven't had two hands for a long time.
S33d
general|(+)Into the mud. Like bottles.
rosa|(+)The fort's coming up the hill!
rosa|(+)They've got their children in there. So would I have.
general|(+)Then nobody breaks anything. We'll carry it.
general|(+)It's slipping! Ropes! Everybody who's got hands!
rosa|Not there! The axles! Under the wheels! I've built these things!
general|(+)Gently. Beside the road.
rosa|Come up. There's soup. He's made far too much, as always. We were where you are.
S34
adam|Eleven guns. There were twelve.
adam|(+)Eleven. I can't see for steam.
you|Then one's in the mud. Count again tomorrow.
jonas|They think the soup's a trick. They don't believe a soldier.
maia|They'd believe a kite.
you|Not you.
maia|I'm the only one Nora lends it to.
you|Only to the gate.
maia|Only to the gate.
maia|And you hold on to her. Whatever happens. Promise.
you|I promise.
nora|You won't let go? Even if something happens?
you|No.
nora|Good. You only tell true ones.
nurse|Count backwards. From ten.
nora|That isn't very many. Ten. Nine. Eight. Seven.
doctor|Listen, both of you. If the splinter goes, she dies. If the blood comes, she dies. If her heart jumps, she dies. There's no hand here that I can spare. Not for a second.
doctor|Now.
doctor|Two minutes.
you|Can't I send it out now?
doctor|The hook's round the big vein. Slowly, or not at all.
doctor|One minute.
doctor|(+)Hold still.
adam|Maia!
general|Go. That's your sister.
doctor|I've nearly got it. Ten more seconds, and she'll live.
doctor|(+)Four hands. If one of them opens, she dies.
E1
doctor|No.
you|(+)Not this time.
general|Is she all right? Your sister?
you|Yes.
general|Good. Then one of them's all right.
doctor|I said I'd think about you later. I can't yet.
E1b
victor|Whose is that?
boots1|They told me about him, up here. He was twelve. You tell me if he was useful.
E1c
general|(+)I've mended it. Would she fly it? I can't.
maia|You promised.
you|Yes.
maia|Lift me.
you|Hello. Who's that?
E2
doctor|There. You can let go now. She's breathing.
jonas|I know how it's done.
E2b
maia|(+)Number one. The sea.
maia|(+)Learn it with the spoon. Then teach Nora.
general|(+)It's burnt on one side.
you|Come in, then. You're letting the cold in.
general|I told you to go.
you|I heard you.
nora|Hello? Who's that?
you|A friend.
`;
const KNOWN = new Set(['you', 'maia', 'adam', 'jonas']);
export const lines: Record<string, Line> = {};
{ let s = ''; const n: Record<string, number> = {}; for (const r of TEXT.trim().split('\n')) { const i = r.indexOf('|'); if (i < 0) { s = r.trim(); continue; } const w = (KNOWN.has(r.slice(0, i)) ? '' : 'x_') + r.slice(0, i), t = r.slice(i + 1), k = `${s}.${w}`; n[k] = (n[k] ?? 0) + 1; lines[`${k}.${n[k]}`] = { who: w as Who, en: t.replace(/^\(\+\)/, ''), ...(t.startsWith('(+)') ? { added: true as const } : {}) }; } }
