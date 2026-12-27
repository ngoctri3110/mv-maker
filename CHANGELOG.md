# Changelog

## [Unreleased]

### Added

- Removed canvas renderers drawn for single episodes (`motion/tech.mjs` and its styles). Use `tech-night` for new videos.
- The podcast sample and the workspace guides use invented topics.
- `mv make <project> <script>` and `mv episode make`: script to checked preview in one command. All script problems are listed
  before anything is recorded, a repeat run re-records only changed sentences, `--final` renders what was previewed.
- `channel.yaml`: voice, format, music and character folder shared by every episode of a channel.
- README: real frames and measured times of narrated explainers.
- Music and sound effects for narrated diagrams: `music: true` composes a bed that changes with each scene's `mood`,
  `sfx: true` puts a sound on every movement, `reveal` lands a hit on the spoken words. Synthesised, ducked under the voice.
- `tech-night` boards: one diagram that grows over several scenes (`continue: true`) with steady traffic, broken and busy
  parts, focus, a code panel and gauges. The mascot now appears only in scenes that name a `pose`.
- `tech-night` motion style: narrated technology diagrams from one YAML script. Signals, states and notes land on the
  spoken words, ten scene kinds, 19 icons, local logos, an optional mascot, landscape and portrait. Guide:
  `reference/tech-night.md`, example: `examples/explain/tech-night.yaml`. Scripts also accept `captions: true`.

- Dossier podcast series workflow with timed kinetic endings, ordered sample illustrations,
  edit-boundary listening reels, subtitle and source review, and versioned local release bundles.

- `story-diorama` motion style: a full-frame 3D night set with depth layers, ink lines and lamplight, where each item
  lands as a tier of a growing tower. Optional `cues` time the landings to the narration.
- `story-cast` motion style: six original 3D characters with ten moods and fourteen moves in a room or lab. The mouth
  follows the narration, acting lands on spoken words (`at: "@words"`), and a board can fill up on cue.
  Example: `examples/explain/dialogue.yaml`. `story-diorama` cues accept words too.
- `mv proof --beats`: one phone-size frame per sung or spoken phrase, to check that the picture matches its words.
- A story craft guide for narrated scenes (`reference/story-craft.md`).

- Rental videos, three-person drama: a third character on stage, split-screen quarrel and make-up scenes, a silent beat,
  a complaint counter and a hallway opening. `make.py new <episode> drama` starts from an acted template,
  `photos` imports pictures with a coordinate grid, `act` records several takes with emotions and keeps the liveliest
  clear one, `draft` renders a preview, and `render` checks the finished file.
- Rental videos: `"style": "duo"`, two original chibi characters that talk (mouth follows the voice), gesture and
  react beside the room photos. Also per-line voices, chat scenes and camera moves inside a photo.
  Reveals (a door that opens on a spoken phrase, whip, iris, flip), confetti and other effects with synthesised sounds,
  a map opening without room photos, and `pitch` / `tempo` per line.

- Rental ad routing, a read-only `mv rental` source check and an optional opening
  camera orbit for inline area3d tours. Copied skills can plan without a renderer.
  Photo and price presentations can omit the map and address.

- A persistent per-user video workspace, channel and topic folders, and indexed episodes.
  Use `mv workspace show` to locate the library and `mv workspace set <directory>` to remember it.
  Motion episodes use `mv episode explain` directly. Both explainer commands support `--check`
  to inspect resolved templates before creating a project. Previews now live under the workspace.

- Disk usage reports, preview-first cache cleanup and verified, deduplicated demo archives.
  `mv doctor --share-runtime` registers an existing Python and portable tools for other checkouts.
  `mv demo all --force --temporary` keeps review strips and releases test media.

- All 132 pinned Explainer Video animations in eight collections, in addition to the eight local designs.
  Offline interactive gallery, original and adapted renders, template inspection, keyword-based style
  selection, presenter timing via VieNeu, editable labels and a Transformer prediction example.

- Local VieNeu-TTS support through an optional external Python interpreter. `mv voices` lists presets,
  `mv explain --tts` creates narrated projects, and `mv tts` updates changed scenes. WAV lengths drive
  shot boundaries, the timing manifest and scene subtitles. See [VieNeu](skills/mv-maker/reference/vieneu.md).

- Optional Canvas and Three.js motion sources with eight styles, per-frame text layout checks, music and
  lyric timing, cached rendering and baked shots for NLE export. `mv styles` builds a dual-aspect gallery,
  previews clips and recommends styles. `mv explain` converts scripts, ytbclaude timing data, reels and
  rental listings to editable storyboards. See [motion](skills/mv-maker/reference/motion.md).

- `mv nle`: the edit as a project for a video editor, to fine-tune by hand (`scripts/nle.py`, standard library):
  - FCP7 XML for Premiere Pro and DaVinci Resolve (free), a CMX3600 EDL, a CapCut desktop draft and the lyrics as
    SRT, in `out/nle/`. `--capcut` copies the draft into CapCut's project list under a new name (existing drafts
    untouched, a backup of CapCut's index kept); CapCut must be closed.
  - One timeline for every format, timed like `mv render`: `cut_lead` applied, `in` points minus a downloaded
    section's offset, boundaries rounded to frames. Source clips keep their handles; shots an editor cannot
    rebuild (generated, shader, 3D, split layouts, speed, ramps, freezes, Ken Burns, windows past the file) use
    the rendered shot file, or stay empty with a marker before a render.
  - Song on A1; lyric lines, transitions and empty slots as markers. Not carried over: fx, grades, lyric
    styling, mirror / flip, beat pulses, layouts (baked only in rendered shots).
  - Checked by conforming the exported timeline with FFmpeg: its cuts match `mv render`'s (median 0 frames).
  - CapCut's draft format is not public: the skeleton (`reference/capcut_template.json`) comes from CapCut 8.5.
  - Idea from zhouxiaoka/autoclip (MIT), no code copied.

- `mv qa` / `mv deliver` measure sync and render-made shake (`scripts/qacheck.py`):
  - sound against the song: windows of the output's audio cross-correlated with the song where the storyboard says
    they come from; a median offset or a spread over 40 ms fails;
  - picture cuts against the plan: boundaries where the picture source really changes (an in-sync MV playing
    through a boundary is no cut) are found with `scdet` within 3 frames; a median offset over 1.5 frames, or one
    that grows 2+ frames along the file, fails;
  - shake on still shots (camera move / Ken Burns), measured on the built shot files without lyrics: zoompan
    rounding or a jerky camera path. Video footage is not judged - on a real MV the director's cranes, whips and
    strobes read as shake.
  - Idea from zhouxiaoka/autoclip's QA (MIT), no code copied.

- Template `lv-mirror` (themes `candy`, `night`), modelled on TikTok mirror lyric edits:
  - `lyric_style: shine` - letters fade in one after another as sung over a glow layer (only alpha is animated per
    letter, NFC-normalised so Vietnamese marks stay on their letter).
  - `lyric_flip` - the picture changes colour with every lyric line (gradient map or flat colour, cycled); the
    lyric colour switches with it (accent on light backgrounds).
  - `lyric_mirror` - the frame above a waterline reflected below it in rippling water (RGB `displace`), struck
    harder on chorus beats.
  - `mv demo lyric-mirror`.
- Word-placed lyric styles `streak` (words overtake into place with speed lines), `rise` (staircase, last word
  bounces in the accent), `glint` (star flare on the key word), `strike` (comma phrases slam in one by one, each hit
  flips the picture colour and ripples the mirror water). Laid out with libass metrics (`fonts.ass_text_width`: libass
  fits ascent + descent into the font size, so PIL widths run ~1.6x wide on tall fonts like Saira).
- lyrics.yaml `style:` per line (over the shot's `lyric_style`); `glint` reads `emph:`.
- `lyric_mirror.smear` - horizontal blur of the reflection (wet road).

### Changed

- Face detection moved to `scripts/faces.py`: OpenCV's YuNet (230 KB ONNX in `skills/mv-maker/models`, MIT) instead
  of the Haar cascades, which stay as the fallback. Finds small, tilted and side-on faces (8 vs 2 on sampled frames
  of a real MV, ~3x faster) and gives landmarks, so a face looking at the camera wins: the reframe tracker follows the
  singer rather than a bigger turned-away head, and thumbnail scoring counts a turned face as half. Used by reframe,
  `mv critique` (lyrics over a face), thumbnail scoring, scene scoring, detail push-ins and cut-outs. `mv doctor`
  reports which detector runs.

### Fixed

- 1080-wide renders no longer have a thin black strip on the right edge with FFmpeg 8.0 (a YUV to RGB conversion bug
  at widths that are not a multiple of 16). Cached shots render again once.
- Harmless OpenCV 5 and Transformers warnings no longer show up in `mv doctor` and `mv align --ctc`, and
  `rental-video/make.py --help` exits with 0.
- `mv align --ctc` with the English model: letters are looked up in upper case (the model's vocabulary), weak-line
  report no longer crashes on unaligned lines, written words keep their spelling ("we'll", "feelin'"), and words the
  model has no letters for ("đê") keep their place, sharing the gap between their timed neighbours instead of being
  dropped from the line.
- `carry:` cut-outs use rembg (BiRefNet portrait, MIT weights) when `mv doctor --install cutout` has put it
  and its model in the skill's `tools/` folder - sharper hair and hands than MediaPipe, and `carry:` now works on
  Python 3.13+. Never downloads during a render; `MV_REMBG_MODEL` picks another model, `MV_SEGMENT=mediapipe` the
  old one. `behind:` stays on MediaPipe (per-frame rembg masks flicker).
- `mv critique`: watches the rendered edit - picture activity vs the song's energy per shot (static on loud, busy on
  quiet), dead stretches, the 3-second hook, lyric readability (the burned-in text found by comparing the final frame
  with the cached shot; glyph contrast counting outlines / boxes, busy backgrounds), lyrics over faces, look-alike
  neighbours, colour jumps -> critique.md / .yaml, a score, `refs/critique.jpg` (energy vs activity timeline).
  `--fix` writes safe fixes to `fixes.yaml`, merged over the storyboard at render time (`--clear` to undo).
- `mv match` matches energy as well as meaning: scene motion (optical flow, cached) ranked against the shot's music
  level; `--energy <weight>` (0.03, 0 = off).
- `mv variants`: A/B versions cut from the master without re-rendering - lengths (bar-snapped windows from the first
  chorus, or full) x openings (as is / a cold open on the loudest 2 bars of a chorus, then a white flash) x optional
  seamless loop; a cover per version and `variants.md`. `reference/critique.md`.

- Trend research: `mv trends` finds trending edits (YouTube Shorts search, most viewed / newest; TikTok, Reels links
  passed with `--links`), writes a numbered sheet and the hashtags they share. `mv reference` measures how references
  are cut - shot length in beats of their own music, cuts on / before the beat, flash / zoom / whip transitions, beat
  zoom / shake / flash pulses, velocity edits, burned-in text (band, size, word-by-word vs line), nearest grade,
  letterbox, palette, hook and loop - with a sheet per reference, and writes `trend.yaml` (the shared grammar + a plan
  fragment at this song's tempo); `--apply` merges it into plan.yaml. References are deleted after analysis.
  `reference/trends.md`.

- GPU shader backgrounds (ModernGL, OpenGL 3.3): `gen:` kinds `tunnel`, `warp`, `grid`, `aurora`, `liquid`, `orbs`,
  `kaleido`, `spectrum`, `shockwave`, `terrain` (raymarched landscape), `chrome` (raymarched liquid metal) and `glsl`
  (the project's own fragment shader). Every frame gets the song's beat pulse, downbeat pulse, tempo-locked beat clock,
  a music-driven travel distance, smoothed bass / mid / high / level and a 24-band spectrum. Source
  `shader: {speed, react, seed, ss, motion_blur, file}`, top-level `shader_quality: draft|normal|high|ultra`
  (supersampling, 180-degree-shutter motion blur). Without ModernGL / OpenGL each falls back to a similar FFmpeg
  background. Lyric-video template `lv-pulse`. `reference/shaders.md`, demo `mv demo shaders`.
- Blender 3D scenes (optional): source `blender: {scene: stage|text3d|vinyl|city}` rendered per shot, headless, from the
  same music drivers baked into keyframes. `stage`: concert (LED wall, moving spots in haze, crowd) / studio / void,
  with the built-in mannequin dancing on the beat (a move per bar by energy) or the user's rigged model (.glb .gltf .fbx
  .blend) whose animation loop is retimed to the beat clock; virtual multi-cam `camera: beat-cut`. `text3d`: 3D title
  or sung lyrics word by word. `vinyl`: the cover on a sliding, spinning record. `city`: night-city flight.
  `transparent: true` + layer `blend: alpha` composites a 3D dancer over anything. `blender_quality` (Eevee draft /
  normal / high, Cycles ultra on OptiX / CUDA / HIP / Metal) and `blender_engine`. `mv doctor` reports Blender and
  installs the official portable LTS build with `--install blender` (checksum verified). `reference/3d.md`, demo
  `mv demo 3d`.
- 3D characters: built-in cartoon `character: chibi` (cel-shaded, ink lines, big eyes, blush; skin / hair / outfit
  colours, `hair_style`); `look: toon` / `anime` (cel shading + inverted-hull ink outline) for the mannequin and any
  model; `.vrm` characters (VRoid Studio, VRM 0.x / 1.0) through the VRM Add-on (`mv doctor --install vrm`, pinned,
  checksum verified); the beat choreography on any humanoid rig (VRM humanoid table or VRoid / Mixamo / Rigify /
  Unreal / CC / Unity bone names, T/A-pose corrected, auto facing) with `dance: auto|procedural|none`; lip-sync on
  face shape keys (VRoid, VRM, visemes, ARKit) from the vocal energy gated by the sung words, vowel per word, natural
  blinks (`lipsync`, `mouth`).
- Music driver `VOX` (vocal energy: the vocal stem after `mv stems`, else the mix's mid band) for shaders and 3D.
- Layer `blend: alpha`: composite by the layer's own transparency (PNG with alpha, transparent 3D renders).
- `mv doctor` shows the GPU used for shaders and the Blender version.

### Fixed

- GPU shader backgrounds without ModernGL installed: the render crashed on `import moderngl` instead of falling back
  to the FFmpeg background (the context check now runs first).
- `song_start` other than 0: beats and lyric timing (both timed on the audio file) are now shifted to the storyboard
  timeline, so beat cuts, `beat_fx`, velocity edits, `lyric_beat`, the edit check and lyrics stay in sync.
- A hung FFmpeg no longer stalls a render: a command whose output file stops growing for 5 minutes
  (`MV_FFMPEG_STALL`) is killed and retried once, then reported.

## [0.12.0] - 2026-11-26

### Added

- Style hints in `mv analyze`: key and mode, tempo, drum weight, brightness, density, dynamics -> genre candidates,
  energy and mood (flags close calls such as K-pop vs EDM); `--genre-model` adds an AudioSet (AST) reading of genre
  and mood. `mv context` shows them.
- Virtual camera on stills and clips: layer `camera:` (push, pull, pans, drift, `{detail: [x, y, zoom]}`,
  `{from, to}`), eased; the old `zoom: in|out` maps to it.
- `mv stills`: detail crops worth pushing into (faces, texture, contrast) + ready `camera:` layers per image.
- 2.5D parallax on stills: `parallax: true` (Depth Anything V2 small via transformers, cached matte).

- Shot-level `camera:` moves the whole composition (a full poster on its blurred background); `title_card` /
  `end_card` center style take `y` and `scale`.

### Fixed

- Camera `detail` moves anchor the crop on the target, so details near the edge of a square poster are reachable in
  9:16, and they start part-way in, so short shots already read as that detail.

## [0.11.0] - 2026-11-26

### Added

- `mv deliver`: every platform version, the short cut (default: from the first chorus), SRT captions, thumbnails,
  credits + description draft and QA of every file -> `out/deliver.md`.
- `mv qa`: black / frozen frames (intended dips, freezes and stills are ignored), A/V sync, duration, codec, EBU R128
  loudness + true peak, platform length limits -> `out/qa.md`.
- `mv thumbnail`: scores frames from the rendered shots (sharpness, exposure, contrast, colour, faces, chorus) and sets
  the title in the MV's fonts - 1280x720 YouTube thumbnail or 1080x1920 cover; `refs/thumb_candidates.jpg`, `--at`.
- `mv srt`: lyrics as SubRip captions (full song or a cut).

### Changed

- `--cut` snaps to the nearest bar line (`--exact` keeps the given points) and fades the audio in / out.

### Fixed

- FFmpeg runs with stdin closed, so a render left behind by a closed terminal cannot spin forever reading the keyboard.

## [0.10.0] - 2026-11-26

### Added

- Colour matching across sources (`color_match`, default 0.6 with footage presets; `match: false` per layer) and any
  `.cube` LUT (`lut:<file>[@strength]`).
- `focus: auto`: the 9:16 crop of 16:9 footage follows the subject (faces, else motion), smoothed like a calm operator.
- Footage repair per layer: `stabilize` (vidstab two-pass, cached; deshake fallback), `denoise`, `denoise_hq`,
  `clarity`; optional AI upscale `upscale: true` (Real-ESRGAN, `mv doctor --install upscale`).
- Footage-quality check in `mv review` / `check` / `status`: sources enlarged more than 1.5x for their slot.
- Velocity edit (`velocity: true` / `ramp: beat`), transitions `zoomblur`, `spin`, `burn`, `strobe`.
- `lyric_beat: pulse|glow`: lyrics react to the beat.
- Film finishing fx: `filmgrain`, `halation`, `flare`, `dust`, `weave`, `lens`; presets use some of them.
- Text behind the person: shot `behind: true` (MediaPipe matte, `mv doctor --install segment`).

### Fixed

- Scene scoring (`mv ingest`) and subject tracking read frames forward instead of seeking each sample: seeks snap to
  keyframes, so motion was often measured as zero.
- The shot cache now includes the colour-match settings.

## [0.9.0] - 2026-11-26

### Added

- Token-lean workflow for agents (same checks, far fewer tokens):
  - `mv proof <p> [--only S03,S07]`: one labelled frame per shot in a single sheet instead of many frames.
  - `plan.yaml` + `mv auto <p> --plan plan.yaml`: a short per-section plan (look_for lists, role / size cycles, fx,
    `shot_len`, `chorus@last` overrides, a lip-synced `performance` source) expanded into every shot
    (`reference/plan-template.yaml`).
  - `mv status <p>`: project state and the next step in a few lines.
  - `mv context`: a digest of the genre grammar, presets / templates, techniques for a mood, the platform plan and
    the fields to use, instead of reading every reference file.
- `mv align` reports per-line match and prints only weak lines (`--verbose` for all); `mv analyze` no longer prints the
  Whisper transcript unless `--verbose`; `mv review` prints its warnings.

### Changed

- SKILL.md rewritten from ~19 KB to ~8 KB; machine setup and the final-render machine moved to `reference/setup.md`.

## [0.8.0] - 2026-11-26

### Added

- Platform planning before editing: `reference/platforms.yaml` + `platforms.md` (TikTok, Instagram Reels, Facebook
  Reels / feed, YouTube Shorts, YouTube: format, length, safe zones, hook, loudness), `mv platforms [--for ...]`
  prints the specs or a production plan (versions, master format, which source footage fits, short cut, safe zones).
- Storyboard `platforms:` - lyrics and title cards move inside the strictest safe zone of the format; `mv review` /
  `mv check` add a platform check (missing versions, length limits, hook, lyric area outside the safe zone).
- `mv render --format 16:9` (another aspect version of the same edit) and `--cut m:ss-m:ss` (short versions).
- Optional `loudness:` (loudnorm) for mixes far from the platforms' ~-14 LUFS.
- README quick start (English + Vietnamese): what to install, what to give the agent, the two approval gates,
  example prompts, planning for the platform.

## [0.7.0] - 2026-11-26

### Added

- Footage chosen by meaning with a free local model (Google SigLIP 2 via transformers, `mv doctor --install match`,
  imported lazily): shot / source `look_for` + `avoid` descriptions (`reference/matching.md`).
- `mv scout`: for every source with `search:`, search stock + YouTube, rank candidates by thumbnail, and deep-scan the
  best YouTube videos through their preview storyboards to find the matching moment before downloading; picks keep
  the suggested `section`, so only those seconds are fetched. `refs/scout.md` summary.
- `mv find --describe --rank --deep N --avoid` and `--links` (rank TikTok / Facebook / Instagram / any yt-dlp links).
- `mv match`: choose a scene and in-point from the user's clip library (and downloaded picks) for every shot with
  `layers: auto` / `{src: auto}`; global assignment without reusing scenes; `matches.yaml` (`use:`, `--pick S03:2`),
  `refs/match_all.jpg`; embeddings cached in `build/match/`.
- `mv auto` with a footage preset + `--genre`: a shot skeleton cut to the genre grammar with `layers: auto`.

### Changed

- The edit check's 3-second hook warning allows a 3.2 s opening shot.

## [0.6.0] - 2026-11-26

### Added

- Professional MV grammar per genre (`genre:` ballad, pop, kpop, rap, edm, rock, indie, rnb): `reference/genres.md` +
  `genres.yaml`, shot `role` (performance / narrative / broll / concept) and `size`, and an edit check (`mv check`,
  also in `storyboard.md`) for shot length per section, performance share, jump cuts, size variety, off-beat cuts,
  the 3-second hook and the energy build into the last chorus. `mv genres` lists them.
- Lip-sync: `mv sync <project> <source>` finds a performance clip's offset by matching its sound to the song;
  layers with `lipsync: true` stay in sync on every cut.
- `cut_lead` (cut picture 1-2 frames before the beat), official-style `title_card` and `end_card`.
- Lyric styles `grunge`, `paper`, `marker` and `stagger` (key word via `emph:`), `lyric_lead`, `typo.size`.
- Generated backgrounds (`gen:` sources): solid, gradient, colour blocks, smoke, particles/bokeh, paper, grunge, CRT.
- Eight lyric-video templates (`lv-kinetic`, `lv-grunge`, `lv-cozy`, `lv-paper`, `lv-glow`, `lv-minimal`,
  `lv-cinematic`, `lv-retro`) with colour `themes` and `palette`, and `mv auto` to build a lyric-video storyboard
  from `lyrics.yaml` in one step. Top-level `visualizer:` (audio spectrum / wave) on any video.
- Presets `rock-grunge`, `rnb-night`, `pop-bright`; demos `genre-mv`, `lyric-kinetic`, `lyric-template`.

### Changed

- Preset section extras match canonical section names (a pre-chorus no longer picks up chorus settings).
- `lofi-chill` uses Patrick Hand: Caveat has no Vietnamese glyphs (catalogue corrected).

## [0.5.1] - 2026-11-26

### Added

- Core unit tests for lyric alignment, storyboard validation, source search/download, and FFmpeg graph generation.
- GitHub Actions CI on Windows and Ubuntu for Python compilation, tests, CLI help, and POSIX shell syntax.

### Changed

- Installers can prepare the Python runtime and font pack when FFmpeg is not installed yet; `mv doctor` reports the missing renderer and install command.
- PowerShell setup now fails clearly when the Python environment or dependency installation fails.
- Installer arguments are validated before making changes.

### Fixed

- Documented the toolchain bootstrap path for machines that are not ready to render yet.

