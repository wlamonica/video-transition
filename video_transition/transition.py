import argparse
from pathlib import Path

from moviepy import VideoFileClip

from utils.validation import resolve_intersection_window, validate_intersection_window
from utils.video_lookup import parse_filename, resolve_start_end
from video_transition.transition_methods import get_method

REPO_ROOT = Path(__file__).resolve().parent.parent


def default_output_name(start_path: Path, end_path: Path, method: str) -> str:
    try:
        start_num = parse_filename(start_path.name).video_num
        end_num = parse_filename(end_path.name).video_num
    except ValueError as exc:
        raise ValueError(
            "Could not derive a default --output-name from the given filenames "
            "(they don't match <video_num>_<suffix>.<ext>); pass --output-name explicitly."
        ) from exc
    if start_num == end_num:
        return f"{start_num}-{method}"
    return f"{start_num}-{end_num}-{method}"


def run_transition(
    start_path: Path,
    end_path: Path,
    method: str,
    intersection_frames: int | None,
    intersection_seconds: float | None,
    output_dir: Path,
    output_name: str | None,
    output_ext: str,
) -> Path:
    start_clip = VideoFileClip(str(start_path))
    end_clip = VideoFileClip(str(end_path))
    try:
        intersection_window, num_frames = resolve_intersection_window(
            intersection_frames, intersection_seconds, start_clip.fps
        )
        validate_intersection_window(intersection_window, start_clip.duration, end_clip.duration)
        method_fn = get_method(method)
        output_clip = method_fn(start_clip, end_clip, intersection_window, num_frames)
        try:
            name = output_name or default_output_name(start_path, end_path, method)
            output_dir.mkdir(parents=True, exist_ok=True)
            output_path = output_dir / f"{name}.{output_ext}"
            output_clip.write_videofile(str(output_path), codec="libx264", audio_codec="aac")
            return output_path
        finally:
            output_clip.close()
    finally:
        start_clip.close()
        end_clip.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Transition between a start and end video.")
    parser.add_argument("--video-num")
    parser.add_argument("--start-file")
    parser.add_argument("--end-file")
    parser.add_argument("--input-dir", default=str(REPO_ROOT / "videos" / "originals"))
    parser.add_argument("--method", required=True)
    parser.add_argument("--intersection-frames", type=int)
    parser.add_argument("--intersection-seconds", type=float)
    parser.add_argument("--output-name")
    parser.add_argument("--output-dir", default=str(REPO_ROOT / "videos" / "outputs"))
    parser.add_argument("--output-ext", default="mp4")
    args = parser.parse_args()

    start_path, end_path = resolve_start_end(
        Path(args.input_dir), args.video_num, args.start_file, args.end_file
    )

    output_path = run_transition(
        start_path,
        end_path,
        args.method,
        args.intersection_frames,
        args.intersection_seconds,
        Path(args.output_dir),
        args.output_name,
        args.output_ext,
    )
    print(f"Wrote {output_path}")


if __name__ == "__main__":
    main()
