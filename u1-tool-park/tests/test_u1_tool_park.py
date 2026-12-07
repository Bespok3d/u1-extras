# SPDX-FileCopyrightText: Copyright (C) 2026 unlucio and the Bespok3d contributors
# SPDX-License-Identifier: GPL-3.0-only
import pytest
from conftest import BATCH_DOING, BATCH_START, BATCH_STOP
from extras.u1_tool_park import tool_needs_parking
from klipper_fakes import TOOL_ON_CARRIER, TOOL_PARKED

ALL_PARKED = (TOOL_PARKED, TOOL_PARKED)
UNKNOWN_ONLY = ("UNKNOWN", TOOL_PARKED)
ON_CARRIER_AND_UNKNOWN = (TOOL_ON_CARRIER, "UNKNOWN")
TWO_ON_CARRIER = (TOOL_ON_CARRIER, TOOL_ON_CARRIER)


def test_cancel_parks_the_tool_after_the_stock_cancel(make_bench):
    bench = make_bench()
    bench.run_gcode("CANCEL_PRINT_BASE")
    assert bench.events == ["cancel", "park"]


@pytest.mark.parametrize("bench_state", [
    {"tool_states": ALL_PARKED},
    {"tool_states": UNKNOWN_ONLY},
    {"tool_states": ON_CARRIER_AND_UNKNOWN},
    {"tool_states": TWO_ON_CARRIER},
    {"tool_states": (None, None)},
    {"homed_axes": "z"},
    {"homed_axes": "x"},
])
def test_cancel_does_not_park_when_parking_is_not_needed_or_safe(make_bench, bench_state):
    bench = make_bench(**bench_state)
    bench.run_gcode("CANCEL_PRINT_BASE")
    assert bench.events == ["cancel"]


def test_the_end_of_a_feeding_batch_parks_the_tool(make_bench):
    bench = make_bench()
    for commandline in (BATCH_START, BATCH_DOING, BATCH_DOING, BATCH_STOP):
        bench.run_gcode(commandline)
    assert bench.events == [BATCH_START, BATCH_DOING, BATCH_DOING, BATCH_STOP, "park"]


def test_the_screens_repeated_stops_park_only_once(make_bench):
    bench = make_bench(batch_running=True)
    for _ in range(3):
        bench.run_gcode(BATCH_STOP)
    assert bench.events.count("park") == 1


def test_a_stop_without_a_running_batch_does_not_park(make_bench):
    bench = make_bench()
    bench.run_gcode(BATCH_STOP)
    assert "park" not in bench.events


@pytest.mark.parametrize("print_state", ["printing", "paused"])
def test_a_refill_during_a_print_leaves_the_tool_alone(make_bench, print_state):
    bench = make_bench(batch_running=True, print_state=print_state)
    bench.run_gcode(BATCH_STOP)
    assert "park" not in bench.events


def test_a_failed_park_is_reported_and_the_cancel_carries_on(make_bench):
    bench = make_bench(park_fails=True)
    bench.run_gcode("CANCEL_PRINT_BASE")
    assert bench.events == ["cancel"]
    assert bench.responses == [
        "// u1_tool_park: the tool could not be parked: Extruder park failed"]


def test_no_stock_cancel_leaves_the_feeding_batch_wrapped(make_bench):
    bench = make_bench(has_cancel=False, batch_running=True)
    assert "CANCEL_PRINT_BASE" not in bench.printer.gcode.ready_gcode_handlers
    bench.run_gcode(BATCH_STOP)
    assert bench.events == [BATCH_STOP, "park"]


def test_no_feeding_batch_macro_leaves_the_stock_command_untouched(make_bench):
    bench = make_bench(has_batch_macro=False)
    handlers = bench.printer.gcode.ready_gcode_handlers
    assert handlers["AUTO_FEEDING_BATCH"] == bench.stock_feeding_batch
    bench.run_gcode("CANCEL_PRINT_BASE")
    assert bench.events == ["cancel", "park"]


@pytest.mark.parametrize(("print_state", "homed_axes", "tool_states", "expected"), [
    ("standby", "xyz", [TOOL_ON_CARRIER], True),
    ("cancelled", "xy", [TOOL_PARKED, TOOL_ON_CARRIER], True),
    ("complete", "xyz", [TOOL_ON_CARRIER], True),
    ("error", "xyz", [TOOL_ON_CARRIER], True),
    ("printing", "xyz", [TOOL_ON_CARRIER], False),
    ("paused", "xyz", [TOOL_ON_CARRIER], False),
    ("standby", "", [TOOL_ON_CARRIER], False),
    ("standby", "xyz", [TOOL_PARKED], False),
    ("standby", "xyz", [], False),
    ("standby", "xyz", [TOOL_ON_CARRIER, "UNKNOWN"], False),
    ("standby", "xyz", [TOOL_ON_CARRIER, TOOL_ON_CARRIER, TOOL_PARKED], False),
])
def test_tool_needs_parking(print_state, homed_axes, tool_states, expected):
    assert tool_needs_parking(print_state, homed_axes, tool_states) is expected
