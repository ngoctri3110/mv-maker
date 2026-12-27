# Explainer Video library

MV Maker includes all 132 original animation programs from
[doorlessai/explainer-video](https://github.com/doorlessai/explainer-video/tree/47369c4ae24036b039a5edf14ee260b03a516355).
These are additional to the eleven local styles. Use the full checkout including
`vendor/explainer-video`. The integration uses the same local Node, Chromium, Three.js and FFmpeg
setup as [motion scenes](motion.md). No external server or API is needed for the animations.

## Short path for one video

Start with a named ID or `mv styles recommend "<topic>" --provider explainer`.
Keep the `explainer:` prefix. Some bare names are legacy aliases for different local
designs. Check the corresponding `styles/<id>/STYLE.md` under the vendor folder.
A gallery is optional. Reuse existing previews when format and source match.
Use `mv workspace show` to locate the preview directory. The examples below use explicit
demo paths. For user work substitute the path returned by `mv workspace path <slug>`.

Run `mv explain "<project>" "<config>" --check` before creating the project. For a channel,
use `mv episode explain <channel> [topic] <episode> "<config>" --check` instead. This
resolves styles and validates the script without synthesizing audio or running a browser.
Check the original/adapt mode and source ranges. Repeat with the same options without
`--check` to create the project. Inspect the actual proxy with the user's text and framing.
An original template preview alone cannot validate an adapted scene.

## Find a template

Run from the repository root. Substitute `skills/mv-maker/mv` or `skills\mv-maker\mv.cmd` for `mv`.

```sh
npm ci --prefix skills/mv-maker/motion --ignore-scripts
mv styles list --provider explainer
mv styles list --collection ai-dev
mv styles gallery --provider explainer
mv styles gallery --collection science
mv styles inspect explainer:llm-transformer-3d
mv styles preview explainer:llm-transformer-3d --format 9:16 --duration 6
mv styles recommend "neural network attention" --provider explainer
```

Open `<workspace>/previews/explainer/gallery-all.html` in Chrome or Edge. Search by ID or subject, filter by
collection, click a poster to play the original scene and use the player's timeline, aspect switch
and safe-zone guide. Only the open preview runs. Copy a command for a silent MP4 at 24 fps.
Preview uses the template's duration unless `--duration` retimes it. Use `--out` for a different
file and `--force` to replace it. Gallery generation renders both orientations locally and can
take several minutes. The resulting standalone HTML includes the runtime and license notices.

| Collection | Slug | Count |
| --- | --- | ---: |
| Product & Launches | product | 10 |
| Viral Shorts & Hooks | shorts | 11 |
| AI & Dev Workflows | ai-dev | 18 |
| Investigations & Crime | investigations | 14 |
| Business & Global Maps | business | 31 |
| 3D Worlds & Science | science | 33 |
| Mindset & Book Essays | mindset | 9 |
| Cinema & Visual Craft | cinema | 6 |

## Build a project

```sh
mv explain projects/model skills/mv-maker/examples/explain/transformer.yaml
mv review projects/model
mv render projects/model --mode proxy --format 16:9
mv render projects/model --mode proxy --format 9:16
```

The [example](../examples/explain/transformer.yaml) combines two automatically chosen templates,
explicit chapter windows, an editable four-outcome model and a local closing card. Use
`--style explainer:<id>` to force a template across a compatible script. For a new script in
Vietnamese, `mv explain projects/lesson script.json --style explainer:auto --collection ai-dev --tts`
uses [VieNeu](vieneu.md) and fits each scene to its recording. Use `--audio` or `--audio-dir` instead
for recorded voice. Existing ytbclaude data adapters work the same way. Keep the review and approval
workflow for final delivery.

Automatic selection reads `title`, narration, `detail` and optional per-scene `topic`. It uses a
local keyword ranking over the English catalog and selected English/Vietnamese topic hints. Set
`collection` globally or per scene to constrain the results. A scene's explicit style overrides
the script's default. CLI style overrides take precedence. The generated storyboard stores concrete
IDs so renders are reproducible. Review the selection, especially for fact-sensitive visuals.
Use a short `title` and a longer `tts` sentence for speech.

## Two ways to edit original scenes

- **Adapt** is the default for custom script scenes. It retains the template's artwork and timing,
  suppresses native Canvas text, then draws your own title, detail, kicker and optional values in a
  separate, measured text area. It supports beat/bass reaction and word/line timing. Items and
  values drive the additional bars. They do not rewrite an existing scientific model or geographic data.
- **Original** retains template labels and layout. Use `mode: original` for a clean template render.
  `replace` maps exact Canvas strings, including punctuation, to new strings. Use `styles inspect`
  to sample the stage's registered labels at 16 times. These samples may miss short or off-screen
  text. A replacement is applied at text measurement and drawing time. Text baked into artwork,
  meshes or paths is unaffected. Preserve the meaning of charts and the attribution of third-party assets.

Both modes accept a time window in original seconds, camera zoom/pan, palette overrides and
`react: beat|bass|none`. Palette entries replace literal hex colors in source order. They cannot
retint textures or arbitrary shader calculations. Zoom/pan are applied to the rendered composition.
A full source program can be long for a short spoken sentence. Set `source_range` to show only
the relevant part. A 16:9 or 9:16 source fits the corresponding shot. Other slots use a center crop.

```yaml
scenes:
  - style: explainer:kinetic-stomp-drums
    mode: original
    seconds: 3
    source_range: [0, 3]
    replace: {"STOP": "START", "SCROLLING.": "BUILDING."}
  - style: explainer:system-arch-iso
    title: Follow one request
    detail: The server checks the cache.
    camera: {zoom: [1, 1.12], pan: [0.2, 0]}
    seconds: 4
  - style: explainer:cli-terminal-launch
    seconds: 6
    payload: {name: "Demo", owner: "studio", language: "Python", stars: 0, tagline: "A local experiment"}
```

Three launch templates accept a built-in repository `payload`. The Transformer template accepts
`prediction` for actual 3D bar heights, probabilities, token labels and the winning outcome.
These controls imply original mode. See the [schema](storyboard-schema.md#motion-sources).
The original scripts may illustrate fictional figures, events or examples. Verify every claim
and inspect the final frames. Keep the project's `out/credits.txt` with exports where attribution
is required. Original soundtracks, Foley, external TTS services and upstream project scripts are
not imported. The soundtrack is managed by MV Maker.

## Maintenance

The catalog is pinned. `tools/sync_explainer.py` imports only the matching Git blobs from a local,
reviewed checkout. Update its revision after reviewing upstream changes, run
`python tools/sync_explainer.py <checkout>`, inspect removed/changed files and retest. Do not
mix the vendor tree with user-provided JavaScript. The renderer checks SHA-256 before serving a
vendored source to the browser and restricts requests to local modules. Metadata is available at
`vendor/explainer-video/styles/<id>/style.json` and each style's `STYLE.md` documents its composition.
The vendor [license](../../../vendor/explainer-video/LICENSE) and asset credits are included.

```sh
python tools/check_explainer.py projects/check-original
python tools/check_explainer.py projects/check-adapt --adapt
```

Each sweep encodes and decodes 264 short MP4s, four samples per template and orientation, checking
dimensions, contrast and motion. These are smoke tests. Review full-length exports separately.
Use a fresh folder per run or `--resume` for the same mode and revision.
