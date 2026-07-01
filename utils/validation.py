from utils.time_convert import frames_to_seconds, seconds_to_frames


def validate_intersection_window(intersection_window: float, start_duration: float, end_duration: float) -> None:
    if intersection_window <= 0:
        raise ValueError(f"intersection_window must be > 0, got {intersection_window}")
    max_window = min(start_duration, end_duration)
    if intersection_window > max_window:
        raise ValueError(
            f"intersection_window ({intersection_window}) exceeds the shorter of the two "
            f"clip durations ({max_window}, start={start_duration}, end={end_duration})."
        )


def resolve_intersection_window(
    intersection_frames: int | None, intersection_seconds: float | None, fps: float
) -> tuple[float, int]:
    """Resolve the mutually-exclusive --intersection-frames/--intersection-seconds pair.

    Returns (seconds, frames), converting whichever one was given to the other via fps,
    so callers (and transition methods) always have both a duration and a concrete
    frame count for the overlap window.
    """
    if (intersection_frames is None) == (intersection_seconds is None):
        raise ValueError("Pass exactly one of --intersection-frames or --intersection-seconds.")
    if intersection_frames is not None:
        return frames_to_seconds(intersection_frames, fps), intersection_frames
    return intersection_seconds, seconds_to_frames(intersection_seconds, fps)
