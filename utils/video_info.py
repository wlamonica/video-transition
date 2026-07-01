import argparse
from pathlib import Path

from moviepy import VideoFileClip

REPO_ROOT = Path(__file__).resolve().parent.parent


def video_info(input_path: Path) -> tuple[float, int, int, float]:
    clip = VideoFileClip(str(input_path))
    try:
        return clip.duration, clip.w, clip.h, clip.fps
    finally:
        clip.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Print a video's duration and resolution.")
    parser.add_argument("--input-file", required=True)
    parser.add_argument("--input-dir", default=str(REPO_ROOT / "videos" / "originals"))
    args = parser.parse_args()

    input_path = Path(args.input_dir) / args.input_file
    if not input_path.is_file():
        raise FileNotFoundError(f"Input file not found: {input_path}")

    duration, width, height, fps = video_info(input_path)
    print(f"{input_path}: {duration:.2f}s, {width}x{height}, {fps}fps")


if __name__ == "__main__":
    main()
