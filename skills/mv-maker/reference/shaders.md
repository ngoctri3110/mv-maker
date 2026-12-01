# GPU shader backgrounds

Procedural, 3D-looking backgrounds rendered on the GPU (ModernGL, OpenGL 3.3) that **move with the song**: every
frame gets the beat pulse, a tempo-locked beat clock, smoothed bass / mid / high energy and a 24-band spectrum from the
project's audio + `analysis.json`. No footage, no downloads. They work like any `gen:` source - as a full background, a
split-screen slot, or a `blend: screen` overlay on footage.

```yaml
sources:
  bg: {gen: "tunnel:$1,$2,$a"}                      # colours: base, main, accent ($1-$3 palette, $a accent, #hex)
  drop: {gen: "warp", shader: {react: 1.4, speed: 1.2}}
  mine: {gen: "glsl:#05050a,$2,$a", shader: {file: shaders/flower.frag}}
shader_quality: high        # top level: finals with 2x supersampling
```

Needs `moderngl` (in requirements; `mv doctor` shows the GPU it uses, `mv doctor --install shader` if missing).
With no ModernGL or no OpenGL context (headless server without EGL), each shader falls back to a similar FFmpeg
background with a warning - the render never fails because of it. Proxy renders always use draft quality.
Run `mv analyze` first: without beats the shaders run on a steady 120 bpm clock.

## Built-in shaders
| kind | look | fits | cost |
|---|---|---|---|
| `tunnel` | neon tunnel flying forward, speed surges with the music, rings flash on beats | EDM, synth-pop, drive | light |
| `warp` | hyperspace star streaks, stretch on bass hits | intro, drop, sci-fi, rap | light |
| `grid` | retro horizon: striped sun, mountains, scrolling neon floor grid | synthwave, city-pop, retro | light |
| `aurora` | aurora curtains over stars, brightness follows the mids | ballad, indie, lo-fi, intro/outro | light |
| `liquid` | slow ink / lava swirl, bass pushes the flow | R&B, pop, dream, fashion | light |
| `orbs` | bokeh orbs in depth, rack focus on the middle layer | dreamy, night, love song | light |
| `kaleido` | kaleidoscope turning on the beat clock, zooms on hits | EDM, psychedelic, dance break | light |
| `spectrum` | circular audio spectrum ring with glow - frames a title or the lyric | lyric video, poster | light |
| `shockwave` | a ring wave out of the centre on every beat, bending the backdrop | hip-hop, trap, punchy pop | light |
| `terrain` | raymarched flight over a 3D landscape at dusk, contour lines glow on beats | cinematic, epic, intro | heavy |
| `chrome` | raymarched liquid-chrome blobs merging, reflecting light strips | fashion, hyperpop, R&B | medium |

Pick by the song's energy and the section: calm verse → `aurora` / `orbs` / `liquid`; build → `warp`; drop / chorus →
`tunnel` / `shockwave` / `kaleido`; key line → `chrome` or `terrain` (signature look). Use the same source on
consecutive shots: time is the song's time, so the motion continues seamlessly across the cut.
Lyric-video template `lv-pulse` cycles tunnel, spectrum, liquid, shockwave, chrome and warp.

## Source options (`shader:`)
| field | default | meaning |
|---|---|---|
| `speed` | 1 | time scale of the motion (0.5 calmer, 2 frantic) |
| `react` | 1 | how strongly the music drives it (0 = ignores the song, 1.5 = hits hard) |
| `seed` | 0 | variation: different layout / mountains / segment count |
| `ss` | quality | supersampling 1-4 (2 = clean thin lines, 4x the GPU work) |
| `motion_blur` | quality | sub-frame samples 1-16, 180° shutter (smooth fast motion; N x the GPU work) |
| `file` | | `gen: glsl` only: the project's fragment shader |

Top-level `shader_quality`: `draft` / `normal` (1x, no blur) · `high` (2x supersampling) · `ultra` (2x + 6-sample
motion blur - for strong GPUs; on an integrated GPU `terrain` at ultra is ~1 fps at 1080x1920). Clips are cached in
`build/<mode>/shader/` by everything that changes the pixels, so re-renders are free.

## Writing a shader (`gen: glsl`)
The file defines `vec3 scene(vec2 p)` and returns linear colour (values above 1 roll off softly). `p` is centred, the
short side spans -0.5..0.5 (9:16: x in ±0.5, y in ±0.89). Uniforms:

| uniform | meaning |
|---|---|
| `R` | render size in pixels (vec2) |
| `T` | song time in seconds x `speed` |
| `BEAT` | 1 on each beat, decays to 0 in ~0.15 s |
| `BAR` | the same on downbeats, ~0.35 s |
| `BEATS` | beat clock: beat index + phase - `rot(BEATS*PI/8.)` turns a quarter every 4 beats, locked to the tempo |
| `DIST` | travelled distance: grows faster when the song is loud and on beats - use it for forward motion |
| `BASS` `MID` `HIGH` `LEVEL` | smoothed band energies 0..1 (fast attack, slow release) |
| `SPEC[24]` | log-spaced spectrum 40 Hz - 11 kHz, 0..1 |
| `VOX` | vocal energy, fast (the vocal stem after `mv stems`, else the mix's mid band) |
| `AGO[4]` | seconds since each of the last 4 beats (99 = none) - shockwaves, echoes |
| `C0` `C1` `C2` | the source's colours |
| `SEED` | `shader.seed` |

Helpers: `h11 h21 h22` (hashes), `vnoise`, `fbm` (5 octaves), `fbm3` (3), `rot(a)`, `pal(t)` (cycles C0→C1→C2),
`aline(d, w)` (antialiased line: 1 where distance `d` < `w`). `PI` is defined. Compile errors stop the render with the
GLSL log. Keep heavy raymarching under ~100 steps; tall frames are drawn in strips so a slow shader cannot trip the
GPU watchdog.
