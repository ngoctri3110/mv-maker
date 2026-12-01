# Trend research: learn a trending edit, then make your own

Short-video audiences reward edits that feel current: the rhythm of the cuts, the transition everyone uses this month,
how the text pops. `mv trends` finds trending edits to learn from; `mv reference` measures how they are cut and turns
that into a plan for **this** song. Only the edit grammar is learned - never the footage, the music or the words of a
reference. References are downloaded just to be measured and deleted afterwards (`--keep` keeps them); nothing of a
reference is ever rendered.

## When
Offer it at intake (step 1) for short-form work - TikTok / Reels / Shorts, fan edits, lyric edits, "make it like the
trend" - or whenever the user names a style they saw. Report the findings in the GATE 1 proposal as one option
("the trend: a cut every 2 beats, flash into the chorus, word-by-word lyrics"), not as a silent default.

## 1. Find (`mv trends`)
```
mv trends --project <p> "vpop edit" "lyrics edit <song>"     # queries in the audience's language work best
mv trends --project <p> --links "https://www.tiktok.com/@user/video/... https://..."
```
- **YouTube Shorts** are searched for each query (metadata only): most viewed first, `*` = also among the newest
  uploads. Without queries it uses the storyboard's genre / title.
- **TikTok has no public search** that tools may use. Ask the user for 3-5 links they like, or - if you (the agent)
  can browse the web - open TikTok search or TikTok Creative Center (trending songs, hashtags and videos per region,
  e.g. Vietnam) and copy the video links into `--links`. Instagram / Facebook Reels links work the same way.
- Writes `trends.yaml` (numbered) + `refs/trends.jpg` (numbered thumbnails) and prints the hashtags they share
  (useful for the caption). Look at the sheet; pick 3-5 edits that are similar to each other and fit the song.

## 2. Learn (`mv reference`)
```
mv reference <p> --pick 1,4,7            # numbers from trends.yaml
mv reference <p> <link-or-file> ...      # or links / local files directly
mv reference <p> --pick 1,4,7 --apply    # also merge the style into plan.yaml
```
Per reference: `refs/trend/ref_<id>.jpg` (first frame of every shot with its length in beats, and a timeline of cuts
against the reference's own beats) and `ref_<id>.yaml`. Look at the sheets - the numbers are measurements, the
sheet shows what they mean. Measured:

| what | how it reads |
|---|---|
| rhythm | median shot length in **beats** of the reference's own music (so it transfers to any tempo), cuts on the beat %, cut lead (ms before the beat), whether cuts speed up |
| transitions | per cut: hard cut, flash (white / black), zoom, whip |
| on the beat inside a shot | zoom pulses, shake, brightness flashes (beat_fx), velocity edit (slow on the beat, fast between) |
| text | share of time with burned-in text, band (top / middle / bottom), size, how often it changes (word by word vs line by line) |
| look | nearest built-in grade (teal-orange, golden, moody, cyberpunk, pastel, matte, noir ...), letterbox, palette |
| hook / loop | cuts and flashes in the first 3 s, whether the last frame loops into the first |

`trend.yaml` = what the references share (medians / majority) + `plan`: style keys for this song (shot_len in seconds
at the song's tempo from `mv analyze`, beat_fx, transition, velocity, fx grade, lyric_style, cut_lead, format).
`--apply` merges them into `plan.yaml` section by section; content (`look_for`, `role`, `size`, `sources`) stays.
Then write the content for the song's meaning and `mv auto <p> --plan plan.yaml`.

Limits: detection is heuristic. Fast motion can read as a cut, a slow dissolve can be missed, the text reading cannot
tell a lyric from a caption. Trust the sheet over a single number; three to five similar references average the
noise out. Analysed length: the first 2 minutes of each reference.

## Rights
Learning a style from public videos is fine; copying them is not. Never use a reference's footage, audio, text,
logo or a recognisable shot-for-shot sequence. If the user wants a trend's *sound*, it must be the song they own or
licensed (or the platform's own library when posting there).
