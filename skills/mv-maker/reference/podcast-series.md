# Editing a podcast series with Dossier

Use the channel brief and index to resume the approved version. Read [Dossier](dossier.md)
for source formats and the regular approval gates in [SKILL.md](../SKILL.md). Keep the
interview in its original language. Write viewer-facing captions and posts in the channel's
language. Keep the master and release history in the workspace.

## Before editing

1. Write the decision a particular viewer faces. Identify a person they might send this
   story to and what they might say. Compare candidate excerpts for relevance, a real
   exchange, verifiable evidence and a fresh perspective. Give the chosen story one point.
2. Locate the original interview, date and speaker for each claim. Watch before and after
   each candidate. A host's hypothetical question is not the guest's prediction. Preserve
   uncertainty, humour and exceptions. A report quoting a prediction only documents the
   prediction. Mark reordered moments, examples and editorial questions explicitly.
3. Write the last thought first. Derive one insight from the exchange and ask for a
   concrete experience. For a short ending, try 8–15 seconds with no new voice. Leave
   room for the last syllable and reaction. Reuse a number from the opening only when its
   meaning survives the edit. Keep the number, unit and time horizon together.
4. Plan hook, open question, evidence, turn and takeaway. Prefer real reactions. Cut away
   to the exact source line when verification matters. Introduce a chart's quantity and
   unit before highlighting the relevant point. Label an illustrative calculation.
   Distinguish a peak from a median and a probability from a share of jobs.
5. Show a storyboard and proxy. If source access is pending use explicitly labelled
   placeholders or synthetic timing material. A transcript gives search windows, not
   word boundaries. Never present a stand-in as the actual interview. Wait for storyboard
   approval, then show selected sources and rights and obtain approval before fetching.
   After approval, compare the captions against the original recording and check the real
   proxy before delivery. Permission to edit is separate from permission to redistribute.

## Commands

Use an existing episode directory. For a new one, see [workspaces](workspaces.md).
The examples use `mv` for the launcher. Set `editorial: editorial.yaml` in dossier.yaml.
Keep the starter storyboard untouched. Run the initializer once for a new brief only.

```sh
mv editorial "<p>" --init --kinetic
# Fill the brief and the interview timeline before the remaining commands.
mv status "<p>" --dossier
mv editorial "<p>"
mv dossier "<p>" --check
mv dossier "<p>" --sheet
mv dossier "<p>" --listen
# After approval and review
mv dossier "<p>" --mode final --bundle v01 --cover-at 2.2 --post post.txt --listen
```

When only dossier.yaml exists, status selects it automatically. When both timelines
exist, specify --dossier. The review table uses original-source time including
source_start. The listening checklist uses the audible end after tail and lists caption
onsets in edit time. Repeated source ranges across adjacent cuts may be intentional.
Review warnings in context.

## A closing thought in three beats

Keep the existing required fields in editorial.yaml. Add this optional block in place
of the old reflection and seconds fields, without duplicate YAML keys.

```yaml
seconds: 11.36
reflection:
  - |-
    A session can be very short.
    Yet 5 minutes still count.
  - What will you do with 15 minutes tomorrow?
kinetic:
  label: AFTER THE INTERVIEW
  at: [2.88, 5.76]
  pivot: ["5", "15"]
```

- Omit kinetic for the original two-part closing card that loops to frame one.
  Use `kinetic: {}` for typography without a numeric transition. The first reflection
  paragraph must have exactly two nonempty lines, setup then takeaway. The second is
  a question of one to three lines. The three timed beats also appear in proof and SRT.
  Keep lines short and inspect them on a phone.
- `label` is an optional editorial credit up to 42 characters. Without it the viewer
  question label is localized. `at` gives two local onsets in seconds relative to the
  start of the closing cut. Default onsets are 27% and 53% of the duration.
  Allow at least 1, 1 and 2 seconds per beat. Align the reveals manually to the bed.
- `pivot` is optional. Supply two distinct quoted integers of one to four digits. Each
  must occur exactly once as a standalone token, first in the takeaway, then in the
  question. For a one-digit number that becomes the last digit of a two-digit number,
  the shared digit stays on screen. Other pairs reveal independently. The animation
  never counts through fictitious values. A numeric pivot must convey a valid comparison.
- The cut dissolves from the last image and fades to a dark background. It has no
  speech. The existing music bed continues if present. Check its loop, ducking and fade
  against the actual endpoint. Without music the closing cut is silent.

## An illustrative distribution

See [distribution.yaml](../examples/dossier/distribution.yaml). Use a credited
`silent: true` cut with `view: distribution`, at least five seconds per cue.
For an editorial plan use a suitable non-evidence role such as plot_twist.
`bins: [4, 3, 2, 1]` means 4 outcomes in A, 3 in B, 2 in C and 1 in D in order.
Use two to five ordered categories, each containing zero to six outcomes, three to
twelve total and a single tallest column. The view highlights that column, then sorts
the same equal-weight tiles into a row and highlights the middle position or pair.
If the middle pair spans categories, explain both positions. Do not infer a numeric
median without appropriate data. This illustration cannot carry a doc or replace
source evidence. Use a paper cue for the actual reference.
Set beats on the second text line to withhold the answer until the row is visible.
The matching SRT changes from question to answer at the first emphasized word.

## Listen and deliver

- `--listen` decodes the actual mixed movie to mono. The .joins.wav reel opens with
  up to three seconds, followed by one second on each side of every cut separated by
  250 ms. The .joins.tsv maps reel positions to the edit and cut numbers. Check
  breaths, premature answers, duplicate words, music changes and the return to the
  host. It cannot identify speakers or detect simultaneous voices within a recording.
  Choose a clean phrase or another moment if the source itself overlaps. Never trim
  away a qualifier to remove an interruption.
- `--mode final --bundle v01` writes a fresh `out/releases/<slug>-v01/` directory.
  It verifies Full HD video, audio and both durations within 80 ms of the plan, then
  saves MP4, SRT, proof JPG, cover.jpg and release.json. The editorial report is included
  for linked briefs. `--cover-at` selects edit seconds, default 55% into the first cut.
  Review the extracted frame for expressions, readable type and framing. `--post` copies
  an existing project-relative UTF-8 .txt or .md into post.txt. Keep internal notes out.
  Set `rights` in dossier.yaml to record clearance status. It defaults to unverified.
  Versions use ASCII letters, digits, hyphens and underscores. Even --force cannot
  replace an existing release. Nothing is uploaded or published.
- Check the first and last frames, loudness, subtitle sync, evidence and text holds.
  Update the channel index with the approved version. Keep old releases available.
  Write a platform-specific title, a concrete reason to watch, original source and
  pinned question. At 24 hours and 7 days compare retention at the transition,
  saves and shares per 1,000 views and replies with first-hand details. Compare like
  platforms, durations and ages. Blank data means unknown. Change one variable next time.

## Offline rehearsal

From the repository root choose a new unused directory. This uses FFmpeg test patterns
and tones only. The example document is fictional. Inspect both the proof and movie.

```sh
python skills/mv-maker/examples/dossier/demo.py "<p>"
mv dossier "<p>" --sheet
mv dossier "<p>" --listen
mv dossier "<p>" --plan "<p>/distribution.yaml" --listen
mv dossier "<p>" --mode final --bundle v01 --post post.txt --cover-at 1 --listen
```

