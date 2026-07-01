import re
from dataclasses import dataclass
from pathlib import Path

FILENAME_PATTERN = re.compile(r"^(?P<num>\d{3})_(?P<suffix>.+)\.(?P<ext>\w+)$")

# (width, height), matching moviepy's resized(new_size=(w, h)) convention.
RESOLUTION_PRESETS: dict[str, tuple[int, int]] = {
    "144p": (256, 144),
    "240p": (426, 240),
    "360p": (640, 360),
    "480p": (854, 480),
    "720p": (1280, 720),
    "1080p": (1920, 1080),
    "1440p": (2560, 1440),
    "2160p": (3840, 2160),
}


@dataclass
class VideoRef:
    video_num: str
    suffix: str
    path: Path


def parse_filename(filename: str) -> VideoRef:
    match = FILENAME_PATTERN.match(filename)
    if not match:
        raise ValueError(
            f"Filename '{filename}' does not match the expected "
            f"'<video_num>_<suffix>.<ext>' pattern (video_num must be 3 digits)."
        )
    return VideoRef(
        video_num=match.group("num"),
        suffix=match.group("suffix"),
        path=Path(filename),
    )


def find_by_video_num(directory: Path, video_num: str, suffix: str) -> Path:
    matches = sorted(directory.glob(f"{video_num}_{suffix}.*"))
    matches = [m for m in matches if FILENAME_PATTERN.match(m.name)
               and FILENAME_PATTERN.match(m.name).group("suffix") == suffix]
    if not matches:
        raise FileNotFoundError(
            f"No file found for video_num='{video_num}', suffix='{suffix}' in {directory}. "
            f"Use --start-file/--end-file to specify the filename explicitly."
        )
    if len(matches) > 1:
        names = ", ".join(m.name for m in matches)
        raise ValueError(
            f"Multiple files found for video_num='{video_num}', suffix='{suffix}' in {directory}: "
            f"{names}. Use --start-file/--end-file to specify the filename explicitly."
        )
    return matches[0]


def resolve_start_end(
    directory: Path,
    video_num: str | None,
    start_file: str | None,
    end_file: str | None,
) -> tuple[Path, Path]:
    has_num = video_num is not None
    has_files = start_file is not None or end_file is not None
    if has_num and has_files:
        raise ValueError("Pass either --video-num, or both --start-file and --end-file, not both.")
    if has_num:
        start_path = find_by_video_num(directory, video_num, "start")
        end_path = find_by_video_num(directory, video_num, "end")
        return start_path, end_path
    if start_file is None or end_file is None:
        raise ValueError("Both --start-file and --end-file must be given together (or use --video-num).")
    start_path = directory / start_file
    end_path = directory / end_file
    if not start_path.is_file():
        raise FileNotFoundError(f"Start file not found: {start_path}")
    if not end_path.is_file():
        raise FileNotFoundError(f"End file not found: {end_path}")
    return start_path, end_path


def resolve_preset_or_dims(
    preset: str | None,
    height: int | None,
    width: int | None,
) -> tuple[int | None, int | None]:
    if preset is not None and (height is not None or width is not None):
        raise ValueError("Pass either --preset, or --height/--width, not both.")
    if preset is not None:
        if preset not in RESOLUTION_PRESETS:
            available = ", ".join(sorted(RESOLUTION_PRESETS))
            raise ValueError(f"Unknown preset '{preset}'. Available: {available}")
        return RESOLUTION_PRESETS[preset]
    if height is None and width is None:
        raise ValueError("Must pass --preset, or at least one of --height/--width.")
    return width, height
