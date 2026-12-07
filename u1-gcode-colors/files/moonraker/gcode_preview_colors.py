from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any

try:
    from .gcode_preview_color_map import compute_filament_colors, parse_sliced_colors
except ImportError:
    # Loaded outside the moonraker.components package: the unit tests put files/moonraker on
    # sys.path and import this module top-level, so the package-relative import above does not
    # resolve. On the printer Moonraker imports it as moonraker.components.gcode_preview_colors
    # and the relative import wins.
    from gcode_preview_color_map import compute_filament_colors, parse_sliced_colors

if TYPE_CHECKING:
    from moonraker.components.file_manager.file_manager import MetadataStorage
    from moonraker.confighelper import ConfigHelper

GCODE_ROOT = "gcodes"
COLORS_KEY = "filament_colors"
SLICED_COLORS_KEY = "filament_colour"


class GcodePreviewColors:
    def __init__(self, config: ConfigHelper) -> None:
        self.server = config.get_server()
        self.enabled = config.getboolean("enabled", True)
        self.server.register_event_handler(
            "server:klippy_ready", self._handle_klippy_ready
        )
        self.server.register_event_handler(
            "file_manager:filelist_changed", self._handle_filelist_changed
        )

    # Filling every file at start also gives back their sliced colors to the files an older
    # version filled with the colors loaded during a print.
    async def _handle_klippy_ready(self) -> None:
        self._fill_all_files()

    def _handle_filelist_changed(self, notify_info: dict[str, Any]) -> None:
        if not self.enabled:
            return
        item = notify_info.get("item") if isinstance(notify_info, dict) else None
        if not isinstance(item, dict) or item.get("root") != GCODE_ROOT:
            return
        filename = item.get("path")
        storage = self._metadata_storage()
        if not isinstance(filename, str) or storage is None:
            return
        self._fill_file(storage, filename)

    def _fill_all_files(self) -> None:
        if not self.enabled:
            return
        storage = self._metadata_storage()
        if storage is None:
            return
        for filename in list(storage.metadata.keys()):
            self._fill_file(storage, filename)

    def _metadata_storage(self) -> MetadataStorage | None:
        try:
            file_manager = self.server.lookup_component("file_manager")
            return file_manager.get_metadata_storage()
        except Exception:
            logging.exception("[gcode_preview_colors] file_manager unavailable")
            return None

    def _fill_file(self, storage: MetadataStorage, filename: str) -> None:
        try:
            entry = storage.get(filename)
            if not isinstance(entry, dict):
                return
            colors = compute_filament_colors(parse_sliced_colors(entry.get(SLICED_COLORS_KEY)))
            if entry.get(COLORS_KEY) == colors:
                return
            storage.insert(filename, _with_colors(entry, colors))
        except Exception:
            logging.exception("[gcode_preview_colors] color fill failed for %s", filename)


# A file with no colour to show carries none: a file an older version filled with the loaded
# colours drops them instead of keeping them for good.
def _with_colors(entry: dict[str, Any], colors: list[str] | None) -> dict[str, Any]:
    if colors is None:
        return {key: value for key, value in entry.items() if key != COLORS_KEY}
    return {**entry, COLORS_KEY: colors}


def load_component(config: ConfigHelper) -> GcodePreviewColors:
    return GcodePreviewColors(config)
