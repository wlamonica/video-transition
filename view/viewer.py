import argparse
import os
import subprocess
import sys
from pathlib import Path

from moviepy import VideoFileClip

from utils.validation import resolve_intersection_window, validate_intersection_window
from utils.video_lookup import resolve_start_end

REPO_ROOT = Path(__file__).resolve().parent.parent
GENERATED_DIR = Path(__file__).resolve().parent / "_generated"

HTML_TEMPLATE = """<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<title>Video Transition Viewer</title>
<style>
  body {{ font-family: sans-serif; background: #111; color: #eee; }}
  .row {{ display: flex; gap: 16px; flex-wrap: wrap; }}
  .col {{ flex: 1; min-width: 240px; }}
  video {{ width: 100%; background: #000; }}
  button {{ font-size: 1.1em; padding: 8px 16px; margin-bottom: 16px; }}
</style>
</head>
<body>
<button id="playAll">Play All</button>
<div class="row">
  <div class="col">
    <h3>start ({start_duration:.2f}s)</h3>
    <video id="startVideo" src="{start_src}" muted controls></video>
  </div>
  <div class="col">
    <h3>end ({end_duration:.2f}s, delayed {end_delay:.2f}s)</h3>
    <video id="endVideo" src="{end_src}" muted controls style="opacity:0.4"></video>
  </div>
  {transitioned_block}
</div>
<script>
const endDelay = {end_delay};
const videos = {{
  start: document.getElementById('startVideo'),
  end: document.getElementById('endVideo'),
  transitioned: document.getElementById('transitionedVideo'),
}};

let masterStart = null;
let endTriggered = false;

function resetAll() {{
  endTriggered = false;
  videos.start.currentTime = 0;
  videos.end.currentTime = 0;
  videos.end.pause();
  videos.end.style.opacity = 0.4;
  if (videos.transitioned) videos.transitioned.currentTime = 0;
}}

function triggerEnd() {{
  videos.end.currentTime = 0;
  videos.end.play();
  videos.end.style.opacity = 1.0;
  endTriggered = true;
}}

function tick() {{
  if (masterStart === null) return;
  const elapsed = (performance.now() - masterStart) / 1000;
  if (!endTriggered && elapsed >= endDelay) {{
    triggerEnd();
  }}
  requestAnimationFrame(tick);
}}

document.getElementById('playAll').addEventListener('click', () => {{
  resetAll();
  masterStart = performance.now();
  videos.start.play();
  if (videos.transitioned) videos.transitioned.play();
  if (endDelay <= 0) {{
    triggerEnd();
  }}
  requestAnimationFrame(tick);
}});
</script>
</body>
</html>
"""

TRANSITIONED_BLOCK_TEMPLATE = """<div class="col">
    <h3>transitioned</h3>
    <video id="transitionedVideo" src="{transitioned_src}" muted controls></video>
  </div>"""


def build_view_html(
    start_path: Path,
    end_path: Path,
    intersection_frames: int | None,
    intersection_seconds: float | None,
    output_html: Path,
    transitioned_path: Path | None = None,
) -> Path:
    start_clip = VideoFileClip(str(start_path))
    end_clip = VideoFileClip(str(end_path))
    try:
        start_duration = start_clip.duration
        end_duration = end_clip.duration
        fps = start_clip.fps
    finally:
        start_clip.close()
        end_clip.close()

    intersection_window, _ = resolve_intersection_window(intersection_frames, intersection_seconds, fps)
    validate_intersection_window(intersection_window, start_duration, end_duration)
    end_delay = start_duration - intersection_window

    output_html.parent.mkdir(parents=True, exist_ok=True)
    start_src = os.path.relpath(start_path, start=output_html.parent)
    end_src = os.path.relpath(end_path, start=output_html.parent)

    transitioned_block = ""
    if transitioned_path is not None:
        transitioned_src = os.path.relpath(transitioned_path, start=output_html.parent)
        transitioned_block = TRANSITIONED_BLOCK_TEMPLATE.format(transitioned_src=transitioned_src)

    html = HTML_TEMPLATE.format(
        start_src=start_src,
        end_src=end_src,
        start_duration=start_duration,
        end_duration=end_duration,
        end_delay=end_delay,
        transitioned_block=transitioned_block,
    )
    output_html.write_text(html)
    return output_html


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate a synced HTML viewer for start/end/transitioned videos.")
    parser.add_argument("--video-num")
    parser.add_argument("--start-file")
    parser.add_argument("--end-file")
    parser.add_argument("--input-dir", default=str(REPO_ROOT / "videos" / "originals"))
    parser.add_argument("--intersection-frames", type=int)
    parser.add_argument("--intersection-seconds", type=float)
    parser.add_argument("--transitioned-file")
    parser.add_argument("--transitioned-dir", default=str(REPO_ROOT / "videos" / "outputs"))
    parser.add_argument("--output-html")
    parser.add_argument("--serve", action="store_true")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()

    start_path, end_path = resolve_start_end(
        Path(args.input_dir), args.video_num, args.start_file, args.end_file
    )

    transitioned_path = None
    if args.transitioned_file:
        transitioned_path = Path(args.transitioned_dir) / args.transitioned_file
        if not transitioned_path.is_file():
            raise FileNotFoundError(f"Transitioned file not found: {transitioned_path}")

    if args.output_html:
        output_html = Path(args.output_html)
    else:
        label = args.video_num or f"{start_path.stem}_{end_path.stem}"
        output_html = GENERATED_DIR / f"{label}.html"

    output_html = build_view_html(
        start_path, end_path, args.intersection_frames, args.intersection_seconds, output_html, transitioned_path
    )

    print(f"Wrote {output_html}")
    print(f"Open: file://{output_html.resolve()}")

    if args.serve:
        # Video src attributes are relative to output_html and can climb above
        # its directory (e.g. into videos/originals/); serve from REPO_ROOT so
        # those requests resolve instead of 404ing against a narrower doc root.
        url_path = os.path.relpath(output_html.resolve(), start=REPO_ROOT)
        print(f"Serving {REPO_ROOT} at http://localhost:{args.port}/{url_path}")
        subprocess.run([sys.executable, "-m", "http.server", str(args.port)], cwd=str(REPO_ROOT))


if __name__ == "__main__":
    main()
