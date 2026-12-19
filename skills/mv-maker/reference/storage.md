# Disk usage and runtime reuse

## Report before cleanup

```sh
mv storage projects
mv storage projects/episode --json
mv clean projects/episode --mode proxy
mv clean projects/episode --mode proxy --apply
```

Use a project folder or a directory containing projects. A directory report groups immediate children,
including ZIP files and QA folders. The report shows logical file sizes in decimal MB, so hardlinks,
compression and allocation units can make physical disk use different. The cache figure is a subset
of build, not an additional cost. Runtime and tool locations are reported separately. The command
does not scan other drives for environments. Junctions, symlinks and special files are skipped.

`clean` takes one project containing `storyboard.yaml`. It lists the candidate paths without removing
anything until `--apply`. Close active render jobs and review the paths before applying. It only matches
known generated filenames under `build`, including motion, shader and Blender source renders, generated
textures, stabilization and upscale intermediates, depth maps, track data and audio features.
Select `--mode proxy` or `--mode final` for one level. The default `all` also includes the shared
analysis caches. Source paths declared in storyboard or picks are excluded. Unknown files, original
audio and footage, narration, backups, output, NLE files and `build/*/shots` are preserved. The shot
files may be referenced by an external editor. Rebuild an intermediate by rendering with `--force`.

## Test without accumulating media

```sh
mv demo all --force --temporary --dir projects/tests
python tools/check_explainer.py projects/tests --temporary
python tools/check_explainer.py projects/tests --adapt --temporary
```

The demo command works in a fresh temporary directory per demo and checks the audio and video streams.
It decodes three frames into one small JPEG strip under a new `demo-review-*` folder. Inspect the strips
before committing. Temporary media is removed on normal completion and handled exceptions.
Use plain `mv demo` when the actual media or an editable demo project is needed. The Explainer check
has its own fresh report folder. It releases successfully decoded samples after checking dimensions,
contrast and motion, retaining failed clips and `issues.json`. Temporary mode cannot resume a previous run.

## Share an existing installation

From a working copy run `mv doctor --share-runtime` once. The command checks that the active interpreter
has the required modules. It records the path in `~/.mv-maker/runtime.txt` and references to existing
tools and the selected VieNeu interpreter in `~/.mv-maker/resources.json`. Set `MV_MAKER_HOME` to choose
another settings location. Keep the source environment and portable tools in place. No packages or models
are copied. Register again if you change interpreters or install new tools.

- Python selection is `MV_PYTHON`, the current skill's `runtime.txt`, its local `.venv`, the registered
  Python, then the dedicated shared virtual environment. If none is available the launcher runs setup.
  To override an existing local environment for one checkout use `mv doctor --use-python <executable>`.
- Explicit settings such as `VIENEU_PY`, `MV_BLENDER`, `MV_REALESRGAN` and `U2NET_HOME` take precedence.
  A checkout with its own tool installation keeps using it. Hugging Face and Torch already use the
  user's model caches by default. Optional Node modules and the small source catalog remain per checkout.
- To opt out, remove the two registration files from the shared settings folder. Other per-copy runtime
  settings are independent. `--use-shared` still creates a separate managed virtual environment when
  desired. `--remove-local-venv` refuses to remove the registered interpreter's environment.

## Archive old synthetic test runs

The repository utility below is for redundant QA copies. It requires a separate retained demo with
the same synthetic song under the projects root. It does not touch sibling galleries or test results.
Use the same arguments for the preview, pack and compact stages.

```sh
python tools/archive_demo_runs.py projects/demos.zip --keep projects --run projects/run-1 --run projects/run-2
python tools/archive_demo_runs.py projects/demos.zip --keep projects --run projects/run-1 --run projects/run-2 --pack
python tools/archive_demo_runs.py projects/demos.zip --keep projects --run projects/run-1 --run projects/run-2 --compact
python tools/archive_demo_runs.py projects/demos.zip --restore projects/recovered
```

Each run must be inside the retained root. Use only dedicated test runs because all files within
matching demo folders, including edits, become part of the archive. Packing writes a new ZIP with a
path index and one copy of each distinct file, then verifies SHA-256 for every object. Compaction
requires a matching archive and rechecks the inventory and all source bytes before releasing files.
Restoration creates a new directory and recovers file contents and relative paths. It does not
reconstruct timestamps, empty directories or external editor links. Keep the archive until you are
sure you no longer need those runs.
