# Editing presets

Run `mv presets` to list built-ins. Use a separate project for each edit. Start with
`mv new <p>` on an unused path. The examples use `--force` only to replace the untouched
starter storyboard. Omit it when keeping previous work. The commands assume the same working
directory throughout. Use your own or cleared media. Keep the reference separate.

## Speech

For non-contiguous interview cuts, source documents, foreground masks, animated
numbers and timed word emphasis see [Dossier](dossier.md). The simple auto hook
also writes a starter dossier.yaml for an in-project clip with its own audio.

Analyze the exact audio used in the edit. For an interview with embedded audio:

```sh
mv analyze talk --audio interview.mp4 --lyrics --language en
mv auto talk --template triangle --clip interview.mp4 --force
mv review talk
mv render talk --mode proxy
```

Choose one template per edit. Existing timed `lyrics.yaml` takes precedence. Otherwise
the four speech templates convert Whisper segments from `analysis.json` into a generated
`speech-<hash>.yaml` beside the storyboard. Keep this file with the project.

| Template | Input | Automatic edit |
|---|---|---|
| dossier | `--clip interview.mp4` | Rank lines using punctuation, numbers, English/Vietnamese cue words and length. Start on the strongest line and include nearby sentences up to 20 s. Verify meaning and endpoints. |
| triangle | `--clip interview.mp4` | Alternate slide directions, camera pulls and word entrances around a central speaker. Check placement manually. |
| blockbuster | `--audio voice.wav` | Use each line as a search query with cinema bars and grading. Replace abstract queries with concrete visual descriptions. Run `mv ingest <p> <folder>` and `mv match <p>` on local footage. |
| heatmap | `--audio voice.wav` | Cycle generated gradients, particles and color blocks under kinetic type. No footage required. |

## Music and footage

```sh
mv analyze sport --audio track.wav
mv auto sport --template fight-edits --audio track.wav --clip training.mp4 --force
mv auto trip --template mosaic --audio travel.wav --clip trip.mp4 --format 16:9 --force
```

Fight Edits cuts every two detected beats, with zoom and shake pulses. Every fourth shot
and the last hold an interior beat for up to 0.45 s. With no beats it uses one-second cuts.
Adjust the layer's `freeze: [at, duration]` to the actual hit. This does not detect punches
or synthesize new viewpoints. Mosaic uncovers moving footage tile by tile.
For multiple sources omit `--clip`, describe the desired footage and use the matching workflow.
With one clip the in-points follow the timeline. Use a clip long enough to cover the edit.

## Save and reuse a style

```sh
mv learn-style example.mp4 second.mp4 -o styles/travel.yaml
mv analyze next --audio new.wav
mv auto next --plan styles/travel.yaml --audio new.wav --clip new.mp4 --force
mv review next
mv render next --mode proxy
```

One or more local videos are accepted. The analyzer samples up to the first 120 seconds
of each. It saves a normal editable plan with a neutral base, aspect ratio, median shot
length and nearest grade. Depending on evidence it also sets a transition, bars, typography,
beat effects, velocity and cut lead. Beat spacing adapts to target tempo if most references
have at least 60% of cuts on beat. Otherwise timing uses seconds. Single-clip edits alternate
framing to make cuts visible. Supply timed lyrics for text. Use `--format` to override aspect.
The file contains no reference paths, footage or audio. Give each preset a distinct filename.
Use `--force` only to replace an existing output intentionally.

These measurements approximate a style. They cannot infer arbitrary animation, exact fonts
or narrative decisions. Compare the proxy to the sample, adjust the plan, then obtain
storyboard and footage approvals as described in SKILL.md.
