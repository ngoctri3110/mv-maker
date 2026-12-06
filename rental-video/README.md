# rental-video

A vertical (9:16) promo video for a room or flat to rent, built from one `listings/<slug>/listing.json`, the room
photos and a voice script. Separate from the MV Maker skill. It lives here only to keep the method under version control.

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

The 3D sections are rendered as silent clips during `build` (one HyperFrames worker: more workers give blank WebGL
frames) and played inside the Remotion video. They re-render only when their scene or length changes.

## Use

```
npm install
python make.py new|locate|osm|tts|check|retake|build|sheet|render <slug>
python make.py area3d <slug> [--render]      # standalone 3D diorama cut
```

`SKILL.md` is the agent workflow (Vietnamese). `listings/` holds two worked examples (photos, voice and renders are
not committed).

Machine paths are environment variables: `VIENEU_PY`, `WHISPER_PY`, `FFMPEG_DIR`. Background music is not
included: put a WAV at `assets/audio/music.wav`.

Map data © OpenStreetMap contributors (ODbL).
