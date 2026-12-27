---
name: mv-maker
description: Create podcast and interview shorts with translated captions, evidence and kinetic endings, room and apartment rental ads, property listing videos, 3D building and neighborhood tours, commute comparisons, music videos, lyric and poster videos, fan edits, beat-synced clips, 2D or 3D explainers and narrated motion graphics. Use for MV Maker workspace setup, video channels, topics, episodes, Explainer Video templates, storyboards and rendering in any language.
---

# MV Maker

**Tool.** `SKILL_DIR` is this file's directory (`${CLAUDE_SKILL_DIR}` when available).
Use the absolute launcher path, `SKILL_DIR/mv` or `SKILL_DIR\mv.cmd` on Windows, shown as `mv`.
Quote paths. First launch bootstraps Python dependencies and fonts (Python 3.10+).
FFmpeg is required for analysis and rendering.

## Rental listings (route first)

For a room, house or apartment for rent, use [the rental guide](reference/rentals.md)
before music or Explainer workflows. Default to the rental-video **area3d** neighborhood
tour with room photos and confirmed costs. Use **city3d** for comparing trips in Ho Chi
Minh City, **photo** for photos only. Use **tiles** for icon and text cards.
Respect requests to omit maps.
For advice only, answer from that guide. Before claiming a template is installed,
run `python "<SKILL_DIR>/scripts/rental.py"` (standard library only) or `mv rental`.
If the check fails, still recommend the right section and explain what is missing.
Never search other checkouts, old listings or personal media for a template.

## Start or resume

- On first use in a session for project work, run `mv workspace show`. For a new project
  with the default location and no stated preference, offer the displayed folder or a custom
  directory once. Save the choice with `mv workspace set "<directory>"` (including an accepted
  default). Reuse saved or environment settings. Respect explicit project paths. Never move work
  or change preferences just to resume, answer a question or inspect a template.
- For channels, read [workspaces.md](reference/workspaces.md). Read only the selected
  CHANNEL.md and TOPIC.md as context. For organization alone, stop after setup.
  For one-offs use `mv workspace path <slug>`. For existing episodes use
  `mv episode path <channel> [topic] <episode>`. Run `mv status "<p>"` before editing.
  Never reinitialize an existing project or infer approval from files on disk.
- Follow the machine check below. Confirm missing essentials only: audience, aspect, length,
  audio, required footage and reference or template. Record choices in the project.
  For music episodes use `mv episode new <channel> [topic] <episode>` instead of `mv new`.
  For explainers use the route below in place of steps 1–3.

## Editing presets and local reference learning

For multi-cut Dossier interviews, read [Dossier](reference/dossier.md) and
[the podcast series guide](reference/podcast-series.md). Resume with
`mv status "<p>" --dossier` when a starter storyboard is also present.
For a short music-only takeaway derived from the conversation, use
`mv editorial "<p>" --init --kinetic` on a new brief. Keep original voices,
distinguish the host's premise from the guest's answer, and time translated captions
to the audible words. Review the actual joins with `mv dossier "<p>" --listen`.
Use a fresh `--mode final --bundle v01` after approval. Do not publish automatically.
For a story-led edit, start with `mv editorial <p> --init` only on a new brief.
Write the viewer's question, check each claim against its source, and map the
hook, open question, evidence, turn and payoff to cuts. Review the resulting
timeline with `mv editorial <p>` and keep the editor's closing question separate
from the interviewee's words. Avoid promises about audience retention.
Check the source timestamps, project documents and original speech. Preview with
`mv dossier <p> --sheet` and `mv dossier <p>` before the final mode. Retain the approval gates below.
For a simple Dossier hook, Blockbuster, Triangle, Heatmap, Mosaic or Fight Edits, use
[editing presets](reference/edit-styles.md) and `mv auto`. For a reusable style from local
reference videos, run `mv learn-style <video> ... -o <style.yaml>`, then apply the file with
`mv auto <project> --plan <style.yaml>`. Inspect the proxy against the reference before
approval. Keep the same storyboard and footage gates below.

## Explainers and narrated motion

1. Read [motion.md](reference/motion.md). For a narrated story or 3D scene also read
   [story-craft.md](reference/story-craft.md) (depth, light, timing to words, the `story-diorama` style, talking characters with `story-cast`). For the Explainer Video library, read
   [explainer-video.md](reference/explainer-video.md). For "how does it work" videos about software, AI or apps with
   diagrams, moving signals and an optional mascot, read [tech-night.md](reference/tech-night.md) and start from its
   example script. Check the installation includes
   `vendor/explainer-video`. For local Vietnamese speech consult [vieneu.md](reference/vieneu.md)
   and check `mv voices` before adding `--tts`.
2. Honor a requested template by exact `explainer:<id>`. Otherwise shortlist with
   `mv styles recommend "<topic>" --provider explainer`. Compare up to three plausible
   candidates. Read only relevant STYLE.md files. Use a gallery when requested or useful.
   Check one `mv styles preview explainer:<id> --format <aspect> --duration 3` for visual fit.
   Use `original` for native art and labels, `adapt` for custom overlays. Verify facts and imagery.
   Changing labels cannot relocate a map or rebuild a specific building. If no style fits,
   explain the gap and offer a suitable footage or custom scene approach.
3. For a script with narration run `mv make "<p>" "<script>"`, or `mv episode make <channel> [topic] <episode> "<script>"`.
   One command checks, records and renders the preview, and is repeated after edits. Show the script before it and the
   preview after it, then add `--final`. The steps below are for silent, imported or hand-timed projects.
   Keep the input script outside the new destination. Run `mv explain "<p>" "<config>" --check`
   or `mv episode explain <channel> [topic] <episode> "<config>" --check` with the intended options.
   Resolve style, mode, source window and aspect mismatches before removing `--check`.
   Skip `mv new` and `episode new` here. Both populate the required empty destination.
4. Continue at step 4. Run `mv proof "<p>" --beats` to check each phrase against its picture.
   Inspect proxy frames at the intended aspect including opening,
   peak motion, labels and closing. Compare with the brief, fix affected scenes and preserve
   credits. For repeated failures, isolate one scene before retrying full renders.

**Approval gates.** Show storyboard and proxy for approval. Present selected footage and licenses
for approval before downloading. Never fetch footage or render a final before storyboard approval.

**Work lean** (same quality, far fewer tokens):
- For disk reporting and cleanup, read [storage.md](reference/storage.md). Preview with `mv clean <project>`
  before applying an authorized cleanup. Use `mv demo all --force --temporary` when only QA frames are needed.
- Start or resume with `mv status <project>` (state + NEXT step) instead of re-reading project files.
- Plan with `mv context --project <p> --type mv|lyric|poster [--genre g] [--platforms ...] [--mood ...]` - a digest of
  the genre grammar, presets, techniques for the mood, platform plan and fields. Open a full reference only for a
  specific question, and only the section you need.
- Footage MV: write a short `plan.yaml` per section (`reference/plan-template.yaml`) and `mv auto <p> --plan plan.yaml`
  - not one storyboard entry per shot by hand. Edit single shots afterwards.
- Look at edits with `mv proof <p>` (one labelled sheet, every shot) and `--only S03,S07` after fixes - not frame by frame.
- Command output is terse; add `--verbose` only when you need every line. `mv review` prints the warnings - no need to
  re-open storyboard.md yourself (it is for the user).

**References** (open when needed): `storyboard-schema.md` (every field) · `genres.md` (pro MV cutting per genre) ·
`techniques.md` (technique IDs, mood picks) · `lyrics.md` (lyric styles, lyric-video templates, poster player) ·
`fonts.md` (any Google Font, matching a poster's lettering) · `matching.md` (`look_for`, `mv scout`, `mv match`) ·
`platforms.md` (platform specs + pre-production plan) · `setup.md` (machine check, final-render machine) ·
`live-footage.md` (live clips: phrases, lip match, offsets; lessons from real MVs) · `shaders.md` (GPU backgrounds
that move with the beat, own GLSL) · `critique.md` (auto critique + fixes, energy
matching, A/B variants) · `trends.md` (find trending edits, learn
their cut rhythm / transitions / text / look) · `3d.md` (Blender 3D: dancer / cartoon / VRoid singer on stage, 3D lyrics, record, city; strong machines) ·
`plan-template.yaml` · `storyboard-template.yaml`.

**Language.** Talk to the user in *their* language and write everything they read in it: chat, `storyboard.yaml` text
fields (`intent`, `note`, `song_reading`, `technique_plan`, `alt`, captions) and so `storyboard.md` (set `lang:`).
Lyrics stay exactly as sung; pick fonts that cover the lyric language. `look_for` / `search` stay in English.

## Workflow (approval gates)
**0. Machine check → GATE 0** (first use on a machine): `mv doctor`, report briefly, ask before installing anything -
details and the duplicate-install check in `reference/setup.md`.

**1. Intake.** Run `mv new <project>` only for a new, unused path. Collect only what is missing: audio (`audio/`), lyrics, scene ideas, full song
or a short cut. **Platforms first, before any footage** (`mv platforms --for <list>`, `platforms.md`): versions (one per
aspect ratio + a short cut where a platform caps length), master `format:`, which source footage fits, safe zones, hook
- set `platforms:` / `format:`. **Video type**: A footage MV · B lyric video · C poster player (only a cover → C).
For A settle the **genre** (`genres.md`) and what footage exists (performance shot to playback, story, b-roll).
`mv analyze` prints **style hints** (genre candidates, mood, key, tempo; `--genre-model` adds a learned reading) - use
them with the lyrics, the artwork and what the user says; on a "close call" ask. Only a poster / a few photos:
`mv stills <p>` suggests detail crops and `camera:` moves so each image yields several shots (`parallax: true` for
2.5D depth), plus generated backgrounds (GPU shader worlds that move with the beat: `shaders.md`), lyric typography and stock
from `mv scout` to avoid a static MV. No performance footage, or a signature moment on a strong machine: Blender 3D
shots (`3d.md`: a dancer on a concert stage retimed to the beat, 3D title / lyrics, the cover on a spinning record).
For B without footage: `mv auto <p> --template lv-<look>` (`lyrics.md`).
**Trends** (short-form, fan / lyric edits, "like the trend"): `mv trends --project <p> "<queries>"` (YouTube Shorts;
TikTok only through links the user gives or you copy while browsing) → look at `refs/trends.jpg` → `mv reference <p>
--pick 1,4,7` learns the shared edit grammar into `trend.yaml` (`--apply` merges it into plan.yaml); bring it to GATE 1
as an option. Learn the edit, never reuse a reference's footage or audio (`trends.md`).

**2. Analyze + time lyrics.** `mv analyze <p> --lyrics` (beats, sections, Whisper words; `--language` = song language).
Released song: `mv lyrics fetch <p> --artist .. --title ..` (LRCLIB). Else `lyrics.txt` (one sung line per line, repeats
written out) → `mv align <p>`; it reports the match % and the weak lines to spot-check. Own / unreleased song (no
LRCLIB): `mv stems <p>` (vocal stem; analyze then transcribes it) → `mv align <p> --ctc` (forced alignment of the known
text, frame-accurate; Whisper runs 0.1-1 s off on sung vocals) - check the weak lines it lists.

**3. Read the song & propose → part of GATE 1.** The user should get ideas they would not have had:
1. `song_reading`: theme, who sings to whom, emotional arc per section, key images, the 1-2 lines that matter most.
2. `look`: one palette + one signature technique + one visual motif (S-MOTIF).
3. `technique_plan` per section: `meaning`, ⭐ `recommend` (technique IDs), `why` (tie it to the lyric/emotion),
   1-2 different `options`. Base it on a fitting `preset`; respect the user's own ideas first, make them land harder.
   Shots carry `technique: [IDs]` and, where a real choice exists, `alt: ["option 2: ..."]`.
4. Lyric treatment: `lyric_style` per section; with artwork, match its lettering (`fonts.md`: shortlist, `mv palette`,
   `mv fonts preview`, let the user pick).
5. `wow_moments`: 2-3 signature edits (hook in the first seconds, drop into the first chorus, the key line).
6. Type A pro grammar (`genres.md`): role mix per section, `role` + `size` per shot, size change on every cut from one
   source, genre shot lengths, last chorus fastest, `cut_lead: 1f`, `title_card` / `end_card`.

**4. Storyboard → GATE 1.** Write it (A: `plan.yaml` → `mv auto --plan`; cuts on beats, shots contiguous). Footage
needs become `sources:` with `note` + `search` (site keywords) + `look_for` (the concrete picture); shots to fill from
the user's clips get `layers: auto` + `look_for` (`matching.md`). `mv review <p>` (edit + platform checks - fix real
problems) and `mv render <p> --mode proxy` (animatic: missing footage = labelled cards). Show `storyboard.md` + the
animatic, summarise the reading, ⭐ per section, wow moments, how to choose alternatives. **Stop and wait for approval.**

**5. Footage → GATE 2** (safest rights first; ranking needs `mv doctor --install match`):
For a scene generated locally, define a storyboard source with `wan: {prompt, image?, frames?}`
(`storyboard-schema.md`) and reference the source ID in the shot's layer. After the storyboard is approved,
run `mv wan <p> [source...]` and review the proxy and proof before the final. The generated MP4 fills the layer
in the same storyboard.

1. User's clips: `mv ingest <p> <folder>` → `mv match <p>` fills `layers: auto` shots by meaning and energy (moving
   scenes on loud parts; `--energy 0` = meaning only) → **look at** `refs/match_all.jpg`, swap with `--pick S07:2`.
2. Stock / CC and online: `mv scout <p>` (every source with `search:`; ranks by `look_for`, finds the moment inside
   YouTube videos so only that section is downloaded) or `mv find ... --rank --deep 5`; **look at** `refs/cand_*.jpg`,
   `mv pick <p> <source> <slot>:<n>`. TikTok/Facebook/Instagram: rank links the user pasted (`--links`).
Show the chosen list with licences and **wait for OK**, then `mv fetch <p>`. Performance clips: `mv sync <p> <id>` →
layers `{src: <id>, lipsync: true}`. Exact in-points by hand: `mv sheet <p> <id> --start .. --end .. --every 0.5`;
`focus: [x, y]` for crops. **Live footage of other songs** (stage, rap verses): `reference/live-footage.md` -
`mv phrases` (where he starts a line), `mv lipmatch` (moment + speed per lyric line, picture-checked), `mv offset`
(swap in a sharper upload of the same show). Look at every candidate sheet: the picture decides, not the audio.

**6. Proxy loop.** `mv render <p> --mode proxy` (cached per shot) → `mv proof <p>` → fix → `mv proof <p> --only ...`.
Make it look like one film: footage presets match colour across sources (`color_match`); fix weak clips per layer -
`focus: auto` (16:9 → 9:16 follows the subject), `fx: [stabilize, denoise]`, `upscale: true`; review's **Footage
quality** lists over-enlarged sources. Finishing, transitions, velocity, `lyric_beat`, `behind`: `techniques.md`.
Before showing a cut: `mv critique <p>` (energy vs picture per shot, dead stretches, the 3-second hook, lyric
readability, faces under text, look-alike neighbours, colour jumps; `refs/critique.jpg`) → fix the real problems
(`--fix` writes the safe ones to fixes.yaml) → re-render → critique again (`critique.md`).

**7. Final + delivery** (`setup.md`): `mv deliver <p>` renders every platform version and the short cut (first chorus,
cut points on bar lines with audio fades; `short_cut:` or `--cut` to choose), SRT captions, thumbnails (open
`refs/thumb_candidates.jpg`; redo with `mv thumbnail <p> --at m:ss`), credits + a description draft (write the text in
the user's language), and runs `mv qa` on every file (black / frozen frames, sound vs song, cuts vs plan, shake on stills, loudness, limits) →
`out/deliver.md`. Fix every QA warning before handing over. For short-form, offer `mv variants <p>` (A/B
versions: 15 / 30 s / full x as-is / cold open on the peak, `--loop`) + `out/variants/variants.md` (what to compare).
If the user wants to fine-tune by hand in an editor, `mv nle <p>` writes the cut as an FCP7 XML (Premiere Pro,
DaVinci Resolve), an EDL and a CapCut draft (`--capcut` adds it to CapCut's project list - ask them to close CapCut
first) in `out/nle/`: source clips at their in-points on V1, the song on A1, lyric lines and transitions as markers.
Shots an editor cannot rebuild (generated / 3D / split layouts / speed / Ken Burns) come in as the rendered shot -
render first. Effects, grades and lyric styling stay in mv-maker's render.

## Rules
- Times in storyboard = song time. `in:` = time in the ORIGINAL source video (even when only a `section` was downloaded).
- Don't invent effects the renderer lacks; extend `scripts/mv.py` and document it in the schema.
- Testing / demos use synthetic media (`mv demo`); never download real footage just to try a feature.
- Rights: other people's footage and commercial songs are copyrighted; platforms fingerprint both (claims, muting,
  blocks, no monetisation). Record `rights:` per source; prefer the user's own, licensed/stock or CC material. Tell the
  user plainly before publishing; never present downloaded clips as cleared.
