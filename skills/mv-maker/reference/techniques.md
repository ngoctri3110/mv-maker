# MV technique catalogue

For interview edits, see [Podcast series](podcast-series.md). Dossier can animate
an ordered sample from columns to a row (`distribution`) and turn a shared number
into a short three-beat closing question (`kinetic`). Use these only when the
spoken point benefits from the visual comparison.

Use this to PROPOSE techniques from the song's meaning (see SKILL.md step 3). Every proposal = technique ID +
one line tying it to the lyric/emotion, written in the user's language. ✅ = `mv` renders it ·
🛠 = manual in CapCut/Resolve, or extend `scripts/mv.py`.

House style: **soft seams by default** - splits use `feather` 0.2 (set `feather: 0` only when a hard,
graphic contrast is the point, e.g. "you / me", before / after, a beat-heavy dance break).

## Motion graphics

- **M-CATALOG** uses `motion.style: explainer:<id>` for one of 132 source animations. Pick a time range
  for short narration, inspect original labels and check the meaning of maps and charts. See [explainer-video.md](explainer-video.md).

- **M-STOMP** uses `motion.style: kinetic-stomp` with `lyrics: true` for a short hook. Use `swiss-grid` for longer lines.
- **M-PAPER** uses `paper-story` for a walking figure or `vintage-collage` for an illustrated memory.
- **M-EXPLAIN** uses `system-flow` for a request path, `neural-3d` for a stylized network, `city-route` for a schematic trip `metric-poster` for supplied numbers and `story-diorama` for steps that build on each other. **M-CAST** uses `story-cast` for characters who talk and react ([story craft](story-craft.md)). See [motion.md](motion.md).

## 1. Composition - two or more videos in one frame
| ID | Name | Meaning / when to use | storyboard | |
|---|---|---|---|---|
| C-SPLIT-SOFT | Soft-seam split | Two worlds / two moments melting together: nostalgia, longing, "in two places" | `layout: split_v` (feather 0.2 default); memory half `fx: [blur:10, warm]` | ✅ |
| C-SPLIT-HARD | Hard split | Clear contrast, strong rhythm, comparison | `split_v` + `feather: 0` | ✅ |
| C-SIDE | Left / right split | Two people facing each other, dialogue, distance | `split_h` (+ `mirror` on one side) | ✅ |
| C-TRIPTYCH | Three rows | Final chorus: every visual thread at once | `split_3v` | ✅ |
| C-PIP | Picture in picture | The present "looking back" at the past, reactions | `pip`, `inset.pos` | ✅ |
| C-DOUBLE-EXPO | Double exposure | A memory haunting the present, missing someone | 2nd layer `blend: screen, opacity: 0.35-0.5, fx: [blur:6-10]` | ✅ |
| C-DREAM-MIX | 50/50 mix + glow | Dream, reminiscence, floating feeling | 2nd layer `blend: normal, opacity: 0.5`, shot `fx: [glow]` | ✅ |
| C-SOFTLIGHT | Keepsake overlay | An old photo / object soaking into the scene | `blend: softlight, opacity: 0.4`, image + `zoom: in` | ✅ |
| C-FIT-BLUR | Landscape on blurred fill | Keep a 16:9 stage/live frame intact in a vertical video | `layout: fit_blur` | ✅ |
| C-LIGHT-LEAK | Light leak / film burn | Warmth, beautiful memories, section changes | stock light-leak clip as `blend: screen` 0.5-0.8 layer | ✅ (needs clip) |

## 2. Rhythm - sync with the music
| ID | Name | Meaning / when to use | storyboard | |
|---|---|---|---|---|
| R-BEAT-CUT | Cut on the beat | The foundation of every MV | cut at `analysis.json` beats/downbeats | ✅ |
| R-ACCEL | Accelerating cuts | Pre-chorus: shots shrink 4→2→1 beats to build tension | decreasing shot length | ✅ |
| R-FLASH-DROP | Flash on the drop | Explosion into the chorus | `transition: flash` | ✅ |
| R-ZOOM-PULSE | Beat zoom pulse | Energetic chorus, dance, cheering crowd | `beat_fx: [zoom]`, `beat_every: 1|2` | ✅ |
| R-BEAT-FLASH | Beat brightness flash | Stage lights, lightsticks, excitement | `beat_fx: [flash]` | ✅ |
| R-SHAKE | Drum-hit shake | Climax, shouting, emotional burst | `beat_fx: [shake]` (sparingly, ≤ 2-4 s) | ✅ |
| R-SLOWMO | Slow motion | Frozen moment, bridge, the key line | `speed: 0.5` (50/60 fps sources look best) | ✅ |
| R-SPEED-RAMP | Speed ramp | A "whoosh" into a line, then slow | layer `ramp: [[0,1],[1.2,3],[2.2,0.4]]` (shot time, speed; interpolated) | ✅ |
| R-FREEZE | Freeze frame + text | Emphasise one line / one look | layer `freeze: [at, hold]` + a caption | ✅ |
| R-CARRY | Character freeze carry-over | The hero freezes, cut out with a white edge, while the world changes behind him, then he is released - edits, hype intros | shot `carry: 0.5` (rembg, else MediaPipe) | ✅ |
| R-TRAIL | Ghost trail | Speed and dance: echoes of the last frames trail the subject | `fx: [trail:6]` | ✅ |
| R-SMOOTH-SLOW | Optical-flow slow motion | Silky slow-mo from 24/30 fps footage | layer `speed: 0.4, smooth: true` (CPU heavy) | ✅ |
| R-HANDHELD | Handheld drift | Intimate, documentary, lo-fi | `fx: [handheld]` (`handheld:0.5` subtler) | ✅ |
| R-MOTION-BLUR | Motion blur | Smooth fast movement, ramps, whips | `fx: [motionblur]` | ✅ |
| R-CUT-LEAD | Cut 1-2 frames early | Cuts feel exactly on the beat (the eye lags ~1-2 frames) - every beat-driven MV | `cut_lead: 1f` | ✅ |
| R-VELOCITY | Velocity edit | Slow motion lands on every beat, fast in between - TikTok dance / car / sport edits | shot `velocity: true` | ✅ |
| R-LIPSYNC | Lip-synced performance | Artist mimes the song; stays in sync on every cut, multi-cam between takes | `mv sync`, layer `lipsync: true` | ✅ |
| R-LIPMATCH | Live clip "sings the line" | Fan edits / tributes: live footage of OTHER songs cut so he starts each line with the song, rhythm matched, played at the matching speed | `mv phrases`, `mv lipmatch` (`live-footage.md`), layer `speed` | ✅ |

## 3. Transitions
| ID | Name | Meaning | storyboard | |
|---|---|---|---|---|
| X-DISSOLVE | Dissolve | Time passing, gentle, memory | `dissolve:0.6` | ✅ |
| X-DIP-BLACK | Dip to black | Closing a chapter, silence before the bridge | `fadeblack:0.8` | ✅ |
| X-DIP-WHITE | Dip to white / flash | Awakening, flashback, heaven | `fadewhite:0.5` / `flash` | ✅ |
| X-CIRCLE | Circle open | "Opening the door", entering a new world | `circleopen:0.5` | ✅ |
| X-BLUR | Blur transition | Dreamy, drunk, dizzy | `hblur:0.4` | ✅ |
| X-SLIDE | Slide / wipe | Energy, fun, dance | `slideup:0.3`, `wipeleft:0.3` | ✅ |
| X-WHIP | Whip pan | Very fast change of place | `whip:0.25` (+ `motionblur` on both shots) | ✅ |
| X-GLITCH | Glitch cut | Digital chaos, drops, rap/EDM | `glitch:0.25` (RGB split + noise + hue burst across the cut) | ✅ |
| X-ZOOM | Zoom-through | Punch into the next scene | `zoom:0.4` | ✅ |
| X-ZOOMBLUR | Zoom-blur punch | Energy cut on a beat, drops | `zoomblur:0.3` | ✅ |
| X-SPIN | Spin | Playful / dance / montage cuts on the beat | `spin:0.3` | ✅ |
| X-BOX | Box zoom | Frame-in-frame energy: the shot shrinks into a card and flies off / the next one grows out of a card - montage, drops | `boxout:0.45`, `boxin:0.45` | ✅ |
| X-BURN | Film burn | Memory, warmth, chapter change, ballads | `burn:0.5` | ✅ |
| X-STROBE | One-frame flash | Snare hits, rap punchlines | `strobe` | ✅ |
| X-MATCH-CUT | Match cut | Match shape/motion across two shots (hand pushes a door → door opens in another era) - cinematic | choose `in:` with `mv sheet`, `cut` | ✅ |

## 4. Look / colour
Colour grades (`fx: ["grade:<name>"]`, put first): `teal-orange` (blockbuster), `kodak` (warm film), `golden`
(golden hour), `moody` (dark, desaturated), `bleach` (bleach bypass, gritty), `noir` (contrasty B&W), `pastel`
(soft idol pop), `matte` (lifted blacks, lo-fi), `cyberpunk` (magenta/cyan night), `cold-blue` (sad, winter).
Finishing: `letterbox[:0.1]` cinema bars · `open[:1.6]` bars parting from the centre (opening reveal) · `leak[:0.4]` drifting warm light leak · `bloom[:0.3]` halation ·
`sharpen` · `chroma[:4]` lens fringing · `grain` · `vignette`.

| ID | Look | Emotion | fx |
|---|---|---|---|
| L-MOSAIC | Tile reveal | Uncover footage through a staggered grid of square tiles | `fx: [mosaic]` or `mosaic:0.45` in seconds |
| D-DOC | Dossier document insert | Zoom to a source line, sweep a highlight over the original pixels | [Dossier views](dossier.md) `paper`, `negative`, `number` |
| D-RACK | Dossier focus pull | Shift focus from the live foreground to a source, or place type behind the speaker | [Dossier views](dossier.md) `rack`, `behind` |
| D-CUE | Interview cutaway | Switch framing, timed words and indexed local B-roll without cutting the voice | [Dossier cues](dossier.md) |
| D-LOOP | Closing question | Fade from the last answer to an attributed viewer question, then back to the first frame | [Editorial planning](dossier.md#editorial-planning) |
| L-GRADE | Colour grade preset | One consistent, graded look across all shots | `grade:<name>` |
| C-LETTERBOX | Cinema bars | "This is a film", ballads, storytelling | `letterbox:0.1` |
| L-LEAK | Light leak | Warm memories, film, love | `leak:0.4` |
| L-BLOOM | Bloom / halation | Dreamy highlights, stage lights, golden hour | `bloom:0.3` |
| L-WARM-FILM | Warm film | Fond nostalgia, youth | `vintage`, `grain:8`, `warm` |
| L-OLDFILM | Faded old film | Distant past, loss | `oldfilm` |
| L-VHS | VHS tape | 90s, family memories, retro | `vhs` |
| L-BW | Black & white | Loneliness, raw truth, bridge | `bw`, `contrast:1.15` |
| L-COOL | Cool | Parting, night, rain | `cool`, `sat:0.85` |
| L-GLOW | Glow | Stage, lightsticks, dream | `glow` |
| L-MATCH | Colour match | One film from many cameras/sources - always for mixed footage | `color_match: 0.6` (preset default) |
| L-LUT | Film LUT | A real film / cinema look from a .cube file | `lut:looks/kodak2383.cube@0.8` |
| L-FILM-FINISH | Film finishing | Halation, anamorphic flare, dust, gate weave, lens - "shot on film" | `halation`, `flare`, `dust`, `weave`, `lens`, `filmgrain` |
| L-REPAIR | Footage repair | Phone / low-light / shaky clips | layer `fx: [stabilize, denoise, clarity]`, `upscale: true` |
| L-GLITCH | Glitch | Chaos, inner conflict, electronic beats | `rgbsplit`, `vhs` (short) |

## 5. Lyrics / text  (full guide: `reference/lyrics.md`)
| ID | Style | When | storyboard |
|---|---|---|---|
| K-FADE | Fade in | Verse, ballad | `lyric_style: subtitle` (fade) |
| K-RISE | Drift up | Gentle, narrative lines | `subtitle` + `lyric_anim: rise` |
| K-POP | Pop in | Hook, catchy line | `subtitle` + `lyric_anim: pop` |
| K-KARAOKE | Words fill as sung | Sing-along, fan edits, chorus | `lyric_style: karaoke` |
| K-WORD | Word by word | Rap, slow emotional lines | `lyric_style: word` |
| K-TYPE | Typewriter | Confessions, letters, messages, intro | `lyric_style: typewriter` |
| K-STACK | Big stacked words (kinetic) | Hook/drop, viral lyric videos | `lyric_style: stack` |
| K-NEON | Neon glow | Night, EDM, retro, late-night love | `lyric_style: neon` |
| K-SCROLL | Apple-Music style scrolling list | Lyric videos, poster player | `lyric_style: scroll` |
| K-BILINGUAL | Bilingual lines | International songs, foreign fans | `original | translation` in lyrics.txt |
| K-POSTER | Poster player (cover + lyrics + progress bar) | Only a cover image, quick lyric video | `layout: poster` |
| K-TITLE | Centred title | Open/close, song title | `caption_style: title` |
| K-GRUNGE | Distressed slam-in words | Rock, punk, rap | `lyric_style: grunge` |
| K-PAPER | Paper cut-out strips | Indie, folk, cute | `lyric_style: paper` |
| K-MARKER | Highlighter as sung | Sing-along, emphatic lines | `lyric_style: marker` |
| K-STAGGER | Kinetic key-word layout | Kinetic-typography lyric videos | `lyric_style: stagger` (+ `emph:`) |
| K-GLIDE | Blur-in words, sung word tinted | Fan lyric edits over footage, rap verses | `lyric_style: glide` |
| K-SLAM | Full-frame slam card | Hook word / ad-lib on the beat, a held sound stretching across | `lyric_style: slam`, `slam_bg: white|black|none` |
| K-KNOCKOUT | Footage inside giant letters | The title or hook word as a window onto the video | `lyric_style: slam` + `slam_bg: knockout` |
| K-ADLIB | Bracketed ad-libs styled apart | Backing vocals / ad-libs read as a second voice | `lyric_adlib: small` or `slam` |
| K-TEMPLATE | Lyric-video template | Whole lyric video from a look in one step | `mv auto --template lv-...` |
| K-WORDFX | One effect per line, chosen by meaning | `streak` for speed, `rise` for climbing, `glint` for star words, `strike` for drops / chants, `shine` for the rest - over the MV in sync, a wet-road `lyric_mirror` with `smear` | lyrics.yaml `style:` per line + `lyric_flip` + `lyric_mirror: {smear: 10}` |
| K-MIRROR | Mirror lyrics | Letters shining in, every line a new colour, the frame reflected in rippling water that is struck on the beat | template `lv-mirror`, or `lyric_style: shine` + `lyric_flip` + `lyric_mirror` |
| K-BEAT | Lyrics on the beat | Lyrics pulse or glow with the music | `lyric_beat: pulse` / `glow` |
| K-BEHIND | Text behind the person | Title / hook line passing behind the singer - a signature shot | shot `behind: true` |
| K-SPECTRUM | Audio spectrum / wave | Lyric videos, visualizers | `visualizer: {type: bars}` |
| L-GEN-BG | Generated background | No footage: smoke, bokeh, paper, grunge, blocks, CRT, gradient | source `gen: "smoke:$1,$3"` |
| L-3D-STAGE | 3D performance | No performance footage: a dancer (built-in mannequin or the artist's rigged avatar, its dance retimed to the beat) on a concert stage with moving spots, haze and a crowd; virtual multi-cam cutting every bar | source `blender: {scene: stage}` (3d.md) |
| L-3D-SINGER | 3D character that sings | Cartoon chibi or a VRoid / rigged avatar of the artist: mouth moves with the vocal on the sung words, blinks, dances on the beat - when the artist can't or won't be filmed | `character: chibi` / `.vrm`, `look: toon` (3d.md) |
| L-3D-TEXT | 3D lyrics / title | Extruded title or sung words flying in on their sung time, glowing while sung - intro, hook line | source `blender: {scene: text3d}` |
| L-3D-COVER | Record reveal | The cover on a sleeve, the record sliding out and spinning - release teaser, poster video intro / outro | source `blender: {scene: vinyl}` |
| L-3D-DANCER-OVER | 3D dancer over anything | A transparent 3D dancer composited over footage, a shader or a 3D city | `transparent: true` + layer `blend: alpha` |
| L-SHADER | Beat-reactive 3D world | GPU shader background driven by the song (tunnel, warp, terrain, chrome, shockwave...): lyric videos without footage, drops, a signature look; `blend: screen` over footage for energy | source `gen: "tunnel:$1,$2,$a"` (shaders.md) |

## 6. Storytelling devices (concept level)
| ID | Device | Description |
|---|---|---|
| S-STILLS | One image, many shots | A poster / few photos: push, pan and detail moves turn each image into several shots; cut them on the beat like footage | layer `camera:`, `mv stills` |
| S-PARALLAX | 2.5D parallax | Depth on a still - the subject comes towards the viewer; key lines, title shots | layer `parallax: true` |
| S-REFRAME | Subject-tracking reframe | 16:9 footage in a 9:16 video without losing the subject | layer `focus: auto` |
| S-INTERCUT | Performance / story intercut | Verses on the story, choruses on the performance, bridge breaks the pattern; `role:` per shot (genres.md) |
| S-COVERAGE | Size progression | Wide → medium → close as emotion rises; change `size:` on every cut from the same source (no jump cuts) |
| S-TITLE-CARD | Official title card | Artist + "Title" lower-left over the intro, end card at the close (`title_card`, `end_card`) |
| S-MOTIF | Recurring image | An object/shape at the start and the end (a door, a piano) → the story closes its loop |
| S-THEN-NOW | Then and now | Same person/place/song at two moments; combine with C-SPLIT-SOFT or C-PIP |
| S-CALLBACK | Callback | Final chorus flashes back through earlier shots (R-ACCEL) |
| S-CALL-RESPONSE | Call and response | Singer sings a line → cut to fans singing along / waving lightsticks |
| S-LITERAL-METAPHOR | Literal vs metaphor | Don't illustrate every word; mix 1 literal line with 2-3 metaphorical ones |
| S-HOOK-3S | 3-second hook | Strongest shot first (best image / the hook line) to hold viewers on TikTok |

## Mood → quick picks
| Song / section feels like | Quick picks |
|---|---|
| Nostalgia, remembering | C-SPLIT-SOFT + L-WARM-FILM + X-DISSOLVE + C-DOUBLE-EXPO |
| Parting, sadness | L-COOL/L-BW + R-SLOWMO + X-DIP-BLACK + K-RISE |
| Sweet love | L-GLOW + C-DREAM-MIX + X-DIP-WHITE + K-FADE |
| Upbeat, dance, party | R-BEAT-CUT + R-ZOOM-PULSE + R-BEAT-FLASH + X-SLIDE + K-POP |
| Climax, emotional burst | R-ACCEL → R-FLASH-DROP + R-SHAKE (short) + C-TRIPTYCH |
| Fan tribute / concert | S-CALL-RESPONSE + C-SPLIT-SOFT (singer / fans) + L-GLOW + R-BEAT-FLASH |
| Storytelling, journey | S-MOTIF + X-MATCH-CUT + X-CIRCLE + S-THEN-NOW |

## Rules of thumb
- Cut on the beat; big changes on downbeats/section starts; never cut mid-word.
- Average shot depends on the genre (`reference/genres.md`, `mv check`): ballad verse 2.5-5 s, pop chorus 0.8-2 s,
  EDM drop 0.25-1 s; the last chorus is the fastest-cut section.
- Change shot size on every cut from the same source; intercut performance / story / b-roll.
- Max 2-3 layers at once; overlays at 25-50 % opacity.
- One signature look per section; save the strongest effect (shake, flash burst) for 1-2 moments.
- Keep faces/text out of the bottom ~20 % and right ~12 % in 9:16 (platform UI).

## Platform specs
See `reference/platforms.md` (TikTok, Reels, Facebook, Shorts, YouTube: format, length, safe zones, hook, loudness)
and `mv platforms`. Plan the platforms before choosing footage.

### Tech Motion pilot (landscape)
Use Node 22+, the motion Playwright setup, Chrome or Edge, FFmpeg and Be Vietnam Pro Bold.
Run `node skills/mv-maker/motion/tech.mjs <project> [M001 M002 ...]` from the checkout.
Use a dedicated project with an existing sources directory. This regenerates the selected
M-numbered clips (all if omitted). Keep the 24 fps storyboard and JSON start times aligned.
Clips have two extra frames for trim tolerance. Run review, proxy and proof after changes.
The 1280 x 720 pilot leaves the bottom strip for separately timed captions.

Use a UTF-8 tech.json object with brand, five chapters, duration in seconds (default 90)
and scenes. Each scene is an array of kind, start seconds, title and its ordered inputs.
The layouts and cue offsets are specific to the pilot. Preserve its order and timing for reuse.
- prompt: stem, blank marker. kitchen: answer, two jar names. desktop: answer, battery label.
- contrast: two contexts, shared term, two completions. Keep the common term centered.
- send: question, answer, button. Show the click before the response.
- journey: three stages and a follow-up. split: two roles, app name, output and interface labels.
- context: three label/value pairs and a group label. Carry the network across the cut.
- tokens: four fragments, caveat, definition. pieces: whole word, two pieces, space and punctuation labels, caveat.
- ids: four strings, four illustrative IDs, caveat. seats: two numbers, two interests, takeaway.
  Match the second ID to the first seat number. Retain the illustrative disclaimer.
Inspect both extremes of zoom and intermediate frames. Treat speech pauses as reading time
when the graphics still convey the current spoken idea.


#### Dark token sequence
Set tech.json style to token-dark for the 548-frame landscape demonstration.
Use duration 22.833333333333332 and three scene entries with start times 0,
7.666666666666667 and 14.333333333333334 seconds. Supply four words including
the punctuation, four numeric illustrative IDs and nine labels in order:
input, simplified segmentation, alternative, single part, two parts, space,
punctuation, hypothetical IDs and disclaimer. The example splits the second
word after three characters and follows its illustrative ID to a number line.
Check the split and text widths manually for a new example. The layout is
timed to this excerpt. Keep captions selectable to avoid covering the diagram.


#### Quote workflow illustration
The quote-flow option for the tech.mjs renderer is an episode-specific worked example.
Use 11 measured cues, a copy array of title and script pairs, and the label array from
the episode's tech.json. A dated inventory becomes 18 symbols worth ten items each.
Six are reserved and three more are required to fulfill the request. Adjust all drawn
quantities and spoken numbers together if the example changes. Use a separate display
transcript for pronunciation overrides. Inspect the camera framing and subtitle tracks.


#### Morning flight pilot
The morning-flight option of tech.mjs uses a fixed set of 25 narrated cues, title and script
pairs in copy, and a labels array in tech.json. Its 120-second landscape composition uses
perspective-projected point clouds, a flight comparison and a triangular tool loop.
Use the scene order in morning-flight.js. Times inside a cue are in seconds. Check the
illustrative fares, arrival deadlines and time buffer against the script when editing.
The 09:00 meeting requires landing by 07:30 given a 90-minute transfer. Optional Foley and
selectable subtitles are mixed separately from the picture.

#### Dawn illustrations for Morning Flight
Set dawn to true in the morning-flight tech.json and include its art array of localized
labels to use motion/dawn.js. The alternate pass replaces 12 of the 25 cues and keeps
the original timing. It uses a layered sunrise, night office, isometric server stack,
aircraft profile, timed transfer map, ticket and permission check. Keep the airport,
meeting room and approval text in sync with the narration. Preview the cut inside
the first cue at 1.87 seconds as well as the outer storyboard boundaries. The other
13 cues use the original renderer. Omitting dawn keeps the first version intact.

#### Morning flight 3D inserts
The internal render.mjs job option laptopPlate applies only to macbook-3d-showcase.
Use original mode. The sleep plate turns the display off. Reverse its 0–3.8 second
range for a closing lid. The booking plate uses scene.items for three display strings
(heading, date, submit button) and the 4.93–7.49 second source range. The optional
cabinSky flag removes the ice ridges from aviation-design-chronicle in the cabin
shot (5–10 seconds). Localize labels with replace. These are render job settings,
not storyboard fields. Keep credits and inspect the footage after grading.

#### Agent lab preview
For the local tech.mjs renderer, agent-lab uses data.rows parallel to scenes, each with
kind, title and three short detail strings. Chapter metadata is hidden. Set portrait to true for a
720 by 1280 canvas. Landscape uses 1280 by 720. Use the flight episode examples for
the fixed ticket, inventory and clock values. Keep localized titles and captions
separate from pronunciation overrides. Test vertical caption wrapping and safe areas
on the encoded preview. The illustration counts depend on the pilot sequence. Keep the camera fixed, omit
channel labels, progress strips and decorative motion, and use timed reveals for
meaningful changes in the diagram.
