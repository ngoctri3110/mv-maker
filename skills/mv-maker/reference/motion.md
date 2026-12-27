# Motion scenes and explainers

Use these for typography, illustrated stories, technical walkthroughs, AI diagrams, data and schematic routes.
Ordinary footage, shader, Wan and Blender projects do not need the optional Node environment.

## Setup and preview

From the repository root with Node 20+, Chrome/Edge, Python dependencies and FFmpeg available, run
`npm ci --prefix skills/mv-maker/motion --ignore-scripts`. Set `CHROME_PATH` to a local Chromium executable
if detection fails. The renderer loads its own JS modules, Three.js and optional Be Vietnam Pro font from disk.
The browser receives a JSON description. Project HTML and JS are never executed.

Use the usual launcher for `mv`. Replace demo paths with `mv workspace path <slug>` output for user work. On Windows, substitute `skills\mv-maker\mv.cmd`.

For the 132 additional templates, use `mv styles recommend "<topic>" --provider explainer` and the
[Explainer library guide](explainer-video.md). The plain commands below use the eleven local designs.

```sh
mv styles list
mv styles gallery
mv styles preview neural-3d --format 9:16
mv explain projects/network skills/mv-maker/examples/explain/network.yaml
mv styles recommend projects/network
mv review projects/network
mv render projects/network --mode proxy --format 16:9
mv render projects/network --mode proxy --format 9:16
```

The self-contained gallery shows two stills per style in `<workspace>/previews/local/index.html`.
A preview is a silent four-second MP4. Use `--out` to change the path, `--force` to replace it.
Recommendations use tempo, genre and lyric availability. They never change the project.

Inspect both layouts and get the normal storyboard approval before final rendering. For edits in another
application, run `mv render <project> --mode final`, then `mv nle <project>` with the same aspect.
The shot video carries the graphics. Individual 3D meshes and text are editable in the source project only.

## Scripts

`mv explain <empty-project> <config.json|config.yaml>` creates an editable storyboard. It accepts a list
under `scenes`, a project `title`, optional `lang`, `aspect`, `style`, four-color `palette` and `react`.
Each scene accepts the [motion fields](storyboard-schema.md#motion-sources), `seconds` (or `duration`),
`transition`, `display` and `tts`. Use `title` for the visual headline. `display` or `text` supplies
fallback copy. `tts` supplies the narration transcript for the shot intent and captions.
`mv make <project> <script>` runs the whole path to a checked preview, see [the guide](tech-night.md#from-a-description-to-a-video).
`music: true` (or a file) and `sfx: true` add [a soundtrack](tech-night.md#music-and-sound-effects).
`captions: true` at the top of the script burns the narration in as subtitles.
Add `--tts` to [synthesize local VieNeu speech](vieneu.md) and time the shots from the generated audio.
Without synthesis, missing durations are estimated at three words per second with a two-second minimum.
Check these estimates against the audio. Overrides `--format` and `--style` apply across the project.
Chart and flow styles require suitable data in every scene they replace.

```yaml
title: Model serving
aspect: "16:9"
react: none
scenes:
  - title: Where does a prompt go?
    seconds: 4
    style: system-flow
    items: [Client, Gateway, Inference worker]
    tts: The gateway sends the request to a worker.
  - title: A simplified network
    seconds: 5
    style: neural-3d
    items: [Input, Hidden, Output]
    tts: Learned weights transform inputs into a prediction.
```

For a soundtrack choose `--audio mix.wav`, `--audio-dir` or `--tts` during import. Otherwise the output
is silent. For music, supply a beat grid
with `--beats beats.json` or run `mv analyze <project>` on the imported soundtrack to detect beats.
Analysis replaces the imported grid. Without beats, the renderer uses a 120 BPM clock.
Use `react: none` for steady animation under spoken narration. Use `mv srt <project>` for the transcript,
or set `lyric_style: subtitle` and check its placement. Import defaults to `lyric_style: none`.

## Importing ytbclaude data

Pass files by path. Source files are read in place. Use a fresh output directory for every import.
Paths below are illustrative and relative to the chosen workspace.

| Input | Conversion |
| --- | --- |
| 2D long form `story.json` and sibling `timing.json` | Shot `s: [first,last]` covers inclusive zero-based sentences. A singleton selects one sentence. Narration time stays on the original audio clock. An untimed title becomes the next shot's kicker. Tags and icon labels guide the illustration. |
| Technical episode `timing.json` with `sentences` | Sentence boundaries, text and word starts become editable scenes and timed lyrics. Use `--style paper-story` for an illustrated version. |
| Science or psychology episode `script.json` | Match `scenes[].id` against `--timing` or sibling `timing.json` for seconds. Use `--audio-dir` to join local WAV paths from the timing file in script order. The files are decoded into mono 48 kHz audio, padded or trimmed to scene lengths. |
| Reel `film.json` | Reads title, duration and first format. Sibling `beats.json` supplies beat and section indexes. Sibling `lyrics.json` supplies line and word `t0/t1` timestamps. A film without sections becomes a single scene. |
| Rental `listing.json` | Section titles and narration become shots. Area scenes use a schematic city and POI labels. This is an illustrative location card. Use the original rental-video workflow for georeferenced tours and real listing photographs. |

```sh
mv explain projects/story 2d-long-form/videos/episode/story.json --audio voice.wav
mv explain projects/tech episode/timing.json --style swiss-grid
mv explain projects/science episode/script.json --timing src/episodes/example/timing.json --audio-dir public
mv explain projects/reel reel/film.json --audio mix.wav --format 9:16
mv explain projects/area "<episode>/listing.json"
```

Override companions with `--timing`, `--beats` or `--lyrics`. A lyric file has `lines` with `text`,
`start/end` or `t0/t1`, and optional `words` as triples or objects with `w,t0,t1`.
The adapters translate text, timings and selected visual hints. They do not reconstruct external casts,
rigs, camera code, sound effects, inserted pauses or custom JS. Edit the generated storyboard to combine
motion layers with local video, shader or Blender sources. Validate technical claims and numerical examples
before approval.

## Rendering and limits

Frames are sampled at the output rate, measured in the browser and streamed into FFmpeg. The renderer
checks its own text rectangles for overlap, minimum size and clipping on every frame. A failure gives a
timestamp. Shorten the text or split the scene. Graphics, final subtitles, face occlusion and platform UI
still need visual review, `mv proof`, `mv critique` and `mv qa` where applicable.
Only two browser jobs run concurrently. Each successful clip is cached in `build/<mode>/motion/`.
Use `--jobs 1` on constrained machines. For a local integration test, set `MV_TEST_MOTION=1` and run
`python -m unittest discover -s tests -p test_motion.py -v`.

## Attribution

The deterministic easing and spring helpers in [vendor/motion.js](../motion/vendor/motion.js) come from
[doorlessai/explainer-video, commit 47369c4](https://github.com/doorlessai/explainer-video/blob/47369c4ae24036b039a5edf14ee260b03a516355/core/runtime/motion.js).
Their [MIT license](../motion/vendor/LICENSE) is included. MV Maker supplies its own eleven scene designs,
layout checks, audio integration and data adapters. Selected upstream names map to related local styles.
Use the explicit `explainer:` prefix for the original library in `vendor/explainer-video`.
