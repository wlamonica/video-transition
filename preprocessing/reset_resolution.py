import argparse
from pathlib import Path

from moviepy import VideoFileClip

from utils.video_lookup import RESOLUTION_PRESETS, parse_filename, resolve_preset_or_dims

REPO_ROOT = Path(__file__).resolve().parent.parent


def reset_resolution(input_path: Path, output_dir: Path, preset: str | None, height: int | None, width: int | None) -> Path:
    ref = parse_filename(input_path.name)
    target_width, target_height = resolve_preset_or_dims(preset, height, width)

    clip = VideoFileClip(str(input_path))
    try:
        # moviepy's resized() only preserves aspect ratio when given a single
        # dimension (height= or width= alone) -- passing both together silently
        # ignores width in favor of an aspect-preserving height. Use new_size=
        # for an exact (possibly aspect-distorting) target when both are set.
        if target_width is not None and target_height is not None:
            resized = clip.resized(new_size=(target_width, target_height))
        elif target_height is not None:
            resized = clip.resized(height=target_height)
        else:
            resized = clip.resized(width=target_width)

        output_dir.mkdir(parents=True, exist_ok=True)
        if preset is not None:
            tag = preset
        else:
            tag = f"{target_width or resized.w}x{target_height or resized.h}"
        output_name = f"{ref.video_num}_{ref.suffix}__{tag}.{ref.path.suffix.lstrip('.')}"
        output_path = output_dir / output_name
        resized.write_videofile(str(output_path), codec="libx264", audio_codec="aac")
        resized.close()
        return output_path
    finally:
        clip.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Resize a video to a given resolution or named preset.")
    parser.add_argument("--input-file", required=True)
    parser.add_argument("--input-dir", default=str(REPO_ROOT / "videos" / "originals"))
    parser.add_argument("--output-dir", default=str(REPO_ROOT / "videos" / "preprocessed"))
    parser.add_argument("--preset", choices=sorted(RESOLUTION_PRESETS))
    parser.add_argument("--height", type=int)
    parser.add_argument("--width", type=int)
    args = parser.parse_args()

    input_path = Path(args.input_dir) / args.input_file
    if not input_path.is_file():
        raise FileNotFoundError(f"Input file not found: {input_path}")

    output_path = reset_resolution(input_path, Path(args.output_dir), args.preset, args.height, args.width)
    print(f"Wrote {output_path}")


if __name__ == "__main__":
    main()
