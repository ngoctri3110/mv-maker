# Story craft for narrated scenes

For explainers, illustrated stories and 3D scenes with narration. Music videos keep the cutting grammar in
[genres.md](genres.md). The numbers are starting points. Judge the rendered frames.

## Why a 3D story shot looks finished

- **Three depths.** A blurred framing layer near the lens, the subject, and a hazed backdrop.
- **Light with a job.** A pool of light on the subject and darker edges. At night or indoors add two or more warm
  lamps. Tint shadows blue or plum instead of grey.
- **No large flat surface.** Give planks, stone and ground some variation, wear and dark joints.
- **Something always moves.** Dust, water, a lamp flicker, a breathing character. Move details, not the layout.
- **One object carries the story.** Build it with the most care and give it the clearest angle.

Set these up in the first test frame. Adding them at the end rarely rescues a flat scene.

## One set that grows

Use this for "how X works" and "how X came to be". One object gains a part with every idea, so the change holds
attention without a new set per sentence.

1. Hook: the simplest version and what is wrong with it.
2. Three to six rungs: "But [visible problem]. So [concrete fix]." Avoid "and then".
3. Payoff: the finished object with every part visible. Return to the hook.

`style: story-diorama` renders this shape. Each of up to six `items` lands as one tier of a lighthouse and the lamp
lights after the last one. It is a metaphor for steps that rest on each other. Use system-flow for branching
processes and footage or an Explainer template when the real object matters.

```yaml
- style: story-diorama
  title: How an answer is built
  items: [Question, Tokens, Context, Answer]
  cues: [0.6, 2.1, 3.8, 5.4]   # seconds into the scene when each tier touches down
  seconds: 7
```

Keep items to one or two words. At 9:16 long labels reach under the platform buttons on the right.
Without `cues` the landings are spread evenly. With narration, take each time from the word that names the item.
Set cues after `mv tts`, which changes scene lengths. A cue past the end of the scene stops the render.

## Characters

`style: story-cast` puts one or two characters in a lit room or lab. The mouth follows the recorded narration, and
idle breathing, blinks and glances run by themselves. Start from
[dialogue.yaml](../examples/explain/dialogue.yaml).

```yaml
style: story-cast
cast:                      # shared by every scene of the script
  - {name: Linh, look: linh, voice: Ngọc Linh}
  - {name: Robot, look: robot, voice: Minh Đức}
scenes:
  - speaker: Linh
    tts: Sao cậu bịa ra một cuốn sách không hề có thật?
    acting:
      - {at: 0, mood: angry}
      - {at: "@không hề", mood: shocked, do: shrug}
      - {at: "@bịa ra", who: Robot, mood: worried, do: startle}
```

| Field | Values |
|---|---|
| `look` (cast) | linh, minh, bac-si, ky-su, ba, robot |
| `mood` | neutral, happy, laugh, sad, angry, shocked, worried, thinking, smug, determined |
| `do` | idle, explain, point, think, shrug, cheer, wave, facepalm, stop, crossed, nod, shake, lean, startle |
| `look` (acting) | camera, other, board, up, down, away |

- One scene is one speaker's line. Two people alternate over scenes, and `framing: auto` cuts to whoever speaks.
- `"@words"` lands the change on those words and survives a new recording. Without word times in lyrics.yaml the
  position is estimated from the sound and the punctuation, usually within 0.2 s. A phrase that is not spoken stops
  the render.
- Give each line one or two changes on the words that carry the feeling. More reads as twitching.
- Let the listener react too (`who:`). By default the listener watches the speaker and nods once.
- `items` puts up to six short lines on a board behind them. Use `framing: two` or `auto` so it stays in view.
- `title` is optional here. Leave it out while people talk.
- With music, keep a voice stem in `audio/stems/vocals.wav` so the mouth ignores the music.

## Timing and camera

- The picture lands on its word or up to 0.1 s before it. Earlier gives the point away.
- Big actions: short wind-up, fast move (about 0.15-0.2 s), overshoot or squash, settle within 0.4 s. Then hold.
- Characters look toward the event before it happens and react just after it.
- Holds creep slowly. Reframes ease in and out over 0.6-1.3 s. Use a cut for a much larger change of size.
- Shake only on impact, for about 0.25 s.
- For short vertical videos set `fade_in: false` on the first shot. By default it opens from black for 0.4 s.
- Neighbouring shots differ in at least two of size, angle and height.

## Checks before the final

1. `mv proof <p> --beats` saves one phone-size frame per phrase, 0.2 s after it starts, in `refs/beats.jpg`.
   A `~` marks an estimated time (the line has no word timings), so check those against the audio.
2. Read the sheet as if the sound were off. For each phrase: does the picture show it, is it too early, is the
   subject whole and clear of text and platform buttons?
3. View a strip across the whole shot too. Two good stills can hide a bad move between them.
4. Write each fix as WHERE (shot and time), PROBLEM (what is measured or seen), CHANGE (one thing) and KEEP (what must
   stay). Fix the three worst, render that shot, check again.

Verify every fact, number and name in the script against a source before recording the voice.

## Credit

These notes summarise ideas from [shorts-studio-skills](https://github.com/fahniazz/shorts-studio-skills) (MIT),
adapted for MV Maker. The scenes, characters, renderer and wording here are original. No code or assets were copied.
