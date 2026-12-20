// Travellers of history on the road, each along the stretch they really travelled. Their journeys run on the wall
// clock alone, the same in every pane and after every reload, whatever the caravans do: a new one sets out every hour
// or two and rides for two to six hours, so two to four are usually on the road at once, stopping where they would have.
import { heraldOnce } from "./journey.js";
import { routeOf, journey, kmAlong, PLACE, hash } from "./routes.js";

// The places each traveller's real journey passed, in order. The roads between them fill in the rest; a journey that
// went on beyond the map leaves by its edge.
const VIA = {
  zhangqian: ["changan", "lanzhou", "dunhuang", "hami", "turpan", "kucha", "kashgar", "osh", "khujand", "samarkand", "termez", "balkh",
    "kunduz", "faizabad", "wakhjir", "tashkurgan", "yarkand", "khotan", "niya", "cherchen", "miran", "yangguan", "dunhuang", "changan"],
  ganying: ["kucha", "kashgar", "osh", "samarkand", "merv", "nishapur", "rayy", "hamadan", "ctesiphon", "basra"],
  faxian: ["changan", "lanzhou", "zhangye", "dunhuang", "yangguan", "miran", "cherchen", "niya", "khotan", "yarkand", "tashkurgan", "gilgit",
    "taxila", "peshawar", "lahore", "mathura", "kannauj", "lumbini", "kushinagar", "vaishali", "pataliputra", "rajgir", "bodhgaya", "varanasi",
    "pataliputra", "tamralipti", "to_lanka"],
  kumarajiva: ["kucha", "karashahr", "turpan", "hami", "dunhuang", "wuwei", "lanzhou", "changan"],
  xuanzang: ["changan", "lanzhou", "wuwei", "dunhuang", "hami", "turpan", "karashahr", "kucha", "aksu", "bedel", "karakol", "suyab", "taraz",
    "tashkent", "samarkand", "termez", "kunduz", "balkh", "bamiyan", "kabul", "peshawar", "taxila", "jalandhar", "thanesar", "kannauj",
    "prayag", "varanasi", "vaishali", "pataliputra", "bodhgaya", "nalanda", "kannauj", "taxila", "kabul", "kunduz", "faizabad", "wakhjir",
    "tashkurgan", "kashgar", "yarkand", "khotan", "niya", "cherchen", "dunhuang", "changan"],
  silkprincess: ["changan", "lanzhou", "dunhuang", "yangguan", "miran", "cherchen", "niya", "khotan"],
  miwnay: ["dunhuang", "hami", "turpan", "kucha", "aksu", "kashgar", "osh", "khujand", "samarkand"],
  silkmonks: ["khotan", "kashgar", "samarkand", "merv", "rayy", "tabriz", "erzurum", "trebizond", "constantinople"],
  duhuan: ["taraz", "tashkent", "samarkand", "bukhara", "merv", "nishapur", "rayy", "hamadan", "baghdad", "basra", "to_india_seas"],
  marcopolo: ["acre", "ayas", "cappadocia", "erzurum", "tabriz", "isfahan", "yazd", "kerman", "hormuz", "kerman", "balkh", "faizabad",
    "wakhjir", "tashkurgan", "kashgar", "yarkand", "khotan", "niya", "cherchen", "charklik", "miran", "dunhuang", "jiuquan", "zhangye",
    "wuwei", "lanzhou", "changan", "luoyang", "to_beijing"],
  barsauma: ["to_beijing", "luoyang", "changan", "lanzhou", "wuwei", "dunhuang", "yangguan", "miran", "khotan", "kashgar", "suyab", "taraz",
    "samarkand", "merv", "tus", "rayy", "maragheh", "baghdad", "tabriz", "erzurum", "trebizond", "constantinople", "to_rome"],
  ibnbattuta: ["bukhara", "samarkand", "termez", "balkh", "herat", "balkh", "kunduz", "kabul", "ghazni", "multan", "lahore", "delhi"],
  alexander: ["nicaea", "konya", "cilicia", "tarsus", "ayas", "antioch", "tyre", "acre", "gaza", "pelusium", "alexandria", "pelusium", "gaza",
    "damascus", "palmyra", "dura", "baghdad", "babylon", "susa", "persepolis", "isfahan", "hamadan", "rayy", "herat", "kandahar", "ghazni",
    "kabul", "balkh", "samarkand", "khujand", "samarkand", "balkh", "kabul", "khyber", "taxila", "lahore", "jalandhar", "lahore", "multan",
    "barbarikon", "hormuz", "kerman", "persepolis", "susa", "babylon"],
  stein: ["gilgit", "hunza", "khunjerab", "tashkurgan", "kashgar", "yarkand", "khotan", "keriya", "niya", "cherchen", "miran", "yangguan",
    "dunhuang"],
  wangxuance: ["changan", "lanzhou", "xining", "riyue", "gyaring", "yushu", "nagqu", "damxung", "lhasa", "shigatse", "lhatse", "kyirong",
    "kathmandu", "vaishali", "pataliputra", "bodhgaya"],
  wencheng: ["changan", "tianshui", "lanzhou", "xining", "riyue", "gyaring", "yushu", "nagqu", "damxung", "lhasa"],
  yijing: ["to_lanka", "tamralipti", "pataliputra", "nalanda"],
};

// A list of places joined up by the roads between each one and the next.
function pathOf(via) {
  const out = [via[0]];
  for (let i = 1; i < via.length; i++) out.push(...journey(via[i - 1], via[i]).slice(1));
  return out;
}

const MIN = 60000, HOUR = 60 * MIN;

export const FAMOUS = [
  { key: "zhangqian", name: "Zhang Qian", years: "died about 113 BCE", role: "Envoy of the Han emperor Wu", kind: "hero-horse",
    from: "Chang'an", to: "Balkh", route: "Chang'an to Bactria and back, 138 to 126 BCE",
    tales: [
      "In 138 BCE Emperor Wu sent Zhang Qian west with about a hundred men to find allies against the Xiongnu nomads. The Xiongnu caught him almost at once and held him for ten years. He married there and had a son, but he never gave up the envoy's staff the emperor had given him. Then he escaped, and instead of going home he carried on west.",
      "He found the people he was sent to find, the Yuezhi, living well beyond the Oxus. They had no wish for another war, so his mission failed. On the way home he was captured a second time. Thirteen years after leaving, he reached Chang'an again. Of the hundred men who set out, two came back: Zhang Qian and his guide, Ganfu.",
      "His report changed China more than any alliance could have. He described the horses of Ferghana, said to sweat blood, and walled cities with busy markets. In Bactria he saw bamboo and cloth from Sichuan for sale, carried there by way of India. The emperor understood there was a world to trade with. Within a generation, caravans were on this road.",
    ] },
  { key: "ganying", name: "Gan Ying", years: "97 CE", role: "Envoy sent to find Rome", kind: "hero-horse",
    from: "Kashgar", to: "Ctesiphon", route: "The Tarim Basin to the Persian Gulf, 97 CE",
    tales: [
      "In 97 CE the general Ban Chao sent Gan Ying to reach Da Qin, the Chinese name for Rome. He crossed Parthia and came to the shore of a great sea, probably the Persian Gulf. Parthian sailors told him the crossing took three months with good winds and two years with bad, so sensible travellers packed food for three years. He turned back.",
      "The sailors also warned him that something in that sea made men so homesick that many died of it. They had good reason to frighten him. Parthia grew rich as the middleman between Rome and China, and the two empires meeting face to face would have ended that. Gan Ying came closer to Rome than any other Chinese envoy of the ancient world.",
      "He did not come home empty-handed. He gathered what people in the west said about Rome: more than four hundred walled towns, roads with post stations, and kings who did not rule for life but were chosen from the worthiest men. It went into the Han histories, and for centuries it was most of what China knew about the Roman world.",
    ] },
  { key: "faxian", name: "Faxian", years: "about 337 to 422", role: "Buddhist pilgrim", kind: "monk",
    from: "Chang'an", to: "Taxila", route: "Chang'an to India on foot, from 399",
    tales: [
      "Faxian set out from Chang'an in 399, already about sixty years old, to bring back the rule books for monks that China lacked. Of the desert beyond Dunhuang he wrote that there was not a bird in the sky nor a beast on the ground, and that the only way to find the road was to follow the dry bones of the dead.",
      "In the snow mountains a freezing wind struck the party, and his companion Huijing could go no further. 'I cannot live,' he said. 'Go on at once, or we will all die here.' Faxian wept over the body, then walked on. He was one of the few of his party to reach the Ganges.",
      "He spent years in India and Sri Lanka copying texts, then sailed for home. A storm blew the ship off course for more than seventy days, and some passengers wanted to put the monk ashore on an island as bad luck. He landed in Shandong, far north of the port he had sailed for, thirteen years after leaving. He was about seventy-five, and spent the rest of his life translating.",
    ] },
  { key: "kumarajiva", name: "Kumarajiva", years: "344 to 413", role: "Monk and translator from Kucha", kind: "monk",
    from: "Kucha", to: "Chang'an", route: "Kucha to Chang'an, 384 to 401",
    tales: [
      "Kumarajiva was the most famous scholar of Kucha, the son of an Indian noble and a Kuchean princess. Around 383 a Chinese ruler sent the general Lü Guang west with an army, and one of his orders was to bring this monk back. Kucha fell. It may be the only time an army marched down this road to fetch a translator.",
      "The ruler who wanted him fell from power before the army got home, so General Lü Guang kept his prize. He was no Buddhist, and he held Kumarajiva in Liangzhou, today's Wuwei, for about seventeen years. The monk used the time to learn Chinese perfectly. He reached Chang'an at last in 401.",
      "In Chang'an he led hundreds of monks in a translation workshop. His Chinese versions of the Lotus Sutra and the Diamond Sutra read so well that they are still the ones chanted today. He is said to have vowed that if his translations were true, his tongue would not burn on his funeral pyre. The story says it did not.",
    ] },
  { key: "xuanzang", name: "Xuanzang", years: "602 to 664", role: "Buddhist pilgrim and scholar", kind: "monk",
    from: "Chang'an", to: "Taxila", route: "Chang'an to India and back, 629 to 645",
    tales: [
      "Xuanzang left China in 629 against the emperor's ban on travel abroad, slipping past the watchtowers at night. In the desert beyond, he dropped his water skin and lost every drop. He went on for four nights and five days without water, until his old horse, which had made the crossing many times, pulled him off the path to a spring.",
      "The king of Turpan admired Xuanzang so much that he refused to let him leave. The monk stopped eating. After three days the king gave in, and then sent him on his way with gold, silver, silk, thirty horses, twenty-five servants and letters of introduction to twenty-four kings along the road.",
      "At Bamiyan he saw the two giant Buddhas shining with gold and wrote down their size, the best early record we have of them. He came home in 645 after sixteen years, with 657 books carried on twenty horses, and the emperor welcomed the man who had left without leave. Centuries later his travels became the novel Journey to the West.",
    ] },
  { key: "silkmonks", name: "The Silk Smugglers", years: "about 552", role: "Two monks in the pay of the emperor Justinian", kind: "monk",
    from: "Kashgar", to: "Constantinople", route: "Central Asia to Constantinople, about 552",
    tales: [
      "Around 550, two monks told the emperor Justinian a secret. They had lived in a land they called Serinda, and they knew that silk was not combed from trees, as many Romans thought, but spun by worms. Justinian promised them a great reward. They walked back east, and about two years later returned to Constantinople with silkworm eggs.",
      "The tradition is that they carried the eggs hidden inside hollow walking canes. The danger was heat: eggs that hatched on the road would starve, so they had to be kept cool across deserts and mountains. In Constantinople the eggs were warmed until they hatched, and the worms were fed on mulberry leaves.",
      "Byzantium had been paying a fortune in gold for silk, and much of it went to its enemy, Persia, which controlled the trade. Those few eggs started a silk industry that the emperors kept as their own monopoly for centuries. It is one of the oldest known cases of industrial espionage.",
    ] },
  { key: "silkprincess", name: "The Silk Princess", years: "a legend of Khotan", role: "Bride of the king of Khotan", kind: "hero-camel",
    from: "Chang'an", to: "Kashgar", route: "China to Khotan, as the legend tells it",
    tales: [
      "Long ago, says the legend, a king of Khotan asked for a Chinese princess as his bride. His envoy quietly told her that Khotan had no silk, and that if she wanted fine clothes she would have to bring the means to make them. Taking silkworms out of China was forbidden. She hid the eggs and some mulberry seeds in her headdress.",
      "At the frontier the guards searched everything in her caravan. But no guard dared to touch the headdress of a princess. So the secret China had kept for thousands of years rode out past the last gate on a young woman's head. The pilgrim Xuanzang heard the story in Khotan in the 600s and wrote it down.",
      "In 1900 the explorer Aurel Stein dug a painted wooden panel out of the sand near Khotan. It shows a lady in a tall headdress, and beside her an attendant pointing straight at it. The panel is now in the British Museum. Khotan still weaves silk today.",
    ] },
  { key: "miwnay", name: "Miwnay", years: "about 313", role: "Sogdian woman stranded in Dunhuang", kind: "hero-camel",
    from: "Dunhuang", to: "Samarkand", route: "Dunhuang to Samarkand, the journey she asked for",
    tales: [
      "In 1907 Aurel Stein found a lost mailbag in a ruined watchtower west of Dunhuang. Inside were letters written by Sogdian merchants around the year 313. They were never delivered. Two of them are from a woman named Miwnay, whose husband had left her in Dunhuang with their daughter and no money.",
      "To her husband she wrote: 'I obeyed your command and came to Dunhuang, and I did not listen to my mother or my brothers. Surely the gods were angry with me on the day I did your bidding. I would rather be a dog's or a pig's wife than yours!' The letter waited sixteen hundred years to be read.",
      "To her mother she wrote that she had asked one man after another to take her home to Samarkand, and each had refused. She was living on charity from a temple priest. Her daughter Shayn added a line: they had become servants of the Chinese. Nobody knows whether they ever got home. On this map, she does.",
    ] },
  { key: "duhuan", name: "Du Huan", years: "captured in 751", role: "Tang soldier taken prisoner at Talas", kind: "hero-camel",
    from: "Samarkand", to: "Ctesiphon", route: "Central Asia to Iraq as a prisoner, then home by sea in 762",
    tales: [
      "In 751 the armies of Tang China and the Abbasid caliphate met at the Talas river, north of here. China lost. Thousands of its soldiers were marched west as prisoners, Du Huan among them. It was the only battle the two empires ever fought, and it marked the farthest west a Chinese army would reach.",
      "Tradition says some of those prisoners were papermakers, and that they were put to work in Samarkand. True or not, Samarkand was soon famous for its paper, and Baghdad had a paper mill by about 794. From there the craft crossed North Africa and reached Spain some four hundred years after the battle.",
      "Du Huan spent eleven years in the lands of the caliph. In Iraq he found Chinese painters and weavers at work, and wrote down their names. In 762 he went home on a merchant ship to Guangzhou and wrote a book about it. The book is lost. About fifteen hundred words survive, quoted in an encyclopedia compiled by a relative.",
    ] },
  { key: "marcopolo", name: "Marco Polo", years: "1254 to 1324", role: "Merchant of Venice", kind: "hero-camel",
    from: "Rayy", to: "Dunhuang", route: "Venice to the court of Kublai Khan, 1271 to 1275",
    tales: [
      "Marco Polo left Venice in 1271, aged seventeen, with his father and his uncle. They carried letters from the pope and a flask of oil from the lamp at Christ's tomb in Jerusalem, which Kublai Khan had asked for. The journey to the Khan's summer court took three and a half years.",
      "Of the desert of Lop he wrote that a traveller who falls behind at night hears spirits talking, and they call him by name in the voices of his friends until he is lost. Sometimes, he said, you hear drums. The dunes near Dunhuang really do boom and sing when the sand slides.",
      "He came home after twenty-four years, was captured in a sea battle with Genoa, and told his story in prison to a cellmate who wrote romances. Many readers took it for a book of a million lies: paper money, black stones that burn. On his deathbed he was asked to take it back. He is said to have answered: 'I have not told half of what I saw.'",
    ] },
  { key: "barsauma", name: "Rabban Bar Sauma", years: "about 1220 to 1294", role: "Monk from Beijing, envoy to Europe", kind: "monk",
    from: "Chang'an", to: "Constantinople", route: "Beijing to Paris, about 1275 to 1288",
    tales: [
      "Bar Sauma was a Christian monk born near Beijing. Around 1275 he set out with his student Markos on a pilgrimage to Jerusalem. War blocked the last part of the road and they never got there. Instead, in Baghdad, the young student was elected head of the whole Church of the East. Neither of them saw China again.",
      "In 1287 the Mongol ruler of Persia sent Bar Sauma to Europe to seek allies. He saw Hagia Sophia in Constantinople, watched a sea battle in the Bay of Naples from a rooftop, and met the king of France in Paris. In Bordeaux he gave communion to King Edward I of England.",
      "He travelled west in the same years that Marco Polo travelled east, and like Polo he wrote it all down. His book is the only account of medieval Europe by a traveller from China. He counted thirty thousand students in Paris, and in Rome the pope gave him communion with his own hands.",
    ] },
  { key: "ibnbattuta", name: "Ibn Battuta", years: "1304 to about 1369", role: "Judge and traveller from Tangier", kind: "hero-horse",
    from: "Constantinople", to: "Taxila", route: "Tangier to China and back, 1325 to 1354",
    tales: [
      "Ibn Battuta left Tangier in 1325, aged twenty-one, to make the pilgrimage to Mecca. He set out alone, he wrote, 'as a bird leaves its nest.' He did not come home for twenty-four years. By the end he had covered about 117,000 km, roughly three times as far as Marco Polo.",
      "He reached Constantinople in the train of a Byzantine princess. She was married to the Mongol khan of the Golden Horde and was going home to have her baby. The emperor gave Ibn Battuta a horse, a robe of honour and a guide to show him the city. He rode back across the steppe in winter, wearing so many furs that he had to be lifted onto his horse.",
      "He crossed these mountains on his way to India, and explained their name. Hindu Kush, he wrote, means 'killer of Hindus', because so many slaves brought from India died there of the cold. In Delhi the sultan made him a judge. Back in Morocco thirty years after he left, the sultan there ordered him to dictate everything he remembered.",
    ] },
  { key: "alexander", name: "Alexander the Great", years: "356 to 323 BCE", role: "King of Macedon", kind: "hero-horse",
    from: "Rayy", to: "Taxila", route: "Persia to India, 330 to 326 BCE",
    tales: [
      "Alexander rode this way two centuries before there was a Silk Road, and several of its stops began as his camps. At Samarkand, then called Maracanda, a drunken feast turned into a quarrel, and he ran his old friend Cleitus through with a spear. Cleitus had once saved his life in battle. Alexander lay in his tent for three days and would not eat.",
      "In Sogdia a chief held a fortress on top of a sheer rock and mocked Alexander: find soldiers with wings. Three hundred men climbed the cliff at night with tent pegs and ropes. About thirty fell. At dawn the rest waved from the summit, and the fortress surrendered. Among the captives was Roxana, whom Alexander married.",
      "At Taxila the king opened the gates and gave him elephants. Alexander turned for home and died in Babylon, but Greeks stayed on in these valleys for three hundred years. When local sculptors first carved the Buddha in human form, they gave him wavy hair and the folded robe of a Greek god. That art travelled this road all the way to China.",
    ] },
  { key: "stein", name: "Aurel Stein", years: "1862 to 1943", role: "Archaeologist and explorer", kind: "hero-horse",
    from: "Kashgar", to: "Dunhuang", route: "Kashgar to Dunhuang, 1906 to 1908",
    tales: [
      "In 1907 Stein reached the Caves of the Thousand Buddhas near Dunhuang. A monk named Wang Yuanlu guarded a walled-up room there, sealed for nine hundred years and packed with manuscripts. Stein persuaded him to sell. For 130 pounds he took away twenty-four cases of manuscripts and five of paintings.",
      "Among them was a copy of the Diamond Sutra printed in the year 868. It is the oldest printed book in the world that carries a date, nearly six hundred years older than Gutenberg's Bible. In Britain Stein was knighted. In China he is remembered as a thief. Libraries in both countries now work together to put the cave's contents online.",
      "He covered about 40,000 km of Central Asia on foot and on horseback, and lost several toes to frostbite in the Kunlun mountains. A fox terrier always went with him, and every one was named Dash. There were seven in all. He died in Kabul at eighty, days after finally getting permission to explore Afghanistan.",
    ] },
  { key: "wangxuance", name: "Wang Xuance", years: "missions 643 to about 661", role: "Tang envoy to India", kind: "hero-horse",
    from: "Chang'an", to: "Bodh Gaya", route: "Chang'an to Magadha by way of Tibet and Nepal, 643 to 661",
    tales: [
      "Wang Xuance went to India as the Tang emperor's envoy at least three times, taking the new road through Tibet and Nepal. On a cliff in Kyirong, near the Nepal border, an inscription of 658 still records his passing.",
      "In 648 he arrived to find King Harsha dead and a usurper on the throne, who attacked his escort and robbed it. Wang escaped to Nepal, came back with Tibetan and Nepali soldiers, defeated the usurper and took him to Chang'an as a prisoner.",
      "Emperor Taizong was curious about Indian sugar. Chinese envoys of these years brought back the way cane juice is boiled into sugar in Magadha, and Chinese sugar-makers learned the art from them.",
    ] },
  { key: "wencheng", name: "Princess Wencheng", years: "about 623 to 680", role: "Tang princess, queen of Tibet", kind: "hero-horse",
    from: "Chang'an", to: "Lhasa", route: "Chang'an to Lhasa by the Tang road through Xining, 640 to 641",
    tales: [
      "In 641 the Tang emperor sent Princess Wencheng to marry Songtsen Gampo, the king who had united Tibet. She travelled for months by Xining and the source lakes of the Yellow River, and by tradition the king came to meet her there.",
      "She brought with her a statue of the Buddha as a young man. Today it is the Jowo, the most sacred image in Tibet, kept in the Jokhang temple in Lhasa, where pilgrims still walk round it day and night.",
      "Legend says she carried a mirror that showed her home, and at the Sun and Moon Pass she threw it down so she would stop looking back. Tibetans remember her as a bringer of crafts, crops and books.",
    ] },
  { key: "yijing", name: "Yijing", years: "635 to 713", role: "Buddhist pilgrim who went by sea", kind: "monk",
    from: "Tamralipti", to: "Nalanda", route: "Guangzhou to India by sea, 671 to 695",
    tales: [
      "Yijing sailed from Guangzhou in 671 on a Persian merchant ship. He stopped in Srivijaya on Sumatra to learn Sanskrit, and landed at Tamralipti, the port of Bengal, in 673.",
      "He studied at Nalanda for about ten years. He wrote down how its monks lived: the bells that marked the hours, the rules of the kitchen, and how a student was examined before he could take part in debate.",
      "He came home by sea in 695 with about four hundred texts. He also wrote short lives of some sixty monks who had gone to India before him. Many of them died on the way.",
    ] },
];


const BY = Object.fromEntries(FAMOUS.map((f) => [f.key, f]));
const MONASTERIES = ["kucha", "turpan", "dunhuang", "khotan", "bamiyan", "balkh", "termez", "taxila", "peshawar", "nalanda", "bodhgaya",
  "kushinagar", "lumbini", "vaishali", "rajgir", "varanasi", "mathura", "kannauj", "lhasa", "kathmandu", "changan", "karashahr", "kabul",
  "kunduz", "kashgar", "yarkand", "suyab", "wuwei"];
const MARKETS = ["kashgar", "samarkand", "bukhara", "kerman", "hormuz", "tabriz", "isfahan", "yazd", "balkh", "khotan", "dunhuang",
  "lanzhou", "changan", "luoyang", "ayas", "acre", "erzurum", "jiuquan", "zhangye"];
const CHURCHES = ["baghdad", "maragheh", "tabriz", "merv", "samarkand", "constantinople", "trebizond", "erzurum", "kashgar", "tus"];

// How each travels: km of road in an hour of the wall clock, the places they stop at for long (and for how many minutes),
// short stops elsewhere, how many stops a leg, and the hours a leg aims for. Then what the road says of them: riding,
// stopping (by place), and making ready to set out.
const WAYS = {
  zhangqian: { speed: 1000, linger: ["osh", "khujand", "balkh", "samarkand", "kashgar"], stops: 3,
    ride: ["rides with his staff of office held high", "rides with his old guide Ganfu, watching the hills for Xiongnu"],
    stop: ["is asking about the blood-sweating horses", "is writing down everything the market sells"],
    ready: ["is making ready, staff in hand", "is counting his men again"] },
  ganying: { speed: 1100, linger: ["ctesiphon", "basra", "merv", "hamadan"], stops: 2,
    ride: ["rides west as fast as the post horses allow", "asks every traveller the way to Da Qin"],
    stop: ["is asking sailors about the Western Sea", "is writing down what they say of Rome"],
    ready: ["is waiting for fresh horses", "has his orders from General Ban Chao"] },
  faxian: { speed: 650, linger: MONASTERIES, stops: 3, long: [14, 20],
    ride: ["walks slowly, leaning on his staff", "walks on, though he is past sixty"],
    stop: ["is copying a sutra by lamplight", "is resting at the monastery"],
    ready: ["is tying up his bundle of books", "has said his prayers and will soon walk on"] },
  kumarajiva: { speed: 600, linger: ["wuwei", "dunhuang", "turpan", "kucha"], stops: 2, long: [16, 20],
    ride: ["walks under guard with General Lü Guang's men", "walks east, practising his Chinese aloud"],
    stop: ["is teaching the monks there", "is translating, and will not be hurried"],
    ready: ["is gathering his books", "is under the general's orders to move on"] },
  xuanzang: { speed: 750, linger: MONASTERIES, stops: 3, long: [15, 20],
    ride: ["walks with his tall pack of books, his old red horse beside him", "walks on with his lamp lit over his pack"],
    stop: ["is debating with the monks at the monastery", "is reading in the monastery library"],
    ready: ["is loading books onto his horse", "has a letter of introduction for the next king"] },
  silkmonks: { speed: 750, linger: ["constantinople", "samarkand", "trebizond"], stops: 2,
    ride: ["walk fast, leaning on their canes and saying little", "keep to the shade, minding their canes"],
    stop: ["keep their canes close and their mouths shut", "are cooling something in the cellar of the inn"],
    ready: ["are wrapping their canes in wet cloth", "say they are only pilgrims, going home"] },
  silkprincess: { speed: 800, linger: ["khotan", "dunhuang", "yangguan"], stops: 2, long: [12, 18],
    ride: ["rides in a tall headdress that no guard dares to touch", "rides west to be married, her caravan heavy with gifts"],
    stop: ["is greeted with music by the whole town", "has not taken off her headdress all day"],
    ready: ["is having her headdress pinned", "is saying farewell at the gate"] },
  miwnay: { speed: 800, linger: ["samarkand", "dunhuang", "turpan"], stops: 2,
    ride: ["rides home to Samarkand at last, her daughter Shayn beside her", "rides west, and this time nobody refuses her"],
    stop: ["is asking for news of her mother", "is buying Shayn a sweet"],
    ready: ["has finally found a caravan to take her home", "is packing her letters"] },
  duhuan: { speed: 850, linger: ["samarkand", "baghdad", "merv", "basra"], stops: 2,
    ride: ["rides under guard, a prisoner of the caliph's army", "rides west, writing down everything he sees"],
    stop: ["is watching the papermakers at work", "has met Chinese weavers here and is writing their names"],
    ready: ["is waiting on his captors' orders", "is mending his boots"] },
  marcopolo: { speed: 950, linger: MARKETS, stops: 4, long: [15, 20],
    ride: ["rides with his father and uncle, asking about everything", "rides east, the Khan's oil flask wrapped in his cloak"],
    stop: ["is haggling in the bazaar and asking the price of everything", "is listening to a story in the market, and writing it down"],
    ready: ["is checking the pope's letters once more", "is buying supplies for the desert crossing"] },
  barsauma: { speed: 800, linger: CHURCHES, stops: 3, long: [12, 18],
    ride: ["walks with his student Markos, telling the beads", "walks west on a pilgrimage he will never finish"],
    stop: ["is praying with the Christians of the town", "is being welcomed by the bishop"],
    ready: ["is blessing those who stay behind", "has letters for the Patriarch"] },
  ibnbattuta: { speed: 1000, linger: ["bukhara", "samarkand", "balkh", "herat", "delhi", "multan"], stops: 3,
    ride: ["rides in so many furs he had to be lifted into the saddle", "rides on, as a bird leaves its nest"],
    stop: ["is guest of the judge and talking law", "is the guest of honour at a feast"],
    ready: ["is taking leave of his hosts, loaded with gifts", "is asking the way to India"] },
  alexander: { speed: 1300, linger: ["samarkand", "balkh", "kandahar", "herat", "persepolis", "babylon", "taxila", "khujand", "alexandria"], stops: 3,
    ride: ["rides Bucephalus at the head of his army", "rides east faster than any messenger"],
    stop: ["is founding another city and naming it after himself", "is holding a feast for his officers"],
    ready: ["is reading Homer before the march", "has the army ready to move at dawn"] },
  stein: { speed: 700, linger: ["niya", "miran", "dunhuang", "khotan", "yangguan"], stops: 3, long: [15, 20],
    ride: ["rides his pony with Dash the terrier trotting alongside", "rides on with his theodolite and his notebooks"],
    stop: ["is digging in the ruins with his men", "is photographing the ruins"],
    ready: ["is packing his crates of finds", "is writing letters to the British Museum"] },
  wangxuance: { speed: 800, linger: ["lhasa", "kathmandu", "kyirong", "bodhgaya", "pataliputra"], stops: 3,
    ride: ["rides with the Tang banner and a small escort", "rides south toward the snows"],
    stop: ["is carving a record of his passing into the cliff", "is meeting the king's ministers"],
    ready: ["is checking the emperor's gifts for the kings of India", "has the escort saddled"] },
  wencheng: { speed: 600, linger: ["xining", "riyue", "gyaring", "lhasa"], stops: 3, long: [15, 20],
    ride: ["rides on a white horse with her whole entourage behind her", "travels slowly, with the statue of the Buddha under its canopy"],
    stop: ["is being welcomed with songs and butter tea", "is resting her entourage by the lakes"],
    ready: ["is taking leave of her family", "is overseeing the loading of the statue"] },
  yijing: { speed: 350, linger: ["nalanda", "tamralipti"], stops: 2, long: [15, 20],
    ride: ["walks inland from the sea, his bundle of texts on his back", "walks with his alms bowl, still unsteady after the voyage"],
    stop: ["is studying with the masters of Nalanda", "is noting down the rules of the monastery kitchen"],
    ready: ["has landed at Tamralipti and is asking the way to Nalanda", "is drying his books after the voyage"] },
};

// Who tells the news in each land.
const TELLERS = { china: "A silk broker", gobi: "A camel driver", tibet: "A yak herder", tarim: "A melon seller", pamir: "A shepherd",
  gandhara: "A stupa keeper", india: "A pilgrim", bactria: "A horse trader", sogdiana: "A Sogdian merchant", persia: "A caravanserai keeper",
  mesopotamia: "A boatman", syria: "A spice seller", anatolia: "A muleteer", rome: "A Greek sailor" };
const tellerAt = (id) => TELLERS[PLACE[id]?.land] ?? "A merchant";
// A place's name; a leaf at the map's edge is the road that leaves by it, or comes in by it.
const nameOf = (id, from = false) => PLACE[id]?.kind === "edge" ? PLACE[id].name.replace(/^to /, from ? "the road from " : "the road to ") : PLACE[id]?.name ?? id;

// A list of places joined up by the roads between each one and the next, with where each of them falls in it.
function joinedAt(via) {
  const path = [via[0]], at = [0];
  for (let i = 1; i < via.length; i++) {
    path.push(...journey(via[i - 1], via[i]).slice(1));
    at.push(path.length - 1);
  }
  return { path, at };
}

// A traveller's journey in legs of two to six hours, each from one of their real stops to another. Each time they
// set out they ride the next leg; after the last, the first again.
const LEGS = new Map();
function legsOf(key) {
  if (LEGS.has(key)) return LEGS.get(key);
  const way = WAYS[key], via = VIA[key], { path, at } = joinedAt(via), along = kmAlong(path), total = along.at(-1);
  const km = (i) => along[at[i]];
  const count = Math.max(1, Math.round(total / way.speed / 3.5));
  const cuts = [0];
  for (let n = 1; n < count; n++) {
    const want = (total * n) / count;
    let best = null;
    for (let i = cuts.at(-1) + 1; i < via.length - 1; i++) if (best == null || Math.abs(km(i) - want) < Math.abs(km(best) - want)) best = i;
    if (best != null && best > cuts.at(-1)) cuts.push(best);
  }
  cuts.push(via.length - 1);
  const legs = cuts.slice(1).map((b, n) => {
    const legPath = path.slice(at[cuts[n]], at[b] + 1), k0 = along[at[cuts[n]]];
    return { via: via.slice(cuts[n], b + 1), path: legPath, km: along.slice(at[cuts[n]], at[b] + 1).map((k) => k - k0) };
  });
  LEGS.set(key, legs);
  return legs;
}

// Departures: one every 90 minutes of the wall clock, each up to half an hour late, so 60 to 120 minutes apart. Each
// run through the travellers is shuffled; those who may still be out when a run ends never open the next one.
const SLOT = 90 * MIN, LATE = 30 * MIN, FIRST = 4;
const KEYS = FAMOUS.map((f) => f.key).sort((a, b) => hash(`famous:${a}`) - hash(`famous:${b}`));
const OPEN = KEYS.slice(0, FIRST), CLOSE = KEYS.slice(FIRST, 2 * FIRST), MIDDLE = KEYS.slice(2 * FIRST);
function shuffled(list, seed) {
  const out = [...list];
  let h = hash(seed);
  for (let i = out.length - 1; i > 0; i--) {
    h = Math.imul(h, 1664525) + 1013904223 >>> 0;
    const j = h % (i + 1);
    [out[i], out[j]] = [out[j], out[i]];
  }
  return out;
}
const runs = new Map();
function whoSetsOut(slot) {
  const run = Math.floor(slot / KEYS.length);
  if (!runs.has(run)) {
    if (runs.size > 8) runs.clear();
    runs.set(run, [...shuffled(OPEN, `open:${run}`), ...shuffled(MIDDLE, `middle:${run}`), ...shuffled(CLOSE, `close:${run}`)]);
  }
  return { key: runs.get(run)[slot - run * KEYS.length], times: run };
}

// The journey that sets out in a slot: who, which leg, when it leaves and arrives, and its stops on the way.
const plans = new Map();
function planOf(slot) {
  if (plans.has(slot)) return plans.get(slot);
  const { key, times } = whoSetsOut(slot), way = WAYS[key], legs = legsOf(key), n = times % legs.length, leg = legs[n];
  const length = Math.max(1, leg.km.at(-1)), start = slot * SLOT + (hash(`late:${slot}`) % LATE);
  // Stops: the places of the leg they linger at, then their other real stops, as many as they make on a leg.
  const inner = leg.path.slice(1, -1).map((id, i) => ({ id, km: leg.km[i + 1] })).filter((s) => PLACE[s.id]?.kind !== "edge");
  const long = new Set(way.linger), real = new Set(leg.via.slice(1, -1));
  const pick = inner.filter((s) => long.has(s.id)).concat(inner.filter((s) => !long.has(s.id) && real.has(s.id)))
    .filter((s, i, all) => all.findIndex((x) => x.id === s.id) === i).slice(0, way.stops).sort((a, b) => a.km - b.km);
  const [lo, hi] = way.long ?? [10, 18];
  const stops = pick.map((s) => {
    const h = hash(`stop:${slot}:${s.id}`), longer = long.has(s.id);
    return { ...s, long: longer, ms: (longer ? lo + (h % (hi - lo + 1)) : 5 + (h % 6)) * MIN };
  });
  const still = stops.reduce((t, s) => t + s.ms, 0);
  const ride = Math.max(2 * HOUR - still, Math.min(6 * HOUR - still, (length / way.speed) * HOUR));
  const speed = length / ride;
  // Laid out in time: rides between the stops, each stop a pause.
  const parts = [];
  let t = start, k = 0;
  for (const s of stops) {
    parts.push({ t0: t, t1: t + (s.km - k) / speed, k0: k, k1: s.km });
    t += (s.km - k) / speed;
    parts.push({ t0: t, t1: t + s.ms, k0: s.km, k1: s.km, stop: s });
    t += s.ms;
    k = s.km;
  }
  parts.push({ t0: t, t1: t + (length - k) / speed, k0: k, k1: length });
  // The route, laid out only when someone is on it: laying out a long one takes time a first frame cannot spare.
  let route = null;
  const plan = { slot, who: BY[key], leg: n, legs: legs.length, path: leg.path, places: leg.path.map((id, i) => ({ id, km: leg.km[i] })),
    km: length, start, end: parts.at(-1).t1, parts, from: nameOf(leg.via[0], true), to: nameOf(leg.via.at(-1)),
    get route() { return route ??= routeOf(leg.path); } };
  if (plans.size > 64) plans.clear();
  plans.set(slot, plan);
  return plan;
}

// Where a journey is at a moment: how far along (d), how far through its time (t), and the stop it is making.
function placeIn(plan, now) {
  const part = plan.parts.find((p) => now < p.t1) ?? plan.parts.at(-1);
  const k = part.stop ? part.k0 : part.k0 + (part.k1 - part.k0) * Math.max(0, Math.min(1, (now - part.t0) / Math.max(1, part.t1 - part.t0)));
  const d = k / plan.km, t = (now - plan.start) / (plan.end - plan.start);
  const stop = part.stop ? { id: part.stop.id, name: nameOf(part.stop.id), until: part.t1, long: part.stop.long } : null;
  // When the line of the journey passes a point d of its route: the moment it gets there, or leaves it after a stop.
  const timeAt = (dd) => {
    const kk = dd * plan.km;
    for (const p of plan.parts) if (!p.stop && kk >= p.k0 - 1e-6 && kk <= p.k1 + 1e-6) return p.t0 + (kk - p.k0) / Math.max(1e-9, (p.k1 - p.k0) / Math.max(1, p.t1 - p.t0));
    return plan.end;
  };
  const near = plan.places.reduce((a, b) => (Math.abs(b.km - k) < Math.abs(a.km - k) ? b : a));
  const v = { slot: plan.slot, who: plan.who, leg: plan.leg, legs: plan.legs, path: plan.path, places: plan.places, km: plan.km,
    start: plan.start, end: plan.end, parts: plan.parts, from: plan.from, to: plan.to, t, d, near: nameOf(near.id), at: near.id, stop,
    left: plan.end - now, back: false, timeAt };
  return Object.defineProperty(v, "route", { get: () => plan.route, enumerable: false });
}

// Everyone on the road at this moment, the first to set out first.
export function visitsAt(now) {
  const last = Math.floor(now / SLOT), out = [];
  for (let slot = last - 6; slot <= last; slot++) {
    const plan = planOf(slot);
    if (plan.start <= now && now < plan.end) out.push(placeIn(plan, now));
  }
  return out;
}

// One traveller on the road now, by key; or, with no key, the one who set out last.
export function visitAt(now, key = null) {
  const all = visitsAt(now);
  return key ? all.find((v) => v.who.key === key) ?? null : all.at(-1) ?? null;
}

// The next to set out after now, and when.
export function nextOut(now, n = 2) {
  const out = [];
  for (let slot = Math.floor(now / SLOT); out.length < n; slot++) {
    const plan = planOf(slot);
    if (plan.start > now) out.push(plan);
  }
  return out;
}

const fill = (text, v) => text.replace(/\{(\w+)\}/g, (_, k) => v[k] ?? "");

// What the road says of the travellers of history now: who is where and doing what, who is about to set out, and who
// is heading for the places a caravan of yours will soon reach (`ahead`, place ids). One line, changing every half minute.
export function rumourAt(now, { ahead = [] } = {}) {
  const lines = [], soon = [];
  const near = new Set(ahead);
  for (const v of visitsAt(now)) {
    const way = WAYS[v.who.key], h = hash(`${v.slot}:${Math.floor(now / (10 * MIN))}`);
    if (v.stop) lines.push({ key: v.who.key, text: `${tellerAt(v.stop.id)} at ${v.stop.name} says ${v.who.name} ${way.stop[h % way.stop.length]}.` });
    else {
      lines.push({ key: v.who.key, text: `${tellerAt(v.at)} near ${v.near} says ${v.who.name} ${way.ride[h % way.ride.length]}, bound for ${v.to}.` });
    }
    const coming = v.places.filter((s) => s.km > v.d * v.km && near.has(s.id));
    if (coming.length) soon.push({ key: v.who.key, text: `${tellerAt(coming[0].id)} says ${v.who.name} is coming your way, toward ${nameOf(coming[0].id)}. Keep an eye on the road.` });
  }
  for (const p of nextOut(now)) {
    if (p.start - now > 3 * HOUR) continue;
    const way = WAYS[p.who.key], from = p.path[0];
    lines.push({ key: p.who.key, text: `${tellerAt(from)} at ${p.from} says ${p.who.name} ${way.ready[hash(`ready:${p.slot}`) % way.ready.length]}, before setting out for ${p.to}.` });
  }
  const turn = Math.floor(now / 30000);
  if (soon.length && turn % 2 === 0) return soon[(turn / 2) % soon.length];
  return lines.length ? lines[hash(`rumour:${turn}`) % lines.length] : null;
}

// The travellers who set out since any copy of the mod last told of one, each told once in the chronicle.
export function herald(keeper, now) {
  return visitsAt(now).filter((v) => heraldOnce(keeper, v.slot, now, nameOf(v.path[0], true),
    `${v.who.name} sets out from ${v.from}, bound for ${v.to}`));
}

// Where to look for a traveller not yet met, for the Book of Roads.
export function hintOf(key) {
  const via = VIA[key], way = WAYS[key], first = nameOf(via[0], true), last = nameOf(via.at(-1));
  const haunts = way.linger.filter((id) => via.includes(id)).slice(0, 2).map((id) => nameOf(id));
  return `Travels from ${first} to ${last}${haunts.length ? `, and lingers at ${haunts.join(" and ")}` : ""}.`;
}
