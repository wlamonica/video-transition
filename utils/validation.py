def validate_intersection_window(intersection_window: float, start_duration: float, end_duration: float) -> None:
    if intersection_window <= 0:
        raise ValueError(f"intersection_window must be > 0, got {intersection_window}")
    max_window = min(start_duration, end_duration)
    if intersection_window > max_window:
        raise ValueError(
            f"intersection_window ({intersection_window}) exceeds the shorter of the two "
            f"clip durations ({max_window}, start={start_duration}, end={end_duration})."
        )
