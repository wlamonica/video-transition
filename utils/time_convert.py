def frames_to_seconds(frame: int, fps: float) -> float:
    return frame / fps


def seconds_to_frames(seconds: float, fps: float) -> int:
    return round(seconds * fps)
