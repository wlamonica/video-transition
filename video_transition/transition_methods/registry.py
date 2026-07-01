from typing import Callable

TransitionMethod = Callable[["VideoFileClip", "VideoFileClip", float, int], "VideoClip"]

REGISTRY: dict[str, TransitionMethod] = {}


def register(name: str):
    def decorator(fn: TransitionMethod) -> TransitionMethod:
        REGISTRY[name] = fn
        return fn
    return decorator


def get_method(name: str) -> TransitionMethod:
    if name not in REGISTRY:
        available = ", ".join(sorted(REGISTRY))
        raise ValueError(f"Unknown transition method '{name}'. Available: {available}")
    return REGISTRY[name]
