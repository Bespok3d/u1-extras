# SPDX-FileCopyrightText: Copyright (C) 2026 unlucio and the Bespok3d contributors
# SPDX-License-Identifier: GPL-3.0-only
"""Just enough of Klipper to load u1_tool_park, matched to Snapmaker's u1-klipper."""

TOOL_ON_CARRIER = "ACTIVATE"
TOOL_PARKED = "PARKED"
REACTOR_TIME = 100.


class CommandError(Exception):
    pass


class ConfigError(Exception):
    pass


class FakeConfig:
    def __init__(self, printer):
        self.printer = printer

    def get_printer(self):
        return self.printer


class FakeReactor:
    def monotonic(self):
        return REACTOR_TIME


class FakeGCodeCommand:
    def __init__(self, gcode, commandline):
        self.gcode = gcode
        self.commandline = commandline

    def respond_info(self, message):
        self.gcode.responses.append("// " + message)


class FakeGCode:
    """gcode.py's handler table: registering None removes a command and hands back its handler."""

    def __init__(self):
        self.ready_gcode_handlers = {}
        self.responses = []
        self.scripts_run = []

    def register_command(self, command_name, handler):
        if handler is None:
            return self.ready_gcode_handlers.pop(command_name, None)
        if command_name in self.ready_gcode_handlers:
            raise ConfigError(f"gcode command {command_name} already registered")
        self.ready_gcode_handlers[command_name] = handler
        return None

    def run(self, commandline):
        command_name = commandline.split()[0]
        self.ready_gcode_handlers[command_name](FakeGCodeCommand(self, commandline))

    def run_script_from_command(self, script):
        self.scripts_run.append(script)
        self.run(script)


class FakeTool:
    """An extruder with its park detector; None stands for a tool without one."""

    def __init__(self, park_state):
        self.park_state = park_state

    def get_park_detector_status(self):
        if self.park_state is None:
            return None
        return {"state": self.park_state}


class FakeStatusObject:
    def __init__(self, status):
        self.status = status

    def get_status(self, eventtime):
        return self.status


class FakeFeedingBatchMacro:
    """gcode_macro AUTO_FEEDING_BATCH: SET_GCODE_VARIABLE swaps in a new variables dict."""

    def __init__(self, batch_running):
        self.variables = {"doing": batch_running}

    def set_batch_running(self, batch_running):
        self.variables = {**self.variables, "doing": batch_running}


class FakePrinter:
    def __init__(self):
        self.reactor = FakeReactor()
        self.gcode = FakeGCode()
        self.event_handlers = {}
        self.command_error = CommandError
        self.objects = {"gcode": self.gcode}

    def get_reactor(self):
        return self.reactor

    def lookup_object(self, name, default=CommandError):
        if name in self.objects:
            return self.objects[name]
        if default is CommandError:
            raise CommandError(f"Unknown config object '{name}'")
        return default

    def register_event_handler(self, event, callback):
        self.event_handlers.setdefault(event, []).append(callback)

    def send_event(self, event):
        for callback in self.event_handlers.get(event, []):
            callback()
