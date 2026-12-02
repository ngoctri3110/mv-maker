# Critique, energy matching and A/B variants

Three tools that make an edit better before and after it is posted. All measure the real render or the real footage.

## `mv critique` - a director watching the render
```
mv render <p> --mode proxy
mv critique <p>            # -> critique.md, critique.yaml, refs/critique.jpg (music energy vs picture activity)
mv critique <p> --fix      # safe fixes -> fixes.yaml, then mv render again and mv critique again
mv critique <p> --clear    # drop fixes.yaml (the storyboard renders exactly as written)
```
| issue | what it measures | fix |
|---|---|---|
| `energy` | per shot: picture activity (motion inside the shot, cut rate) ranked against the music level ranked over the song - a static shot on a loud part, a busy shot on a quiet part | auto: `beat_fx: [zoom]` on static-on-loud shots; else suggestions (moving clip, camera push, split the shot; calmer clip / slow motion) |
| `dead` | 2.5 s+ where the picture barely changes and no cut or new lyric line arrives | suggestions: another shot, a camera move, beat_fx, a lyric / caption beat |
| `hook` | first 3 s: no cut, calmer than the rest, no text by 1.5 s | suggestions; `mv variants` makes a cold-open version |
| `readable` | each lyric line, mid-line: the burned-in text (final frame vs the cached shot without text) - contrast of the glyph fill against what is behind it (counting an outline / shadow / box), and how busy that background is | auto: `fx: [bright:-0.12]` (light text) or `bright:0.1` (dark text) on that shot; or typo outline / shadow, `lyric_area` |
| `face` | lyrics covering a detected face (OpenCV, or MediaPipe from `mv doctor --install segment`; skipped and noted when neither is there) | move `lyric_area`, reframe (`focus`, camera), `behind: true` |
| `repeat` | two neighbouring shots, hard cut, that look nearly the same (reads as a jump cut) | change size / angle, another source, a transition |
| `colour` | a hard brightness / colour jump across a hard cut | auto: `color_match: 0.6` (when not set); or a grade, a flash / dissolve |

`fixes.yaml` is merged over the storyboard at render time - a shot's own values win, `fx` is appended, top-level keys
are defaults - so `storyboard.yaml` (and its comments) is never rewritten. The score (0-100) weighs each kind once
with diminishing repeats; use it to compare versions of the same edit, not different songs. Critique the proxy; the
measurements do not depend on resolution.

Limits: activity is optical flow + frame difference, so a slow but meaningful shot (a held close-up on the key line) can
read as "dead" - that is a deliberate choice, keep it and say why. Readability needs the cached shot files of the same
mode (render first).

## `mv match --energy` - footage by meaning and by energy
`mv match` ranks scenes by `look_for` (SigLIP). With the song's audio it also measures how much each library scene
moves (optical flow over ~1.2 s in its middle, cached in `build/match/motion.json`) and adds `energy * (fit - 0.5)` to
the score, where fit = 1 - |rank of the shot's music level - rank of the scene's motion|: loud shots get moving
scenes, quiet shots calm ones. Default weight 0.03 (a tie-breaker that can swap close matches, not override meaning);
`--energy 0` = meaning only, 0.06+ = energy matters more. Stills count as calm-to-medium (a camera move animates them).
Candidates in matches.yaml carry `motion` and `fit`.

## `mv variants` - A/B versions to post
```
mv variants <p> [--mode final] [--lengths 15,30,full] [--openings asis,cold] [--loop]
```
Cut from the rendered master (no re-render, seconds per version) into `out/variants/`:
- **lengths**: windows that start at the first chorus (or the loudest part), snapped to bar lines, plus `full`;
- **openings**: `asis`, or `cold` - the song's loudest 2 bars inside a chorus / drop (never the version's own opening,
  never across a fade, shortened to fit), then a white flash into the version;
- **--loop**: the last 0.35 s crossfade into the first frame and the audio fades, so a replay is seamless.
Each version gets a cover (the most scroll-stopping frame) and `variants.md` says what each one tests. Compare two
that differ in ONE thing, posted to the same audience at the same hour on different days; judge by the share still
watching at 3 s and the completion rate, and carry the winner's choice into the next video.
