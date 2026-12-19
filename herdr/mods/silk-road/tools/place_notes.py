"""What a place's card says: what was traded there and a line or two of its history.

Landmarks and the old waystations have their cards in main.js; this covers every other place on the network.
HEIGHTS gives a pass its known height, since the elevation grid rounds summits down."""

NOTES = {
    # China and the Gansu corridor
    "luoyang": ("Silk, books, peonies",
                "Eastern capital of the Han, Wei and Tang. By tradition the White Horse Temple, founded here in 68, was "
                "China's first Buddhist temple, and the nearby Longmen Grottoes hold about 100,000 carved Buddhas."),
    "jiuquan": ("Grain, jade cups, horses",
                "The 'Wine Spring'. Legend says the Han general Huo Qubing poured the emperor's gift of wine into a spring "
                "here so that all his soldiers could share it, about 121 BC."),
    "yumen": ("Jade from Khotan, passing east",
              "The Jade Gate, named for the jade of Khotan that came through it. Its square mud-brick fort still stands "
              "in the desert north-west of Dunhuang, where the northern road left China."),
    "yangguan": ("Grain and water for the desert crossing",
                 "The gate to the southern road round the Taklamakan. The Tang poet Wang Wei made it the last farewell: "
                 "'west of Yang Pass you will meet no old friends'."),
    # Qinghai and the Tang road to Tibet
    "xining": ("Horses, wool, salt",
               "A frontier town on the Huangshui river where Chinese, Tibetan and Tuyuhun lands met. The Tang road to "
               "Tibet set out from here."),
    "riyue": ("Nothing but the view",
              "The Sun and Moon Pass. Legend says Princess Wencheng, riding to marry the Tibetan king Songtsen Gampo in "
              "641, looked back toward China here for the last time."),
    "qinghai": ("Horses, salt, fish",
                "China's largest lake, salty and about 3,200 m up. The Tuyuhun kingdom grazed horses round it, and its "
                "'blue sea' horses were famous at the Chinese court."),
    "dulan": ("Horses, wool",
              "A town of the Tuyuhun, whose kingdom held the Qinghai road from the 300s to the 600s. Tombs nearby held "
              "silks from both China and Persia."),
    "gyaring": ("Fish, salt from the plateau lakes",
                "One of the twin lakes at the source of the Yellow River, about 4,300 m up. By tradition Songtsen Gampo "
                "came here to meet Princess Wencheng on her way to Lhasa."),
    "yushu": ("Yak, butter, caterpillar fungus",
              "A Tibetan town on the upper Yangtze. A temple nearby honours Princess Wencheng, who is said to have "
              "rested here on her way to Lhasa."),
    "nagqu": ("Yak wool, butter, salt",
              "A herders' town on the high Changtang plateau, about 4,500 m up, where yak caravans gathered on the "
              "northern road to Lhasa."),
    "damxung": ("Yaks, butter",
                "A broad grassy valley below the Nyenchen Tanglha range, close to the sacred lake Namtso, on the last "
                "stage of the northern road to Lhasa."),
    # Tarim Basin
    "karashahr": ("Fish, horses, grapes",
                  "Ancient Agni, a Buddhist oasis kingdom beside Bosten Lake. Xuanzang passed through on his way west "
                  "in 630."),
    "korla": ("Pears, cotton",
              "An oasis on the Konqi river, where the old road from Loulan joined the northern road. Its fragrant pears "
              "are famous across China."),
    "aksu": ("Cotton, apples, horses",
             "Ancient Gumo, an oasis at the foot of the Tian Shan. Here a road turned north over the mountains by the "
             "Bedel Pass."),
    "loulan": ("Once: silk, grain and wool for the garrison",
               "Capital of the Kroraina kingdom beside Lop Nur. When the lake and its river moved in the 300s, the town "
               "was left to the sand. Sven Hedin found its ruins in 1900."),
    "miran": ("Once: grain for a Tibetan fort",
              "A fort and Buddhist shrines on the southern road. In 1907 Aurel Stein found wall paintings here of "
              "winged figures in a Roman style."),
    "charklik": ("Water and food for the desert crossing",
                 "The last town before Lop Nur on the southern road. Marco Polo called it Lop, and wrote that travellers "
                 "rested here a week before setting out across the desert."),
    "cherchen": ("Jade, fruit",
                 "An oasis on the southern road. Mummies more than 3,000 years old, dressed in woollen plaid, were found "
                 "in the graves of Zaghunluq nearby."),
    "niya": ("Once: silk, wool, grain",
             "The ruins of Cadota, left to the sand about the 300s. Stein dug up hundreds of wooden tablets here, "
             "written in Kharosthi, the script of Gandhara."),
    "keriya": ("Jade, melons",
               "An oasis where the Keriya river runs north into the Taklamakan and dies out in the sand."),
    "khotan": ("Jade, carpets, silk",
               "A Buddhist kingdom famous for its jade, carried east to China for more than 2,000 years. A legend says "
               "the first silkworms to leave China came here, hidden in a princess's headdress."),
    "yarkand": ("Wool, horses, goods from India",
                "A large oasis where the roads from India over the Karakoram met the southern road. From 1514 to 1705 it "
                "was the capital of the Yarkand Khanate."),
    # Tian Shan and Ferghana
    "bedel": ("Nothing: only ice and wind",
              "A pass over the Tian Shan. Xuanzang crossed it in 630, and wrote that three or four of every ten in his "
              "party died of cold on its glaciers."),
    "karakol": ("Fish, horses",
                "At the east end of Issyk-Kul, a mountain lake that never freezes. Xuanzang camped on its shore on his "
                "way west."),
    "suyab": ("Horses, felt, furs",
              "Capital of the Western Turks, near today's Tokmok. Xuanzang met their khagan here in 630, and in 679 "
              "the Tang built their westernmost fort beside it."),
    "taraz": ("Horses, wool, leather",
              "Ancient Talas. In 751 an Arab army defeated the Tang near the Talas river; legend says prisoners taken "
              "there taught the Arabs to make paper."),
    "isfijab": ("Horses, grain",
                "A walled market town where the steppe met the farmland, the frontier of the Samanid state in the "
                "800s and 900s."),
    "tashkent": ("Grain, horses, bows",
                 "Ancient Chach, an oasis of Sogdian traders and Turkic horsemen, famous for its bows. Xuanzang passed "
                 "through about 630."),
    "torugart": ("Nothing: a high road between valleys",
                 "A pass between the Tarim Basin and the valleys of the Naryn, on the road from Kashgar to Issyk-Kul."),
    "tashrabat": ("Shelter, fodder, water",
                  "A stone caravanserai of about the 1400s, in a high valley at 3,500 m, with a domed hall and about "
                  "thirty rooms for travellers waiting out the snow."),
    "naryn": ("Horses, wool",
              "A town on the Naryn, the upper course of the Syr Darya, on the road from Kashgar to Issyk-Kul."),
    "irkeshtam": ("Nothing: a high road between valleys",
                  "A pass into the Alai valley, on the road from Kashgar to Ferghana. Ptolemy's 'Stone Tower', a "
                  "trading place on Greek maps, may have stood not far away."),
    "osh": ("Silk, horses, fruit",
            "One of the oldest towns of Central Asia, below Sulayman Mountain. Its bazaar is one of the oldest on the "
            "road."),
    "andijan": ("Horses, silk, cotton",
                "A town of the Ferghana valley, whose 'heavenly horses' the Han emperor Wu went to war for in 104 BC."),
    "khujand": ("Fruit, silk, wine",
                "Founded by Alexander the Great in 329 BC as Alexandria Eschate, 'the farthest', on the Syr Darya."),
    # Karakoram, Pamir and Afghanistan
    "khunjerab": ("Nothing: only snow",
                  "A pass between the Pamir and Hunza. Its name is often read as 'valley of blood', after the bandits "
                  "who once raided caravans here."),
    "hunza": ("Apricots, gold dust",
              "A valley kingdom below Rakaposhi. Travellers' carvings on the Sacred Rock of Hunza go back to the 1st "
              "century."),
    "wakhjir": ("Nothing: only snow",
                "A pass at the head of the Wakhan corridor. Xuanzang came home this way over the Pamir, and Marco Polo "
                "crossed the same high plateau."),
    "ishkashim": ("Lapis lazuli, rubies, horses",
                  "A town on the Panj river where the road from the Pamir came down to Badakhshan."),
    "faizabad": ("Lapis lazuli, rubies",
                 "Chief town of Badakhshan. The mines of Sar-i Sang in its mountains have sent lapis lazuli west for "
                 "6,000 years, as far as Egypt."),
    "kunduz": ("Grain, horses",
               "Ancient Drapsaka in Bactria, on the road from the Oxus to the passes of the Hindu Kush."),
    "termez": ("Grain, cotton",
               "A crossing of the Oxus and a Buddhist centre under the Kushans, with the stupa of Fayaz Tepe and the "
               "cave monastery of Kara Tepe."),
    "herat": ("Carpets, silk, saffron",
              "Under the Timurids in the 1400s, capital of Khorasan, where the finest painters and poets of Persia "
              "worked."),
    "kandahar": ("Fruit, horses",
                 "Founded or refounded by Alexander as Alexandria in Arachosia. The Indian emperor Ashoka left an edict "
                 "here in Greek and Aramaic."),
    "ghazni": ("Horses, grain",
               "Capital of Mahmud of Ghazni about 1000, whose raids reached deep into India. The scholar al-Biruni "
               "worked at his court."),
    "multan": ("Cotton, indigo, sugar",
               "An old trading city of the Punjab, whose sun temple drew pilgrims from all India. Ibn Battuta stopped "
               "here in 1333."),
    # Transoxiana and Khorasan
    "tus": ("Grain, fruit",
            "Birthplace of the poet Ferdowsi, who wrote the Persian epic Shahnameh, and of the scholar al-Ghazali."),
    "nishapur": ("Turquoise, silk, pottery",
                 "A great city of Khorasan, famous for its turquoise, and home of the poet and mathematician Omar "
                 "Khayyam, who died here in 1131."),
    # Persia and Mesopotamia
    "rayy": ("Pottery, silk, carpets",
             "Ancient Rhages, one of the largest cities of Persia until the Mongols sacked it in 1220. Tehran grew up "
             "beside it."),
    "sultaniyeh": ("Silk, horses",
                   "Capital of the Mongol Ilkhans, built about 1302 to 1312. The tomb of Öljeitü here has one of the "
                   "largest brick domes in the world."),
    "tabriz": ("Silk, carpets, jewels",
               "Capital of the Ilkhans and the great market of the Mongol age. Marco Polo wrote that merchants came here "
               "from India, Baghdad and the west."),
    "maragheh": ("Grain, fruit",
                 "The Ilkhans' first capital. The astronomer Nasir al-Din Tusi built an observatory here in 1259."),
    "hamadan": ("Leather, carpets, ceramics",
                "Ancient Ecbatana, capital of the Medes and summer seat of the Persian kings. The physician Avicenna "
                "died here in 1037."),
    "bisotun": ("Nothing: a rock and a spring",
                "A cliff where Darius I carved an account of his reign about 520 BC, in Old Persian, Elamite and "
                "Babylonian. It helped scholars learn to read cuneiform."),
    "kermanshah": ("Grain, horses",
                   "A town of the Zagros on the road from Persia to Mesopotamia. Sasanian kings carved hunting scenes "
                   "in the rock arches of Taq-e Bostan here."),
    "baghdad": ("Paper, books, silk, everything",
                "The Round City built by the caliph al-Mansur in 762. Under the Abbasids it was one of the largest "
                "cities in the world and home of the House of Wisdom."),
    "babylon": ("Once: grain, dates, wool",
                "Capital of Hammurabi and Nebuchadnezzar on the Euphrates. Alexander the Great died here in 323 BC."),
    "susa": ("Grain, textiles",
             "A capital of Elam and of the Persian kings, where the Royal Road from Sardis ended. Alexander held a mass "
             "wedding of his officers here in 324 BC."),
    "basra": ("Dates, pearls, goods from India",
              "Founded as an Arab camp in 636, it became the port for ships to India and China. The tales of Sinbad "
              "the Sailor set out from here."),
    "isfahan": ("Silk, carpets, tiles",
                "A Seljuk capital, and from 1598 the capital of Persia under Shah Abbas I. Its people said 'Isfahan is "
                "half the world'."),
    "kerman": ("Carpets, wool shawls",
               "A desert city on the road from Yazd to Hormuz, known for its carpets and its shawls of goat wool."),
    "persepolis": ("Once: tribute from all the Persian empire",
                   "Ceremonial capital of the Persian kings from about 518 BC. Alexander burned it in 330 BC."),
    "shiraz": ("Wine, rosewater",
               "A city of gardens, home of the poets Saadi and Hafez."),
    "siraf": ("Pearls, goods from India and China",
              "The great port of the Persian Gulf in the 800s and 900s. Its ships sailed to India and China until an "
              "earthquake ruined it in 977."),
    "hormuz": ("Spices, pearls, horses for India",
               "An island port at the mouth of the Persian Gulf. Marco Polo came here twice; ships from India unloaded "
               "spices and pearls, and carried horses back."),
    # Anatolia, the Levant and Egypt
    "erzurum": ("Horses, leather",
                "Byzantine Theodosiopolis, a fortress town on the high road from Tabriz to the Black Sea."),
    "trebizond": ("Silk, hazelnuts",
                  "A Black Sea port, and from 1204 to 1461 capital of the Empire of Trebizond. Goods from Tabriz took "
                  "ship here for Constantinople and Italy."),
    "raqqa": ("Glass, pottery",
              "Harun al-Rashid's capital on the Euphrates from 796 to 809."),
    "aleppo": ("Silk, soap, spices",
               "One of the oldest cities still lived in, with a citadel on its hill and one of the longest covered "
               "markets in the world."),
    "damascus": ("Damask cloth, steel, dried fruit",
                 "One of the oldest cities still lived in, and capital of the Umayyad caliphs from 661 to 750. Damask "
                 "cloth and Damascus steel are named for it."),
    "tyre": ("Purple dye, glass",
             "A Phoenician island port, famous for its purple dye made from sea snails. Alexander joined the island to "
             "the shore with a causeway in 332 BC."),
    "acre": ("Silk, spices, sugar",
             "A crusader port and from 1104 their chief harbour. Marco Polo set out from here in 1271."),
    "petra": ("Incense, myrrh, spices",
              "Capital of the Nabataeans, cut into rose-red cliffs, rich from the incense trade of Arabia."),
    "gaza": ("Incense, wine",
             "The port where the incense road from Arabia reached the Mediterranean."),
    "pelusium": ("Linen, grain",
                 "A fortress at the eastern mouth of the Nile, the gate of Egypt on the coast road from Gaza."),
    "alexandria": ("Papyrus, glass, grain, spices",
                   "Founded by Alexander in 331 BC. Its lighthouse and its Library were famous across the ancient "
                   "world, and goods from the East reached it up the Red Sea and the Nile."),
    "tarsus": ("Linen, timber",
               "Birthplace of Paul the Apostle, at the southern end of the Cilician Gates. Antony and Cleopatra met "
               "here in 41 BC."),
    "ayas": ("Silk, spices, cotton",
             "The port of Lesser Armenia, where Marco Polo landed in 1271. Venetian and Genoese ships loaded goods "
             "brought from Tabriz."),
    "cilicia": ("Nothing: a gorge through the mountains",
                "A narrow gorge through the Taurus. Cyrus the Younger, Alexander and the crusaders all marched through "
                "it."),
    "sultanhan": ("Shelter, fodder, water",
                  "Built in 1229 for the Seljuk sultan Kayqubad I, one of the largest caravanserais in Anatolia, with "
                  "a great carved gateway."),
    # Chang'an to Chengdu and the Tea Horse Road
    "hanzhong": ("Grain, tea",
                 "Here Liu Bang was made King of Han in 206 BC. The Han dynasty, and the Chinese people, take their "
                 "name from it."),
    "guangyuan": ("Grain, timber",
                  "A town on the road over the Qinling to Sichuan. By tradition Wu Zetian, the only woman to rule China "
                  "in her own name, was born near here."),
    "jianmen": ("Nothing: a gate in the cliffs",
                "The Sword Gate, a pass between cliffs on the road from Chang'an to Chengdu. The poet Li Bai wrote that "
                "the road to Shu was harder than climbing to the sky."),
    "mianyang": ("Grain, silk",
                 "A town of the Sichuan basin on the Fu river. The poet Li Bai grew up near here."),
    "chengdu": ("Silk brocade, tea, lacquer",
                "Capital of Shu, famous for its silk brocade. The world's first paper money was printed here about "
                "1024."),
    "dujiangyan": ("Rice, from the water it brings",
                   "An irrigation work built about 256 BC by Li Bing. It splits the Min river and still waters the "
                   "plain of Chengdu."),
    "leshan": ("Tea, salt",
               "The Giant Buddha of Leshan, 71 m tall, carved into a cliff where three rivers meet, between 713 and "
               "803."),
    "yaan": ("Brick tea",
             "A rainy town where Sichuan's tea was pressed into bricks for the long road to Tibet."),
    "luding": ("Tea, passing west",
               "The Luding Bridge, hung on thirteen iron chains over the Dadu river in 1706, on the tea road to Tibet."),
    "kangding": ("Tea, horses, musk",
                 "The great market of the Tea Horse Road, where Chinese tea was traded for Tibetan horses."),
    "litang": ("Yak, wool",
               "One of the highest towns in the world, about 4,000 m up. The 7th Dalai Lama was born here in 1708."),
    "batang": ("Barley, tea",
               "A town on the Jinsha, the upper Yangtze, where the southern tea road crossed into Tibet."),
    "chamdo": ("Tea, salt, wool",
               "The gateway of eastern Tibet, where the northern and southern tea roads met beside the Mekong."),
    "lhorong": ("Yak, butter",
                "A herders' town on the tea road between Chamdo and Lhasa."),
    "lhari": ("Yak, butter",
              "A high post station of the tea road, about 4,500 m up, on the way to Lhasa."),
    "lhasa": ("Musk, wool, gold, tea",
              "Capital of the Tibetan empire from Songtsen Gampo in the 600s. The Jokhang temple keeps the statue of "
              "the Buddha that Princess Wencheng brought from Chang'an."),
    "shigatse": ("Wool, barley",
                 "Tibet's second city, seat of the Panchen Lamas at Tashilhunpo monastery, founded in 1447."),
    "lhatse": ("Barley, salt",
               "A town on the Yarlung Tsangpo, where the road to Nepal leaves the river."),
    "tingri": ("Salt, wool, grain from Nepal",
               "A trading village on a wide plain in sight of Everest, where Tibetan and Sherpa traders met."),
    "kyirong": ("Rice, salt",
                "A valley on the old road to Nepal. A rock inscription of 658 records the Tang envoy Wang Xuance "
                "passing this way to India."),
    "kathmandu": ("Metalwork, rice",
                  "Capital of the Licchavi and Malla kings. By tradition the Nepali princess Bhrikuti married the "
                  "Tibetan king Songtsen Gampo."),
    "lumbini": ("Pilgrims' offerings",
                "Birthplace of the Buddha. Ashoka set up a pillar here about 249 BC; it was found again in 1896."),
    "kushinagar": ("Pilgrims' offerings",
                   "Where the Buddha died and passed into nirvana."),
    "vaishali": ("Rice, mangoes",
                 "Capital of the Licchavi republic, one of the first republics on record. The Buddha often taught "
                 "here."),
    "pataliputra": ("Cotton, spices, elephants",
                    "Capital of the Maurya and Gupta empires. About 300 BC the Greek envoy Megasthenes described its "
                    "timber walls with 570 towers."),
    "nalanda": ("Books, learning",
                "A Buddhist university with thousands of monks. Xuanzang studied here for about two years. It was "
                "destroyed about 1200."),
    "rajgir": ("Rice, iron",
               "Rajagriha, the first capital of Magadha. The first Buddhist council met in a cave here after the "
               "Buddha's death."),
    "bodhgaya": ("Pilgrims' offerings",
                 "Where the Buddha became enlightened under the Bodhi tree. The Mahabodhi temple stands on the spot."),
    "tamralipti": ("Cotton, spices, pearls",
                   "The great port of Bengal. The pilgrim Faxian took ship here for Sri Lanka about 410, and Yijing "
                   "landed here in 673."),
    "varanasi": ("Silk, muslin",
                 "One of the oldest cities still lived in, holy to Hindus, on the Ganges. The Buddha gave his first "
                 "sermon at Sarnath close by."),
    "prayag": ("Pilgrims' offerings, grain",
               "Where the Ganges and the Yamuna meet. In 643 Xuanzang saw King Harsha give away his treasure to "
               "pilgrims at a great gathering here."),
    "kaushambi": ("Cotton, grain",
                  "Capital of the Vatsa kingdom on the Yamuna, where the Buddha stayed. An Ashoka pillar stands among "
                  "its ruins."),
    "kannauj": ("Perfume, cotton",
                "Capital of King Harsha in the 600s, who welcomed Xuanzang. Its perfumes are still famous."),
    "mathura": ("Red sandstone sculpture, cotton",
                "By tradition the birthplace of Krishna. Under the Kushans its sculptors carved some of the first "
                "images of the Buddha, in red sandstone."),
    "delhi": ("Horses, cloth",
              "Capital of the Delhi Sultanate from 1206. Ibn Battuta served here as a judge from 1334."),
    "thanesar": ("Grain, cloth",
                 "Sthanvishvara, the first capital of King Harsha. Nearby Kurukshetra is the battlefield of the "
                 "Mahabharata."),
    "jalandhar": ("Grain, cotton",
                  "An old Punjab town between the Beas and the Sutlej. Xuanzang stayed here on his way through India."),
    "lahore": ("Cotton, indigo",
               "A Punjab city on the Ravi that grew great under the Ghaznavids, and became their capital in the "
               "1100s."),
    "barbarikon": ("Turquoise, indigo, Chinese silk",
                   "The port of the Indus delta described in the Periplus of the Erythraean Sea in the 1st century. "
                   "Ships loaded turquoise, indigo and Chinese silk here."),
    "gilgit": ("Salt, gold dust, apricots",
               "A valley town deep in the Karakoram. Buddhist manuscripts found here in 1931 are among the oldest "
               "books to survive in South Asia."),
    # Where the roads leave the map
    "to_beijing": ("",
                   "Beyond the map the road runs on east to Beijing, the Mongol capital Khanbaliq, where Marco Polo "
                   "served Kublai Khan."),
    "to_rome": ("",
                "Beyond the map ships sail west through the Aegean to Venice, Genoa and Rome."),
    "to_egypt_west": ("",
                      "Beyond the map the coast runs west to Cyrene and Carthage."),
    "to_lanka": ("",
                 "Beyond the map ships sail south to Sri Lanka, and on to Southeast Asia and China."),
    "to_india_seas": ("",
                      "Beyond the map the monsoon winds carry ships to the ports of western India, and on to China."),
}

HEIGHTS = {"khunjerab": 4693, "torugart": 3752, "bedel": 4284, "wakhjir": 4923, "khyber": 1070, "cilicia": 1050,
           "riyue": 3520}
