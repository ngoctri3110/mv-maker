# Dossier interview edits

For a complete episode workflow, see [Podcast series](podcast-series.md).
The [offline example](../examples/dossier/demo.py) includes two runnable plans.

Use the normal project folder. The separate dossier.yaml timeline preserves the original interview audio across picture changes. Use only cleared sources, check edits in context and keep the storyboard and footage approval gates in SKILL.md. Document excerpts provide context, not proof of a prediction.

## Workflow

1. Put a video containing speech in the project, e.g. sources/talk.mp4. With the same clip as audio, `mv analyze <p> --audio <p>/sources/talk.mp4 --lyrics --language en` followed by `mv auto <p> --template dossier --clip <p>/sources/talk.mp4` can supply a starter dossier.yaml. Use --force only to replace a known starter storyboard. This never replaces an existing dossier.yaml. The starter selects a short, continuous hook with estimated group timing. Verify word boundaries, speaker attribution and intent before selecting more excerpts.
2. Alternatively author the timeline directly. Add cuts in playback order, and credit any editorial insert separately. Keep all media inside the project.
3. `mv dossier <p> --check` validates timeline and media references. `mv dossier <p> --sheet` renders a contact sheet. `mv dossier <p>` renders the proxy with audio. Check faces, highlights, numbers, translation, source dates, audio cuts and the last frame.
4. After approval use `mv dossier <p> --mode final`. Outputs are out/<slug>_final.mp4, .jpg and .srt, H.264/AAC, vertical 1080x1920 at 25 fps. Proxy and sheet width is 540. Use --force for an intentional rerender. --plan selects another YAML file. The normal mv render command uses storyboard.yaml and does not read this timeline.

## Editorial planning

This is optional for existing edits. Run `mv editorial <p> --init` once in an existing project
to create editorial.yaml. It refuses to replace a draft. Fill in the brief before choosing
effects. Set `editorial: editorial.yaml` at the top of dossier.yaml. Assign a `beat` to each
cut, in playback order. Start on real speech with `hook`, then introduce the viewer's
question with `open_loop`. Use `evidence` for cuts showing an indexed source and
`plot_twist` for a change of perspective. End on `payoff`. Each role is required and can
span several cuts. Record the claim behind every displayed document, including documents
outside evidence cuts. Use an explicit attribution for inserts drawn from other sources.

Example brief for a segment about a shorter queue:

```yaml
lang: en
core_message: A shorter queue may hide more follow-up work.
audience_pain: Customers lose time making repeat calls.
hook: Start on the interviewee's claim about faster service.
open_loop: Are callers actually getting answers sooner?
evidence:
  call_log: The log measures waiting time before pickup only.
plot_twist: The next call may be about the same unresolved issue.
payoff: Compare resolution time as well as pickup time.
reflection:
  - "If you had to call twice,"
  - "how long did you really wait?"
loop_ending: Return to the claim with the second call in mind.
seconds: 8
source_url: ""
source_start: 0
```

Use `lang: vi` for Vietnamese headings. `source_url` is an optional HTTPS source link.
`source_start` gives the offset in seconds of the local excerpt inside the original
interview, for the review report only. Each evidence key must be a document ID actually
shown. Checks validate references and timing, not factual truth. The editor verifies
claims and translations. `reflection` contains a premise and a question. Allow one to
three lines each, using explicit line breaks for long copy. The renderer appends a
separate silent card, reveals the question, holds it, and returns to the first frame.
`seconds` adds 5 to 20 seconds to the edit. `loop_ending` describes the editorial reason
for returning to the beginning. No playback setting on the viewer's device is changed.

Run `mv editorial <p>` to review the brief, citations and two timelines. Use
`--plan <path>` to choose another dossier.yaml. `mv dossier` also writes a Markdown
report beside the video, sheet and SRT when planning is enabled. A cut's optional
`fade` sets the audio fade length in seconds before its silent tail (default 0.016).

## Minimal plan

```yaml
slug: interview
video: sources/talk.mp4
cuts:
  - speaker: Host
    tag: INTERVIEW
    in: 1.2
    duration: 3.6
    focus: [0.36, 0.45]
    cues:
      - {at: 0, view: close, text: ["What changes", "tomorrow?"], beats: [0.42]}
      - {at: 1.6, view: punch, text: ["Who makes", "the call?"]}
```

Times are seconds. Each cut has a source `in`, a `duration`, a speaker label and cues in increasing local `at` order, starting at zero. Times round to frames. `tail` silences the last fraction of a cut to avoid a syllable from the next sentence. `silent: true` is an editorial insert, using only document or number cues. `tag` is a short header. `focus` is the center [x,y] in source fractions. A cue can override it. For split use the two horizontal centers [x1,x2].

- Each cue has `text: [lead, emphasis]`. Set `side` to left, right or center. Optional `color` is a hex emphasis color. Set `delay` in seconds or `beats` to one local onset per emphasized word. `hold: true` keeps a phrase visible across a picture cut. `note` adds a small source or context line.
- `view` supports close, punch, split, wide, behind, rack, paper, negative and number. `zoom` scales close framing. `back` sets large type for behind or wide. MediaPipe is optional for behind and rack. Without it, the renderer prints a warning and keeps the speaker. Use paper if the document is essential.
- `documents` maps IDs to {image, label, tags}. Use `doc: id` or `doc: auto` on paper, negative, rack or number. Number needs a quoted display `value` and accepts an optional integer `count` for a short count-up.
- `broll` maps IDs to {path, tags}. A close, wide or punch cue can use `broll: id` or `broll: auto`, with `from` in seconds. The interview audio continues. Both auto selectors match the longest case-insensitive phrase from the supplied tags against the subtitle. No network search or model inference occurs. Missing matches fail rather than guessing an unrelated source.
- `music` is an optional local bed, looped to fit. `music_db` adjusts gain. `duck` accepts [start,end] pairs in output time. `effect` is a local short sound file. A nonzero `hit` in dB on a cue triggers its first 0.68 s.

## Document excerpts

Use a local image (maximum 3600 pixels on either side) with a matching <stem>.source.json containing `url` (HTTPS), `quote` (verified source text), and `lines` (one [x,y,width,height] pixel rectangle per line of the quote). The renderer softens adjacent text and highlights these pixels. Verify the crop and attribution manually.

For saved public articles, `node motion/evidence.mjs <folder>` uses the existing motion Chromium runtime offline. Put the original UTF-8 article in <archive>.html and its metadata in <archive>.json with keys url and styles (a map from absolute stylesheet URLs to original CSS text). Provide excerpts.json in the same folder:

```json
{"snippet":{"archive":"article","quote":"Exact visible phrase","context":160,"width":1080}}
```

This exports snippet.png and snippet.source.json without overwriting originals. Quote matching requires a single visible text node. The offline layout uses saved HTML and CSS with scripts and remote assets disabled. Fonts or wrapping can differ from a live page. Use only pages you are authorized to use. Never reconstruct a missing quote or imply that a translation appeared in the original document.
