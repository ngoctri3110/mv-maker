# Live footage and lessons from real MVs

Open this when an MV uses stage / live / fancam clips of *other* songs (a fan edit, a tribute, a rap verse cut to
someone's concerts), and before the final when you want the checklist of mistakes viewers actually noticed.

## 1. Live clips that "sing the line"

A live clip of another song never lip-syncs by itself. It reads as "he raps this line" when:

1. the shot **opens where he starts a phrase** in his own live vocal,
2. the **syllable rhythm** of that moment matches the song's line,
3. it plays at the **speed** that keeps that rhythm from drifting inside the line (0.85-1.2x),
4. the **picture shows him rapping** - mic at the mouth, on camera, not posing / pointing / talking / behind dancers.

Audio alone cannot decide 4: shows run playback tracks and crowds sing along, so the vocal stem "sings" while he
points at the sky. The picture decides.

```
mv fetch <p>                                   # keeps the audio track now (needed below; render drops it)
mv stems <p>                                   # song vocal stem -> audio/stems/vocals.wav
mv sheet <p> <id> --start 80 --end 150 --every 0.5 --crop 0.6   # see where he raps, poses, talks (x10 timecodes)
mv phrases <p> <id> --start 80 --end 150       # his phrase starts (original time)
mv lipmatch <p> --from 1:22 --to 1:46 --sources oppohd,hucpod --ranges oppohd:81-142,hucpod:85-95
```

`lipmatch` writes `lipmatch.yaml` and `refs/lipmatch_lineNN.jpg` (one row per candidate, 4 frames across the line,
ranked by rhythm + a SigLIP picture score "rapping into the mic" vs crowd / pointing / talking / empty stage).
**Open every sheet** and take the best row whose 4 frames all show him rapping. Then per line:

```yaml
- {start: <beat at line start>, end: <beat after the last word>, layers: [{src: oppohd, in: <t - (line start - shot start) * speed>, speed: <speed>}]}
```

- Give `--ranges` the spans you saw him rap in on the sheet; it is cheaper than ranking crowd shots.
- A wide shot (podium, pyro) hides the lips: use it between lip-matched lines, held longer, with `velocity` -
  but start it on his phrase (`mv phrases`), never in the breath before the verse.
- Line-end "punch" shots (pyro, beams) only in a real gap after the last word (>= 0.35 s); otherwise cut straight
  into the next line with `flash:0.12` - a cutaway over the last word reads as off-sync.
- Two uploads of one show: `mv offset <p> old new` → `new = old + X`, so every chosen moment survives the swap to the
  sharper upload.

## 2. Lyric timing for an own / unreleased song

- No LRCLIB entry → `mv stems` → `mv align --ctc` (forced alignment of the known text over the whole song; Whisper
  word times on sung vocals were 0.1-1 s off and put a chorus line on the wrong repeat).
- Words the acoustic model does not know (an English hook in a Vietnamese song) come out weak; repeats of a confident
  line are moved to its spacing automatically. Check the weak lines it lists by ear.
- Viewers judge sync against the voice: show a line with it or at most ~0.05 s early (`lyric_lead`).

## 3. Checklist - what the viewer noticed on the first full MV

Picture
- **Logos / watermarks** on every TV and event upload: crop them with a static `camera: {from, to}` per source (fit_blur
  ignores the crop - use a full layout there). Giant LED brand text on the stage cannot be cropped: pick other shots.
- **Old / soft sources** look worse next to 4K: `mv fetch --max-height 2160` (fetch now really gets 4K), keep archive
  footage short and graded "past"; `upscale: true` only for stills and very short clips (slow).
- **Strangers on screen**: MVs cut fast - a 3 s hold on one in-point can land on dancers, models or the title card.
  Check every hold longer than ~1.5 s at 4 points (`mv sheet --every 0.5`) before using it.
- **Crowd shots without the artist** read as an empty stage; prefer him on stage with the lightsticks in front.
- **Repeats**: `mv review` now warns when one moment of a source appears twice.
- **Dark stretches**: QA flags black > 0.4 s; fast-forward a dark part of a source with `ramp` instead of holding it.

Cutting
- Choruses on the beat grid (a cut every 2 beats, forced cuts at line starts) feel tight; the last chorus by the bar
  (4 beats) feels bigger without becoming confetti. `mv review` warns on slivers < 0.3 s.
- No more than a few repeated `flash` / `glitch` per section: a flash on every cut stops meaning anything.
- Intro: open the frame (`fx: [open:1.8]`), let the image breathe 2-3 s, then the line (`anim: flicker`), then one
  smooth move into the first cut on the downbeat. A long dark glide loses the viewer.

Lyrics on screen
- Hybrid works: only the key lines on picture (`lyric_style: none` hides the rest), full `.srt` for the platform.
- Never wrap a short line ("VƯƠN / XA"): the subtitle style now scales a long line down instead.
- A meaningless line on screen (a count-in) is better hidden than shown.

Tooling pitfalls (fixed or pinned)
- yt-dlp + avc1 filter capped 4K at 1080p; fetch dropped the audio track. Both fixed in `mv fetch`.
- transformers 5 breaks SigLIP; PyAV 16+ breaks faster-whisper - pinned by `mv doctor --install`.
- yt-dlp `--download-sections` can cut a section short: check the fetched duration, fetch the whole video if needed.
