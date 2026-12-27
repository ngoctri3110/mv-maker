# Technology explainers in the night-blue diagram style

Use `style: tech-night` when someone asks for a "how does it work" video about software, AI, the web or everyday apps:
dark blue ground, two to four labelled parts, light signals that travel as the narration names them, and an optional
mascot on the left. One YAML script becomes the whole video: voice, timing, pictures, captions.

## From a description to a video

1. Turn the request into one question a viewer would ask ("Why is the second visit faster?"). Give it 5 to 9 scenes of
   one or two short spoken sentences each, 45 to 90 seconds in total. For a long episode write chapters of that size.
2. Order: the question, how it works the normal way, what changes, the catch, what to do or remember. Show the change on
   the same diagram with the same parts, so the viewer compares two states instead of learning a new picture.
3. Copy an example next to the project and fill it in: [one growing diagram](../examples/explain/tech-board.yaml) for
   anything with parts that work together (the default choice), or [separate scenes](../examples/explain/tech-night.yaml). Write `tts` first, then pick
   the kind that shows it, then hang each event on the words that name it.
4. Show the script and get it approved. Then `mv make <project> <script.yaml>`, or for a channel
   `mv episode make <channel> [topic] <episode> <script.yaml>`. It checks the script, records the voice (see
   [vieneu.md](vieneu.md)), renders a preview, writes captions and measures the sound. Fix every problem it lists and run it
   again. Unchanged sentences keep their recording.
5. Look at `refs/beats.jpg` (one frame per phrase), fix what does not match, and show the preview. After approval run the same
   command with `--final`. It refuses a script that changed since the preview.

Verify facts and numbers against a primary source before writing the script. Label invented numbers as an example, on
screen or in the narration. Keep the script, mascot and renders in the workspace, never in this repository.

## Channel defaults

`channel.yaml` in the channel folder holds what every episode shares: `voice`, `lang`, `aspect`, `style`, `captions`, `music`,
`music_volume`, `sfx`, `bpm`, `host`, `palette`, `react`, `tts_gap`. Paths are relative to that file. A script contains only its
title and scenes, and overrides a default by giving its own. Read CHANNEL.md too: it has the tone and rules no field can hold.
When the user corrects something that applies to all episodes, change it there, not in one script.

The check before recording reads the script with estimated timing. It finds cue words that are not spoken, text that does not
fit, missing pictures and more than 7 seconds without anything new on screen. A few overlaps can still depend on the real
recording, and then the render names the scene and the text.

## Scene kinds

| `kind` | Use it for | Data |
| --- | --- | --- |
| `title` | The opening question, a chapter | `title`, up to 3 `items` |
| `flow` | A request, a payment, a message moving between parts | 2 to 4 `nodes`, `events` |
| `board` | A system that grows and changes over several scenes | `nodes`, `links`, `events`, optional `code`, `meters` |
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
robot, chat, mail, file, search, check, cross, lock, clock, gear, brain, money, crowd, queue, balancer, globe, key, shield. `image` is a local picture beside the
script (a logo, a photo). Check the licence and credit it. Tones: gold (old, waiting), mint (new, good), ice (neutral),
red (wrong), white.

## The growing board

Most of an explanation should be one board that the viewer gets to know, not a new picture per sentence. Start with two or
three parts, then add, break and repair them. The parts move apart by themselves when new ones join.

- `nodes`: up to 9 of `{id, at: [column, row], icon or image, label}`, optional `tag`, `tone`, `color`, `state`
  (normal, busy, broken, ok) and `hidden: true` for a part that joins later. `at` gives the order on a grid. Gaps close up.
- `links`: pairs of ids. `code`: `{title, lines}` with up to 9 short lines. `meters`: up to 3 of `{label, value 0..1, text}`.
- `continue: true` starts the next scene from the state the board ended in. List only what changes: a node with a known id
  is updated, `links` are added, `unlink` removes pairs, `code` and `meters` stay unless given again.

Board events use node ids. Each has `at` and one or more of:

| Event | Effect |
| --- | --- |
| `send: [a, b, c]` | one signal along the path, `time` seconds per hop, `repeat` for a burst |
| `traffic: [a, b]` | a steady stream until the same path comes with `stop: true` |
| `show: [a]` | hidden parts join |
| `node: a` with `state`, `tag`, `tone` | the part breaks, gets busy, recovers, changes its label line |
| `focus: a` | the rest dims, `focus: ""` returns to the whole board |
| `line: 2` | lights a code line, 0 clears it |
| `meter: 0` with `value`, `text`, `tone` | moves a gauge |
| `note: text` | a short line above the board |

Change one thing at a time and let the narration name it. Put a code line and its signal on the same words.

## Music and sound effects

At the top of the script: `music: true` composes a bed that follows the scenes, `sfx: true` adds a sound to every movement.
Both are synthesised, so there is nothing to license. `music: track.mp3` uses a file of the user's own instead (check the
licence), `music_volume: -4` changes the level in dB and `bpm` the speed. The music ducks under the voice.

- `mood` per scene: curious (explaining), tension (a question, trouble), light (a calm pause), feed (busy, crowded), sad
  (the bad outcome), uplift (the solution, the ending), none. Without it the place in the story decides. One bed that never
  changes is the most common complaint, so give neighbouring parts of the story different moods.
- `reveal: "@words"` drops the music 1.5 seconds before the words and lands a hit on them. Once or twice per video.
- The mix is made while rendering from the resolved cues, so it stays in sync after a new recording. Listen to the proxy.

## Mascot and captions

- `host: <folder>` at the top of the script names a folder of pose pictures with a transparent ground, all the same size.
  The character is a guest. It appears only in scenes with a `pose`, the part of a file name: `pose: point`. Use it where a
  person would react, such as the opening question, a surprise or the closing line, in about one scene out of four. Some
  topics need no character at all. Diagrams explain better with the whole frame.
- `captions: true` burns the narration in at the bottom. Leave it out on YouTube and upload the SRT from `mv srt`.
- 16:9 gives the mascot a column on title and number scenes and a small corner beside a diagram. 9:16 stacks the nodes from top to bottom and puts it in the lower left corner.

## Quality checks

- One idea per scene, no more than four parts, labels of one to three words.
- The camera stays still. Things move only because the narration mentions them.
- A failed render names the time and the text that overlaps or leaves the safe area: shorten it or split the scene.
- Watch each scene once with the sound off. If the change is not visible in the picture, add an event.
