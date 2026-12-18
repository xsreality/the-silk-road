# The Silk Road

Your agents travel the Silk Road, from Chang'an to Constantinople. Each agent is a caravan on a pixel-art map. It moves west while the agent works, makes camp when it is done, and halts with a broken wheel when it needs you. The map stays dark until your caravans travel through it. Every 40 minutes a traveller from history, such as Marco Polo or Xuanzang, rides part of the road and tells their story. The land turns through the four seasons on the real dates, each region as its year really goes. On the real dates of 31 festivals of the road, the towns put up lanterns, light bonfires and dance. There are two ways to use it:

- **As a mod in your own layout.** Open the map with `cmd-shift-a` or "The Silk Road" in the command palette. Put it in a status-bar block and it becomes a small road.
- **As the layout "The Silk Road".** The map runs as a wide band across the top of the window. A sidebar called the caravanserai lists your caravans, and your terminals sit beside it.

![The Silk Road](preview.png)

## What you see

The map opens as a dialog that fills 94% × 92% of the window. The background is `#120f0d` and the padding is 12px. All text is Palatino. Panels have a 2px bronze border (`#8a6a32`), a navy body (`#1c2132`), and a header (`#252b40`) with a gold `◆` and a gold small-caps title (`#e2bf6a`, 15px bold).

1. **Top bar** (50px). From left to right:
   - a camel and "THE SILK ROAD" (gold, 19px), with "Chang'an to Constantinople" in italics below;
   - a count for each status, each with a colored dot: on the road `#e0b050`, need you `#e8603f`, made camp `#86c35e`, resting `#9aa3c0`;
   - "11,260 km of road" and "N% of the map charted";
   - news of the famous traveller: either "★ Marco Polo is passing Peshawar · hear the tale" on a gold plate, or "Next famous traveller in N min". Under it, in pink italics (`#e89ab0`, 11px), the festival news: "✦ Christmas in Constantinople and Cappadocia · Dongzhi tomorrow";
   - the sky: a sun, or the moon in its real phase, with "Dusk" / "first quarter" or "sun sets 16:31";
   - the clock;
   - "Close esc".
2. **Left column** (300px), three panels:
   - **Caravans.** One block per space, with a roman numeral, the space's banner color and a count. Under it are chips such as "2 on the road · 1 resting". Then one row per agent: a status dot, the name, a thin progress bar (how far along the road), "12m" in red when blocked, "×3" when it has helpers, and a small sprite of its animal.
   - **Chronicle.** The last 5 events: "caravanmap breaks camp and rides on · 17:10 · Jiayuguan". Each older line is fainter. Festival lines have a pink dot.
   - **Selected traveller.** A 72×80 portrait, the name, the kind ("Camel merchant", "Horse rider", "Pilgrim monk"), the program, and the status. Then one line of story ("Through the last gate of the Great Wall · near Jiayuguan", "1,650 km from Chang'an · 8m on the road"), a progress bar, heading / height / next stop, and buttons **Go**, **Follow**, **Journal**, **Next ›**.
3. **Map** (the rest of the width, 960 × 540 map pixels scaled to fit, in a 3px `#3b2a14` frame). It is an isometric pixel-art land. Buildings, animals and people are modelled in small cubes, lit from the top left. Buildings are drawn at twice the fineness of the ground. Animals and people are drawn at four times, with rounded bodies, so legs, necks and faces stay sharp. Travellers stand at an angle, not side-on. The map has:
   - 18 landmark buildings, each labelled on a navy plate, and 12 waystations in italics. Each landmark shows the place in its prime where that is known: the Bamiyan Buddhas standing, Merv's turquoise dome, both wings of Taq Kasra;
   - region names in spaced capitals with an outline (TAKLAMAKAN, HINDU KUSH);
   - rivers, the Sea of Marmara with surf and sparkles, boats, clouds whose shadows move apart from them as the pointer moves, flocks of birds, snow over the high mountains, desert gusts, chimney smoke, flags on poles on the landmarks, turning waterwheels at Lanzhou, sheep and yaks, people walking near cities, and 8 non-agent caravans walking parts of the road;
   - festivals and market days beside the towns, each under a pink plate such as "✦ Nowruz";
   - zoom buttons (+ − ◇) at the top right, a compass at the bottom right, and a fog toggle at the bottom left ("17% charted · press M to show the whole map").
4. **Road profile** under the map. This is the whole road as a mountain cross-section, as wide as the map. It shows the 2,000 m and 4,000 m lines, each landmark with a tick and a name (labels alternate above and below), "Khunjerab Pass, 4,660 m", a gold line for how far the selected caravan has travelled on this crossing, a pin for each agent at its height, and a ★ for the famous traveller.

### The layout "The Silk Road"

![The Silk Road layout](layouts/silk-road.png)

The layout uses the theme `silk-road`: a navy background (`#161a28`), parchment text (`#ece0c4`), a gold accent and cursor (`#e2bf6a`), and a dark brown frame (`#120f0d`). There is no title bar; the window buttons sit at 12, 16. Dividers are 1px bronze (`#8a6a32`), and they turn gold on hover. From top to bottom:

1. **The road** (weight 2, at least 160px). This is only the map, filling the whole width. It is zoomed in so that it covers the band, and you drag it to see the rest. At the top centre is the famous traveller's plate, when one is riding. At the bottom left are **☰ Caravanserai** and the fog toggle.
2. **The camp** (weight 3, at least 200px), a row:
   - **Caravanserai** (300px, from 240 to 480px, id `sidebar`). It has the same three panels as the map's left column. The first is called "Caravanserai" and the chronicle shows 3 lines. Under each agent is its pack train: one line per helper, indented by depth, with "└", a small pack animal, the helper's name and a status dot.
   - **Work**: Herdr's `tabs` bar (42px), then the active tab's panes, each with a 30px `pane` header, a 1px border, a gold focus border and 6px corners. A hidden 368px panel on the right stacks Herdr's `files` and `changes`.
3. **Status row** (28px): Herdr's `workspace-status`, then the Silk Road road strip (600px).

**In the status bar** (when the mod sits in a layout block): on the right is a 340 × 16 road profile with a dot for each agent. On the left of it is one line of text. It shows the famous traveller when one is riding ("★ Marco Polo · near Peshawar"). Otherwise it shows the agent that has been blocked the longest ("api has waited 14m"). Otherwise it shows the festival news in pink (`#c8708e`), and on a day with no festival near, "Next famous traveller in 12m".

## How it behaves

- **The road.** Position comes only from working time. One crossing is 60 minutes of work. At Constantinople the caravan turns for home, and at Chang'an it sets out again. A caravan that stops makes camp where it stands, and later rides on from there. A new agent waits at the gates of Chang'an until its first work.
- **Statuses:**
  - **working:** walks in two frames with a small bob and kicks up dust.
  - **done:** a tent, a fire, bales of goods and a sparkle.
  - **idle:** a tent and a fire.
  - **blocked:** a broken wheel, a red pulsing halo and a speech bubble. After 10 minutes, three vultures circle. After 30 minutes, a sandstorm or snowstorm (snow above 2,800 m) closes over the caravan, its name plate turns red, and a warning toast says "api has waited 31m. A sandstorm is closing in near Merv. It still needs your word." Clicking the toast focuses the agent's pane.
- **Who looks like what.** The animal (camel, horse or monk) comes from a hash of the agent's address. Every space gets its own banner color, from 8 colors, and keeps it. Each live helper terminal of an agent walks behind it as a pack animal, up to 4.
- **Camps.** A caravan that stops within 0.7% of the road from a town lodges at its caravanserai. At night one window is lit for each guest, up to 3. Stopped caravans of one space that are close together sit in a ring around one bonfire.
- **Fog.** The map is a grid of 20 × 12 squares. A square is clear only where a caravan has passed in the last 20 hours, and it fades back to dark by 60 hours. The land around Chang'an is always clear. A town in the dark shows only a faint pulsing dot. Its card says "Travellers speak of a great city here…". `m` or the toggle shows the whole map.
- **Day and night.** The light follows the real sun at 40° north on today's date: dawn and dusk tints, a night veil that moonlight thins, lamps in windows, a glow around camps, and fireflies along the rivers in summer. Clicking the sky or pressing `t` previews dawn, noon, dusk and night, then goes back to live.
- **Famous travellers.** There are 14 travellers from history. A new one sets out every 40 minutes and rides for 26 minutes along the stretch they really travelled, in a new order each round. Each has 3 short true tales. At a first meeting a traveller tells tale 1. On each later visit, or on **Next tale ›**, they tell the next one. The first time one appears, the chronicle notes it and, if the map is closed, a toast says "Marco Polo is on the Silk Road". When the map opens, the traveller's card opens once. The card has **Next tale ›** and **Ride along**.
- **Cards.** Hovering a landmark shows its card: what it is today, its trade goods, its height, and the travellers near it. Clicking a landmark, waystation or region name pins its card. Clicking the map puts the card away.
- **Mouse.** Click a caravan or a row to select it. Double-click to follow it with the camera. Scroll or pinch to zoom (4 levels: 1, 1.5, 2.2, 3.2). Drag to pan when zoomed in. **Go** closes the map and focuses the agent's pane. The map reopens where it was left: the same zoom, spot, selected traveller and followed traveller.
- **Keys** (the map takes focus when it opens): `esc` closes, `↑ ↓ ← →` change the selection, `enter` goes to the agent, `f` follows it, `j` opens its journal, `m` switches the fog, `t` cycles the sky, `+ − 0` zoom.
- **Journal.** A parchment sheet over the map. It shows distance travelled, crossings, time on the road, and time spent waiting for you. Under that is a log grouped by day: "Passed Dunhuang", "Crossed the Khunjerab Pass at 4,660 m", "Took a room at the caravanserai in Merv, the work done".
- **Ordering.** Agents are sorted blocked, then working, then done, then idle, and then by how far west they are. The mod also sets Herdr's own agent order to match.
- **In the layout.** The road band, the caravanserai and the map dialog share who is selected, who is followed and whose journal is open. A click in one shows in the others. Clicking a helper line goes to it if it is an agent, or opens a peek of its terminal if it is not. A helper that is also an agent is listed under its leader, not on its own row. Following a traveller in the band zooms in one step, not two, because the band is already zoomed. **☰ Caravanserai** and `cmd-b` show or hide the sidebar. In this layout the road band also raises the "has waited" warnings. Each warning comes once, from whichever copy notices it first.
- **Seasons.** The map has four seasons, set by today's date. Each change fades over 20 days: winter to spring from 1 March, spring to summer from 5 May, summer to autumn from 20 September, and autumn to winter from 20 November. Each region keeps its real climate:
  - **Winter.** Snow lies on the Pamir, the Hindu Kush, Bamiyan and the Anatolian plateau, and deep in Persia and around Samarkand. China is cold and dry, with bare trees and a frozen Yellow River. Gandhara and Mesopotamia turn green with the winter rains. Fields lie fallow, and in snowy regions snow settles on roofs and landmarks.
  - **Spring.** About one tree in three is in blossom, and tulips and poppies flower in the grass and the steppe. Snow stays only on the high passes.
  - **Summer.** The land as it is the rest of the year, with Mesopotamia brown and dry.
  - **Autumn.** Leaves turn gold and red, and the poplars turn golden.
  - The deserts and the sea look the same all year.
- **Festivals.** There are 31 real festivals, each on its real date and in the towns that keep it:
  - **Dates.** `calendar.js` works them out from the sun and the moon. Chinese months start at the new moon in Beijing time, and month 11 holds the winter solstice. Qingming and Dongzhi are solar terms. Islamic months start the day after the new moon is seen in Mecca. Nowruz is the day of the spring equinox in Tehran. Orthodox Easter uses the Julian reckoning. Diwali is the autumn new moon in India. The rest have fixed dates. A festival can last several days, and most have an eve, when only the decorations and stalls go up.
  - **Examples.** The Spring Festival and Mid-Autumn in Chang'an, Nowruz from Merv to Kashgar, Ramadan and the two Eids in Samarkand and Bukhara, Easter and Christmas in Constantinople, Diwali in Taxila, and the Kalash feasts north of the Khyber.
  - **Ordinary days.** Kashgar has its Sunday market. Every day, up to 3 other towns get a market day, a wedding or a great caravan, and Constantinople can have chariot races. The day number picks them, so every copy of the mod agrees.
  - **Where.** Each town has an open patch of ground beside it (`SQUARES`). A landmark with no patch gathers in the street in front of it. A waystation with no patch has no festivals.
  - **Kits.** A festival is built from pieces. Lanterns, bunting or a flower garland hang at the back. Stalls stand in the middle, and a crowd dances in a ring round a bonfire or in front of the stalls. Clay lamps stand along the front. Lanterns, lamps and fires shine after dark. At night, fireworks go up over the town, above the fog, so you see them from far away. Kites fly for Qingming, Sizdah Bedar and the Double Ninth, and blossom drifts over Kashgar's orchards. Dragon boats race and lanterns float down the Yellow River below Lanzhou, and boats sail off Constantinople for Epiphany. Horses race round the Hippodrome. A wedding party walks the street, and a great caravan rests with its camels.
  - **Plates and cards.** A pink plate over each gathering names what is on ("✦ Ramadan · The Sunday market" in Kashgar, or "✦ Mid-Autumn, soon" on the eve). If a town's name is in the way, the plate goes under the gathering. Clicking it pins a card with the story, the dates ("12 April to 13 April"), the other towns that keep it, and anything else on in the same place.
  - **News.** The top bar and the status bar show what is on today and what comes next. The first time any copy sees a festival or a day's doing begin, the chronicle gets one line, such as "Lamps are lit for Diwali".
- Everything that moves glides between 4-second ticks. Nothing is redrawn while the window is hidden.

## Built from

- `mods/silk-road/`:
  - `mod.json`: `place: "none"`, an overlay `{ kind: "dialog", width: 0.94, height: 0.92 }`, and a palette entry for `mod.open {name: "silk-road"}`.
  - `keys.json`: `"cmd-shift-a": "mod.open:silk-road"`.
- `layouts/silk-road.json`: the layout. Root `column`, `title: "The Silk Road"`, `preview: "layouts/silk-road.png"`, `theme: "silk-road"`, `titlebar: "none"`, `traffic_lights: [12, 16]`, `background: "chrome"`, `terminal_padding: [10, 12]`.
  - `upper` column (gap 6):
    - `road`: block `{ mod: "silk-road", props: { role: "map" } }`;
    - `camp` row:
      - `sidebar`: block `{ mod: "silk-road", props: { role: "caravanserai" } }`;
      - `work` column: `tabs` block (`window_drag`), then a `work-body` row with the `main` block (`tab: "active"`, with a `pane` header) and a hidden `panel` stack of `files` and `changes`.
  - `status-row` (28px, not resizable): `status` (`workspace-status`) and `silk-road` (the mod with no props: the status-bar road).
- `themes/silk-road.json`: the layout's own theme. Because it has the same name as the layout, Settings offers it only there.
- The shipped mods it uses: `tabs`, `pane`, `files`, `changes`, `workspace-status`.
- `main.js`: the view (`SilkRoad`).
  - With `props().role` set to `"map"`, it draws only the map, filling its block.
  - With `"caravanserai"`, it draws only the three panels.
  - With `props().overlay` set, it is the full map dialog.
  - Otherwise it is the status-bar road. A bar that is given more than 120px of height turns into the map.
- `bar.js`: the status-bar road and its toasts. Toasts come only from the bar, because the bar is always there.
- `localStorage` keys: `road` (journeys), `view` (zoom, spot, selection, follow), `told` (which tale each traveller told last), `met`, `banners`, `whole`.
- `journey.js`: the shared bookkeeping (trips, chronicle, fog, waiting time, which famous visit was announced, which festivals the chronicle has noted). It keeps one module-level record for all copies of the mod and saves it to `localStorage` under `"road"`. At start, the newest saved record wins.
- `famous.js`: the travellers of history, their tales and the 40-minute schedule.
- `calendar.js`: `seasonOn(day)` gives the season, or the two seasons it is fading between and how far. It also has the Chinese, Islamic and Persian calendars, the solar terms, Orthodox Easter and Diwali, from the sun and the moon (Meeus). Dates are day numbers: whole days since 1 January 1970, as on the local wall calendar.
- `festivals.js`: the 31 festivals (`FEASTS`: name, towns, kit, date rule, story, chronicle line), the daily doings, `happeningsOn(day)`, `comingUp()`, and `heraldFeasts()` for the chronicle.
- `fete.js`: draws the festivals. `fete()` returns `ground` pieces (sorted in with the caravans), `glow` (over the night veil) and `sky` (over the fog). It also has the plate placement (`spotOf`) and the news line (`feastNews`).
- `scene.js`: generated data. It holds landmark and waystation positions, the road as a polyline with its distance, sprite sizes, flag spots (`FLAGS`: x, y, colour), the waterwheel box (`WHEEL`: x, y, w, h), the elevation profile, the fog grid, and the festival grounds (`SQUARES`: place → x, y, the middle of the patch's front edge).
- `art/`: 381 generated files, about 9.4 MB. The modelled things are PNG: the animals and riders (frames `a`, `b`, `still`, and `-r` for facing east), townsfolk, sheep, yak, caravanserai (`inn`, `inn-lit-1…3`), tent, bales and waterwheel. So are the ground in each season, `world-{spring,summer,autumn,winter}.png`, each with a `-4x` copy (shown above 1.2× zoom), and `profile.png`, `night.png`, `lights.png` and `fog-0…239.png`. While a season turns, `ground()` in `main.js` lays the next season over the last at a growing opacity. Small effects (clouds, birds, flags, snow, storms, glows, moon) are SVG, and so are the festival pieces: `lanterns`, `lanterns-gold`, `lamps`, `bunting`, `garland`, `firework-*`, `stall-a…c`, `dragonboat`, `floatlamp`, `kite-*` and `petals`. In `main.js`, `art(name)` picks `.png` or `.svg` with the `MODELLED` pattern.
- `tools/` (Python 3, standard library only). Run `python3 tools/build_art.py`, which takes about 40 seconds. It paints the four seasons in parallel. It wipes `art/` and writes it and `scene.js` again.
  - `hd.py` renders cube models to pixel art. Each pixel casts a ray, with light from the top left, shadows, darker corners, material textures and seven tones. `render(snow=)` settles snow on the faces that point up. A `Mat` with `outline=False`, such as twigs, gets no outline.
  - `landmarks.py` holds the 18 landmark models, with tables to scale and nudge them. Run it on its own for a preview.
  - `props.py` holds trees (with bare winter ones: `bare`, `bare_poplar`, `twiggy`, and a `leaf=` colour for spring and autumn), rocks, houses in five styles, the Great Wall, tents, the caravanserai, and the animals and people.
  - `build_art.py` lays out the map (the dunes are still drawn flat) and writes everything. The season tables (`GROUND`, `COVER` for snow, `SNOWLINE`, `BLOOMS`, `WARM`) and `look()` say how each region and tree looks in each season. `festive()` draws the festival pieces. `festival_squares()` finds a 46 × 16 patch beside each town with no building, water, steep hill, road, caravanserai or name plate on it, and at most a tree or two.
- `herdr` functions it uses: `agents()`, `terminals()` (a live terminal with a `parent` counts as a helper), `run("pane.focus")`, `run("mod.open")`, `run("terminal.peek")`, `run("layout.toggle", {id: "sidebar"})`, `setShared("silk-road.pick")`, `notify()`, `closeOverlay()`, `setAgentOrder()`, `settings().zoom`, `theme()`, `window().visible`, `checking()`, `localStorage`. It uses no network, runs no programs, and reads no files outside its folder.

## Watch out

- Image paths are relative to the Herdr home: `mods/silk-road/art/...`. If you rename the folder, change `ART` in `main.js`, `bar.js` and `fete.js`, and the `mod.open` names in `bar.js` and `mod.json`.
- Copies of a mod do not share `localStorage`, but they do share module state. That is why `journey.js` keeps one record in the module and lets the newest saved copy win when it loads. Without this, the map and the status bar disagree about where everyone is.
- Before the first `on_size_change`, positions are for a guessed size. Moving things are held back until the size is known. If they are not, everything glides across the map on the first resize.
- If you model a new sprite as a PNG, add its name to `MODELLED` in `main.js`. If you don't, the map asks for an `.svg` that doesn't exist.
- Don't restore a followed traveller before the first measure. Until the size is known, the traveller may not be placed yet, and the follow would be dropped.
- Divide pointer positions by `settings().zoom`, or zooming and dragging drift at any app zoom other than 1.
- Element ids include the zoom level and a "cut" counter. A zoom or a jump then makes new elements instead of gliding the old ones across the map.
- The selection, the follow and the open journal live in one module-level object (`pick`), so every copy of the mod agrees. A change also bumps the shared key `silk-road.pick`, so the other copies redraw.
- An agent can have no tab name, for example a helper on another machine. `nameOf` then falls back to the program name or the address. If it returns nothing, drawing breaks.
- The sidebar block must have the id `sidebar`. Herdr's stock `cmd-b` (`layout.toggle:sidebar`) and the **☰ Caravanserai** button both toggle that id.
- `setAgentOrder` changes the order Herdr uses for `cmd-]` / `cmd-[` while the map is open.
- Festival dates are day numbers on the local wall calendar, not instants. Compare them with `today(now)`, not with `Date.now()`, or a festival starts and ends at the wrong hour.
- The daily doings are picked from the day number, not from `Math.random()`. If they were random, the map and the status bar would show different market days.
- Fireworks and kites go in `sky`, after the fog. Put them before it and they vanish over uncharted land.
- `easter()` is right only until 2099.
- The season comes from the local date (`today(now)`), like the festivals, so it changes at midnight, not at a UTC hour.
- Both season layers must be full-size images in the same place. If the next season is not laid over the last, the map jumps from one season to the next on the first day of a turn.
- The fog clears only where agents have worked. A new install starts dark except around Chang'an.
- The map needs about 1000 × 700 px to read well. The layout has a 300px minimum for the map width and 260px for the height.

## Done when

- `herdr-app check mods/silk-road` passes.
- `cmd-shift-a` opens the map. `esc` and "Close esc" close it.
- A working agent walks west and its progress bar grows. After an hour of work it reaches Constantinople, and the chronicle says it turned for home.
- A blocked agent shows a broken wheel at once, vultures after 10 minutes, and a storm and a warning toast after 30 minutes.
- An agent that finishes near a town lodges at the caravanserai. Two stopped agents of one space next to each other share a bonfire.
- `m` switches the fog. Only land along the road the agents have travelled is clear.
- `t` cycles dawn, noon, dusk and night.
- A famous traveller appears within 40 minutes. The card starts at tale 1 and **Next tale ›** moves through all 3.
- After you zoom in, pan and close the map, it reopens at the same zoom and spot.
- `python3 tools/build_art.py` gives the same `art/` and `scene.js`, byte for byte.
- Double-clicking a caravan zooms in and follows it. **Go** focuses that agent's pane.
- `layout.switch {name: "silk-road"}` shows the road band on top, the caravanserai under it on the left, and your terminals beside it. `cmd-b` hides and shows the caravanserai.
- Selecting a caravan in the caravanserai selects it on the road band too. A helper is listed under its leader, and clicking the line goes to it or peeks at it.
- In the layout, an agent blocked for 30 minutes raises a warning toast.
- `calendar.js` gives these dates: Chinese New Year on 6 February 2027, Nowruz on 21 March 2027, Eid al-Fitr on 20 March 2026, Orthodox Easter on 2 May 2027, Mid-Autumn on 15 September 2027.
- On a festival day, the town shows the festival's kit under a pink plate. Clicking the plate pins its card. The top bar and the status bar name the festival, and the chronicle has one line for it, even with several copies of the mod open.
- On the eve of a festival, only the decorations and stalls are up, and the plate says "soon".
- At night, lanterns, lamps and fires glow, and fireworks show over the fog.
- `seasonOn()` gives winter on 15 February, winter fading into spring on 10 March, summer on 1 July, autumn on 1 November and winter on 25 December.
- In winter the Pamir, the Hindu Kush and Anatolia are white, the Yellow River is frozen, the trees in China are bare, and Gandhara and Mesopotamia are green. In spring, trees are in blossom. In autumn, the poplars are golden.
- During a turn, the map shows both seasons, the new one clearer each day. Fireflies come out only around summer.
- Put in a status-bar block 600px wide and 28px high, it shows the road strip with one dot per agent. Clicking it opens the map.
