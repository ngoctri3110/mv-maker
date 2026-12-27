# AGENTS.md

This repository is **MV Maker**, an agent skill that turns a song into a music video or lyric video.

## Using it (any agent: Codex, Claude Code, others)
- For room or apartment rental ads, read `skills/mv-maker/SKILL.md` and
  [the rental guide](skills/mv-maker/reference/rentals.md) first. Use the blank
  rental-video template from this checkout. Never search other projects for listings.
- The skill lives in `skills/mv-maker/`. When the user asks for a music video, lyric video, fan edit,
  "video lyric", an explainer, motion graphics, channel setup, episode management or cuts to a song, **read `skills/mv-maker/SKILL.md` and follow its workflow**
  (it has two approval gates - do not skip them).
- Run the tool with `skills/mv-maker/mv <cmd>` (macOS/Linux/Git-Bash) or `skills\mv-maker\mv.cmd <cmd>` (Windows).
  The first run installs Python deps into `skills/mv-maker/.venv`; Python 3.10+ is required. FFmpeg is required for analysis/rendering and `mv doctor` reports it when absent.
- Use `mv workspace show` and `mv workspace path <slug>` for new one-offs. For channels, topics and series, follow
  [the workspace guide](skills/mv-maker/reference/workspaces.md) and preserve existing project locations.
- Smoke test: `skills/mv-maker/mv demo story`.

## Developing it
- This repository is public. Never commit, or mention in a branch name, commit message or pull request, the topics, scripts, guests,
  channel names, addresses or characters of a user's real videos. Those stay in their workspace. Examples, tests, docs and README
  pictures use invented topics only. Before every commit, compare the diff with the channel and episode names in the workspace.
- For disk reporting, selective cleanup and temporary QA runs, see `skills/mv-maker/reference/storage.md`.
  Use `mv demo all --force --temporary` for test runs and visually inspect all saved frame strips.
- Original Explainer Video templates and their notices live in `vendor/explainer-video`. The adapter uses
  `scripts/explainer_catalog.py`, `scripts/explainer_ui.py` and `motion/explainer.mjs`. Keep original
  bytes intact. See `reference/explainer-video.md` for the pinned import and both full-catalog smoke tests.
- VieNeu narration runs in a separate interpreter via `scripts/narration.py` and `scripts/vieneu_worker.py`.
  See `reference/vieneu.md`. Tests mock inference with FFmpeg tones. Never commit model weights or local runtime paths.
- Optional motion scenes use `scripts/motion.py`, `motion/render.mjs` and `motion/scenes.js`. Script and
  ytbclaude adapters are in `scripts/explain.py`. Treat project input as data. See `reference/motion.md`
  for the browser integration test and the license for the vendored easing helpers.
- Renderer: `skills/mv-maker/scripts/mv.py` (CLI, FFmpeg graph builder), `scripts/lyrics.py` (ASS lyric styles,
  poster geometry, lyric alignment, title cards), `scripts/gen.py` (generated backgrounds), `scripts/critique.py` (mv critique: energy vs picture, dead
  stretches, hook, lyric readability from the final frame vs the cached shot, faces, look-alike / colour jumps; safe
  fixes go to fixes.yaml, never into storyboard.yaml), `scripts/trend.py` (mv trends / mv reference: trending-edit search and edit-grammar
  measurement - cuts vs beats, transitions, beat pulses, text, look; references are analysed and deleted, never rendered),
  `scripts/shader.py`
  (ModernGL GPU shader backgrounds + the per-frame music drivers: beat pulse, beat clock, band energies), `scripts/blender.py`
  (finds / installs Blender, renders `blender:` 3D sources per shot; the scene builder that runs inside Blender is
  `blender/scenes.py` - bpy only, keep it working on Blender 4.2-4.5 LTS), `scripts/assist.py` (proof sheet, `mv context` digest, plan.yaml expansion),
  `scripts/match.py` (SigLIP 2 footage matching), `scripts/platforms.py` (platform specs/checks), `scripts/deliver.py` (QA, SRT, thumbnails, short cuts), `scripts/qacheck.py` (QA that needs numpy: sound vs
  song, cuts vs plan, render-made shake on still shots), `scripts/nle.py` (mv nle: the edit as FCP7 XML / EDL / CapCut
  draft; stdlib only; the CapCut skeleton is `reference/capcut_template.json`, structure only - never put ids, paths or names from a real draft in it), `scripts/style.py` (audio style hints / genre model), `scripts/faces.py` (face detection: YuNet
  from `models/`, Haar fallback, frontal check from landmarks), `scripts/footage.py` (colour match, tracking, stabilise,
  upscale, person matte), `scripts/live.py` (vocal stems, phrase starts, offsets between uploads, lip matching of live
  clips), `scripts/ctc.py` (whole-song CTC forced alignment of known lyrics), `scripts/editcheck.py`
  (genre edit check, data in `reference/genres.yaml`), `scripts/doctor.py` (machine check; never installs without `--install`) and
  `scripts/make.py` (one-command flow, check before
  recording, channel defaults), `scripts/tech_night.py` (tech-night scene data, growing boards), `scripts/soundtrack.py` (synthesised music and effects
  mixed under a narration at render time, numpy only) and `scripts/runtime.py` (runtime choice + duplicate detection; machine scope is read-only and opt-in; only
  environments mv-maker created - its `.venv` or `~/.mv-maker/venv` - may be installed into or removed). Standard library + PyYAML at import time; heavy deps (librosa, faster-whisper,
  scenedetect) are imported lazily inside their commands.
- Every new storyboard field must be documented in `skills/mv-maker/reference/storyboard-schema.md`; new techniques
  in `reference/techniques.md`, lyric styles / templates in `reference/lyrics.md`, genre grammar in `reference/genres.md`.
- Tests and demos use synthetic media generated by FFmpeg only - do not download real footage, images or lyrics
  to try a feature (network features: test with a tiny query at most, then delete what was fetched).
- Blend/screen/glow effects must run in RGB (`format=gbrp`) - screen-blending YUV chroma tints frames purple.
- GPU / 3D features stay optional: without ModernGL a shader falls back to an FFmpeg background, without Blender a 3D
  shot renders as a labelled placeholder. All GL calls run on one thread (`shader._GL`) - a GL context belongs to the
  thread that created it.
- Before committing, render all demos: `mv demo all --force` (add `--temporary` to keep only frame strips), then look at frames of the outputs
  (`ffmpeg -ss <t> -i <out.mp4> -frames:v 1 frame.jpg`) - rendering without errors is not enough.
- Keep the skill agent-neutral: no tool-specific instructions in SKILL.md except the `${CLAUDE_SKILL_DIR}` hint.
- Keep everything under `skills/` in English (instructions, references, code, examples' notes). User-facing language
  is handled at runtime (`lang:` labels in `REVIEW_LABELS`, the agent writes storyboard text in the user's language).
  Demo lyrics are Vietnamese on purpose (diacritics test).
- Windows PowerShell 5.1: never rewrite UTF-8 files with `Get-Content | Set-Content` - it re-encodes them as cp1252
  mojibake. Use the editor tools or Python with `encoding="utf-8"`.
