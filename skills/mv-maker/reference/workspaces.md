# Organize channels, topics and videos

Use one installation. Channel commands default to `~/Video Studio/` in the current
user's home directory, independently of the install and working directories. Creation
is lazy. Listing channels creates no files. Keep personal media outside Git checkouts
and back it up separately. Existing projects inside a clone can be lost when it is removed.

Run `mv workspace show` to check the location and its source. After the user chooses a folder,
`mv workspace set "<directory>"` verifies write access and remembers the absolute path in
`~/.mv-maker/workspace.json` (or under `MV_MAKER_HOME`). This does not migrate files.
Use `mv workspace path <slug>` to resolve a single video under the workspace's `projects/`.
Pass the printed path to the appropriate command. Explicit paths passed to `new`, `explain`
and `render` always refer to the specified location. Renders go into each project's `out/`.
Gallery and preview commands use `previews/` in the active workspace unless given `--out`.

```text
<root>/
  shared/                         assets licensed across channels
  channels/
    room-tours/
      CHANNEL.md                  audience, voice, visual rules, defaults
      assets/                     logo, intro, credits and licenses
      index.md                    episode links, status and approved version
      topics/
        district-a/
          TOPIC.md                local landmarks and topic-specific guidance
          episodes/
            001-balcony/          one MV Maker project
            002-studio/
        binh-thanh/
    tech/
      topics/
        ai/
        java/
```

Create a channel for a distinct audience or brand, a topic for a recurring subject and
an episode for each video. Skip the topic level for a single series. Use short stable
lowercase slugs with hyphens. Keep alternate aspect ratios of one edit together.

## Set up a channel

Check existing paths first. Reuse the user's folders and naming. Create only missing
folders and notes needed for the request. Leave unknown details open. A new channel
can start with this `CHANNEL.md` and an empty index.

```md
# Room tours
- Audience: commuters comparing rentals.
- Format: 9:16, 30–45 seconds, Vietnamese narration.
- Sequence: highlight, location, photos, total cost, contact.
- Assets: assets/logo-v2.png with rights recorded in assets/credits.md.
- Checks: verify prices, hide private addresses, label 3D illustrations.
```

Keep exceptions in `TOPIC.md` and individual facts in the episode brief.
Example index entry: `[DA-001](topics/district-a/episodes/001-balcony/) | Draft | v02`.
Read the notes and carry the chosen settings into the episode brief and storyboard.
The renderer does not interpret these notes. Follow the user's current instructions if defaults differ.

## Create and find projects

Use the skill launcher (shown as `mv`). An explicit `--root` takes precedence over
`MV_WORKSPACE`, then the saved choice, then the home-directory default. Prefer an absolute path for a custom
workspace. Relative paths resolve from the working directory. Existing data stays
in place. For a previous `projects/channels/` layout, run `mv channel list --root projects`
from the clone and use the same root for subsequent workspace commands.
Use lowercase ASCII letters, digits and single hyphens for slugs.

```sh
mv channel new room-tours
mv topic new room-tours district-a
mv episode new room-tours district-a 001-balcony
mv channel list
mv topic list room-tours
mv episode list room-tours
mv episode list room-tours district-a
mv episode path room-tours district-a 001-balcony
```

- `channel new` creates shared storage, assets, topics, a channel brief and an index.
  `topic new` adds a topic brief and an episodes folder. Missing parents are created.
- `episode new` initializes a standard `mv new` project, creates `exports/` and links it
  in the channel index. Skip the topic for a single series, e.g. `mv episode new tech 001-intro`
  creates `channels/tech/episodes/001-intro/`.
- For a new motion episode use `mv episode explain tech ai 001-model "<config>" --check`.
  Check scene styles and timing, then run without `--check` to create it. The destination
  must be new. Use the same options as `mv explain`. Never run `episode new` first.
- For narrated episodes prefer `mv episode make tech ai 001-model "<config>"`. It checks, records, renders a preview and can be
  repeated on the same episode after an edit. `--final` follows approval. Shared settings live in the channel's
  [channel.yaml](tech-night.md#channel-defaults).
- Repeat music project setup preserves existing notes and storyboard files. An existing episode folder
  without a storyboard requires manual inspection. Keep status and version labels up to
  date in the index after creation.
- `list` prints absolute paths. Omit the topic to list all episodes in a channel.
  On resume, use `episode path` and pass its output as the quoted project argument to
  `mv status` and subsequent commands.

For a rental listing, create the channel or topic first. Use its printed directory and
append `episodes/<slug>`. From the full checkout run
`python rental-video/make.py new "<absolute-episode-directory>"` for a blank template.
Keep the filled listing, photos and renders inside that episode. Link it from the channel
index. Use `mv episode path` to find it later and `make.py` for listing operations.
Do not run `mv new` inside a listing. For an existing storyboard, use `mv status` as usual.

## Preserve finished work

- Keep shared originals in one place. For a portable archive, include the exact assets
  used, check external paths and record credits, licenses and the tool version.
- Copy approved exports into the episode's `exports/`, e.g. `gv-001_9x16_v02.mp4`.
  Update the index. Mark archived episodes in place to preserve links.
- Back up notes, sources, edit files, lyrics, rights and masters separately. Test a
  restore and check media before clearing caches. Git ignores are neither backups nor
  access controls. Keep private client data and credentials out of shared folders.
