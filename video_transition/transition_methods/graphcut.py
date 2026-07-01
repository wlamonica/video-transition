import maxflow
import numpy as np
from moviepy import VideoClip, concatenate_videoclips

from utils.video_lookup import RESOLUTION_PRESETS
from video_transition.transition_methods.registry import register

WORKING_RESOLUTION_PRESET = "240p"  # key into RESOLUTION_PRESETS; affects only where the cut is computed
SPATIAL_WEIGHT = 1.0  # scales the neighbor (smoothness) term against the per-pixel data cost

# Large enough to dominate any real diff-based edge weight (raw L1 over uint8 RGB tops out at 765)
# while staying well inside float32 range, standing in for an infinite-capacity constraint edge.
INFINITE_CAPACITY = 1e6


def compute_switch_time_map(
    start_frames: np.ndarray, end_frames: np.ndarray, spatial_weight: float
) -> np.ndarray:
    """Min-cut over a (T, h, w) pixel grid picking each pixel's switch frame index.

    start_frames/end_frames: (T, h, w, 3) arrays sampled at the same T instants.
    Returns an (h, w) int array with values in 0..T-1: the frame index at which
    that pixel switches from "start" to "end" content.
    """
    num_frames, height, width, _ = start_frames.shape
    diff = np.abs(start_frames.astype(np.float32) - end_frames.astype(np.float32)).sum(axis=-1)

    graph = maxflow.GraphFloat()
    nodeids = graph.add_grid_nodes((num_frames, height, width))

    # Terminal constraints: frame 0 is always "start", the last sampled frame is always "end".
    graph.add_grid_tedges(nodeids[0], INFINITE_CAPACITY, 0)
    graph.add_grid_tedges(nodeids[-1], 0, INFINITE_CAPACITY)

    # Per-pixel data cost (Ishikawa's ordinal-label construction): a finite forward edge
    # node(t) -> node(t+1) with capacity diff(x,y,t) makes "switch between t and t+1" cost
    # diff(x,y,t) if cut. Combined with the infinite backward edges below (which forbid ever
    # cutting more than one link per pixel), an isolated pixel's cheapest valid cut is exactly
    # the single lowest-diff transition along its own chain -- this is what makes the switch
    # time depend on pixel content at all; without it, an entirely uniform switch time for
    # every pixel is always a zero-cost solution regardless of the actual frames.
    forward_structure = np.zeros((3, 3, 3))
    forward_structure[2, 1, 1] = 1
    graph.add_grid_edges(nodeids, weights=diff, structure=forward_structure, symmetric=False)

    # Monotonicity (Ishikawa ordering trick): node(t) -> node(t-1), one direction only, infinite
    # capacity, so a min-cut can sever at most one link per pixel's temporal chain.
    temporal_structure = np.zeros((3, 3, 3))
    temporal_structure[0, 1, 1] = 1
    graph.add_grid_edges(nodeids, weights=INFINITE_CAPACITY, structure=temporal_structure, symmetric=False)

    # Spatial coherence (Kwatra's seam cost): 4-connected neighbors within the same frame get an
    # edge whose capacity is spatial_weight * (diff(p) + diff(q)) -- cheap where both clips already
    # look similar at both pixels, expensive where either diverges. add_grid_edges only lets a
    # single call assign capacity from one endpoint's weight array, so each direction is built from
    # two calls (own diff, then the shifted neighbor's diff) whose capacities accumulate.
    weighted_diff = spatial_weight * diff
    right_structure = np.zeros((3, 3, 3))
    right_structure[1, 1, 2] = 1
    down_structure = np.zeros((3, 3, 3))
    down_structure[1, 2, 1] = 1
    for structure, axis in ((right_structure, 2), (down_structure, 1)):
        graph.add_grid_edges(nodeids, weights=weighted_diff, structure=structure, symmetric=True)
        neighbor_diff = np.roll(weighted_diff, shift=-1, axis=axis)
        graph.add_grid_edges(nodeids, weights=neighbor_diff, structure=structure, symmetric=True)

    graph.maxflow()
    segments = graph.get_grid_segments(nodeids)  # (T, h, w) bool; True = sink ("end") side

    switch_idx = np.argmax(segments, axis=0)  # first True index per pixel
    never_switched = ~segments.any(axis=0)  # defensive: shouldn't happen given the t=T-1 terminal edge
    switch_idx = np.where(never_switched, num_frames - 1, switch_idx)
    return switch_idx.astype(int)


def _upsample_nearest(switch_idx: np.ndarray, target_height: int, target_width: int) -> np.ndarray:
    src_height, src_width = switch_idx.shape
    row_idx = (np.arange(target_height) * src_height // target_height).clip(max=src_height - 1)
    col_idx = (np.arange(target_width) * src_width // target_width).clip(max=src_width - 1)
    return switch_idx[row_idx[:, None], col_idx[None, :]]


@register("graphcut")
def graphcut(start_clip, end_clip, intersection_window: float, intersection_frames: int):
    if intersection_frames < 2:
        raise ValueError(
            f"graphcut needs at least 2 sampled frames across the overlap window, got "
            f"{intersection_frames} (derived from --intersection-frames/--intersection-seconds)."
        )

    working_width, working_height = RESOLUTION_PRESETS[WORKING_RESOLUTION_PRESET]
    start_resized = start_clip.resized(new_size=(working_width, working_height))
    end_resized = end_clip.resized(new_size=(working_width, working_height))

    start_overlap_begin = start_clip.duration - intersection_window
    sample_times = np.linspace(0, intersection_window, intersection_frames)
    start_frames = np.stack(
        [start_resized.get_frame(start_overlap_begin + t) for t in sample_times]
    )
    end_frames = np.stack([end_resized.get_frame(t) for t in sample_times])

    switch_idx = compute_switch_time_map(start_frames, end_frames, SPATIAL_WEIGHT)
    switch_time_map = switch_idx / (intersection_frames - 1) * intersection_window
    switch_time_map_full = _upsample_nearest(switch_time_map, start_clip.h, start_clip.w)

    def make_frame(t):
        start_frame = start_clip.get_frame(start_overlap_begin + t)
        end_frame = end_clip.get_frame(t)
        mask = t >= switch_time_map_full
        return np.where(mask[..., None], end_frame, start_frame)

    before = start_clip.subclipped(0, start_overlap_begin)
    overlap = VideoClip(frame_function=make_frame, duration=intersection_window)
    after = end_clip.subclipped(intersection_window, end_clip.duration)
    return concatenate_videoclips([before, overlap, after], method="compose")
