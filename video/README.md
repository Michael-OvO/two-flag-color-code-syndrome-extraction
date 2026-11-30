# Explainer video (manim)

A captioned explainer of the two-flag classification, for a physics or CS undergraduate.
There is no narration; captions at the bottom of the frame carry the story.

**Status: the scenes are written but not yet rendered.** Manim could not be installed: its
dependency `pycairo` has no macOS wheel and needs the system library cairo, which is not
on this machine. See "Setup" below.

## Setup

```bash
brew install cairo pkgconf                                   # system library that pycairo builds against
uv pip install --python .venv/bin/python manim               # into the project venv only
.venv/bin/manim --version
```

LaTeX is not needed: all text is set with `Text` (Pango), so the scenes do not use `MathTex`.

## Render

From this directory:

```bash
../.venv/bin/manim -ql --media_dir media scenes.py S3Flags    # one scene at 480p15, for iteration
./render.sh l                                                # all scenes at 480p15 -> media/two_flag_explainer_preview.mp4
./render.sh                                                  # all scenes at 720p30 -> two_flag_explainer.mp4
```

`render.sh` renders the scenes in order, concatenates them with ffmpeg (stream copy), and
prints the duration of each scene. To check frames:

```bash
mkdir -p frames
ffmpeg -loglevel error -ss 30 -i two_flag_explainer.mp4 -frames:v 1 frames/t030.png
```

## Scenes

Durations are rough estimates from the wait times in the script; `render.sh` prints the real ones.

| scene | content | est. |
|---|---|---:|
| `S1Why` | title; data qubits, checks, the measurement circuit and its own faults; distance d | ~45 s |
| `S2ColorCode` | the real D5 patch (from `twoflag/analysis/geometry.py`), D5/D7/D9 side by side; hook error on the flag-free octagon circuit with the order π = 0 6 7 2 3 1 4 5; 1 hook + 3 data errors = undetected logical, 4 faults < 5 | ~75 s |
| `S3Flags` | the two-flag circuit of the paper's example schedule (P = 12DDD1DDDD2D); flag windows; the hook before CNOT 7 flips flag 2; schedule = placement × order; 2,970 → 1,908 → 954 placements, × 8! = 38,465,280 | ~75 s |
| `S4Columns` | the column model: the five columns of the paper's Fig. "columns" (g, f, q1, q9, q14), computed from the D5 supports, XOR to parity 1; bad set, w*, validity | ~65 s |
| `S5Search` | why brute force fails (187 keys, ≤ 8); meet-in-the-middle (50,422,494 half-sets at d = 9); the block method (private flag bits, options, DFS, 100,608 subsets; 1.18 s vs 419 s); generator → checker → certificate | ~85 s |
| `S6Results` | the counts (log bars), V9 ⊂ V7 ⊂ V5, the gap result (3,072 with w* = 8) and its failure one step down (269,760 / 507,456); one flag vs two at d = 5; the explicit schedule | ~70 s |
| `S7Outlook` | necessary and sufficient at d = 5, 7, 9; scope and open problems; the beyond-d = 9 notes, boxed as unrefereed and conjectural | ~45 s |

## Where the numbers come from

Every number on screen is in `FACTS` (or the example constants) at the top of `scenes.py`,
each with its source: `certify/results/certificate_summary.json`, `paper/values.tex`,
`README.md`, `docs/GLOSSARY.md` or `docs/block_method.md`. The bit vectors in `S4Columns` are
computed at render time from `twoflag/codes.py`, and the scene asserts that they XOR to
"parity 1, syndrome 0, flags 0". The single new statement derived on screen is in `S2ColorCode`:
the paper's 5-fault bad set without the flag-readout fault is an undetected logical of 4 faults
for the flag-free circuit (qubits 1, 3, 6, 10, 14; checked against the D5 supports).

## Files

- `scenes.py`: all seven scenes and the shared helpers (palette, captions, patch, circuit)
- `render.sh`: renders and stitches
- `two_flag_explainer.mp4`: the stitched 720p30 video (after `./render.sh`)
- `media/`: manim cache and per-scene videos (ignored by git)
