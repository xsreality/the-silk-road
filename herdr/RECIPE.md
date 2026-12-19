# The Silk Roads

Your agents travel the Silk Road. Each agent is a caravan on a pixel-art map of the real land, from the Aegean to Luoyang and the Ganges delta. Each space has a home city; its caravans ride the network of real roads while their agents work, make camp when they are done, and halt with a broken wheel when they need you. The map stays dark until your caravans travel through it. Travellers from history ride their real routes and tell their stories. The land turns through the seasons, and the towns hold 35 festivals on their real dates. There are two ways to use it:

- **As a mod in your own layout.** Open the map with `cmd-shift-a` or "The Silk Roads" in the command palette. In a status-bar block it becomes a small road.
- **As the layout "The Silk Roads".** The map runs as a band across the top of the window. A sidebar called the caravanserai lists your caravans, and your terminals sit beside it.

![The Silk Roads](preview.png)

## What you see

The map opens as a dialog that fills most of the window, styled in Palatino with bronze, navy and gold panels.

1. **Top bar:** a count of agents for each status, the km of roads and how much of the map is charted, news of the famous traveller and the festivals, the sky (sun, or the moon in its real phase) and the clock.
2. **Left column**, three panels. Click a panel's heading to fold it away:
   - **Caravans.** One block for each space, numbered as `ctrl-1`…`ctrl-9` pick them, with its home city. The space you are in has a gold frame. Each block lists its agents with a status dot, a progress bar and its animal.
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

**Options** in Settings > Look: Pane gaps, Road in the status bar, Sounds, Ambience, Map (only what is charted, or the whole map) and Motion (moving or still). The map's buttons and keys switch the last four as well, and the latest change wins.

**In the status bar,** the mod shows the classic road from Chang'an to Constantinople with a dot for each agent at the point nearest to it, and one line of news: the famous traveller, the agent that has waited longest, or the festivals.

## How it behaves

- **The network.** Each space has one of eight home cities: Chang'an, Luoyang, Samarkand, Baghdad, Constantinople, Alexandria, Pataliputra or Lhasa. A caravan plans its whole path when it sets out: to another home city and back, often by another way. Paths come from a fixed calculation on the agent and its trip, so every copy of the mod agrees. Position comes only from working time: an hour of work covers the length of the classic road, about 11,300 km.
- **Statuses.** Working caravans walk and kick up dust. Done and idle ones make camp with a tent and a fire. A blocked one shows a broken wheel. After 10 minutes vultures circle, and after 30 minutes a sandstorm or snowstorm closes in and a toast warns you.
- **Look.** An agent's animal (camel, horse or monk) comes from its address. Each space has its own banner colour. Each live helper terminal walks behind its agent as a pack animal.
- **Camps.** A caravan that stops near a town lodges at its caravanserai. Stopped caravans of one space that are close together share a bonfire. A caravan behind a ridge shows faintly through it.
- **Fog.** Land is clear only where a caravan has passed in the last 20 hours, and round the home cities. `m` shows the whole map.
- **Day and night.** The light follows the real sun: dawn and dusk tints, a night veil that moonlight thins, lamps in windows, and fireflies in summer. `t` previews the times of day.
- **Famous travellers.** 17 travellers from history take turns, a new one every 40 minutes, each riding through the places their journey really passed, leaving by the map's edge where it went on beyond, and telling 3 true tales.
- **Journal.** A parchment log of one traveller's trips, grouped by day: "Passed Dunhuang", "Crossed the Khunjerab Pass at 4,693 m".
- **Mouse and keys.** Click a caravan to select it. Double-click it on the map to follow it with the camera. Scroll to zoom and drag to pan. **Go** focuses the agent's pane. Keys: `esc`, arrows, `enter` (go), `f` (follow), `j` (journal), `m` (fog), `t` (sky), `s` (sounds), `a` (ambience), `x` (still), `+ − 0` (zoom).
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
- **Sounds.** A short sound when the chronicle has news: camel bells when a caravan sets out or rides on, a tent and a fire when it makes camp, a breaking wheel when it needs you, vultures and a storm as it waits, coins at a trade, a long trumpet for a traveller of history, a drum for a festival. If several come at once, the most urgent plays, and only trouble sounds come closer than 6 seconds apart. Ambience, off by default, plays a few seconds of the place a caravan is in every few minutes: wind, a river, a town, crickets or an owl at night. The ♪ and ≋ buttons on the map switch them. Every copy of the mod plays a sound once, and nothing plays while the window is hidden or Herdr's own sounds are off.
- **Night.** Lit windows and lamplight shine over the dark land. Caravans stand in front of them and darken with the night by their own silhouettes.
- **Festivals.** 35 festivals on their real dates, worked out from the sun and the moon: the Spring Festival in Chang'an, Losar in Lhasa, Nowruz from Tabriz to Kashgar, the Eids from Damascus to Samarkand, Easter in Constantinople and Alexandria, Holi, Diwali and the Magh Mela on the Ganges, Buddha Purnima at Bodh Gaya and Lumbini, and more. Ordinary days bring markets, weddings and great caravans. A festival shows lanterns, stalls, dancers and bonfires beside its town under a pink plate, with fireworks at night. The top bar, the status bar and the chronicle carry the news.
- Everything that moves glides between 4-second ticks. Only what is on screen is drawn, and nothing while the window is hidden. **Still** (the ❚❚ button, `x`, or the Motion option) stops every animation and glide, so the map costs next to nothing.

## Built from

- `mods/silk-road/`:
  - `mod.json`: an overlay dialog and a palette entry for `mod.open {name: "silk-road"}`. `keys.json` adds `cmd-shift-a`.
  - `main.js`: the view. `props().role` `"map"` draws only the map, `"caravanserai"` only the panels; an overlay is the full dialog; otherwise it is the status-bar road.
  - `bar.js`: the status-bar road and its toasts.
  - `journey.js`: the shared bookkeeping (trips, chronicle, fog), one module-level record for every copy, saved to `localStorage`. `routes.js`: the network, the home cities, and the path each caravan plans.
  - `encounters.js`: the meetings and everything said on the road, recorded once in the shared record so every copy shows the same.
  - `sounds.js`: which sound the chronicle's news gets, the ambience for a place, and the mute switches.
  - `famous.js`: the travellers of history and the places of their journeys. `calendar.js`: the seasons and the Chinese, Islamic, Persian and Indian calendars. `festivals.js` and `fete.js`: the festivals and how they are drawn.
  - `scene.js`: generated data: the places and roads, the classic road, landmark sizes, the ground tiles, the fog grid, river life and festival grounds.
  - `art/`: generated pictures, about 55 MB: the ground of each season in 2× and 4× tiles (palette PNGs), the 53 landmarks (by day, in snow, at night and their lit windows), and the sprites. Caravan sprites have a silhouette (`mask-*.svg`).
  - `sounds/`: 19 generated MP3s, about 0.9 MB.
  - `tools/` (Python 3 with numpy, scipy and Pillow): `build_art.py` draws the sprites, `scene_build.py . --terrain` the land (`terrain.py`), roads, landmarks (`landmarks.py`, `landmarks_new.py`) and `scene.js`, and `build_sounds.py` the sounds (it needs `lame`). `tools/geo/` holds the prepared data; `fetch_geo.py` (elevation, coasts, rivers, ground colour, Roman roads), `gazetteer.py` (each place's coordinates and description from Wikipedia) and `roads.py` (each road traced over the land) make it again. `places.py` lists the places and roads, `place_notes.py` their stories, `features.py` the peaks, lakes, lands of old and the river and range cards. `fetch_geo.py` also fetches the rainfall that decides deserts and seasons, and the Great Wall. `geo/SOURCES.md` credits the data.
  - `tools/cpu_check.py`: measures what the map costs Herdr in five views and compares it with `tools/cpu-baseline.json`. `--profile band` shows what each layer costs alone. The map reads the view to open at, and layers to leave out, from `bench.js`, which is otherwise `null`.
- `layouts/silk-road.json` and `themes/silk-road.json`: the layout and its theme. It uses the shipped mods `tabs`, `pane`, `files`, `changes` and `workspace-status`.
- `herdr` functions: `agents()`, `terminals()`, `spaces()`, `terminalRows()`, `playSound()`, `layoutOptions()`, `run()` (`pane.focus`, `space.select`, `mod.open`, `terminal.peek`, `layout.toggle`), `setShared()`, `notify()`, `closeOverlay()`, `setAgentOrder()`, `settings()`, `theme()`, `window()`, `checking()`, `localStorage`. No network, no programs, no files outside its folder. It reads the last lines of an agent's screen only to pick a joke, and keeps nothing of them.

## Watch out

- Image paths are relative to the Herdr home. If you rename the folder, change `ART` in `main.js`, `bar.js` and `fete.js`, `DIR` in `sounds.js`, and the `mod.open` names.
- Copies of a mod share module state but not `localStorage`. Keep shared state in the module, or the map and the status bar disagree.
- Nothing glides or fades for long. A `transition` redraws the whole window at the display's rate, up to 120 times a second; a `loop` at about 30. Slow movers are drawn afresh every `STEP` (0.4 s), a fraction of a pixel on; things that go to and fro use loops.
- Run `tools/cpu_check.py` after any change that draws more. It fails when a view costs more than 20% and 3 points above the baseline. Save a new baseline with `--save` only after a change meant to cost less.
- A new PNG sprite needs its name in `MODELLED` in `main.js`. One drawn above the night's lamplight also needs its name in `SHADED` in `build_art.py`.
- An SVG drawn with `svg()` keeps its proportions, so a shape that must fit a box needs a file in that box's proportions.
- Festival and season dates are day numbers on the local calendar. Compare them with `today(now)`, not `Date.now()`.
- Pick daily doings from the day number, not `Math.random()`, so every copy shows the same.
- The sidebar block must have the id `sidebar` for `cmd-b`.
- The map needs about 1000 × 700 px to read well.
- The element functions (`loop`, `transition`, `spring`) are shared with other mods. The still switch wraps them only while this mod draws, and each load wraps the originals again.
- While Herdr is not the front window, the map stands still and looks again every 32 seconds. While the map is open as a dialog, the band behind it keeps only its ground.
- Journeys are kept in a record with a version (`RECORD` in `journey.js`). A record of another shape is set aside, and every caravan starts again at home.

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
