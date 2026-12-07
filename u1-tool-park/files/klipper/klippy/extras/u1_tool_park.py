# SPDX-FileCopyrightText: Copyright (C) 2026 unlucio and the Bespok3d contributors
# SPDX-License-Identifier: GPL-3.0-only
"""Parks the Snapmaker U1 tool after a cancelled print and after a load or unload from the screen.

The stock firmware parks the tool only at the end of a finished print. A cancel, or a filament
load or unload from the screen, leaves the last tool on the carrier.
"""

import logging
from typing import Any

CANCEL_COMMAND = "CANCEL_PRINT_BASE"
FEEDING_BATCH_COMMAND = "AUTO_FEEDING_BATCH"
FEEDING_BATCH_MACRO = "gcode_macro AUTO_FEEDING_BATCH"
PARK_COMMAND = "PARK_EXTRUDER"
# Park detector states. The stock firmware trusts them only when one tool is on the carrier and
# every other tool is in its dock; any other mix sends PARK_EXTRUDER into its forced-park recovery.
TOOL_ON_CARRIER = "ACTIVATE"
TOOL_IN_DOCK = "PARKED"
# A screen load or unload during a paused print is a refill, and the print needs its tool back.
PRINT_IN_PROGRESS_STATES = ("printing", "paused")
PARK_AXES = ("x", "y")

_log = logging.getLogger("bespok3d")


def tool_needs_parking(print_state: str, homed_axes: str, tool_states: list[str]) -> bool:
    """True when no print holds the tool, the carrier can move, and one known tool sits on it."""
    if print_state in PRINT_IN_PROGRESS_STATES:
        return False
    # PARK_EXTRUDER homes X and Y first when they are not homed: a move nobody asked for.
    if not all(axis in homed_axes for axis in PARK_AXES):
        return False
    return one_tool_on_carrier_rest_docked(tool_states)


def one_tool_on_carrier_rest_docked(tool_states: list[str]) -> bool:
    return (tool_states.count(TOOL_ON_CARRIER) == 1
            and tool_states.count(TOOL_IN_DOCK) == len(tool_states) - 1)


class U1ToolPark:
    """Wraps the stock cancel and the screen's feeding batch, and parks the tool after them."""

    def __init__(self, config: Any) -> None:
        self.printer = config.get_printer()
        self.reactor = self.printer.get_reactor()
        self.gcode = self.printer.lookup_object("gcode")
        self.feeding_batch_macro: Any = None
        self.stock_cancel: Any = None
        self.stock_feeding_batch: Any = None
        self.printer.register_event_handler("klippy:ready", self._handle_ready)

    def _handle_ready(self) -> None:
        # At ready every command exists, including the CANCEL_PRINT_BASE that the CANCEL_PRINT
        # macro's rename_existing creates during connect.
        self.stock_cancel = self._take_over(CANCEL_COMMAND, self.cmd_CANCEL_PRINT_BASE)
        self.feeding_batch_macro = self.printer.lookup_object(FEEDING_BATCH_MACRO, None)
        if self.feeding_batch_macro is None:
            _log.warning(
                "u1_tool_park: no %s, so loads and unloads do not park", FEEDING_BATCH_MACRO)
            return
        self.stock_feeding_batch = self._take_over(
            FEEDING_BATCH_COMMAND, self.cmd_AUTO_FEEDING_BATCH)

    def _take_over(self, command: str, handler: Any) -> Any:
        stock_handler = self.gcode.register_command(command, None)
        if stock_handler is None:
            _log.warning("u1_tool_park: no stock %s, so it does not park", command)
            return None
        self.gcode.register_command(command, handler)
        return stock_handler

    def cmd_CANCEL_PRINT_BASE(self, gcmd: Any) -> None:  # noqa: N802 - Klipper's cmd_<COMMAND> naming
        # CANCEL_PRINT calls this after its Z lift and before it turns the motors off, the same
        # spot where PRINT_END parks.
        self.stock_cancel(gcmd)
        self._park_tool_left_on_carrier(gcmd)

    def cmd_AUTO_FEEDING_BATCH(self, gcmd: Any) -> None:  # noqa: N802 - Klipper's cmd_<COMMAND> naming
        batch_was_running = self._feeding_batch_running()
        self.stock_feeding_batch(gcmd)
        # Only the batch's stop step turns a running batch off. The screen sends that stop more
        # than once, and the later ones find the batch already off.
        if not batch_was_running or self._feeding_batch_running():
            return
        self._park_tool_left_on_carrier(gcmd)

    def _feeding_batch_running(self) -> bool:
        return bool(self.feeding_batch_macro.variables.get("doing"))

    def _park_tool_left_on_carrier(self, gcmd: Any) -> None:
        eventtime = self.reactor.monotonic()
        if not tool_needs_parking(
                self._print_state(eventtime), self._homed_axes(eventtime), self._tool_states()):
            return
        try:
            self.gcode.run_script_from_command(PARK_COMMAND)
        except self.printer.command_error as park_error:
            # What follows the park still has to run: CANCEL_PRINT turns the heaters off next.
            gcmd.respond_info(f"u1_tool_park: the tool could not be parked: {park_error}")

    def _print_state(self, eventtime: float) -> str:
        return str(self.printer.lookup_object("print_stats").get_status(eventtime)["state"])

    def _homed_axes(self, eventtime: float) -> str:
        return str(self.printer.lookup_object("toolhead").get_status(eventtime)["homed_axes"])

    def _tool_states(self) -> list[str]:
        tools = self.printer.lookup_object("extruder_list", [])
        park_statuses = [tool.get_park_detector_status() for tool in tools]
        return [park_status["state"] for park_status in park_statuses if park_status is not None]


def load_config(config: Any) -> U1ToolPark:
    return U1ToolPark(config)
