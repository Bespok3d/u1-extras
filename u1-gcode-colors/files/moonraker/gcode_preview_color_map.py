"""Pure mapping from a gcode file's sliced colors to Fluidd's per-tool preview colors.

This module has no Moonraker imports so it stays independently type-checked and unit-testable.
The Moonraker component (gcode_preview_colors.py) is the only caller: it reads each gcode file's
sliced filament_colour and asks this module for the filament_colors array Fluidd renders.

Each tool shows the color the slicer gave it, or Fluidd's palette when the slicer gave none. The
colors loaded in the printer are never used: a spool swapped during a print would otherwise repaint
the file's preview with colors it was never sliced with.
"""
from __future__ import annotations

from typing import Any


def parse_sliced_colors(filament_colour: Any) -> list[str]:
    # Keep every ";"-separated slot, including empties, so the list stays aligned with the tool
    # index: an empty slot must map to tool t, not silently shift later colors down one.
    if not isinstance(filament_colour, str) or not filament_colour.strip():
        return []
    return [chunk.strip() for chunk in filament_colour.split(";")]


def compute_filament_colors(sliced_colors: list[str]) -> list[str] | None:
    if not any(sliced_colors):
        return None
    return list(sliced_colors)
