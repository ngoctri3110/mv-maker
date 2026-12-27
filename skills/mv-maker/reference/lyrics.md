# Lyrics guide - styles, lyric videos, poster players

Lyrics are a design element, not an afterthought. Pick the style from the song's energy and the video type,
then keep it consistent per section. Propose 2 options to the user (see SKILL.md step 3) with a one-line reason.

Use `lyric_style: triangle` for talking heads. Words enter from the left, right and bottom
in rotation. The lower word uses the accent color. Use timed words for speech, or the
renderer will estimate timing within each line. Check long words and faces in the proxy.
See [editing presets](edit-styles.md) for transcript input and Heatmap typography.

## Pipeline

The [Dossier](dossier.md) renderer uses its own two-line timed cues and exports
an SRT. Use `beats` for per-word emphasis offsets, and `hold` when the camera
changes inside a phrase. These settings belong in dossier.yaml only.
1. `lyrics.txt` - one SUNG line per text line, in singing order, repeats written out (no "Chorus x2").
   `[Chorus]` headers mark sections. `original line | translated line` adds a translation sub-line.
2. `mv analyze <p> --lyrics` - Whisper word timestamps (approximate on sung vocals; use a demucs vocal stem if poor).
3. `mv align <p>` - maps YOUR lyric text onto Whisper timing -> `lyrics.yaml` (per-word `[word, start, end]`).
   Reports the % of words matched; < 50 % means wrong order/repeats or noisy transcription.
   No Whisper? `mv align <p> --start 0:12 --end 3:40` spreads lines evenly - then fix times by hand.
4. Storyboard: `lyrics_file: lyrics.yaml`, `lyric_style:` (global) and optional per-shot `lyric_style:`.
5. Check timing in the proxy: a line appears `lyric_lead` (default 0.15 s) BEFORE the first sung syllable.
   Lyric videos read better with 0.25-0.4 s so viewers can sing along (the templates set it).
6. `mv fonts` once per machine - downloads the Vietnamese-ready font pack.

## Lyric style catalogue
| ID / `lyric_style` | Look | Best for | Notes |
|---|---|---|---|
| `subtitle` | Clean line, fade (or `lyric_anim: rise/pop`) | Story MV, ballad verses, cinematic edits | Least distracting; supports bilingual `sub` line |
| `karaoke` | Line visible, words fill with the accent colour as sung | Sing-along, fan edits, chorus, TikTok trends | Needs good word timing; accent = brand colour of the MV |
| `word` | Words appear one by one as sung | Rap, spoken parts, emotional slow lines | Strong pull on attention - use for 1-2 sections |
| `typewriter` | Characters type in | Letters / confessions / text-message mood, intros, storytelling | Feels personal; pair with blur/bw background |
| `stack` | BIG uppercase words stacked centre, popping in, longest row in accent | Hook, drop, chorus, viral edits, text-led videos | Display font (Anton). 2-5 words per line work best |
| `neon` | Glow outline in accent colour, flicker-in | Night city, EDM, retro 80s, love songs at night | Needs dark background (`fx: [bright:-0.3]`) |
| `scroll` | Apple-Music style list: current line bright, neighbours dim, scrolls up | Lyric videos, poster players, "full lyric" uploads | `lyric_highlight: karaoke` fills the current line word by word |
| `grunge` | Distressed uppercase rows, tilted, slamming in word by word with an accent misprint ghost | Rock, punk, rap, angry / raw songs | Display font; pair with `gen: grunge` and shake on hits |
| `paper` | Each row on a tilted paper strip (cut-out label) popping in; longest row on an accent strip | Indie, folk, cute pop, kids, scrapbook mood | `typo.paper` / `typo.paper_text` colours; works on light and dark backgrounds |
| `marker` | Words get a thick highlighter stroke (accent) and dark ink as they are sung | Sing-along, study/lo-fi, emphatic lines | Best on darker backgrounds; `typo.marker_ink` |
| `stagger` | Kinetic layout: the key word huge in the display font, the rest small; lines alternate left / right / centre and slide in | Kinetic-typography lyric videos, pop, hip-hop, hooks | Key word = `emph:` on the lyric line, else the longest word |
| `glide` | Mid-frame words drift in from a blur as sung; the word being sung keeps the accent colour, then turns white; a long line breaks once into two balanced rows | Fan lyric edits on footage (TikTok), rap and verses over busy pictures | Text sits mid-frame next to the subject; keep `lyric_lead` small (0.05) |
| `streak` | Each word overtakes into place at its sung time - shooting in from the right stretched and blurred, speed lines trailing - then settles sharp | speed / car / dance lines, "fast car", "pick up the pace" | One line at a time; `lyric_flip` colours it |
| `rise` | A staircase: each word stands higher than the one before and rises into place as sung; the last word lands in the accent colour with a bounce | climbing lines - "raise the bar", "turn it louder" | Short lines (one row, scaled to fit) |
| `glint` | `shine` letters, the key word (`emph`, else the last) in the accent colour and a four-point star flaring on its last letter as it is sung | "superstar", "diamond", "shine" | Gold accent; dark scenes |
| `strike` | Hit words: each comma phrase slams in big and alone in the display font, the picture takes the next `lyric_flip` colour per hit and a ring spreads on the `lyric_mirror` water | drops, chants - "bass drop", "Tới đê, tới đê" | Use on few lines; put it in lyrics.yaml `style:` |
| `shine` | Big letters fade in one after another as sung, a soft gradient running through the word, over a glow; a long line breaks once into two balanced rows | TikTok lyric edits, text-led videos over a still scene, pop / R&B / dance | Pair with `lyric_flip` and `lyric_mirror` (template `lv-mirror`); chunky retro fonts (Sigmar, Paytone One) |
| `slam` | One giant tall word / line filling the frame on a white card (`slam_bg`), popping in; a held sound ("Drrrahhhh", "Ooooh") stretches across the frame while sung; `slam_bg: knockout` plays the footage inside the letters | Hook words, ad-libs, drops - 1-2 beats each, a few per video | Short lines only (1-3 words); pair with `lyric_adlib: slam` for bracketed ad-libs |

Mix rules: one style per section; verse calm (`subtitle`/`typewriter`) → chorus loud (`karaoke`/`stack`);
never more than 3 styles in one MV. Captions (`caption:`) remain for titles/credits/notes.

## Video types
### A. Music MV with lyrics (footage-led)
- Lyrics support the image: `subtitle` or `karaoke`, bottom area (above TikTok/Reels UI), small and steady.
- Chorus/hook can switch to `stack` for 1 line to create a "screenshot moment".
- Hide lyrics during strong visual moments (instrumental, dance break) - just leave those lines out of lyrics.txt.

### B. Lyric video (text-led) - fastest route: a template
```
mv analyze projects/<slug>                       # beats, so scene changes land on beats
mv auto projects/<slug> --template lv-kinetic --title "Song" --artist "Artist" [--theme sunset] [--format 16:9]
mv render projects/<slug>
```
`mv auto` writes `storyboard.yaml`: a new scene every 1-2 lyric lines or at each section change (scene variety keeps
people watching), the template's generated backgrounds (no footage), a title card, the template's lyric styles per
section. Then customise like any storyboard: put the user's own footage/poster in some shots (`layers:`), pick colours
from the cover (`palette:` from `mv palette cover.jpg`, `accent:`), change fonts. Templates (`mv presets`):
| template | look | genres |
|---|---|---|
| `lv-kinetic` | stagger verses, stacked chorus, gradient / smoke / bokeh scenes, spectrum bars | pop, hip-hop, viral |
| `lv-grunge` | grunge lettering, scratchy dark texture, glitch cuts, shake on chorus hits | rock, punk, rap |
| `lv-cozy` | handwriting typewriter verses, warm dust motes, light leaks | acoustic, lo-fi, bedroom pop |
| `lv-paper` | paper strips over paper texture | indie, folk, cute pop |
| `lv-glow` | neon lines, floating bokeh, haze, wave visualizer | EDM, synth-pop, night love songs |
| `lv-minimal` | flat colour blocks swapping on the bar, big uppercase type | pop, indie, brand-style |
| `lv-cinematic` | serif lyrics rising, fog, cinema bars, centred title | ballad, soundtrack, epic |
| `lv-retro` | CRT scanlines, terminal typing, VHS bleed | synthwave, 8-bit, 80s/90s |
| `lv-mirror` | shine lyrics, the scene changes colour every line (`lyric_flip`), water reflection struck on chorus beats (`lyric_mirror`); themes `candy` (red / white), `night` | pop, R&B, dance, TikTok lyric edits |
| `lv-pulse` | GPU shader worlds on the beat (tunnel, spectrum ring, liquid, shockwave, chrome, warp), neon / stack lyrics | EDM, hyperpop, club, rap, synth-pop |
Match the template to the song's energy and the artwork (as Videobolt-style template sites do): punk → grunge,
acoustic → cozy/paper, club → glow or pulse, ballad → cinematic. Each template has `themes:` (ready colour variants).

Manual lyric videos:
- Text is the hero: `stack`, `word`, `neon`, `typewriter`; background = slow footage, blur, gradient or loop.
- Keep backgrounds low-contrast: `fx: [blur:10, bright:-0.25]`, or `fit_blur`.
- One accent colour taken from the cover/poster.

### Poster + a few photos (no footage)
A release poster is one message (title, artist, date): keep it whole - `layout: fit_blur` + a slow shot `camera:`
push, type on the beat (`title_card` center, `end_card` with `y: 0.8` under the poster), small photos as cards
(`layout: pip`), warm transitions (`strobe`, `dissolve`, `burn`). Crop into details only when the image is large
enough (`mv review` flags enlargement) and the detail still tells the story. Make it move: `mv stills <p>` lists the best details of each image; give shots `camera:` moves (push / pans /
`{detail: [x, y, zoom]}`) and `parallax: true` on key shots, cut them on the beat, mix with a lyric-video template's
generated scenes for variety, take colours from the poster (`mv palette`) and its lettering (`fonts.md`).

### C. Poster player (cover + lyric panel) - one poster image → lyric video
`layout: poster` turns one image (or video) into a music-player style video:
blurred cover fills the background, sharp cover card with shadow, title + artist, audio visualizer,
progress bar with elapsed/total time, and a scrolling lyric panel.
- 9:16: card on top, lyrics below. 16:9: card left, lyrics right (YouTube).
- Default `lyric_style` for poster videos is `scroll` with `lyric_highlight: karaoke`.
- `accent:` = a colour picked from the poster (look at the image; e.g. its brightest highlight).
- Card can be a video loop or a slowly zooming poster (`zoom: in, zoom_amount: 0.04`).
```yaml
format: "9:16"            # or "16:9" for YouTube
accent: "#FFB86B"
lyrics_file: lyrics.yaml
lyric_style: scroll
lyric_highlight: karaoke   # or line
poster: {title: "Song title", artist: "Artist", progress: true, time: true, visualizer: wave, visualizer_color: "#FFFFFF"}
sources:
  poster: {path: sources/poster.jpg}
shots:
  - {id: P01, start: 0, end: 3:45, layout: poster, layers: [{src: poster, zoom: in, zoom_amount: 0.04}]}
```
Variants: split the song into several poster shots (e.g. swap to a second artwork at the chorus with
`transition: dissolve:1`), `visualizer: bars` or `none`, add `blend: screen` light-leak layers over the whole frame.

## Typography
Full guide, catalogue and poster matching: **`reference/fonts.md`**. Defaults (installed by setup):
| Font | Character | Use |
|---|---|---|
| Be Vietnam Pro | Modern, very readable, Latin + Vietnamese | default for lyrics/subtitles/scroll |
| Anton | Tall condensed display | `stack`, titles, hooks (uppercase) |
| Montserrat | Geometric, clean | pop/EDM subtitles |
| Playfair Display | Elegant serif | ballad, romantic, cinematic titles |
| Dancing Script / Pacifico | Handwritten | love songs, diary mood, acoustic - short lines only |
Set `font:` (lyrics) and `display_font:` (stack) to any Google Font spec (`"Kanit:900i"`); always check the font
covers the lyric language (`mv fonts check`). With artwork, match its lettering (fonts.md recipe + `typo`).

Readability rules
- 9:16: ≤ ~30 characters per row, max 2 rows; keep text inside x 8-92 %, y below 20 % and above 80 % of height.
- On-screen time ≥ 1.2 s per line; reading speed ≤ ~17 characters/second.
- Contrast: outline/shadow is built in; darken or blur busy backgrounds instead of making text bigger.
- Accent colour on ≤ 1 element at a time (filled word, one stacked row, glow).
