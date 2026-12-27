# storyboard.yaml schema

Interview timelines live in separate files. See [the podcast schema](podcast-series.md)
for `editorial.yaml` → `kinetic` (`at`, `label`, `pivot`), `dossier.yaml` → `rights`
and the `distribution` cue with ordered `bins`. These fields are not read by `mv render`.

Footage MVs: write a short `plan.yaml` (`plan-template.yaml`) and `mv auto <p> --plan plan.yaml` expands it into the
shots below; edit single shots afterwards.

For the six [editing presets](edit-styles.md), use `mv auto` for timing and source selection.
The storyboard itself accepts `preset: dossier | blockbuster | triangle | heatmap | mosaic | fight-edits`
for styling. Shot or layer `fx: [mosaic]` reveals a grid over 0.65 seconds. Use
`fx: ["mosaic:0.4"]` for a shorter reveal. The lyric style `triangle` animates words at three positions.
In a **plan only**, `sections: {"*": {shot_len: 2, shot_beats: 4}}` supplies defaults for every
section. The beat value takes precedence when the target tempo is known. Set it to null
to use seconds. Learned plans use one continuous section named verse.

## Top level

Multi-cut Dossier uses a separate [dossier.yaml timeline](dossier.md) with an
original audio window per cut. Its cues are not ordinary storyboard shot fields.
The optional Dossier `editorial` file, `beat` and `fade` cut fields and derived
reflection card are documented in [Editorial planning](dossier.md#editorial-planning).

| field | default | meaning |
|---|---|---|
| `voice` | Hải Đăng | Local VieNeu preset name for `mv tts`. Individual shots can override it. |
| `tts_gap` | 0.30 | Minimum pause in seconds after each recorded scene, 0 to 10. Speech retiming rounds boundaries up to shared proxy and final frames. |
| `title`, `slug`, `concept` | | display / output name / one-paragraph idea (shown in storyboard.md) |
| `preset` | | style preset or lyric-video template from `reference/presets.yaml` (`mv presets`); explicit values win, shots opt out with `preset: false` |
| `theme` | | a colour variant of the preset (`themes:` in presets.yaml), e.g. `theme: sunset` |
| `palette` | preset's | list of colours `$1 $2 $3` used by generated backgrounds (`gen:`); pick from the cover with `mv palette` |
| `blender_quality`, `blender_engine` | normal, eevee | 3D scenes in finals: `draft` `normal` `high` `ultra` (Cycles); `blender_engine: cycles` forces Cycles - reference/3d.md |
| `shader_quality` | normal | GPU shader backgrounds in finals: `draft`, `normal`, `high` (2x supersampling), `ultra` (+ motion blur; strong GPU) - reference/shaders.md |
| `platforms` | | where it will be posted: `tiktok` `reels` `facebook_reels` `facebook_feed` `shorts` `youtube`, or `all` / `vertical` / `meta` - lyrics move inside the strictest safe zone; `mv review` adds a platform check (`mv platforms`, platforms.md) |
| `color_match` | 0.6 with a footage preset | match exposure + white balance of every footage layer to the edit's median (0..1 strength; `true` = 0.6, `false` off; per layer `match: false`). `color_target` fixes the exposure (0..1) |
| `lyric_beat` | | lyrics react to the music: `pulse` (scale pop) or `glow`, or `{mode, every}` (every 2nd beat by default) |
| `short_cut` | first chorus | `m:ss-m:ss` - the short version `mv deliver` renders for TikTok / Reels / Shorts (snapped to bars) |
| `audio_fade_in` | 0 | audio fade-in seconds (short cuts get 0.25 automatically) |
| `loudness` | | integrated LUFS target (e.g. `-14`) - only for a mix far too quiet / loud; finished masters are left alone |
| `genre` | | cutting grammar for the edit check: `ballad` `pop` `kpop` `rap` `edm` `rock` `indie` `rnb` (`mv genres`, genres.md) |
| `cut_lead` | 0 | cut picture this much BEFORE each shot boundary: `1f`, `2f` (frames) or seconds (≤ 0.2). Audio/lyrics unchanged |
| `title_card` | | official-MV title: `{artist, title, sub, start, dur, style: official|center|minimal}` (official = lower-left, letter-spaced artist, "Title"); `center` also takes `y` (0..1, e.g. 0.8 under a poster) and `scale` |
| `end_card` | | closing card: `{text, sub, dur, start, style}` (default centred, last `dur` seconds) |
| `visualizer` | | audio spectrum on any video: `{type: bars|wave, color, opacity, area: [x0, y0, x1, y1]}` (poster videos use `poster.visualizer`) |
| `lang` | en | language of the `storyboard.md` labels (`en`, `vi`; others fall back to `en`) - set to the user's language |
| `audio` | | song file, relative to project folder |
| `format` | `9:16` | `9:16` 1080x1920 · `16:9` 1920x1080 · `1:1` · `4:5` |
| `fps` | 30 | final fps (proxy always 24) |
| `font` / `font_file` | Arial | caption font name / .ttf used for placeholder labels |
| `song_start` | 0 | offset into the audio file: the storyboard timeline starts there. `analysis.json` beats and `lyrics.yaml` stay timed on the audio file; the renderer shifts them, so cuts, beat effects and lyrics stay in sync |
| `soundtrack` | | `{music: true / false / file, sfx: true, volume: dB, bpm}`: a bed and effects mixed under the narration at render time. Written by `music:` and `sfx:` in an explain script. Composed music and effects need tech-night scenes, a music file works with any style |
| `caption_split` | false | set by `captions: true` in an explain script: `mv tts` writes caption-sized lyric lines timed to the voice |
| `fade_out` / `audio_fade_out` | 1.0 / 0 | end fades (s) |
| `sources` | | map id -> `{url, section, path, search, note, rights, wan}` |
| `shots` | | list, contiguous in time |
| `captions` | [] | fine-timed lines `{start, end, text, style, anim}` (song time) |
| `caption_anim` | fade | default caption animation: `fade` · `rise` · `pop` · `flicker` (neon switching on) · `none` |
| `lyrics_file` | | `lyrics.yaml` from `mv align` (lines with per-word timing) |
| `lyric_style` | subtitle (scroll for poster) | `subtitle` · `karaoke` · `word` · `typewriter` · `stack` · `neon` · `scroll` · `grunge` · `paper` · `marker` · `stagger` · `glide` · `slam` · `shine` · `streak` · `rise` · `glint` · `strike` (see lyrics.md) |
| `lyric_lead` | 0.15 | seconds a lyric line appears before it is sung (0.25-0.4 for sing-along lyric videos) |
| `lyric_highlight` | line | scroll only: `line` or `karaoke` (fill current line word by word) |
| `lyric_anim` | = caption_anim | subtitle style animation |
| `lyric_adlib` | same | lines written fully in brackets `(…)` (ad-libs, backing vocals): `same` = like any line · `small` = small display caps above the lyrics · `slam` = a full-frame slam card |
| `slam_bg` | white | `slam` cards: `white` / `black` card behind the letters · `none` = letters over the footage · `knockout` = the footage plays inside the letters cut out of a white card |
| `lyric_area` | auto | `[x0, y0, x1, y1]` fractions of the frame where lyrics live |
| `lyric_flip` | | the picture changes colour with every lyric line - a list of entries cycled line by line: `none` (picture as is) · `"#hex"` / `"$2"` (gradient map black -> colour -> white over the picture) · `["#a", "#b"]` or 3 colours (gradient map through them) · `{solid: "#hex"}` (flat colour). Any entry may be a dict with `text: "#hex"` = that line's lyric colour (`shine` style); light backgrounds get the `accent` colour by default. Each colour holds until the next line starts. e.g. `[none, "$2"]`, `[{solid: "$1"}, {solid: "$3"}]` |
| `lyric_mirror` | | water reflection: the frame above the waterline (picture + lyrics) flipped below it and rippling. `true` or `{axis: 0.58, ripple: 1.0, beat: chorus, dim: 0.7}` - `axis` = where the water starts (share of the height; keep `lyric_area` above it), `ripple` = wave strength, `beat` = `chorus` / `all` / `none` (beats that strike the water: stronger waves for a quarter second), `dim` = darkness at the bottom, `smear` = horizontal blur of the reflection in px at 1080p (0-40; ~10 = a wet road under headlights). `strike` lyric hits also strike the water |
| `font` / `display_font` | Be Vietnam Pro / Anton | lyric font / big kinetic (stack) font. Font spec: `"Family"`, `"Family:800"`, `"Family:900i"`, `"Family:900i@125"` - any Google Font, downloaded on demand (see fonts.md) |
| `typo` | | lettering: `{upper, color, outline_color, outline, shadow, shadow_color, spacing, slant, bold, size}` (see fonts.md); `size` scales every lyric style (1.3 = 30 % bigger); `paper` / `paper_text` colour the paper style, `marker_ink` the marker style's inked words |
| `accent` | #FFD24D | accent colour: karaoke fill, neon glow, stack highlight, progress bar |
| `poster` | | poster player: `{title, artist, title_font, artist_font, progress: true, time: true, visualizer: wave|bars|none, visualizer_color}` |
| `song_reading`, `look` | | review only: interpretation of the song / overall palette + signature + motif |
| `technique_plan` | | review only: list of `{section, time, meaning, recommend, why, options: [..]}` |
| `wow_moments` | | review only: list of strings |

Source file lookup: `path` if given, else `sources/<id>.(mp4|mkv|webm|mov|jpg|png...)`. Missing -> placeholder card.
Source extras: `gen: "<kind>:<colours>"` = generated background, no file needed - `solid`, `gradient`, `blocks`, `smoke`,
`particles`, `paper`, `grunge`, `crt`; colours `#hex`, `$1`-`$3` (palette) or `$a` (accent), e.g. `gen: "smoke:$1,$3"`.
GPU shader kinds that move with the song (reference/shaders.md): `tunnel`, `warp`, `grid`, `aurora`, `liquid`, `orbs`,
`kaleido`, `spectrum`, `shockwave`, `terrain`, `chrome`, and `glsl` (the project's own shader); options in
`shader: {speed, react, seed, ss, motion_blur, file}`.
`blender: {scene: stage|text3d|vinyl|city, ...}` = a 3D scene rendered in Blender for each shot that uses it, driven by
the song (reference/3d.md: dancer on a concert stage - mannequin, cartoon chibi, your rigged / VRoid .vrm character,
retimed or danced on its humanoid bones, toon look, lip-sync - 3D title / lyrics, record with the cover, night city).
`sync: 1.5` = this clip's time at song second 0 (written by `mv sync` into picks.yaml) for `lipsync` layers.
`search:` site keywords (a list = several phrasings), `look_for:` the picture to rank candidates by, `avoid:`, `orient:`
- used by `mv scout` (reference/matching.md).
`fixes.yaml` (written by `mv critique --fix`) is merged over `shots:` - a shot's own keys win, `fx` is appended,
`top:` keys are defaults; delete it to undo (reference/critique.md).
`picks.yaml` (written by `mv pick` / `mv ingest`) is merged over `sources:` - it adds `url`, `provider`, `creator`,
`rights`, `page` or a local `path` without touching storyboard.yaml.
Images are allowed as sources (stills; combine with `zoom` for Ken Burns).

### Wan 2.2 clips

Define a source with `wan` and use its ID as `src` in a shot layer. For example

```yaml
sources:
  lake_pan:
    wan:
      prompt: A slow camera push across a quiet lake at dusk, soft water ripples
      image: refs/lake.png
      frames: 49
shots:
  - id: S01
    start: 0
    end: 2
    layers: [{src: lake_pan}]
```

`prompt` is required. Omit `image` for text-to-video, or use a local PNG, JPEG, or WebP to animate a still.
Optional settings are `negative` (negative prompt), `width` and `height` (multiples of 32, inferred from `format`
by default), `frames` (49 by default, 4n+1 at 24 fps), `steps` (8), and `seed` (42). Match the clip length to the
shot and its in-point. Use a separate source ID for each version you want to keep.

After storyboard approval, run `mv wan <project> lake_pan` (omit IDs to generate all Wan sources). It uses a local
ComfyUI server or starts the installed `local-video/ComfyUI` beside MV Maker's projects. Use `--comfy-dir` for a
different installation or `--comfy-url` for a different local port. The Wan 2.2 TI2V-5B, UMT5, and VAE weights must
already be installed. The command writes `sources/lake_pan.mp4` and keeps existing files. Avoid `path`, `url`, `section`,
`gen`, or `blender` on the same source. Preview renders can show a placeholder before generation. Final renders
require the Wan clips used in the timeline.

## Motion sources

`sources.<id>.motion` declares a built-in Canvas/Three.js scene. Use the ID in a layer at speed 1.
The scene uses the shot clock. Leave `in`, `freeze`, `ramp` and velocity off. Keep file paths, Wan,
Blender and `gen` on separate IDs. Setup and script imports are in [motion.md](motion.md).

```yaml
sources:
  request:
    motion:
      style: system-flow
      title: One request
      items: [Client, API, Database]
      react: beat
shots:
  - {id: S01, start: 0, end: 4, layers: [{src: request}]}
```

| Field | Meaning |
| --- | --- |
| `style` | Required. `kinetic-stomp`, `swiss-grid`, `paper-story`, `vintage-collage`, `system-flow`, `neural-3d`, `city-route`, `metric-poster`, `story-diorama`, `story-cast` or `tech-night`. |
| `title` | Main text and fallback between cues. Required unless lyrics are enabled. Optional in story-cast. |
| `kicker`, `detail` | Optional heading and supporting text. |
| `items` | Up to six short labels. Required for flow steps and chart categories. Optional for network and city captions. One tier each in story-diorama, one board line each in story-cast. |
| `cues` | story-diorama, story-cast and tech-night. One per item, in order: seconds from the scene start or `"@words"` as written in the narration (`tts` when it differs from `text`). Default: evenly spread. |
| `cast` | story-cast, required. One or two of `{name, look, voice, colors}`. `look`: linh, minh, bac-si, ky-su, ba, robot. `colors` overrides skin, hair, top, legs with #RRGGBB. In an input script `voice` becomes the shot voice when that member speaks. |
| `speaker` | story-cast. The member whose mouth follows the narration. Leave it out for a silent scene. |
| `acting` | story-cast. List of `{at, who, mood, do, look}`. `at` is seconds or `"@words"` (`"@words#2"` = second time). `who` defaults to the speaker. Names are in [story-craft.md](story-craft.md#characters). |
| `set`, `framing` | story-cast. `room` (default) or `lab`. `auto` (default), `close`, `two` or `wide`. |
| `links`, `code`, `meters`, `carried`, `host_in` | tech-night boards. `carried` and `host_in` are written by `continue: true` and the mascot import, see [the board](tech-night.md#the-growing-board). |
| `mood`, `reveal` | tech-night. Music mood of the scene and the moment of a reveal, see [music](tech-night.md#music-and-sound-effects). |
| `kind`, `nodes`, `events`, `sign` | tech-night. Scene type and its diagram, see [tech-night.md](tech-night.md#scene-kinds). |
| `host` | tech-night. Mascot picture inside the project. In an input script `host` is a folder and `pose` picks a file. |
| `values` | Required for metric-poster and for tech-night bars. Supply one finite nonnegative number per item. |
| `react` | `beat` (default), `bass` or `none`. Pulse controls vary by style. |
| `lyrics` | Boolean, default false. Use the active word or line from `lyrics_file` as the headline. Set the shot's `lyric_style: none` to avoid duplicate ASS subtitles. |
| `palette` | Four quoted #RRGGBB colors for background, ink and two accents. Defaults depend on style. |

### Explainer provider

`style: explainer:<id>` selects a [vendored animation](explainer-video.md). Use `mv styles list --provider explainer`
for IDs. The unprefixed local styles and aliases keep their original behavior. In an **input script**,
`style: explainer:auto` resolves to one concrete style per scene using the optional `collection` and
scene `topic`. A saved storyboard always uses explicit IDs.

| Motion field | Meaning |
| --- | --- |
| `mode` | `adapt` by default, or `original` for the native template. Original mode does not draw the overlay title. Use `replace` for existing labels. |
| `source_range` | Optional [start, end] in seconds of native animation, retimed to the shot. Defaults to the whole template. |
| `camera` | Optional composition crop with `zoom: [start, end]` from 1 to 4 and `pan: [x, y]` from -1 to 1 over available overscan. |
| `react` | Optional `beat` or `bass` zoom pulse or `none` (default for Explainer). |
| `palette` | Replace consecutive template palette slots with one or more quoted #RRGGBB colors, up to the template's palette length. |
| `title`, `kicker`, `detail`, `lyrics`, `accent` | In adapt mode, a headline or current timed lyric, optional section heading, supporting text and #RRGGBB overlay accent. |
| `items`, `values` | In adapt mode, up to six short labels with optional corresponding nonnegative bar values. These are separate from native template geometry. |
| `replace` | Original mode. Exact source-to-target string mapping for Canvas text. Use `mv styles inspect explainer:<id>` to discover registered labels. |
| `payload` | Original mode for `macbook-3d-showcase`, `github-3d-skyline`, `cli-terminal-launch`. Optional keys: owner, name, fullName, stars, language, license, tagline, description, installCmd, cloneCmd, version, pills (three strings), captions (four strings). Commands are display text. |
| `prediction` | Original mode for `llm-transformer-3d`. Four `tokens`, four `outcomes`, four positive `weights` (largest first). The animation normalizes the weights and selects outcome one for its final frame. |

## Shot

For [VieNeu narration](vieneu.md), `tts` is the nonempty text read aloud, `voice` is an optional
per-shot preset and `tts_id` preserves a unique external scene ID for timing export (default shot ID).
These fields are inert until `mv tts` or `mv explain --tts` generates the WAV and updates timings.

| field | meaning |
|---|---|
| `id` | S01... (auto if omitted) |
| `start`, `end` | song time, seconds or `m:ss.xx` |
| `section`, `lyric`, `intent` | documentation for review; `section` also picks preset section extras (intro, verse, pre, chorus/hook, drop, bridge, outro) |
| `role` | `performance` · `narrative` · `broll` · `concept` - for the edit check (performance share per section) |
| `look_for` | concrete visual description (string or list of phrasings, English best) for `mv match`; a shot with `look_for` and no layers is matched automatically |
| `avoid` | what must not be in the picture (`"text, logo"`) - lowers matching scores |
| `size` | `ews` `wide` `full` `medium` `mcu` `close` `ecu` `insert` `aerial` `pov` - edit check flags jump cuts / no size variety |
| `velocity` | velocity edit: `true` or `{slow: 0.35, fast: 2.2, every: 1}` - slow motion on each beat, fast between (needs `mv analyze`) |
| `camera` | shot-level virtual camera on the whole composition (same moves as the layer `camera`) - e.g. a slow push on a full poster with `layout: fit_blur` |
| `behind` | `true` = text / lyrics pass BEHIND the person in this shot (MediaPipe matte; `mv doctor --install segment`) |
| `carry` | character freeze: the person in the LAST frame of the previous shot is cut out (rembg BiRefNet when `mv doctor --install cutout` was run - clean hair / hands - else MediaPipe; `MV_SEGMENT=mediapipe` forces MediaPipe), held frozen with a white edge over the start of this shot, then released (pops bigger + fades). `0.5` = hold seconds, or `{hold, release: 0.22, edge: "#FFFFFF"}` |
| `layout` | `full` · `split_v` (top/bottom) · `split_h` (left/right) · `split_3v` (3 rows) · `pip` · `fit_blur` (whole source frame centred on its own blurred copy) · `poster` (cover card + blurred cover bg + player UI + lyric panel) |
| `fit_bg` | `fit_blur` background: `blur` (default) or `black` = cinema bars, the source keeps its own aspect (a 2.39:1 MV in 16:9); also top-level for every shot |
| `lyric_style` | per-shot override of the lyric style for lines starting inside this shot; `none` = those lines stay off the picture (`mv srt` / `deliver` captions still include them) |
| `ratio` | split position for split_v/split_h (0.5) |
| `feather` | split_v/split_h only: soft seam width as a fraction of frame height/width. **Default 0.2**; `0` = hard cut, 0.3 = very dreamy |
| `beat_fx` | beat-synced punch on the composed frame: `[zoom]`, `[flash]`, `[shake]` (any mix). Needs `analysis.json` |
| `beat_every` | 1 = every beat, 2 = every other, 4 ≈ downbeats only (1) |
| `beat_zoom`, `beat_flash` | pulse strength (0.07 / 0.3) |
| `caption_anim` | per-shot override: `fade` · `rise` · `pop` · `flicker` (neon switching on) · `none` |
| `technique`, `alt` | review only: technique IDs from techniques.md / alternative options shown to the user |
| `inset` | pip only: `{w: 0.5, aspect: "16:9", pos: tr|tl|br|bl|c}` |
| `layers` | list (see below). First N un-blended layers fill the layout slots in order. `layers: auto` = the scene `mv match` chose (`matches.yaml`, `use:`) |
| `fx` | effects on the composed frame |
| `transition` | into the NEXT shot (see below) |
| `caption`, `caption_style` | text for the whole shot; style `lyric` (default) · `title` · `credit` |

## Layer
| field | meaning |
|---|---|
| `src` | source id; `auto` = filled by `mv match` (keeps the layer's other settings, e.g. `fx`) |
| `in` | start time inside the original source video |
| `lipsync` | `true` = `in` follows the song (song time + the source's `sync`), so a performance clip stays lip-synced on every cut; a number = explicit offset. Speed must stay 1 |
| `speed` | 0.5 = slow-mo, 2 = fast |
| `focus` | `[x, y]` 0..1 crop anchor when aspect differs (e.g. `[0.5, 0.3]` keep faces); `auto` = the crop follows the subject (faces, else motion) through the shot |
| `upscale` | `true` = AI upscale (Real-ESRGAN) of the part used, for soft / low-res sources (`mv doctor --install upscale`) |
| `match` | `false` = keep this layer out of `color_match` |
| `zoom` | `in` / `out` Ken Burns; `zoom_amount` (0.12) |
| `camera` | virtual camera on a still or clip: `push` `pull` `pan-left` `pan-right` `pan-up` `pan-down` `drift`, `{detail: [x, y, zoom]}` (wide -> into a detail; `mv stills` suggests them), `{from: [x, y, zoom], to: [x, y, zoom], ease: true}` |
| `parallax` | stills: `true` or a zoom amount (0.12) - 2.5D push-in, the foreground (depth model) moves ~2x faster than the background; `parallax_fg` share of the image treated as foreground (0.35), `parallax_depth` (2.2) |
| `fx` | per-layer effects |
| `ramp` | speed ramp keyframes `[[shot_time, speed], ...]`, linearly interpolated (replaces `speed`); `beat` = velocity edit from the beats |
| `freeze` | `[at, hold]` - hold the frame at shot second `at` for `hold` seconds |
| `smooth` | `true` = optical-flow frame interpolation for slow motion / ramps (CPU heavy) |
| `blend` | makes this an overlay over the whole frame: `screen` `overlay` `softlight` `lighten` `darken` `multiply` `addition` `hardlight` `difference` `normal`; `alpha` = composite by the layer's own transparency (a `transparent: true` 3D source, a PNG with alpha), `opacity` default 1 |
| `opacity` | overlay strength (0.4) |
| `note` | label shown on the placeholder card |

## fx names
`bw` · `vintage` · `oldfilm` · `vhs` · `grain[:n]` · `vignette` · `warm[:x]` · `cool[:x]` · `blur[:sigma]` ·
`bright[:x]` · `contrast[:x]` · `sat[:x]` · `rgbsplit[:px]` · `mirror` · `glow[:opacity]` ·
`grade:<teal-orange|kodak|golden|moody|bleach|noir|pastel|matte|cyberpunk|cold-blue>` · `letterbox[:0.1]` · `open[:1.6]` (black bars part from the centre over N s - an opening reveal) ·
`leak[:0.4]` · `bloom[:0.3]` · `handheld[:1]` · `motionblur` · `trail[:6]` (ghost trail of the last n frames) · `sharpen[:0.8]` · `chroma[:4]`
Footage repair (layer fx): `stabilize[:strength]` (vidstab two-pass, cached; deshake fallback) · `denoise[:k]` ·
`denoise_hq` · `clarity[:x]` · `lut:<file.cube>[@strength]` (any .cube LUT, path relative to the project).
Film finishing: `filmgrain[:n]` (luma grain) · `halation[:x]` · `flare[:x]` (anamorphic streaks) · `dust[:x]` ·
`weave[:k]` (gate weave) · `lens[:k]` (barrel + vignette).
(shot-level `fx` apply to the composed frame; put `grade:` first)

## transition (into next shot)
- `cut` (default)
- `flash[:d]` - next shot starts from white
- `fadeblack[:d]` - dip to black
- `dissolve[:d]` - crossfade
- `flashblack[:d]` - quick dip to black · `glitch[:d]` - RGB split/noise/hue burst across the cut ·
  `whip[:d]` - fast whip slide · `zoom[:d]` - zoom-through · `zoomblur[:d]` - punch-in with blur across the cut ·
  `spin[:d]` - rotate + zoom across the cut · `burn[:d]` - film burn / light-leak flare · `strobe` - one-frame white flash · `boxout[:d]` - the frame shrinks into a white-edged box and flies away over the next shot · `boxin[:d]` - the next shot grows out of a small box
- any FFmpeg xfade name with duration: `circleopen:0.5`, `wipeleft:0.4`, `slideup:0.4`, `radial:0.6`, `pixelize:0.5`,
  `hblur:0.4`, `zoomin:0.5`, `fadewhite:0.5`, `smoothleft:0.5`, `squeezev:0.4` ...

xfade/dissolve shots get an automatic tail so music sync is kept.

## lyrics.yaml line extras
`style: <lyric style>` - this line's lyric style, over the shot's `lyric_style` (one effect per line: `streak` on "fast car", `strike` on "bass drop"). `emph: "word"` - the key word of the line for `stagger` (default: the longest word) and `glint` (default: the last word). `section` - from `[Chorus]`
headers in lyrics.txt; `mv auto` uses it to start new scenes.

## Render options
`mv render <p> --format 16:9` renders another aspect version of the same edit (output name carries the aspect);
`--cut m:ss-m:ss` renders only that part of the song (short versions for TikTok / Reels / Shorts; output `<slug>_cutA-B_...`).
