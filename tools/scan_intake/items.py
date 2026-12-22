# Catalog "thing" items, split to single objects: id | category | era | catalog wording | name regex | reject regex | real longest side (m)
I = r'''
log_stool|household|I|log stool|\b(log|stump) (stool|seat)|tree stump|baumstumpf||0.5
wood_bowl|household|I|carved bowl|wood(en)? (carved )?bowl|carved bowl|holzsch(ale|üssel)||0.3
wood_ladle|household|I|carved ladle|\b(ladle|wood(en)? spoon|dipper)\b||0.3
hide_bed|household|I|hide bed|(fur|hide|pelt|animal skin|bear skin|sheepskin)s? (bed|rug|mat|blanket)|\b(bearskin|sheepskin|bedroll)\b||1.9
clay_pot|household|I|clay pot|(clay|neolithic|prehistoric|earthenware|bronze age|iron age|cooking|ceramic) (pot|vessel|urn|beaker|jar)|\bpottery\b||0.3
woven_basket|household|I|woven basket|\b(basket|weidenkorb|cesta)\b|basketball|bike|shopping|laundry|gift|easter|fruit|picnic|tennis|star|balloon|wash|hoop|plastic|wire|frying|chip|fry|trash|waste|ornament|weave tile|egg|toy|sword|shield|metal|supermarket|store|court|net\b|ball\b|flower|0.45
quern|household|I|quern|\b(quern|saddle stone|grinding stone|metate|millstone|mano and metate|hand ?mill)\b||0.5
stone_hearth|household|I|stone hearth|\b(hearth|fire ?pit|campfire|fireplace ring)\b|gas|1.2
plank_chest|household|II|plank chest|\b(wood(en)?|old|antique|medieval|viking|oak|dowry|carved|marriage|storage|blanket) (chest|trunk|coffer)\b|tree|1.1
loom|household|II|loom|\b(loom|webstuhl|telar)\b|light|heir|1.8
plain_table|household|II|table|\b(wood(en)?|rustic|farm|old|medieval|trestle|kitchen) table\b|tennis|pool|1.6
plain_bench|household|II|bench|\b(wood(en)?|rustic|old|medieval) bench\b|press|1.5
dining_chair|household|V|dining chair|\b(dining|wood(en)?|antique|windsor|kitchen|side) chair\b|wheel|electric|0.95
dining_table|household|V|dining table|\bdining table\b||1.8
stove|household|V|stove|\b(cast iron stove|wood(burning| burning)? stove|old stove|range cooker|antique stove|vintage stove|pot ?belly|iron stove|coal stove|barrel stove|kitchen stove|gas stove)\b||0.9
fridge|household|VI|fridge freezer|\b(fridge|refrigerator)\b||1.8
electric_cooker|household|VI|electric cooker|\b(electric (stove|cooker|oven|range)|oven|cooker)\b|pizza|clay|bread|brick|dutch|0.9
tv|household|VI|TV|\b(tv|television)\b||1.1
espresso_machine|household|VI|espresso machine|\b(espresso|coffee) (machine|maker)\b||0.35
kitchen_sink|household|VI|kitchen sink|\bsink\b||0.8
sofa|household|VI|sofa|\b(sofa|couch|settee)\b||2.0
wardrobe|household|VI|wardrobe|\b(wardrobe|armoire|closet)\b||2.0
washbasin|household|VI|washbasin|\b(wash ?basin|bathroom sink|lavabo|hand ?basin)\b||0.6
toilet|household|VI|toilet|\btoilet\b|paper|brush|roll|public|0.75
washing_machine|household|VI|washing machine|\b(washing machine|washer dryer|laundry machine)\b||0.85
table_lamp|household|VI|table lamp|\b(table|desk) lamp\b||0.5
raw_meat|food_drink|I|raw and roast meat|\b(meat|steak|roast|ham|ribs|chicken leg|drumstick|bbq)\b|grinder|robot|knight|monster|baseball|coffee|0.25
fish|food_drink|I|fish|\b(fish|trout|salmon|carp|mackerel|sardine|sea ?bass|perch|herring)\b|robot|bowl|tank|hook|bone|skelet|trap|knife|sculpt|statue|boat|man\b|eye|0.35
berries_nuts|food_drink|I|berries, roots, nuts|\b(berr(y|ies)|raspberry|blackberry|blueberry|strawberry|walnut|hazelnut|acorn|chestnut|nuts|ginger|root vegetable|parsnip|turnip|beet|mushroom)\b|house|bolt|donut|cake|0.05
honey|food_drink|I|honey|\b(honey ?comb|bee ?hive|honey)\b|wall|panel|0.2
water_skin|food_drink|I|water in skins and bowls|\b(water ?skin|wine ?skin|leather (flask|bottle|canteen)|goat ?skin|water gourd|gourd|calabash|bota)\b|mask|0.4
bread|food_drink|II|bread, porridge|\b(bread|loaf|sourdough|baguette|flatbread)\b|board|bin|box|knife|0.3
milk_cheese|food_drink|II|milk, cheese|\b(cheese|milk (jug|pail|churn|can)|butter churn)\b|cake|burger|grater|knife|sand|0.3
fruit_veg|food_drink|II|fruit, vegetables|\b(apple|pear|cabbage|carrot|onion|pumpkin|squash|potato|grapes?|pomegranate|garlic|leek|cauliflower|plum|peach)\b|phone|watch|mac|ipad|tree|shot|pie|fruit|cake|halloween|jack|racquet|dessert|0.12
preserved_food|food_drink|IV|market produce, preserved food|\b(sausage|salami|dried fish|jam jar|pickle|cured ham|jamon|garlic braid|sack of|crate of)\b|dog|0.35
packaged_food|food_drink|VI|packaged food and drinks (original labels)|\b(can|carton|packet|juice|soda|cereal|snack|chips|canned|food can|tin can)\b|trash|watering|oil|spray|gas|garbage|paint|beer|energy|0.15
cooked_dishes|food_drink|VI|cooked dishes|\b(burger|pizza|soup|pasta|noodles?|sandwich|pancakes?|stew|curry|ramen|sushi|plate of|fried|breakfast|dish)\b|satellite|planet|truck|dish ?wash|0.25
coffee_cup|food_drink|VI|coffee|\b(coffee (cup|mug)|cup of coffee|cappuccino|espresso cup|latte)\b||0.1
firewood|small_props|I|firewood piles|\b(fire ?wood|wood ?pile|log ?pile|stack(ed)? (of )?(wood|logs)|pile of (wood|logs)|wood stack)\b||1.2
hide_drying|small_props|I|hides drying|\b((animal )?(hide|pelt|skin)s? (drying|stretched|rack|frame)|tann(ing|ed) (hide|frame|rack)|stretched hide|deer ?skin|cow ?hide|raw ?hide|fur pelt)\b||1.5
flint_core|small_props|I|flint cores, flakes|\b(flint|knapp|levallois|lithic|stone (core|flake|tool)|obsidian (core|blade)|chert)\b|lighter|lock|gun|fred|rifle|0.12
shell_beads|small_props|I|shell and bead strings|\b(beads?|shell necklace|bead necklace|sea ?shell|cowrie|scallop)\b|curtain|0.1
tally_stick|small_props|I|tally sticks|\b(tally|ishango|notched bone|engraved bone)\b||0.2
sack|small_props|II|sacks|\b(sack|burlap|grain bag|flour bag|jute bag|sandbag)\b|punch|potato chip|boy|0.6
jar|small_props|II|jars|\b(storage jar|clay jar|amphora|pithos|jug|pitcher|ceramic jar|earthen jar)\b|baseball|0.6
barrel|small_props|II|barrels|\b(wood(en)? barrel|oak barrel|wine barrel|old barrel|cask|barrel)\b|gun|oil|metal|explos|nuclear|toxic|rust|plastic|steel|rifle|cactus|0.95
trade_token|small_props|II|trade tokens|\b(clay (token|tablet)|cylinder seal|token|cuneiform)\b|board|poker|metro|crypto|0.06
coin|small_props|III|coins|\b(coins?|denarius|drachma|tetradrachm|sestertius)\b|bit ?coin|arcade|crypto|mario|0.03
net_rope|small_props|III|nets, ropes|\b(fishing net|rope( coil)?|coil(ed)? (of )?rope|mooring rope)\b|bridge|jump|0.6
oar|small_props|III|oars|\b(oars?|paddle)\b|ping|tennis|table|steam|pop|1.8
book|small_props|IV|books|\b(old book|antique book|leather book|books?|bible|codex)\b|shelf|case|mac|notebook|comic|0.28
scroll_map|small_props|IV|scrolls, maps, signs|\b(scroll|parchment|old map|papyrus|wood(en)? sign|signpost)\b|compressor|saw|0.4
crate_box|small_props|VI|boxes, bins|\b(cardboard box|wood(en)? (crate|box)|trash (bin|can)|garbage (bin|can)|waste bin|recycl(e|ing) bin|dustbin)\b||0.6
bottle_cup|small_props|VI|bottles, cups|\b(glass bottle|wine bottle|plastic bottle|water bottle|mug|tea ?cup|cup)\b|world|trophy|cake|suction|0.25
hand_axe|tools|I|hand axe|\b(hand ?axe|biface|acheulean|faustkeil|bifaz)\b||0.16
spear|tools|I|spear (hunting)|\b(spear|spear ?head|spear point|arrow ?head|projectile point|lance head)\b|gun|fish|statue|soldier|warrior|0.15
digging_stick|tools|I|digging stick|\b(digging stick|antler (pick|tool)|walking stick|staff|driftwood)\b|room|meeting|magic|wizard|1.2
scraper_awl|tools|I|scraper, awl|\b(scraper|bone awl|awl|bone (needle|point|tool|harpoon)|harpoon|burin)\b|ice|sky|paint|gun|snow|0.1
fire_drill|tools|I|fire drill|\b(fire drill|bow drill|fire ?making|pump drill|tinder|fire (steel|striker)|strike[- ]a[- ]light)\b||0.6
throwing_stick|tools|I|throwing stick|\b(boomerang|throwing stick|atlatl|spear ?thrower|club|waddy)\b|night|golf|soldier|penguin|dance|house|fight|mickey|0.6
sickle_hoe|tools|II|sickle, hoe|\b(sickle|scythe|hoe|mattock)\b|death|reaper|fantasy|anime|0.6
plough|tools|II|plough|\b(plough|plow|ard)\b|snow|truck|star|2.2
bow_arrow|tools|II|bow (hunting)|\b(long ?bow|hunting bow|recurve bow|wood(en)? bow|quiver|bow and arrow)\b|tie|tree|1.6
bronze_knife|tools|III|bronze knives|\b(bronze (age )?(knife|dagger|sword|axe)|(ancient|iron age|roman) (knife|dagger)|palstave|socketed axe)\b||0.3
smith_hammer_tongs|tools|III|hammers, tongs|\b(hammer|tongs|blacksmith)\b|thor|head|war|drill|shark|jack|mjolnir|sickle|toy|anvil|0.4
saw_chisel_plane|tools|IV|saws, chisels, planes|\b(hand ?saw|chisel|wood(en)? plane|hand plane|jack plane|smoothing plane|bow ?saw|hobel|spoke ?shave|brace drill|adze)\b||0.4
printing_tools|tools|IV|printing tools|\b(letterpress|type ?case|movable type|composing stick|printing block|wood ?block print|printer.?s? type)\b||0.5
spanner|tools|V|spanners|\b(spanner|wrench)\b|statue|0.25
power_drill|tools|V|power drills|\b(power drill|electric drill|cordless drill|hand drill|drill press|drill)\b|oil|rig|sergeant|bit|mining|ice|0.3
medical_kit|tools|VI|power tools, medical kit|\b(first aid|med ?kit|medical (kit|bag|box)|angle grinder|circular saw|jigsaw|chain ?saw)\b|man|puzzle|0.35
extinguisher|tools|VI|fire extinguisher|\bextinguisher\b||0.55
clockwork|electronics|IV|mechanical reckoners, clockwork|\b(antikythera|clock ?work|clock mechanism|mechanical calculator|arithmometer|adding machine|orrery|astrolabe|abacus|gear train|pocket watch|sextant)\b|orange|0.3
radio|electronics|V|radio|\b(radio|wireless set|gramophone|phonograph)\b|tower|active|telescope|control|station|toy|mast|logy|car |walkie|0.45
telephone|electronics|V|telephone|\b(telephone|rotary phone|phone)\b|booth|box|smart|i ?phone|cell|mobile|case|pole|head ?phone|holder|stand|samsung|android|micro|booth|card|charger|grip|0.25
light_bulb|electronics|V|light bulbs, switches|\b(light ?bulb|bulb|light switch|wall switch|electric socket)\b|christmas|plant|tulip|0.12
smartphone|electronics|VI|phone|\b(smart ?phone|mobile phone|cell ?phone|i ?phone)\b||0.15
laptop|electronics|VI|laptop, computer|\b(laptop|notebook computer|desktop computer|personal computer|keyboard)\b|piano|music|stand|bag|0.35
screen|electronics|VI|screens|\b(monitor|computer screen|flat screen|lcd)\b|lizard|baby|heart|merrimac|ship|speaker|0.6
game_console|electronics|VI|game console (original)|\b(game ?console|game ?pad|controller|arcade)\b||0.3
camera|electronics|VI|cameras|\b(camera)\b|man|obscura|rig|0.15
sat_dish|electronics|VII|satellite dishes|\b(satellite dish|parabolic antenna|radio telescope|dish antenna|antenna)\b|insect|5.0
drying_rack|industry|I|drying racks, smoking racks|\b(drying rack|fish (rack|drying)|smoking rack|smoke ?house|drying (fish|frame)|rack)\b|server|wine|weapon|gun|towel|shoe|bike|bicycle|dish|bottle|spice|magazine|key|clothes|coat|hat|roof|car|nuclear|bomb|squat|power|pallet|tool|audio|pool|rackham|cloth|shelf|metal|steel|warehouse|storage|2.0
kiln|industry|II|kiln|\b(kiln|clay oven|bread oven|bake ?oven|pottery oven|lime kiln)\b||2.0
potters_wheel|industry|II|potter's wheel|\b(potter'?s? wheel|pottery wheel)\b||0.9
mill|industry|II|mill (water/animal)|\b(water ?mill|mill (wheel|stone)|water ?wheel|horse mill|oil mill|olive (press|mill)|wind ?mill)\b|toy|farm wind|golf|6.0
forge_anvil|industry|III|forge, bellows, anvil|\b(anvil|forge|bellows|smithy)\b|clifton|world of|0.7
smelter|industry|III|smelter|\b(smelter|blast furnace|bloomery|furnace|crucible)\b|3.0
steam_engine|industry|IV|steam engine|\b(steam (engine|machine|pump|boiler|hammer)|beam engine|traction engine|portable engine|dampfmaschine|locomobile)\b|punk|loco|train|3.0
printing_press|industry|IV|printing press|\b(printing press|hand press|gutenberg|print press)\b||2.0
generator_line|industry|V|generator, factory lines|\b(generator|dynamo|turbine|lathe|milling machine|electric motor|conveyor|industrial machine)\b|wind|2.0
oil_derrick|industry|V|oil derrick|\b(derrick|pump ?jack|oil (rig|well|pump))\b||8.0
tower_crane|industry|VI|tower cranes|\b(tower crane|construction crane|crane)\b|bird|paper|origami|fly|common|40.0
power_station|industry|VI|power station|\b(power (station|plant)|cooling tower|substation|transformer)\b|optimus|movie|robot|bumble|prime|30.0
robot_line|industry|VI|robots on lines|\b(industrial robot|robot(ic)? arm|kuka|welding robot)\b||2.0
launch_tower|industry|VII|launch tower, reactors|\b(launch (pad|tower|complex)|gantry|reactor|tokamak)\b|iron man|arc|60.0
travois|vehicles_land|I|travois|\btravois\b||2.5
sledge|vehicles_land|I|sledge|\b(sledge|sled|sleigh)\b|hammer|santa|bob|christmas|2.0
cart|vehicles_land|II|cart|\b((wood(en)?|ox|horse|old|farm|hand|hay|medieval|donkey|antique|bullock|hand) ?(cart|wagon)|cart|wagon|carreta|oxcart|charrette)\b|golf|shopping|mine|train|rail|kart|food|volks|vw|station|coffee|race|tool|chuck|star|tea|flower|2.8
pack_saddle|vehicles_land|II|pack saddle|\b(pack ?saddle|saddle)\b|bike|bicycle|motor|0.7
coach|vehicles_land|IV|coach|\b(stage ?coach|carriage|horse[- ]drawn|coach|landau|barouche|brougham|kutsche)\b|train|rail|bus|gun|return|canon|cannon|undercarriage|baby|3.5
steam_loco|vehicles_land|IV|steam locomotive|\b(steam (loco(motive)?|train|engine)|locomotive|dampflok)\b|diesel|electric|toy|punk|11.0
bicycle|vehicles_land|V|bicycle|\b(bicycle|bike|cycle)\b|motor|dirt|quad|rack|exercise|super|spin|1.8
motor_car|vehicles_land|V|motor car|\b((vintage|old|classic|antique|abandoned|rusty|veteran) (car|automobile|truck)|oldtimer|car wreck|model t)\b||4.0
motorcycle|vehicles_land|V|motorcycle|\b(motor ?cycle|motor ?bike|moped|scooter)\b|kick|electric|2.1
truck|vehicles_land|V|truck|\b(truck|lorry)\b|toy|monster|food|fire|hand|6.0
hatchback|vehicles_land|VI|hatchback|\b(hatchback|city car|car|sedan)\b|cart|card|toy|race|racing|seat|wheel|park|engine|cable|wash|4.0
bus|vehicles_land|VI|bus|\bbus\b|stop|station|shelter|11.0
train|vehicles_land|VI|train|\b(train|tram|metro|subway (car|train)|railcar|electric locomotive)\b|station|track|toy|steam|20.0
construction_vehicle|vehicles_land|VI|construction vehicles|\b(excavator|bulldozer|digger|back ?hoe|wheel loader|dump truck|fork ?lift|road roller)\b|toy|6.0
raft|vehicles_water|I|log raft (pine)|\braft\b|life|inflat|rubber|3.0
dugout|vehicles_water|I|dugout|\b(dug ?out|log ?boat|canoe|einbaum|pirogue|piragua)\b|baseball|4.5
plank_boat|vehicles_water|II|plank boat|\b((wood(en)?|row(ing)?|fishing|old|clinker|small) ?boat|rowboat|skiff|dinghy)\b|sail|air|inflat|4.5
sailing_ship|vehicles_water|III|sailing ship|\b(sail(ing)? (ship|boat)|galleon|caravel|trireme|viking ship|long ?ship|schooner|frigate|cog)\b|star|space|air|20.0
steamer|vehicles_water|IV|steamer|\b(steam ?(ship|boat|er)|paddle ?(steamer|wheeler)|tug ?boat)\b|rice|food|clothes|30.0
cargo_cruise|vehicles_water|VI|cruise ship, cargo ship|\b(cruise ship|cargo ship|container ship|freighter|ferry|tanker)\b|truck|star|space|100.0
speedboat|vehicles_water|VI|speedboat|\b(speed ?boat|motor ?boat|yacht)\b||7.0
submersible|vehicles_water|VII|submersible|\b(submersible|submarine|bathyscaphe)\b|sandwich|yellow|7.0
balloon|vehicles_air|IV|balloon|\b(hot ?air balloon|montgolfier|gas balloon)\b||20.0
glider|vehicles_air|V|glider|\b(glider|sail ?plane)\b|sugar|para|9.0
prop_plane|vehicles_air|V|propeller plane|\b(prop(eller)? plane|(old|small|light|vintage) (air)?plane|wright flyer|cessna|aeroplane|dc-?3|piper cub)\b|engine|9.0
biplane|vehicles_air|VI|biplane|\bbi-?plane\b||9.0
jet_airliner|vehicles_air|VI|light jet, airliner|\b(air ?liner|passenger plane|private jet|business jet|boeing|airbus|jet ?liner|learjet)\b||30.0
helicopter|vehicles_air|VI|helicopter|\bhelicopter\b|toy|10.0
spacecraft|vehicles_space|VII|their own rockets, capsules, satellites|\b(rocket|space capsule|capsule|satellite|space ?craft|command module)\b|dish|league|launcher|toy|bazooka|raccoon|pill|rpg|team|hotel|stove|5.0
orbital_station|vehicles_space|VIII|orbital stations|\b(space station|orbital station|iss)\b||50.0
moon_lander|vehicles_space|B|moon landers|\b(lunar module|moon lander|lander|rover)\b|land rover|range|robot|mars exp|7.0
fence|infrastructure|II|fences, palisade|\b(wood(en)? fence|palisade|wattle|fence)\b|chain|metal|wire|iron|electric|2.5
well|infrastructure|II|wells|\b(water well|stone well|wishing well|old well|draw ?well|well)\b|oil|fare|gas|come|made|known|2.0
stone_wall|infrastructure|II|field walls|\b(dry ?stone|stone wall|field ?stone wall|rock wall|rubble wall)\b||3.0
footbridge|infrastructure|II|footbridges|\b(foot ?bridge|wood(en)? bridge|log bridge|rope bridge)\b||6.0
dock|infrastructure|II|docks|\b(dock|jetty|wood(en)? pier|pier)\b|usb|station|ing|8.0
stone_bridge|infrastructure|III|stone bridges|\b(stone bridge|old bridge|roman bridge|arch bridge|medieval bridge)\b||20.0
harbour_wall|infrastructure|III|harbour walls, aqueducts|\b(harbou?r|quay|sea ?wall|breakwater|aqueduct)\b||20.0
city_wall|infrastructure|IV|city walls, gates|\b(city wall|town wall|city gate|castle (wall|gate)|gate ?house|rampart)\b||15.0
rail_track|infrastructure|IV|steam rail track|\b(rail ?(way|road)? ?tracks?|train tracks?)\b||5.0
street_lamp|infrastructure|V|street lamps|\b(street ?(lamp|light)|lamp ?post|lantern post)\b||5.0
power_pole|infrastructure|V|power poles and lines|\b(power pole|utility pole|telephone pole|electric(ity)? (pole|pylon)|pylon|telegraph pole)\b|cone|egypt|9.0
port_crane|infrastructure|VI|container port, pipelines|\b(shipping container|cargo container|port crane|gantry crane|pipeline)\b||6.0
standing_stones|ruins_wonders|I|standing stones|\b(standing stones?|menhir|megalith|dolmen|stone circle|monolith|stonehenge)\b||3.0
ruin|ruins_wonders|III|ruins of villages|\b(ruins?|ruined|archaeological site|excavation)\b||12.0
abandoned_factory|ruins_wonders|VI|abandoned factories|\b((abandoned|old|derelict|ruined) (factory|mill|industrial|warehouse|building))\b||25.0
roundhouse|buildings|I|roundhouse|\b(round ?house|mud hut|thatched hut|wattle and daub|hut)\b|pizza|sun|jabba|baba|7.0
longhouse|buildings|I|longhouse|\b(long ?house|viking house|neolithic house)\b||15.0
hide_tent|buildings|I|hide tent|\b(tipi|teepee|tepee|hide tent|yurt|ger|yaranga|lavvu|nomad tent)\b||4.0
rock_shelter|buildings|I|rock shelter camp|\b(rock ?shelter|cave entrance|cave|overhang)\b|bat|man|8.0
farmhouse|buildings|II|farmhouse|\b(farm ?house|cottage|barn|log (cabin|house))\b||10.0
granary|buildings|II|granary|\b(granary|h[oó]rreo|corn ?crib|grain store|silo)\b|missile|4.0
market_stall|buildings|II|market stalls|\b(market (stall|stand|booth)|stall)\b||2.5
shrine|buildings|II|shrine|\b(shrine|chapel|altar)\b||4.0
stone_house|buildings|III|stone houses|\b(stone (house|building|cottage)|trullo|old house)\b||9.0
lighthouse|buildings|III|lighthouse|\blight ?house\b||20.0
temple|buildings|III|temple|\b(temple|pagoda)\b||15.0
town_house|buildings|IV|town houses, printing house|\b(town ?house|half[- ]timbered|fachwerk|medieval (house|building)|timber frame)\b||12.0
clock_tower|buildings|IV|clock tower|\b(clock ?tower|bell ?tower|campanile)\b||25.0
castle_keep|buildings|IV|castle keep|\b(castle|keep|donjon)\b|sand|bouncy|disney|25.0
factory|buildings|V|factory|\b(factory|industrial building)\b||30.0
station|buildings|V|station, shop, garage|\b((train|railway|petrol|gas) station|garage|shop ?front|store ?front)\b|space|15.0
apartment|buildings|VI|apartment block, skyscraper|\b(apartment (block|building)|sky ?scraper|office building|high ?rise|tower block)\b||40.0
airport_hospital|buildings|VI|airport terminal, hospital, school|\b(airport|hospital|school|terminal)\b|bed|bus|bag|desk|chair|60.0
launch_site|buildings|VII|launch site, control room|\b(launch site|control room|mission control|observatory)\b||30.0
hide_clothes|clothing|I|hide tunic, fur mantle|\b(fur (coat|cloak|cape)|leather tunic|buckskin|parka|hide (coat|dress|shirt)|moccasins?|fur hat)\b||1.0
jewellery|clothing|I|bead and shell jewellery|\b(necklace|bracelet|torc|pendant|fibula|brooch)\b|diamond ring|0.2
sandals_wool|clothing|II|woven cloth, sandals|\b(sandals?|wool (cloth|blanket)|woven (cloth|blanket|textile)|tunic)\b||0.28
bronze_armour|clothing|III|bronze armour-like gear|\b(corinthian helmet|bronze helmet|cuirass|breastplate|(ancient|roman|greek|viking|medieval) helmet|greaves)\b||0.35
coat_hat|clothing|IV|tailored coats, hats|\b(top hat|bowler hat|frock coat|waistcoat|tailcoat|tricorn|hat|coat)\b|hard|tree|rack|hanger|cow|santa|fur|chef|cat|hatch|0.35
helmet_goggles|clothing|V|work clothes, helmets, goggles|\b(goggles|work boots|boots?|hard ?hat|safety helmet|leather gloves?|work gloves?|overalls)\b|vr|0.3
modern_wear|clothing|VI|modern wear, watches, bags|\b(jacket|hoodie|jeans|t-?shirt|sneakers?|shoes?|back ?pack|hand ?bag|suit ?case|wrist ?watch|sunglasses|glasses)\b||0.4
space_suit|clothing|B|pressure suits, space suits|\b(space ?suit|pressure suit|astronaut suit|flight suit)\b||1.8
driftlog|plants|I|fallen logs, branches|\b(fallen (log|tree)|dead (tree|log)|log|tree trunk|driftwood|branch)\b|cabin|house|logo|fire|3.0
boulder|terrain|I|boulders, rock and scree|\b(boulder|rock|cliff|river stones?)\b|star|music|band|guitar|chair|crystal|2.0
'''
def items():
    o=[]
    for l in I.strip().split('\n'):
        # fields are separated by | but regexes hold | inside; split from both ends
        a=l.split('|',4); rest=a[4]; body,size=rest.rsplit('|',1)
        # include regex ends where the bracket depth is zero and we meet a top-level "|"
        d=0; cut=None; i=0
        while i<len(body):
            c=body[i]
            if c=='\\': i+=2; continue
            if c in '([': d+=1
            elif c in ')]': d-=1
            elif c=='|' and d==0 and body[i-1:i+1] is not None:
                cut=i
                if re_ok(body[:i],body[i+1:]): break
            i+=1
        inc,exc=(body[:cut],body[cut+1:]) if cut is not None else (body,'')
        o.append(dict(id=a[0],cat=a[1],era=a[2],want=a[3],inc=inc,exc=exc,size=float(size)))
    return o
def re_ok(a,b):
    # the include part must end with \b, or the rest must be empty / plain words
    return b=='' or a.endswith('\\b') and not b.startswith('\\b') and not b.startswith('(') and '\\b' not in b.replace('ball\\b','').replace('net\\b','').replace('man\\b','')
if __name__=='__main__':
    import collections,re
    L=items(); print(len(L),collections.Counter(x['era'] for x in L))
    for x in L: re.compile(x['inc'],re.I); re.compile(x['exc'],re.I); print(x['id'],'##',x['inc'],'##',x['exc'],'##',x['size'])
