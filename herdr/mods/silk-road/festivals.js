// The feasts of the road, on their real dates, and the small doings of an ordinary day: markets, weddings, races.
import { chinese, solarTerm, hijri, hijriYears, nowruz, persian, easter, diwali, fullMoonFrom, dayOf, today, weekday, yearOf } from "./calendar.js";
import { noteOnce } from "./journey.js";
import { SQUARES, LANDMARKS } from "./scene.js";

// A landmark can always gather in its street; a waystation only where it has open ground of its own.
const placed = (p) => p in SQUARES || LANDMARKS.some((l) => l.key === p);

// What a festival is made of, from the art: decorations hang at the back, people gather in the middle, lamps along the front.
// "@night" keeps a piece for after dark.
const CHINA = ["changan", "lanzhou", "dunhuang", "Wuwei", "Zhangye"];
const ISLAM = ["samarkand", "bukhara", "merv", "kashgar", "Balkh", "baghdad", "damascus", "isfahan", "herat", "aleppo"];
const PERSIA = ["persia", "merv", "ctesiphon", "Balkh", "isfahan", "tabriz", "herat"];
const BYZANTIUM = ["constantinople", "cappadocia", "Antioch", "alexandria", "trebizond"];
const BUDDHIST = ["bodhgaya", "lumbini", "kathmandu", "nalanda", "varanasi"];

const fixed = (m, d) => (y) => dayOf(y, m, d);
const islamic = (m, d) => (y) => hijriYears(y).map((h) => hijri(h, m, d));

export const FEASTS = [
  { key: "losar", name: "Losar", at: ["lhasa"], kit: ["bunting", "crowd", "fire"], when: (y) => chinese(y, 1, 1), days: 3,
    text: "The Tibetan new year, which falls on or near the Chinese one. Houses are swept clean, new prayer flags go up, and on the first morning families make offerings of barley and butter at the shrine.",
    news: "Prayer flags go up for Losar in Lhasa" },
  { key: "maghmela", name: "the Magh Mela", at: ["prayag"], kit: ["bunting", "crowd", "stalls", "boats"], when: fixed(1, 14), days: 45, eve: 0,
    text: "In the month of Magh, pilgrims camp on the sands where the Ganges and the Yamuna meet and bathe at dawn. Every twelfth year it becomes the Kumbh Mela, the largest gathering of people on earth.",
    news: "Pilgrims bathe at the meeting of the rivers" },
  { key: "holi", name: "Holi", at: ["varanasi", "pataliputra", "prayag"], kit: ["petals", "crowd", "fire"], when: (y) => fullMoonFrom(dayOf(y, 2, 25)) + 1, eve: 1,
    text: "The festival of colours at the full moon of Phalgun. On the eve a bonfire burns the demoness Holika; in the morning everyone throws coloured powder and water at everyone else.",
    news: "Coloured powder flies for Holi" },
  { key: "vesak", name: "Buddha Purnima", at: BUDDHIST, kit: ["lamps", "bunting", "crowd"], when: (y) => fullMoonFrom(dayOf(y, 4, 20)), days: 1,
    text: "The full moon of Vaisakha marks the Buddha's birth, his enlightenment and his death. Pilgrims come to Lumbini, Bodh Gaya and Kushinagar, and lamps are lit under the Bodhi tree.",
    news: "Lamps are lit under the Bodhi tree for the Buddha's day" },
  { key: "epiphany", name: "Blessing of the Waters", at: ["constantinople"], kit: ["garland", "crowd", "boats"], when: fixed(1, 6),
    text: "At Epiphany a priest throws a cross into the sea and young men dive to bring it back. The one who finds it is blessed for the year. In Istanbul it is still done in the Golden Horn.",
    news: "The waters are blessed at Constantinople" },
  { key: "sadeh", name: "Sadeh", at: PERSIA, kit: ["fire", "crowd"], when: (y) => persian(y - 1, 11, 10),
    text: "Fifty days before the new year, Persians light a great bonfire against the winter cold. The Shahnameh says fire was found on this night, when a stone thrown at a serpent struck a spark.",
    news: "Bonfires burn for Sadeh" },
  { key: "laba", name: "Laba", at: ["changan", "dunhuang"], kit: ["stalls", "crowd"], when: (y) => chinese(y - 1, 12, 8),
    text: "On the eighth day of the twelfth month, Buddhist temples cook laba porridge of grains, beans and dried fruit and give it away. It marks the day the Buddha found enlightenment.",
    news: "The temples give out laba porridge" },
  { key: "chunjie", name: "the Spring Festival", at: CHINA, kit: ["lanterns", "crowd", "fireworks"], when: (y) => chinese(y, 1, 1) - 1, days: 3, eve: 2,
    text: "The Chinese new year begins at the second new moon after the winter solstice. Families gather for a feast on the eve, and firecrackers scare off Nian, a beast that comes for the village.",
    news: "Firecrackers greet the new year in Chang'an" },
  { key: "lantern", name: "the Lantern Festival", at: ["changan", "lanzhou", "dunhuang"], kit: ["lanterns", "crowd", "lamps", "fireworks"], when: (y) => chinese(y, 1, 15),
    text: "On the first full moon of the year the streets fill with lanterns. Under the Tang, the curfew of Chang'an was lifted for three nights so that everyone could walk out to see them.",
    news: "Lanterns light the streets for the first full moon" },
  { key: "suri", name: "Chaharshanbe Suri", at: PERSIA, kit: ["fire", "crowd"], eve: 0,
    when: (y) => { let d = nowruz(y) - 1; while (weekday(d) !== 3) d--; return d - 1; },
    text: "On the last Tuesday night of the year, people jump over small fires and sing: 'my yellow to you, your red to me'. The fire takes their pallor and gives them its warmth.",
    news: "People leap over fires for Chaharshanbe Suri" },
  { key: "nowruz", name: "Nowruz", at: ["samarkand", "bukhara", "merv", "persia", "kashgar", "Balkh", "ctesiphon", "isfahan", "tabriz", "herat"], kit: ["garland", "crowd", "stalls"],
    when: nowruz, days: 4,
    text: "The Persian new year begins at the moment of the spring equinox. Families set a table of seven things whose names begin with the letter 's'. It is kept from the Balkans to western China.",
    news: "The new year comes in with Nowruz" },
  { key: "sizdah", name: "Sizdah Bedar", at: ["persia", "merv", "samarkand"], kit: ["crowd", "kites"], when: (y) => persian(y, 1, 13), eve: 0,
    text: "On the thirteenth day of the new year, families leave their houses to picnic outdoors. At the end they throw the sprouted greens from the Nowruz table into running water, and the year's bad luck goes with them.",
    news: "Families picnic outdoors for Sizdah Bedar" },
  { key: "qingming", name: "Qingming", at: ["changan", "Wuwei"], kit: ["crowd", "kites"], when: (y) => solarTerm(15, y), days: 2, eve: 0,
    text: "Fifteen days after the spring equinox, families sweep their ancestors' tombs and fly kites. Some cut the string and let the kite go, to carry bad luck away.",
    news: "Kites fly over the tombs for Qingming" },
  { key: "blossom", name: "the apricot blossom", at: ["kashgar", "Kucha"], kit: ["petals", "crowd"], when: fixed(3, 25), days: 14, eve: 0,
    text: "Each spring the oasis orchards flower white and pink. Xinjiang is still one of the great apricot-growing regions of China.",
    news: "The apricot orchards are in flower" },
  { key: "easter", name: "Easter", at: BYZANTIUM, kit: ["lamps", "crowd", "garland"], when: easter, days: 2,
    text: "At midnight before Easter the churches go dark. One flame is lit and passed from candle to candle, until the whole crowd holds a light.",
    news: "Candles are passed hand to hand for Easter" },
  { key: "founding", name: "the city's birthday", at: ["constantinople"], kit: ["bunting", "races"], when: fixed(5, 11),
    text: "Constantine dedicated his new capital on 11 May 330. For centuries its birthday was kept with chariot races in the Hippodrome.",
    news: "Constantinople keeps its birthday with races" },
  { key: "buddha", name: "the Buddha's Birthday", at: ["dunhuang", "bamiyan", "taxila", "Kucha"], kit: ["bunting", "lamps", "crowd"], when: (y) => chinese(y, 4, 8), days: 2,
    text: "Buddhists bathe statues of the infant Buddha in scented water and carry images through the streets on great carts. The pilgrim Faxian watched such a procession at Khotan on his way to India.",
    news: "Images of the Buddha are carried through the streets" },
  { key: "joshi", name: "Joshi", at: ["khyber"], kit: ["garland", "crowd"], when: fixed(5, 13), days: 4,
    text: "The Kalash people of the Chitral valleys, north of the pass, welcome spring with Joshi: days of dancing, singing and fresh flowers in mid-May.",
    news: "The Kalash valleys dance for Joshi" },
  { key: "duanwu", name: "the Dragon Boat Festival", at: ["lanzhou", "changan"], kit: ["bunting", "crowd", "dragonboats"], when: (y) => chinese(y, 5, 5),
    text: "Dragon boats race to the beat of drums. The story says they first rowed out to search for the poet Qu Yuan, who drowned himself in the Miluo River.",
    news: "Dragon boats race on the Yellow River" },
  { key: "tirgan", name: "Tirgan", at: ["persia", "merv"], kit: ["bunting", "crowd"], when: (y) => persian(y, 4, 13),
    text: "In midsummer Persians splash each other with water and tie rainbow-coloured bands on their wrists. The feast honours Tishtrya, the star Sirius, who brings the rain.",
    news: "Water flies for Tirgan" },
  { key: "qixi", name: "Qixi", at: ["changan"], kit: ["lamps", "crowd"], when: (y) => chinese(y, 7, 7),
    text: "Once a year the herd boy and the weaver girl, the stars Altair and Vega, cross the Milky Way on a bridge of magpies to meet. Girls pray for skill with the needle.",
    news: "The weaver girl meets the herd boy tonight" },
  { key: "ghost", name: "the Ghost Festival", at: ["dunhuang", "lanzhou"], kit: ["lamps", "floats", "crowd@night"], when: (y) => chinese(y, 7, 15),
    text: "In the seventh month the gates of the underworld open. On its fifteenth night Buddhists hold the Ullambana feast and float lanterns on the rivers to guide lost spirits home.",
    news: "Lanterns float on the river for the Ghost Festival" },
  { key: "uchau", name: "Uchau", at: ["khyber"], kit: ["stalls", "crowd"], when: fixed(8, 20), days: 3,
    text: "The Kalash harvest feast. Shepherds come down from the high pastures with cheese, and there is dancing in the valleys north of the pass.",
    news: "The Kalash shepherds come down for Uchau" },
  { key: "grapes", name: "the grape harvest", at: ["turpan", "Hami"], kit: ["stalls", "crowd"], when: fixed(8, 20), days: 26, eve: 0,
    text: "The grapes ripen in late summer. They are dried in airy brick houses with walls full of holes, and the raisins are sold all over China.",
    news: "The grape harvest is in" },
  { key: "midautumn", name: "Mid-Autumn", at: ["changan", "dunhuang", "lanzhou", "Wuwei"], kit: ["lanterns", "crowd", "lamps"], when: (y) => chinese(y, 8, 15),
    text: "On the night of the brightest full moon, families eat round mooncakes and look at the moon together. The goddess Chang'e is said to live there with a jade rabbit.",
    news: "Families watch the full moon for Mid-Autumn" },
  { key: "mehregan", name: "Mehregan", at: PERSIA, kit: ["garland", "stalls", "crowd"], when: (y) => persian(y, 7, 16),
    text: "The autumn feast of Mithra, the god of friendship and promises. After the harvest, people gather with fruit, sweets and new clothes.",
    news: "The harvest is feasted for Mehregan" },
  { key: "chongyang", name: "the Double Ninth", at: ["changan", "Zhangye"], kit: ["garland", "crowd", "kites"], when: (y) => chinese(y, 9, 9),
    text: "On the ninth day of the ninth month people climb hills, drink chrysanthemum wine and wear sprigs of dogwood to keep harm away. The poet Wang Wei wrote of missing his brothers on this day.",
    news: "People climb the hills for the Double Ninth" },
  { key: "diwali", name: "Diwali", at: ["taxila", "Peshawar", "varanasi", "pataliputra", "kathmandu"], kit: ["lamps", "crowd", "fireworks"], when: (y) => (diwali(y) == null ? null : diwali(y) - 1), days: 3,
    text: "The festival of lights, at the new moon of autumn. Rows of small clay lamps stand in doorways to welcome Lakshmi, goddess of wealth, and many merchants open new account books.",
    news: "Lamps are lit for Diwali" },
  { key: "chawmos", name: "Chawmos", at: ["khyber"], kit: ["fire", "crowd", "lamps"], when: fixed(12, 7), days: 16, eve: 0,
    text: "The Kalash winter festival lasts about two weeks around the solstice, in the valleys north of the pass. There are torch-lit processions, bonfires and songs for the new year.",
    news: "The Kalash valleys light their fires for Chawmos" },
  { key: "yalda", name: "Yalda Night", at: PERSIA, kit: ["lamps", "fire", "crowd@night"], when: (y) => persian(y, 9, 30),
    text: "The longest night of the year. Families stay up past midnight eating pomegranates and watermelon and reading the poems of Hafez, to help the sun be born again.",
    news: "Families sit up through Yalda, the longest night" },
  { key: "dongzhi", name: "Dongzhi", at: ["changan", "lanzhou"], kit: ["lanterns", "stalls", "crowd"], when: (y) => solarTerm(270, y),
    text: "The winter solstice. In the north of China families eat dumplings. An old saying warns that whoever skips them will lose their ears to the frost.",
    news: "Dumplings for the winter solstice" },
  { key: "christmas", name: "Christmas", at: BYZANTIUM, kit: ["lamps", "garland", "crowd"], when: fixed(12, 25), days: 2,
    text: "The feast of the Nativity. In Constantinople the emperor walked in procession to Hagia Sophia, lit by thousands of oil lamps.",
    news: "The bells ring for Christmas" },
  { key: "ramadan", name: "Ramadan", at: ISLAM, kit: ["lanterns-gold", "lamps", "crowd@night"], when: islamic(9, 1), days: 29, eve: 0,
    text: "The month of fasting. Nothing is eaten from dawn to sunset. Then the fast is broken, often with dates and water, and the streets stay lit and busy far into the night.",
    news: "The month of Ramadan begins" },
  { key: "fitr", name: "Eid al-Fitr", at: [...ISLAM, "persia"], kit: ["lanterns-gold", "stalls", "crowd"], when: islamic(10, 1), days: 3,
    text: "The feast that ends Ramadan. People put on new clothes, visit their families, give to the poor and share sweets.",
    news: "Ramadan ends with the feast of Eid" },
  { key: "adha", name: "Eid al-Adha", at: [...ISLAM, "persia"], kit: ["bunting", "stalls", "crowd"], when: islamic(12, 10), days: 4,
    text: "The feast of the sacrifice, at the time of the pilgrimage to Mecca. Families share the meat of a sheep with relatives, neighbours and the poor.",
    news: "Families share the feast of Eid al-Adha" },
];

// The doings of an ordinary day. Which town has one comes from the day itself, so every copy of the mod agrees.
const TOWNS = ["changan", "lanzhou", "jiayuguan", "dunhuang", "samarkand", "bukhara", "merv", "persia", "cappadocia", "palmyra", "ctesiphon",
  "Wuwei", "Zhangye", "Hami", "Kucha", "Balkh", "Antioch", "Dura-Europos", "taxila", "kashgar"];
const DOINGS = {
  market: { name: "market day", kit: ["stalls", "crowd"], places: TOWNS,
    text: "Market day. Farmers and herders from the villages around come in to sell grain, fruit, wool and animals." },
  wedding: { name: "a wedding", kit: ["garland", "procession"], places: TOWNS,
    text: "A wedding party rides through town with drums and music, bringing the bride to her new home." },
  caravan: { name: "a great caravan", kit: ["caravan", "crowd"], places: ["jiayuguan", "dunhuang", "kashgar", "merv", "palmyra", "ctesiphon", "bukhara", "Hami"],
    text: "A great caravan has come in after weeks on the road. Merchants crowd round to see what it carries." },
  races: { name: "the chariot races", kit: ["bunting", "races"], places: ["constantinople"],
    text: "Races in the Hippodrome, which held about 100,000 people. The fans of the Blues and the Greens were fierce as parties, and in 532 their riot nearly brought down Justinian." },
};
const SUNDAY = { key: "sunday", name: "the Sunday market", kit: ["stalls", "crowd"], at: ["kashgar"],
  text: "Kashgar's Sunday market has drawn traders for centuries: carpets, knives, melons and hats, and a livestock market where sheep and horses change hands." };

const cache = new Map();
// The 60-day preview often spans New Year. Compute each feast's dates once
// for the three relevant years, keeping the catalogue's original order.
const dates = new Map();
function startsAround(year) {
  if (!dates.has(year)) {
    dates.set(year, FEASTS.map(f => [f, [year-1, year, year+1].flatMap(y => f.when(y))]));
    if (dates.size > 3) dates.delete(dates.keys().next().value);
  }
  return dates.get(year);
}

// Every feast and doing under way on a day, newest calendar first: { key, id, name, text, kit, at, start, end, eve, small }.
export function happeningsOn(day) {
  if (cache.has(day)) return cache.get(day);
  const out = [];
  for (const [f, starts] of startsAround(yearOf(day))) {
    const days = f.days ?? 1, eve = f.eve ?? 1;
    for (const start of starts) {
      if (start == null || day < start - eve || day >= start + days) continue;
      if (!out.some((o) => o.id === `${f.key}-${start}`)) {
        out.push({ ...f, at: f.at.filter(placed), id: `${f.key}-${start}`, start, end: start + days - 1, eve: day < start, small: false });
      }
    }
  }
  const busy = new Set(out.flatMap((o) => o.at));
  if (weekday(day) === 0) out.push({ ...SUNDAY, id: `sunday-${day}`, start: day, end: day, eve: false, small: true });
  let seed = (day * 2654435761) >>> 0;
  const next = () => (seed = (seed * 1664525 + 1013904223) >>> 0) / 2 ** 32;
  const kinds = Object.keys(DOINGS);
  for (let n = 0; n < 3; n++) {
    const kind = kinds[Math.floor(next() * kinds.length)], d = DOINGS[kind];
    const free = d.places.filter((p) => placed(p) && !busy.has(p));
    if (!free.length) continue;
    const place = free[Math.floor(next() * free.length)];
    busy.add(place);
    out.push({ key: kind, id: `${kind}-${place}-${day}`, name: d.name, text: d.text, kit: d.kit, at: [place], start: day, end: day, eve: false, small: true });
  }
  cache.set(day, out);
  if (cache.size > 40) cache.delete(cache.keys().next().value);
  return out;
}

export const happenings = (now) => happeningsOn(today(now));

// The feasts still to come, soonest first, for the next few weeks.
export function comingUp(now, count = 3) {
  const from = today(now), seen = new Set(), out = [];
  for (let day = from + 1; day < from + 60 && out.length < count; day++) {
    for (const h of happeningsOn(day)) {
      if (h.small || h.eve || seen.has(h.key) || happeningsOn(from).some((x) => x.id === h.id)) continue;
      seen.add(h.key);
      out.push({ ...h, inDays: day - from });
    }
  }
  return out.slice(0, count);
}

// A chronicle line the first time any copy of the mod sees a feast's day begin.
export function heraldFeasts(keeper, now, nameOfPlace) {
  for (const h of happenings(now)) {
    if (h.eve) continue;
    const text = h.news ?? `${h.name[0].toUpperCase()}${h.name.slice(1)} in ${nameOfPlace(h.at[0])}`;
    noteOnce(keeper, h.id, now, nameOfPlace(h.at[0]), text);
  }
}
