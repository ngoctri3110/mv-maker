# Technology explainers in the night-blue diagram style

Use `style: tech-night` when someone asks for a "how does it work" video about software, AI, the web or everyday apps:
dark blue ground, two to four labelled parts, light signals that travel as the narration names them, and an optional
mascot on the left. One YAML script becomes the whole video: voice, timing, pictures, captions.

## From a description to a video

1. Turn the request into one question a viewer would ask ("Why is the second visit faster?"). Give it 5 to 9 scenes of
   one or two short spoken sentences each, 45 to 90 seconds in total. For a long episode write chapters of that size.
2. Order: the question, how it works the normal way, what changes, the catch, what to do or remember. Show the change on
   the same diagram with the same parts, so the viewer compares two states instead of learning a new picture.
3. Copy [the example](../examples/explain/tech-night.yaml) next to the project and fill it in. Write `tts` first, then pick
   the kind that shows it, then hang each event on the words that name it.
4. `mv explain <project> <script.yaml> --check`, then the same command with `--tts` (see [vieneu.md](vieneu.md) for voices).
   For a channel episode use `mv episode explain <channel> [topic] <episode> <script.yaml> --tts`.
5. `mv review`, `mv render --mode proxy`, `mv proof --beats`. Get approval, then `mv render --mode final` and `mv srt`.

Verify facts and numbers against a primary source before writing the script. Label invented numbers as an example, on
screen or in the narration. Keep the script, mascot and renders in the workspace, never in this repository.

## Scene kinds

| `kind` | Use it for | Data |
| --- | --- | --- |
| `title` | The opening question, a chapter | `title`, up to 3 `items` |
| `flow` | A request, a payment, a message moving between parts | 2 to 4 `nodes`, `events` |
| `compare` | Old and new, two choices | 2 `nodes`, `events`, optional `sign` ("?", "→") |
| `steps` | What to do, in order | 2 to 5 `items` |
| `loop` | A cycle that repeats | 3 or 4 `items` |
| `timeline` | Moments in time | 2 to 4 `items` |
| `chat` | A conversation, a prompt and its answers | 1 to 4 `items`, sides alternate |
| `list` | Checks, rules, a log | 1 to 5 `items` |
| `bars` | Comparing supplied numbers | 2 to 5 `items` with `values` |
| `number` | One figure to remember | 1 or 2 `items`: the figure, what it means |

`cues` gives one landing per item. `events` belongs to flow and compare. Each event has `at` and one or more of:

- `send: [0, 1]` a signal from node 0 to node 1 (`time` = seconds of travel, default 0.9). It only runs on flow.
- `node: 1` with `tag` (and `tone`) changes the state written under that node and lights it up.
- `note` a short line above the diagram. An empty string clears it.

`at` and `cues` take seconds or `"@words"` exactly as spoken in that scene (`"@words#2"` for the second time). Words
survive a new recording, seconds do not. Without them the landings are spread evenly.

Nodes take `label`, `icon` or `image`, `tag`, `tone`, `color`. Icons: phone, laptop, server, database, cache, cloud, user,
robot, chat, mail, file, search, check, cross, lock, clock, gear, brain, money. `image` is a local picture beside the
script (a logo, a photo). Check the licence and credit it. Tones: gold (old, waiting), mint (new, good), ice (neutral),
red (wrong), white.

## Mascot and captions

- `host: <folder>` at the top of the script names a folder of pose pictures with a transparent ground, all the same size.
  `pose: point` picks the file whose name contains it, `pose: none` hides the character for a scene, and without `pose`
  the scenes take turns. Match the pose to the line: thinking for a question, pointing at a diagram, open hand to explain.
- `captions: true` burns the narration in at the bottom. Leave it out on YouTube and upload the SRT from `mv srt`.
- 16:9 puts the mascot in its own column. 9:16 stacks the nodes from top to bottom and puts it in the lower left corner.

## Quality checks

- One idea per scene, no more than four parts, labels of one to three words.
- The camera stays still. Things move only because the narration mentions them.
- A failed render names the time and the text that overlaps or leaves the safe area: shorten it or split the scene.
- Watch each scene once with the sound off. If the change is not visible in the picture, add an event.
