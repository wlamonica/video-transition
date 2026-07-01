import numpy as np

from video_transition.transition_methods.graphcut import compute_switch_time_map


def _uniform_frames(num_frames: int, height: int, width: int) -> np.ndarray:
    return np.zeros((num_frames, height, width, 3), dtype=np.float32)


def _apply_column_curve(frames: np.ndarray, x: int, curve: list[float]) -> None:
    for t, value in enumerate(curve):
        frames[t, :, x, :] = value


def test_switch_time_tracks_per_pixel_lowest_divergence():
    # Three independent columns (no spatial coupling), each with a uniquely cheapest
    # divergence point. With spatial_weight=0 every column should pick its own minimum.
    num_frames = 8
    start = _uniform_frames(num_frames, height=1, width=3)
    end = _uniform_frames(num_frames, height=1, width=3)
    _apply_column_curve(end, x=0, curve=[9, 9, 1, 9, 9, 9, 9, 9])  # cheapest at index 2
    _apply_column_curve(end, x=1, curve=[9, 9, 9, 9, 9, 1, 9, 9])  # cheapest at index 5
    _apply_column_curve(end, x=2, curve=[1, 9, 9, 9, 9, 9, 9, 9])  # cheapest at index 0

    switch_map = compute_switch_time_map(start, end, spatial_weight=0.0)

    assert switch_map.tolist() == [[3, 6, 1]]


def test_spatial_weight_pulls_neighbor_switch_times_together():
    # Two adjacent columns whose independently-cheapest switch points are far apart.
    num_frames = 8
    start = _uniform_frames(num_frames, height=1, width=2)
    end = _uniform_frames(num_frames, height=1, width=2)
    _apply_column_curve(end, x=0, curve=[9, 9, 1, 9, 9, 9, 9, 9])  # cheapest at index 2
    _apply_column_curve(end, x=1, curve=[9, 9, 9, 9, 9, 1, 9, 9])  # cheapest at index 5

    independent = compute_switch_time_map(start, end, spatial_weight=0.0)
    coupled = compute_switch_time_map(start, end, spatial_weight=2.0)

    independent_gap = abs(int(independent[0, 0]) - int(independent[0, 1]))
    coupled_gap = abs(int(coupled[0, 0]) - int(coupled[0, 1]))

    assert independent_gap > 0  # columns disagree when there's no coupling
    assert coupled_gap < independent_gap  # spatial coupling pulls them closer together
