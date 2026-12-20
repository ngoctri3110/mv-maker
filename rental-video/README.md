# rental-video

Build a vertical (9:16) room or apartment ad from an episode's `listing.json`, room
photos and a voice script. MV Maker selects the sections using the
[rental guide](../skills/mv-maker/reference/rentals.md). Run `mv rental` to check
the renderer location. Existing `listings/<slug>/` directories still work.

To start with a 90-degree camera sweep, put `area3d` first in `sections` and set
`"area3d": {"openingOrbit": true}` at the top level. The default inline shot
dives toward the building. The standalone tour keeps its closing orbit.
For a photo or price presentation without a map, omit `place` and use just
`photo`, `tiles` (icons with text) or `costs`. Skip `locate` and `osm` in that case.

What a video can contain (section `kind` in listing.json):

- `hook`, `area`, `location`, `photo`, `tiles`, `costs`, `end`: a 2D map explainer drawn by Remotion (`src/`)
  over a real OpenStreetMap map, with room photos and callouts, cost table, karaoke captions and a Vietnamese voice
  (VieNeu-TTS).
- `area3d`: a quick 3D tour of the places near the room on a watercolour paper map (`area3d/template.html`, Three.js
  rendered by HyperFrames; layout in `scripts/area3d.py`).
- `city3d`: a 3D block map of Ho Chi Minh City's districts that compares trips. `far` shows the current room
  far away with road distances to the centre, a famous place and the office. `near` shows the same trips from the
  listing, shorter (`city3d/template.html`, `scripts/city3d.py`; distances from the OSRM demo server, district outlines
  in `assets/city/hcm_districts.json` from OSM historic boundaries, refreshed by `scripts/fetch_city.py`).

The 3D sections render as silent clips during `build`. The inline renderer reuses MV Maker's
local Three.js and Playwright packages when installed. Run `npm ci --prefix skills/mv-maker/motion --ignore-scripts`
from the repository root and set `CHROME_PATH` if Chrome or Edge is not detected.
Only the repository templates and JSON data are loaded. Without the motion packages, the
original single-worker HyperFrames path remains available. The standalone 3D tour still uses HyperFrames.

## Use

```
npm install
python make.py new|locate|osm|tts|check|retake|build|sheet|render <slug>
python make.py area3d <slug> [--render]      # standalone 3D diorama cut
```

`SKILL.md` is the agent workflow (Vietnamese). `new` copies the blank
`listing-template.json`. Keep all filled listings and media in Video Studio.

For Video Studio, pass the absolute episode directory instead of the slug. Use the
MV Maker launcher to get it with `episode path <channel> [topic] <episode>`. Put
`listing.json` and `img/` directly in the episode and the WAV files in the channel's
`assets/audio/`. The shared renderer writes to the episode's own `build/` and `out/`.
Keep the original exports separately before rendering a revision. For a new listing,
use `python rental-video/make.py new "<absolute-episode-directory>"` from the repository
root, then fill in the blank fields locally. Provide the WAV effects used by the chosen
sections (`click.wav`, `pop.wav`, `ding.wav`, `whoosh.wav`). Do not commit channel assets,
completed JSON files, generated workspaces or renders.

The voice worker reuses the local or shared VieNeu interpreter registered with MV Maker.
Machine overrides are environment variables: `VIENEU_PY`, `WHISPER_PY`, `FFMPEG_DIR`. Background music is not
included: supply your own licensed `music.wav` and sound effects in `assets/audio/`.

Map data © OpenStreetMap contributors (ODbL).
