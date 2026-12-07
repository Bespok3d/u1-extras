# SPDX-FileCopyrightText: Copyright (C) 2026 unlucio and the Bespok3d contributors
# SPDX-License-Identifier: GPL-3.0-only
"""A Klipper bench with the U1's cancel, feeding batch and park commands, and the plugin loaded."""

import dataclasses
import pathlib
import sys

import pytest

KLIPPY_DIR = pathlib.Path(__file__).resolve().parent.parent / "files" / "klipper" / "klippy"
sys.path.insert(0, str(KLIPPY_DIR))

# The plugin module imports as Klipper loads it, from klippy/, so the path goes in first.
from extras import u1_tool_park  # noqa: E402
from klipper_fakes import (  # noqa: E402
    TOOL_ON_CARRIER,
    TOOL_PARKED,
    CommandError,
    FakeConfig,
    FakeFeedingBatchMacro,
    FakePrinter,
    FakeStatusObject,
    FakeTool,
)

# The batch steps the screen sends, as the stock macro's branches handle them.
BATCH_START = "AUTO_FEEDING_BATCH ACTION=START"
BATCH_DOING = "AUTO_FEEDING_BATCH ACTION=DOING"
# Any ACTION other than START or DOING, or none, is the stop step.
BATCH_STOP = "AUTO_FEEDING_BATCH"


@dataclasses.dataclass(frozen=True)
class PrinterState:
    """How the U1 stands when a test starts: by default idle, homed, one tool on the carrier."""

    tool_states: tuple = (TOOL_ON_CARRIER, TOOL_PARKED)
    print_state: str = "standby"
    homed_axes: str = "xyz"
    batch_running: bool = False
    has_cancel: bool = True
    has_batch_macro: bool = True
    park_fails: bool = False


class ToolParkBench:
    """One U1 Klipper after ready: the stock commands, the tools, and [u1_tool_park]."""

    def __init__(self, **printer_state):
        state = PrinterState(**printer_state)
        self.printer = FakePrinter()
        self.events = []
        self.tools = [FakeTool(park_state) for park_state in state.tool_states]
        self.park_fails = state.park_fails
        self.feeding_batch_macro = FakeFeedingBatchMacro(state.batch_running)
        self._add_objects(state.print_state, state.homed_axes, state.has_batch_macro)
        self._register_stock_commands(state.has_cancel)
        self.tool_park = u1_tool_park.load_config(FakeConfig(self.printer))
        self.printer.send_event("klippy:ready")

    def _add_objects(self, print_state, homed_axes, has_batch_macro):
        self.printer.objects["extruder_list"] = self.tools
        self.printer.objects["print_stats"] = FakeStatusObject({"state": print_state})
        self.printer.objects["toolhead"] = FakeStatusObject({"homed_axes": homed_axes})
        if has_batch_macro:
            self.printer.objects[u1_tool_park.FEEDING_BATCH_MACRO] = self.feeding_batch_macro

    def _register_stock_commands(self, has_cancel):
        gcode = self.printer.gcode
        if has_cancel:
            gcode.register_command("CANCEL_PRINT_BASE", self.stock_cancel)
        gcode.register_command("AUTO_FEEDING_BATCH", self.stock_feeding_batch)
        gcode.register_command("PARK_EXTRUDER", self.stock_park)

    def stock_cancel(self, gcmd):
        self.events.append("cancel")

    def stock_feeding_batch(self, gcmd):
        self.events.append(gcmd.commandline)
        if gcmd.commandline == BATCH_DOING:
            return
        self.feeding_batch_macro.set_batch_running(gcmd.commandline == BATCH_START)

    def stock_park(self, gcmd):
        if self.park_fails:
            raise CommandError("Extruder park failed")
        self.events.append("park")
        for tool in self.tools:
            tool.park_state = TOOL_PARKED

    def run_gcode(self, commandline):
        self.printer.gcode.run(commandline)

    @property
    def responses(self):
        return self.printer.gcode.responses


@pytest.fixture
def make_bench():
    return ToolParkBench
