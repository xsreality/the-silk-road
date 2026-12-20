# The Silk Roads

Your agents travel the Silk Road. Each space is an expedition on a pixel-art map of the real land, from the Aegean to Luoyang and the Ganges delta, and its agents ride with it as caravans. Each space has a home city; its expedition rides the network of real roads while any of its agents works, makes camp when the last one stops, and keeps its place from one day to the next. An agent that needs you halts with a broken wheel. The places the expedition passes go into a passport for good, and its first chapter, the Jade Road, brings letters from the road. The map stays dark until your caravans travel through it. Travellers from history ride their real routes and tell their stories. The land turns through the seasons, and the towns hold 35 festivals on their real dates. There are two ways to use it:

- **As a mod in your own layout.** Open the map with `cmd-shift-a` or "The Silk Roads" in the command palette. In a status-bar block it becomes a small road.
- **As the layout "The Silk Roads".** The map runs as a band across the top of the window. A sidebar called the caravanserai lists your caravans, and your terminals sit beside it.

![The Silk Roads](preview.png)

## What you see

The map opens as a dialog that fills most of the window, styled in Palatino with bronze, navy and gold panels.

1. **Top bar:** a count of agents for each status, the km of roads and how much of the map is charted, news of the famous traveller and the festivals, the sky (sun, or the moon in its real phase) and the clock.
2. **Left column.** Click a panel's heading to fold it away:
   - **Needs your word.** Shown only while an agent is blocked: each one, the longest wait first, with how long it has waited, where, and a **Go** button that goes to it.
   - **Caravans.** One block for each space, numbered as `ctrl-1`…`ctrl-9` pick them, with its home city. The space you are in has a gold frame. Each block says where its expedition is, where it is bound and at what pace, and lists its agents with a status dot, a progress bar and its animal. Rows keep their order as caravans move: blocked agents first, the longest wait first, then by tab. Done and resting agents fold under "at camp", each with a word for its status. A new expedition shows its departure card: where it is bound, how far, about how many working hours at the current pace, and what it carries.
   - **Letters.** Shown once the road has sent one: each letter under a wax seal, a quiet count of the unread. A letter is read, answered or left for later. It never touches an agent.
   - **Chronicle.** The last few events of the road, such as "api breaks camp and rides on · 17:10 · Jiayuguan".
   - **Selected traveller.** A portrait, a line of story, where it is bound, its height and next stop, and the buttons **Go**, **Follow**, **Journal** and **Next ›**.
3. **Map.** The real land, 2900 × 1063 map pixels in Mercator, drawn from elevation data and stood up so mountains rise in front of what lies behind them, with cast shadows and snow on the high ranges. It fills the room beside the panels; drag to see the rest. Seas, lakes (with the old Aral Sea and Lop Nur) and about a hundred rivers are in their real places, and the 187 roads and sea lanes are drawn into the ground. About 156 places are marked by kind (home city, city, town, pass, port, ruin, the edge of the map) with their names, which give way to each other and appear as you zoom in; clicking one opens its card: what it is today, its story, what it traded, its height and its roads. 53 landmarks modelled in small cubes stand beside their towns. A minimap in the corner shows the whole land and every caravan; click it to look there.
4. **Road profile** under the map: the selected caravan's route as a mountain cross-section, with its towns, landmarks, passes and a pin for each caravan on that route.

### The layout "The Silk Roads"

![The Silk Roads layout](layouts/silk-road.png)

The layout uses its own theme, `silk-road`, and has no title bar. From top to bottom:

1. **The road:** only the map, filling the band. Drag it to see the rest.
2. **The camp:** the caravanserai sidebar (the same three panels) and your work: Herdr's tabs, the active tab's panes, and a hidden files/changes panel.
3. **Status row:** Herdr's `workspace-status` and the Silk Road road strip.

**Options** in Settings > Look: Pane gaps, Road in the status bar, Sounds, Sound volume, Ambience, Ambience volume, Music, Map (only what is charted, or the whole map), Motion (moving or still), Map activity (calm or lively) and Pace. The map's buttons and keys switch Sounds, Ambience, Map and Motion as well, and the latest change wins.

**In the status bar,** the mod shows the classic road from Chang'an to Constantinople with a dot for each agent at the point nearest to it, and one line of news: the agent that has waited longest (a click goes to it), else the famous traveller, else the festivals.

## How it behaves

- **The network.** Each space has one of eight home cities: Chang'an, Luoyang, Samarkand, Baghdad, Constantinople, Alexandria, Pataliputra or Lhasa. Paths come from a fixed calculation, so every copy of the mod agrees.
- **Expeditions.** Each space rides as one expedition. It moves while any of its agents works, and the work counts once however many agents do it: two agents working minutes 0 to 10 and 5 to 15 move it 15 minutes. It camps when the last one stops, where it stopped, and an agent that joins later rides on from there. Everyone travels with it: working agents ride ahead as scouts, resting ones ride in its covered wagon, and one that waits for you or has failed walks beside it under a pennant. Each agent keeps its status, waiting time and journal. Agents of one expedition never trade with each other. **Classic** journeys, in the Book of Roads, give every agent its own road again, as before.
- **Ride Along.** Select an agent and click Ride Along in the band or dialog. With the map focused, `r` toggles the view and Escape returns to the map. The scene follows the selected agent. The arrow keys change travellers. Use `t` to preview daylight and `x` to hold animation still. A waiting agent has a broken wheel. A resting agent pitches a tent. Everything below is passive and asks for nothing; Still mode freezes it, and none of it changes the journey.
  - **The party.** Each agent keeps one look all journey: its robe, turban, saddle cloth, baggage and the coat of its animal. The banner is in the space's colour and streams with the wind. Goods from trades ride lashed on behind, and keepsakes from travellers of history hang beside them. Scouts riding side by side chat now and then, and at a halt people wave, stretch and look round. Now and then a scout rides back with a letter. After dark the leader carries a torch and the wagon a lamp; in the cold, breath shows. Tracks stay behind in sand and snow, the party wades through shallow water at fords, dust turns gold at sunset, camp smoke follows the wind, and a branch sometimes reaches over the road.
  - **Weather and sky.** Weather follows the land and the season and changes over an hour or so: mostly clear or cloudy, with rain, the Indian monsoon, snow in winter and on the passes, sandstorms over the dunes, morning mist by the rivers, and summer storms with distant lightning. Cloud shadows slide over the valley, haze softens the far ridges, and heat shimmers over the dunes. At night the moon shows its real phase, and on clear nights the stars, the Milky Way, a shooting star and herders' fires far off come out.
  - **Life on the road.** Gazelles and wild horses graze and bolt as the party comes near, ibex stand on high crags, cranes fly over in spring and autumn, and dolphins leap beside the ship. Farmers sow, hoe and reap by the season, shepherds keep their flocks, waterwheels turn, children wave or run alongside, birds scatter from the verge, and animals drink at the crossings. About every half hour at Caravan pace something rare passes: a wedding, a falconer, a guarded covered cart, a lone musician, wild horses running, a caravanserai half buried in sand, an army on the horizon, lantern pilgrims at night, a shipwreck, and, once in many journeys, an eclipse.
  - **Cities.** Approaching a town, farms and orchards thicken, traffic fills the road both ways, the skyline rises, the party rides under the gate into a street of stalls and townsfolk, and on leaving it all falls behind again. Chang'an, Dunhuang, Khotan, Samarkand, Baghdad and Constantinople have their own look; other towns are built in the manner of their region. On a festival day the street is dressed for it, and windows and lanterns glow at night.
- **Scenery.** Each land road has a side projection of nearby ETOPO1 heights. Relief is exaggerated. The ground palette uses elevation, regional data and seasonal terrain colors. Buildings, plants and foreground rocks illustrate the setting. The closest stop supplies the landmark within 55 km. A river appears within 22 km of its crossing. Sea legs use a boat. A stretch of ground shorter than 40 km takes the look of the ground before it, so a few km of dunes never flash past in the steppe; the sea keeps its own. Trees, buildings and river crossings move together with distance along the route. Horse caravans keep their banner and lead ropes even at camp. The selected agent’s gait and nearby grass use a separate visual clock. Neither adds working time or distance.
- **Pace.** Working hours to ride the classic road, Chang'an to Constantinople, about 11,300 km: Express 1, Caravan 4, Traveller 8, Expedition 40, Pilgrimage 160. Set it in Settings > Look > Pace; Caravan is the default. Without the layout, the Book of Roads sets it. Each stretch of work counts at the pace it was done at, so changing the pace never moves a caravan back or on: an hour at Express then an hour at Expedition rides 11,568 km. Paces squeeze the land into working time; they are not how fast real caravans went.
- **Working time.** Only the time agents report working counts. A weekend away adds nothing. After a restart an expedition rides on for an agent that still reports the same start; work nobody saw is not counted.
- **The Jade Road.** A new expedition sets out for Khotan. There it gets a stamp in the passport, a load of white jade and a letter. The road goes on by Keriya, Niya and Cherchen to Charklik, where it divides: by Miran and the Yang Pass to Dunhuang and the Jade Gate, or over the Qaidam to Qinghai Lake and Xining. The letter asks which; unanswered, the caravan takes the Jade Gate. A choice changes only the road ahead. At the end of the chapter the expedition goes home and rides out and back as before. The facts it learns name their sources; the wording waits for a historian's review.
- **Discoveries.** A place is found when an expedition really rides past it, never by looking at the map. A found place keeps its name and card for good, whatever the fog does; the fog shows only where caravans have been lately.
- **The Book of Roads.** `b` on the map, or the ❦ button. The passport: places found, stamps, finished chapters, goods and what was learned, with each fact's source. It also shows the pace (and sets it when the map runs without the layout), sets the kind of journeys, and offers the Jade Road to an expedition that is wandering.
- **Statuses.** Working caravans walk and kick up dust. Done and idle ones make camp with a tent and a fire. A blocked one shows a broken wheel. After 10 minutes vultures circle, and after 30 minutes a sandstorm or snowstorm closes in and a toast warns you.
- **Look.** An agent's animal (camel, horse or monk) comes from its address. Each space has its own banner colour. Each live helper terminal walks behind its agent as a pack animal.
- **Camps.** A caravan that stops near a town lodges at its caravanserai. Stopped caravans of one space that are close together share a bonfire. A caravan behind a ridge shows faintly through it.
- **Fog.** Land is clear only where a caravan has passed in the last 20 hours, and round the home cities. `m` shows the whole map.
- **Day and night.** The light follows the real sun: dawn and dusk tints, a night veil that moonlight thins, lamps in windows, and fireflies in summer. `t` previews the times of day.
- **Famous travellers.** 17 travellers from history take turns, a new one every 40 minutes, each riding through the places their journey really passed, leaving by the map's edge where it went on beyond, and telling 3 true tales.
- **Journal.** A parchment log of one traveller's trips, grouped by day: "Passed Dunhuang", "Crossed the Khunjerab Pass at 4,693 m".
- **Mouse and keys.** Click a caravan to select it. Double-click it on the map to follow it with the camera. Scroll to zoom and drag to pan. **Go** focuses the agent's pane. Keys: `esc`, arrows, `enter` (go), `f` (follow), `j` (journal), `b` (Book of Roads), `m` (fog), `t` (sky), `s` (sounds), `a` (ambience), `x` (still), `+ − 0` (zoom). `b` only works in the focused map; `cmd-b` stays Herdr's.
- **In the caravanserai.** Click a space's heading to go to that space. Click an agent to select it, or double-click to follow it and go to its pane, switching space if needed. Hovering a row says this. Clicking a helper line goes to it, or peeks at it if it is not an agent.
- **Shared choice.** The road band, the caravanserai and the map dialog share who is selected, who is followed and whose journal is open.
- **Seasons.** Set by today's date, each change fading over 20 days from 1 March, 5 May, 20 September and 20 November. Each region keeps its real climate: snow on the high passes, Persia and Anatolia in winter, bare trees and a frozen Yellow River in China, green Gandhara and Mesopotamia in the winter rains, blossom and tulips in spring, golden poplars in autumn.
- **Rivers.** The rivers wind in meanders of uneven size and widen downstream, and side streams join them. Their banks have sand bars on the inside of bends, reeds, and a green floodplain. The water stands high in spring and low in autumn. In winter the Yellow River freezes, and the others freeze where snow falls.
- **Life on the rivers.** Boats ply the open stretches: sheepskin rafts and skiffs on the Yellow River, a sailboat and a round basket boat on the Tigris. Ducks paddle, and fishers, washerwomen, herons and a water buffalo keep to the banks. On frozen stretches the boats are gone and people fish through the ice.
- **Talk on the road.** Oval speech bubbles rise over whoever speaks, and stay on the map at its edges. Each caravan says something now and then that fits where it is and how it is doing: about 250 lines, mostly real history with a joke, walked in turn so they rarely repeat.
  - **Two caravans meet.** They greet each other in the local tongue ("Staray ma shay!" near the Khyber, "Kolay gelsin!" in Anatolia) and trade goods from the last towns they passed. The journals, the chronicle and the traveller card record it.
  - **A traveller of history.** They say something they really wrote or are told to have said, and the first time give a keepsake, such as Marco Polo's golden paiza. The card collects them, 17 in all.
  - **The people of the road.** Towns call out as a caravan passes, in the greeting of their land, Tibet and India among them, with what is on there today and word of the road ahead. Other caravans trade news, couriers want the road, pilgrims want alms, herders offer kumis, ferrymen and bridge keepers wait at the rivers, and innkeepers chat with their guests.
  - **When you give an agent work,** its caravan answers at once, with a joke about the kind of work if its screen shows what that is.
- **Sounds.** A short sound when the chronicle has news: camel bells when a caravan sets out or rides on, a tent and a fire when it makes camp, a breaking wheel when it needs you, vultures and a storm as it waits, coins at a trade, a long trumpet for a traveller of history, a drum for a festival. If several come at once, the most urgent plays, and only trouble sounds come closer than 6 seconds apart. Ambience, off by default, plays a few seconds of the place a caravan is in every few minutes, and every minute or so in Ride Along: hooves or feet on sand, stone, snow or grass, camel bells, a creaking wagon, mountain wind, a river growing louder near a ford, a market, waves and sails at sea, the campfire, crickets or an owl at night, and animal calls. Music, also off by default, plays a few quiet notes in the mode of the land now and then, most often at camp, at dusk or on arrival. Sound volume, Ambience volume and Music each have a level in Settings; trouble sounds always play at medium or louder. The ♪ button mutes everything and ≋ switches ambience. Every copy of the mod plays a sound once, and nothing plays while the window is hidden or Herdr's own sounds are off.
- **Night.** Lit windows and lamplight shine over the dark land. Caravans stand in front of them and darken with the night by their own silhouettes.
- **Festivals.** 35 festivals on their real dates, worked out from the sun and the moon: the Spring Festival in Chang'an, Losar in Lhasa, Nowruz from Tabriz to Kashgar, the Eids from Damascus to Samarkand, Easter in Constantinople and Alexandria, Holi, Diwali and the Magh Mela on the Ganges, Buddha Purnima at Bodh Gaya and Lumbini, and more. Ordinary days bring markets, weddings and great caravans. A festival shows lanterns, stalls, dancers and bonfires beside its town under a pink plate, with fireworks at night. The top bar, the status bar and the chronicle carry the news.
- **Motion follows attention.** Nothing glides: what moves is drawn afresh, a little further on, at each redraw. The band is calm while you work: it redraws every 3 seconds while a caravan moves and every 20 at camp. Nothing loops: a working caravan steps between its two poses at each redraw, and one that comes to need you pulses for 20 seconds, then shows a steady alarm. Touch the band and it is lively for a minute. Following a caravan redraws it every 0.6 s; the dialog redraws every 0.4 s with everything moving. The caravanserai redraws every 15 seconds, and at once when an agent's status changes. Map activity: Lively keeps the band lively all the time. Only what is on screen is drawn. Nothing is drawn while the window is hidden or the dialog covers the band, and every 30 seconds while Herdr is not the front window. **Still** (the ❚❚ button, `x`, or the Motion option) stops every animation, showing one pose of each sprite, so the map costs next to nothing. Travel never depends on any of this.
- **Saves.** Journeys are kept in a ledger beside the older record, which is never changed, so an older version still finds its journeys. On the first start the older record's caravans are carried over where they were, then ride on at the layout's pace; in a space with several, the furthest-travelled leads and the others are kept to continue instead. The places they really passed are the first discoveries, without dates. Discoveries, letters and choices are saved at once, routine progress every 30 seconds, fog and talk every 15. Each save is read back and checked before it replaces the last one. A save from a newer version is left alone and the book says so. A damaged save is kept as `ledger.damaged` and the journeys are rebuilt from the older record.

## Built from

- `mods/silk-road/`:
  - `mod.json`: an overlay dialog and a palette entry for `mod.open {name: "silk-road"}`. `keys.json` adds `cmd-shift-a`.
  - `main.js`: the view. `props().role` `"map"` draws only the map, `"caravanserai"` only the panels; an overlay is the full dialog; otherwise it is the status-bar road.
  - `bar.js`: the status-bar road.
  - `ride.js` draws a side view in place of the map. `ride-sky.js` (weather and sky), `ride-cities.js` (towns and festivals) and `ride-life.js` (animals, people and rare encounters) each paint at named depths of its scene. The existing timer requests a frame every 200 ms during visible active travel. The ride has no continuous native loops. Run `python3 tools/build_ride.py` after rebuilding the road network to refresh `art/ride/`. `tools/ride_walk.py` renders the walkers and riders in Blender (`ride_blender.py`); `ride_party_art.py`, `ride_sky_art.py`, `ride_cities_art.py` and `ride_life_art.py` (with `ride_life_blender.py`) draw the rest. Run `python3 tools/ride_landmarks.py` to refresh only the roadside views and `ride-sites.js` after changing the voxel models. The atlas keeps its isometric art.
  - `world.js`: the one update every copy asks for. The first copy in a moment moves the road and the expeditions and delivers sounds and toasts, once per event; the others get the same answer, so the order copies draw in changes nothing.
  - `journey.js`: each agent's own trip, the chronicle and the fog, one module-level record for every copy, saved to `localStorage` as `road`.
  - `ledger.js`: the ledger: its shape, checks, the carrying over of the older record, and checked writes. `book.js`: the ledger in use, the newest one any copy holds, saved in batches. `expedition.js`: each space's expedition, its pace, its discoveries and its chapter. `itineraries.js`: the Jade Road, its letter, facts and sources, written apart from the generated map.
  - `motion.js`: the modes, how often each redraws and what animates. `pages.js`: the Needs your word panel, letters, the departure card and the Book of Roads. `palette.js`: the shared look. `routes.js`: the network, the home cities, and the path each caravan plans.
  - `encounters.js`: the meetings and everything said on the road, recorded once in the shared record so every copy shows the same.
  - `sounds.js`: which sound the chronicle's news gets, the ambience and music for a place, the volumes and the mute switches.
  - `famous.js`: the travellers of history and the places of their journeys. `calendar.js`: the seasons and the Chinese, Islamic, Persian and Indian calendars. `festivals.js` and `fete.js`: the festivals and how they are drawn.
  - `scene.js`: generated data: the places and roads, the classic road, landmark sizes, the ground tiles, the fog grid, river life and festival grounds.
  - `art/`: generated pictures, about 70 MB: the ground of each season in 2× and 4× tiles (palette PNGs), the 53 landmarks (by day, in snow, at night and their lit windows), and the sprites. Caravan sprites have a silhouette (`mask-*.svg`).
  - `sounds/`: 150 generated MP3s, 50 sounds at three volumes, about 4.5 MB.
  - `tools/` (Python 3 with numpy, scipy and Pillow): `build_art.py` draws the sprites, `scene_build.py . --terrain` the land (`terrain.py`), roads, landmarks (`landmarks.py`, `landmarks_new.py`) and `scene.js`, and `build_sounds.py` the sounds (it needs `lame`). `tools/geo/` holds the prepared data; `fetch_geo.py` (elevation, coasts, rivers, ground colour, Roman roads), `gazetteer.py` (each place's coordinates and description from Wikipedia) and `roads.py` (each road traced over the land) make it again. `places.py` lists the places and roads, `place_notes.py` their stories, `features.py` the peaks, lakes, lands of old and the river and range cards. `fetch_geo.py` also fetches the rainfall that decides deserts and seasons, and the Great Wall. `geo/SOURCES.md` credits the data.
  - `tools/cpu_check.py`: measures what the map costs Herdr in five views and compares it with `tools/cpu-baseline.json`. `--profile band` shows what each layer costs alone. The map reads the view to open at, and layers to leave out, from `bench.js`, which is otherwise `null`. Measure a copy installed by `tools/install_preview.py` (mod and layout `silk-next`, with its own storage), with `--mod silk-next --layout silk-next`.
  - `tools/test/`: the mod in Node with a stand-in for Herdr. `TZ=UTC node --import ./tools/test/register.mjs --test tools/test/` runs the tests; `node tools/test/measure.mjs` measures what each copy builds and how often it wakes in fixed scenes, against `tools/render-baseline.json`.
- `layouts/silk-road.json` and `themes/silk-road.json`: the layout and its theme. It uses the shipped mods `tabs`, `pane`, `files`, `changes` and `workspace-status`.
- `herdr` functions: `agents()`, `terminals()`, `spaces()`, `terminalRows()`, `playSound()`, `layoutOptions()`, `run()` (`pane.focus`, `space.select`, `mod.open`, `terminal.peek`, `layout.toggle`), `setShared()`, `notify()`, `closeOverlay()`, `setAgentOrder()`, `settings()`, `theme()`, `window()`, `checking()`, `localStorage`. No network, no programs, no files outside its folder. It reads the last lines of an agent's screen only to pick a joke, and keeps nothing of them.

## What it costs

Measured with `tools/cpu_check.py` on Herdr 0.1.21, a 1728 × 1084 window on a MacBook, in points of one CPU core above a still map with every layer off. The code before The Long Journey and this code were installed side by side as preview copies and measured in turn, two runs each:

| View | Before | Now |
|---|---:|---:|
| Band while you work (Calm) | 32–36 | −0.5–1.4 |
| Band, Lively | — | 20–22 |
| Band, Still | — | about 0 |
| Dialog, whole map | 40–43 | 37–39 |
| Dialog, close up | 31–33 | 36 |
| Dialog, western view | 37–38 | 38–39 |
| Dialog, still close up | 5–6 | 3–5 |

Readings move by a few points from run to run, more when another terminal in the window is busy. Any native loop on screen costs about 20 points, however few there are, because Herdr repaints the window as long as one runs. That is why the calm band has none, and why the dialog, which animates everything, still costs as much as before.

## Watch out

- Image paths are relative to the Herdr home. If you rename the folder, change `ART` in `main.js`, `bar.js` and `fete.js`, `DIR` in `sounds.js`, and the `mod.open` names.
- Copies of a mod share module state but not `localStorage`. Keep shared state in the module, or the map and the status bar disagree.
- Nothing glides or fades for long. A `transition` redraws the whole window at the display's rate, up to 120 times a second; a `loop` at about 30, for as long as it is drawn, whether or not the script redraws. Slow movers are drawn afresh at each redraw; things that go to and fro use loops, and only in the layers the mode lets move (`MOVES` in `motion.js`).
- One native loop on screen costs about as much as hundreds. A calm mode must build none: step between poses at redraws instead (`motion.step`), and pulse an alarm only for `BURST` after it starts.
- Each copy has one timer, rescheduled by its mode. Do not add `every()` timers: each wakes the copy even when nothing is drawn.
- Move the road only through `step()` in `world.js`. A copy that moved it itself would take news from the others.
- Run `tools/cpu_check.py` after any change that draws more. It fails when a view costs more than 20% and 3 points above the baseline. Save a new baseline with `--save` only after a change meant to cost less.
- A new PNG sprite needs its name in `MODELLED` in `main.js`. One drawn above the night's lamplight also needs its name in `SHADED` in `build_art.py`.
- An SVG drawn with `svg()` keeps its proportions, so a shape that must fit a box needs a file in that box's proportions.
- Festival and season dates are day numbers on the local calendar. Compare them with `today(now)`, not `Date.now()`.
- Pick daily doings from the day number, not `Math.random()`, so every copy shows the same.
- The sidebar block must have the id `sidebar` for `cmd-b`.
- The map needs about 1000 × 700 px to read well.
- The element functions (`loop`, `transition`, `spring`) are shared with other mods. The still switch wraps them only while this mod draws, and each load wraps the originals again.
- While the map is open as a dialog, the band behind it keeps only its ground. The dialog says it is open with a heartbeat every second and clears it when it closes, not through its draws.
- Never change `RECORD` in `journey.js` or the shape of the `road` record: older versions and the carrying over read it. A new kind of saved journey goes in the ledger with a new `SCHEMA`, and a migration that reads the old one.
- Facts in `itineraries.js` need a source in `SOURCES` and a kind: history, account, legend or letter.

## Done when

- `tools/cpu_check.py` passes. `herdr-app check mods/silk-road` passes, the tools give the same `art/`, `scene.js` and `sounds/`, and `python3 tools/preview.py` draws labelled previews of the map.
- `cmd-shift-a` opens the map and `esc` closes it.
- A working agent rides from its space's home city toward another, and its card says where it is bound. A blocked one shows a broken wheel, vultures after 10 minutes, and a storm and a toast after 30.
- `m` switches the fog and `t` cycles the sky. A famous traveller appears within 40 minutes.
- In the layout, clicking a space's heading switches space, and double-clicking an agent goes to its pane. Hiding the road in Settings hides the status-bar road.
- `seasonOn()` gives winter on 15 February, spring fading in on 10 March, summer on 1 July and autumn on 1 November.
- Two working caravans that pass greet and trade, and both journals record it. Sending an agent a message makes its caravan answer.
- A blocked agent plays the breaking wheel once. `s` mutes every sound.
- In summer, boats move on the rivers. In winter, the Yellow River is frozen and people fish through the ice.
- On a festival day the town shows its festival under a pink plate, and the chronicle has one line for it.
- The tests pass, and `node tools/test/measure.mjs` shows every visible tree unchanged except where a change meant it.
- A new space sets out for Khotan. Its expedition keeps its place after Herdr restarts and when its agents close, and another agent of the space rides on from there. At Khotan the passport has a stamp and the caravanserai a letter; unanswered, the expedition takes the Jade Gate road at Charklik.
- Changing Pace in Settings leaves every caravan where it is.
- With an agent blocked, the caravanserai and the status bar show it first, and its toast comes once, even while the dialog covers the band.
