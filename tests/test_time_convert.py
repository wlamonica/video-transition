from utils.time_convert import frames_to_seconds, seconds_to_frames


def test_frames_to_seconds():
    assert frames_to_seconds(30, 30.0) == 1.0
    assert frames_to_seconds(0, 30.0) == 0.0


def test_seconds_to_frames():
    assert seconds_to_frames(1.0, 30.0) == 30
    assert seconds_to_frames(0.5, 24.0) == 12


def test_roundtrip():
    fps = 29.97
    frame = 90
    assert seconds_to_frames(frames_to_seconds(frame, fps), fps) == frame
