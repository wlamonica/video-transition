import argparse
from pathlib import Path

from moviepy import VideoFileClip

from utils.video_lookup import parse_filename

REPO_ROOT = Path(__file__).resolve().parent.parent


def cut_video(input_path: Path, output_dir: Path, edge: str, seconds: float) -> Path:
    ref = parse_filename(input_path.name)
    clip = VideoFileClip(str(input_path))
    try:
        if not 0 < seconds < clip.duration:
            raise ValueError(
                f"--seconds must be > 0 and < clip duration ({clip.duration}), got {seconds}"
            )
        if edge == "head":
            trimmed = clip.subclipped(seconds, clip.duration)
        else:
            trimmed = clip.subclipped(0, clip.duration - seconds)

        output_dir.mkdir(parents=True, exist_ok=True)
        output_name = f"{ref.video_num}_{ref.suffix}__cut{edge}-{seconds}s.{ref.path.suffix.lstrip('.')}"
        output_path = output_dir / output_name
        trimmed.write_videofile(str(output_path), codec="libx264", audio_codec="aac")
        trimmed.close()
        return output_path
    finally:
        clip.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Cut seconds off the head or tail of a video.")
    parser.add_argument("--input-file", required=True)
    parser.add_argument("--input-dir", default=str(REPO_ROOT / "videos" / "originals"))
    parser.add_argument("--output-dir", default=str(REPO_ROOT / "videos" / "preprocessed"))
    parser.add_argument("--edge", required=True, choices=["head", "tail"])
    parser.add_argument("--seconds", required=True, type=float)
    args = parser.parse_args()

    input_path = Path(args.input_dir) / args.input_file
    if not input_path.is_file():
        raise FileNotFoundError(f"Input file not found: {input_path}")

    output_path = cut_video(input_path, Path(args.output_dir), args.edge, args.seconds)
    print(f"Wrote {output_path}")


if __name__ == "__main__":
    main()
