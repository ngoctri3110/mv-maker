# Local VieNeu narration

VieNeu is optional. Ordinary renders use the saved narration WAV and do not import a speech model.
The adapter follows the ytbclaude episode workflow with a separate interpreter, one model load per
synthesis batch, preset voices, per-scene files and a timing manifest. It uses VieNeu v3 Turbo.
Tested with VieNeu 3.8.4 on Python 3.12. The model and its weights are not distributed here.

## Connect an existing installation

Point the launcher at the Python executable in your **existing** VieNeu environment. Run the following
from the MV Maker repository root in PowerShell, adjusting the sibling folder as needed.

```powershell
$tts = Resolve-Path ..\ytbclaude\hai-nhan-vat\tts-venv\Scripts\python.exe
.\skills\mv-maker\mv.cmd voices --tts-python "$tts" --remember
```

On macOS/Linux the interpreter typically ends in `tts-venv/bin/python`. The normal MV Maker launcher
still uses its regular Python. The speech worker chooses `--tts-python`, then `VIENEU_PY`, then the saved
`vieneu_python` setting in the skill's ignored `runtime.json`, then the current Python. The setting is
stored only after the preset list loads successfully. No project file can select an executable.
Run `mv voices` for the exact preset names. Without an existing installation, provision a separate
environment with `vieneu==3.8.4` and point to that Python. Initial model loading may fetch weights.
To require cached weights, set `HF_HUB_OFFLINE=1`. No microphone or reference recording is needed.

## Generate a narrated project

Prepare a UTF-8 script with a short display title and a complete sentence to read per scene.
Use the preset names from your local installation. This example uses placeholders for the copy.
The default preset is Hải Đăng. A scene's `voice` overrides the project voice. The CLI option
`--voice` overrides both and removes per-shot overrides from the resulting storyboard.

```yaml
title: First lesson
lang: vi
react: none
tts_gap: 0.30
scenes:
  - id: hook
    style: paper-story
    title: "<short heading>"
    tts: "<first sentence to speak>"
  - id: flow
    style: system-flow
    title: "<second heading>"
    items: [Client, API, Model]
    voice: "Ngọc Huyền"
    tts: "<second sentence to speak>"
```

```sh
mv explain projects/lesson script.yaml --tts
mv review projects/lesson
mv render projects/lesson --mode proxy
mv srt projects/lesson
```

For a plain text script use `mv explain projects/lesson script.txt --tts --style swiss-grid`.
Each nonempty line becomes a shot. Lines starting with a hash are skipped. Keep paragraphs short enough
to fit on screen, or use JSON/YAML to separate narration and visible copy. For an existing episode,
`mv explain projects/lesson episode/script.json --tts` keeps scene IDs in the timing manifest.
Text comes from `tts`, then imported intent, display/text or title. Use the [motion guide](motion.md)
for rendering setup. The normal storyboard and footage approvals apply.

## Editing and timing

- Edit the shot's `tts` field in `storyboard.yaml`, then run `mv tts projects/lesson`. Change a single
  shot's `voice` there or switch all speakers with `mv tts projects/lesson --voice "Ngọc Huyền"`.
  Use `--gap 0.45` to set the minimum pause after each shot, including the last one. The allowed
  range is 0 to 10 seconds. Boundaries round up to a time shared by proxy and final frame rates.
- Generated speech determines the scene length. A supplied estimate is replaced. Check transitions,
  custom overlays and timed effects again, since their own explicit timestamps do not move automatically.
  The render defaults to a loudness target of -14 LUFS. Set `loudness: null` on the storyboard to opt out.
- Each shot must have text. Use a fresh project for music reels, existing songs, external lyric or beat
  grids and shifted timelines. For fixed timings and pre-recorded speech use `--audio` or
  `--timing ... --audio-dir ...` instead. Custom voice cloning and background music mixing are outside
  this command.
- Cached clips live in `audio/vieneu/parts/`. The key includes the worker, interpreter, preset and text.
  Use `mv tts projects/lesson --force` after changing the model or replacing weights in the same environment.
  No new synthesis is needed for pause-only edits. Rerenders reuse the current mixed file.
- The storyboard points to a generated folder under `audio/vieneu/` containing mono 48 kHz
  `narration.wav`, scene-level `lyrics.yaml` and `timing.json`. Captions end before the pause.
  There is no estimated word-by-word alignment. Enable `lyric_style: subtitle` for burned-in captions.
  `mv srt` works with captions hidden. For episode reimport, pass the timing file to `--timing`
  and the project directory to `--audio-dir` alongside the original script with unique scene IDs.
- `mv tts` writes an updated YAML file only after successful synthesis. Its previous bytes, including
  comments, are saved in `build/narration-backups/`. YAML formatting may change. Rerun review and render
  before exporting an NLE project. The audio track references the narration WAV.
