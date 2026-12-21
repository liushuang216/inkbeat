"""Compatibility import for the projection model."""

from .cinematography import Camera
from .cinematography.camera import (
    Move,
    Target,
    arc_in,
    crane_up,
    dolly_in,
    dolly_out,
    dolly_zoom,
    dutch_angle,
    flyover,
    handheld,
    orbit,
    pedestal,
    roll,
    still,
    truck,
    whip_pan,
    zoom,
)

__all__ = [
    "Camera",
    "dolly_zoom",
    "still",
    "orbit",
    "dolly_in",
    "dolly_out",
    "arc_in",
    "crane_up",
    "flyover",
    "roll",
    "dutch_angle",
    "truck",
    "pedestal",
    "zoom",
    "whip_pan",
    "handheld",
    "Target",
    "Move",
]
