# Video Transitioning

Playing around with Computer Vision methods for seamless/stylized video transitions.

## Setup

```bash
pip install -r requirements.txt
```

All commands below are run as modules from the repo root (so the internal
`utils`/`video_transition` packages resolve), e.g. `python -m preprocessing.cut ...`.

## Filename convention

Scripts that accept `--video-num` look for files named `<video_num>_<suffix>.<ext>`
(video_num is 3 digits) under `videos/originals/`, e.g. `001_start.mp4` / `001_end.mp4`.
You can bypass this by passing explicit filenames instead (`--start-file`/`--end-file`
or `--input-file`).

## `preprocessing/cut.py`

Cut a fixed number of seconds off the head or tail of a video.

```bash
python -m preprocessing.cut \
  --input-file 001_start.mp4 \
  --edge tail \
  --seconds 3.0
```

| Flag | Required | Default | Description |
|---|---|---|---|
| `--input-file` | yes | | Filename to read, resolved under `--input-dir` |
| `--input-dir` | no | `videos/originals` | Directory containing the input file |
| `--output-dir` | no | `videos/preprocessed` | Directory to write the trimmed video to |
| `--edge` | yes | | `head` or `tail` — which end to trim |
| `--seconds` | yes | | Seconds to remove (must be `> 0` and `<` clip duration) |

Output is named `<video_num>_<suffix>__cut<edge>-<seconds>s.<ext>`.

## `preprocessing/reset_resolution.py`

Resize a video to a named resolution preset or explicit dimensions.

```bash
python -m preprocessing.reset_resolution \
  --input-file 001_start.mp4 \
  --preset 144p
```

```bash
python -m preprocessing.reset_resolution \
  --input-file 001_start.mp4 \
  --height 480
```

| Flag | Required | Default | Description |
|---|---|---|---|
| `--input-file` | yes | | Filename to read, resolved under `--input-dir` |
| `--input-dir` | no | `videos/originals` | Directory containing the input file |
| `--output-dir` | no | `videos/preprocessed` | Directory to write the resized video to |
| `--preset` | no* | | One of `144p, 240p, 360p, 480p, 720p, 1080p, 1440p, 2160p` |
| `--height` | no* | | Target height in px (preserves aspect ratio if `--width` omitted) |
| `--width` | no* | | Target width in px (preserves aspect ratio if `--height` omitted) |

\* Pass either `--preset`, or one/both of `--height`/`--width` — not a mix of preset
and explicit dims. If both `--height` and `--width` are given, the output is stretched
to exactly that size instead of preserving aspect ratio.

Output is named `<video_num>_<suffix>__<tag>.<ext>` where `<tag>` is the preset name
or `<width>x<height>`.

## `video_transition/transition.py`

Join a start and end video together using a named transition method.

```bash
python -m video_transition.transition \
  --video-num 001 \
  --method cut \
  --intersection-seconds 1.0
```

Or specify the two clips explicitly instead of `--video-num`:

```bash
python -m video_transition.transition \
  --start-file 001_start.mp4 \
  --end-file 001_end.mp4 \
  --method cut \
  --intersection-frames 24
```

| Flag | Required | Default | Description |
|---|---|---|---|
| `--video-num` | one of this or the two `--*-file` flags | | 3-digit id used to look up `<num>_start.*` / `<num>_end.*` in `--input-dir` |
| `--start-file` / `--end-file` | (see above) | | Explicit filenames, used together instead of `--video-num` |
| `--input-dir` | no | `videos/originals` | Directory to resolve clips from |
| `--method` | yes | | Transition method name (`cut` or `graphcut`) |
| `--intersection-frames` | one of this or `--intersection-seconds` | | Overlap window as a frame count (converted to seconds via the start clip's fps) |
| `--intersection-seconds` | one of this or `--intersection-frames` | | Overlap window in seconds (converted to a frame count via the start clip's fps); must be `> 0` and `<=` the shorter clip's duration |
| `--output-name` | no | `<start_num>[-<end_num>]-<method>` | Output filename stem |
| `--output-dir` | no | `videos/outputs` | Directory to write the result to |
| `--output-ext` | no | `mp4` | Output file extension |

Exactly one of `--intersection-frames`/`--intersection-seconds` must be given; whichever
one is passed, the other is derived from it via the start clip's fps, and both the
resolved seconds and frame count are passed to the transition method (`cut` ignores the
frame count; `graphcut` uses it as its sample count, see below).

The `cut` method removes half of the intersection window from the tail of the start
clip and the same amount from the head of the end clip, then concatenates them — a
single hard switch for the whole frame, at the midpoint.

The `graphcut` method instead lets both clips play simultaneously for the full
intersection window, sampling exactly `--intersection-frames` (or the frame count
derived from `--intersection-seconds`) frames across it, and finds a spatiotemporal
min-cut (Kwatra et al.'s "Graphcut Textures" formulation) over that window so that
**each pixel picks its own switch time** from start-clip content to end-clip content,
rather than one global switch instant. A spatial-coherence term discourages
neighboring pixels from switching at very different times unless the two clips
actually look different there, producing a smooth, content-aware seam that sweeps
through the frame instead of a flat cut. It downsamples to `240p` internally to keep
the min-cut solve tractable (tuned via constants at the top of
`video_transition/transition_methods/graphcut.py`) before upsampling the result to
blend the full-resolution output; audio is silent for the duration of the overlap
window in this first version. Requires the `PyMaxflow` dependency (see Setup). Note
that the min-cut's cost scales with sample-frame count × working resolution, so a
long `--intersection-seconds` window at a high fps can be slow — pass
`--intersection-frames` directly to control that cost independent of the clip's fps.

New transition methods are registered in `video_transition/transition_methods/`.

## `view/viewer.py`

Generate a static HTML page that plays the start/end (and optionally the transitioned
output) clips side-by-side, synced so the end clip kicks in where the transition
would occur.

```bash
python -m view.viewer \
  --video-num 001 \
  --intersection-seconds 1.0 \
  --transitioned-file 001-cut.mp4
```

| Flag | Required | Default | Description |
|---|---|---|---|
| `--video-num` | one of this or the two `--*-file` flags | | Looks up `<num>_start.*` / `<num>_end.*` in `--input-dir` |
| `--start-file` / `--end-file` | (see above) | | Explicit filenames, used together instead of `--video-num` |
| `--input-dir` | no | `videos/originals` | Directory to resolve start/end clips from |
| `--intersection-frames` | one of this or `--intersection-seconds` | | Overlap window as a frame count (converted to seconds via the start clip's fps), used to time the end clip's delayed start |
| `--intersection-seconds` | one of this or `--intersection-frames` | | Overlap window in seconds, used to time the end clip's delayed start |
| `--transitioned-file` | no | | If given, also shows this rendered transition output alongside start/end |
| `--transitioned-dir` | no | `videos/outputs` | Directory to resolve `--transitioned-file` from |
| `--output-html` | no | `view/_generated/<video_num or filenames>.html` | Path to write the viewer page to |
| `--serve` | no | off | If set, starts `python -m http.server` in the output directory after writing |
| `--port` | no | `8000` | Port used when `--serve` is set |

Open the printed `file://...` path in a browser, or use `--serve` to view it over
HTTP, and click "Play All" to watch the two clips play in sync.

## Tests

```bash
pytest
```
