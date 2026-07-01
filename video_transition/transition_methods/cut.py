from moviepy import concatenate_videoclips

from video_transition.transition_methods.registry import register


@register("cut")
def cut(start_clip, end_clip, intersection_window: float, intersection_frames: int):
    # intersection_frames unused: a hard midpoint switch has no per-frame sampling to size.
    half = intersection_window / 2
    start_part = start_clip.subclipped(0, start_clip.duration - half)
    end_part = end_clip.subclipped(half, end_clip.duration)
    return concatenate_videoclips([start_part, end_part], method="compose")
