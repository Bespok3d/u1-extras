import asyncio
from copy import deepcopy

from gcode_preview_colors import GcodePreviewColors

SLICED_COLORS = "#101010;#202020;#303030"
SLICED_FILAMENT_COLORS = ["#101010", "#202020", "#303030"]
# Obviously-fake colors standing for the ones an older version wrote from the loaded spools.
LOADED_FILAMENT_COLORS = ["#AA0000", "#00BB00", "#0000CC"]


class FakeMetadataStorage:
    def __init__(self, metadata):
        self.metadata = metadata

    def get(self, key, default=None):
        return deepcopy(self.metadata.get(key, default))

    def insert(self, key, value):
        self.metadata[key] = deepcopy(value)


class RaisingMetadataStorage(FakeMetadataStorage):
    def get(self, key, default=None):
        raise RuntimeError("metadata store exploded")


class FakeFileManager:
    def __init__(self, storage):
        self._storage = storage

    def get_metadata_storage(self):
        return self._storage


class FakeServer:
    def __init__(self, components):
        self._components = components
        self.handlers = {}

    def lookup_component(self, name):
        if name not in self._components:
            raise KeyError(name)
        return self._components[name]

    def register_event_handler(self, event, handler):
        self.handlers.setdefault(event, []).append(handler)


class FakeConfig:
    def __init__(self, server, enabled=True):
        self._server = server
        self._enabled = enabled

    def get_server(self):
        return self._server

    def getboolean(self, key, default):
        return self._enabled


def _build(metadata, enabled=True, storage=None):
    store = storage if storage is not None else FakeMetadataStorage(metadata)
    server = FakeServer({"file_manager": FakeFileManager(store)})
    return GcodePreviewColors(FakeConfig(server, enabled)), store


def _start(component):
    asyncio.run(component._handle_klippy_ready())


def test_start_fills_the_sliced_colors_that_the_metadata_endpoint_would_serve():
    entry = {"filament_colour": SLICED_COLORS, "filament_type": "PLA"}
    component, store = _build({"model.gcode": entry})
    _start(component)
    # /server/files/metadata serves gcode_metadata.get(filename) verbatim, so asserting the store
    # entry is asserting exactly what Fluidd receives.
    served = store.get("model.gcode")
    assert served["filament_colors"] == SLICED_FILAMENT_COLORS
    assert served["filament_colour"] == SLICED_COLORS


def test_a_printed_file_filled_with_loaded_colors_gets_its_sliced_colors_back():
    """An older version wrote the loaded colours into the printed file; a swap then repainted it."""
    entry = {"filament_colour": SLICED_COLORS, "filament_colors": LOADED_FILAMENT_COLORS}
    component, store = _build({"model.gcode": entry})
    _start(component)
    assert store.get("model.gcode")["filament_colors"] == SLICED_FILAMENT_COLORS


def test_a_file_sliced_with_no_colors_drops_the_loaded_ones():
    entry = {"filament_colour": ";;", "filament_colors": LOADED_FILAMENT_COLORS}
    component, store = _build({"model.gcode": entry})
    _start(component)
    assert "filament_colors" not in store.get("model.gcode")


def test_toggle_off_never_writes():
    component, store = _build({"model.gcode": {"filament_colour": SLICED_COLORS}}, enabled=False)
    _start(component)
    component._handle_filelist_changed({"item": {"root": "gcodes", "path": "model.gcode"}})
    assert "filament_colors" not in store.get("model.gcode")


def test_filelist_changed_fills_the_added_gcode_file():
    component, store = _build({"added.gcode": {"filament_colour": SLICED_COLORS}})
    notify = {"action": "create_file", "item": {"root": "gcodes", "path": "added.gcode"}}
    component._handle_filelist_changed(notify)
    assert store.get("added.gcode")["filament_colors"] == SLICED_FILAMENT_COLORS


def test_filelist_changed_ignores_non_gcode_roots():
    component, store = _build({"cfg.cfg": {"filament_colour": "#101010"}})
    component._handle_filelist_changed({"item": {"root": "config", "path": "cfg.cfg"}})
    assert "filament_colors" not in store.get("cfg.cfg")


def test_store_failure_is_swallowed_so_moonraker_is_never_broken():
    storage = RaisingMetadataStorage({"model.gcode": {"filament_colour": SLICED_COLORS}})
    component, _ = _build({}, storage=storage)
    _start(component)  # must not raise


def test_missing_file_manager_is_swallowed():
    component = GcodePreviewColors(FakeConfig(FakeServer({})))
    _start(component)  # must not raise


def test_malformed_filelist_event_does_not_raise_into_moonraker():
    component, _ = _build({"model.gcode": {"filament_colour": "#101010"}})
    component._handle_filelist_changed({"item": None})  # must not raise
    component._handle_filelist_changed({})  # must not raise
