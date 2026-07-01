import pytest

from utils.validation import resolve_intersection_window


def test_resolve_from_seconds_derives_frames():
    seconds, frames = resolve_intersection_window(None, 1.0, fps=30.0)
    assert seconds == 1.0
    assert frames == 30


def test_resolve_from_frames_derives_seconds():
    seconds, frames = resolve_intersection_window(24, None, fps=24.0)
    assert seconds == 1.0
    assert frames == 24


def test_rejects_neither_given():
    with pytest.raises(ValueError):
        resolve_intersection_window(None, None, fps=30.0)


def test_rejects_both_given():
    with pytest.raises(ValueError):
        resolve_intersection_window(24, 1.0, fps=30.0)
