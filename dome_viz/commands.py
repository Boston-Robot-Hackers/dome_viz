#!/usr/bin/env python3
# commands — the names of the command bank's commands, read from a page (F19)
# Author: Pito Salas and Claude Code
# Version: 1
# Created: 2026-12-17
# Updated: 2026-12-17
# Open Source Under MIT license
"""Every command a page can send, and the check on one that arrives.

`BridgeNode.on_command` hands each to the module that carries it out.
"""

SURVEY_COMMANDS = ("start_survey", "stop_survey")
SAVE_MAP = "save_map"
COMMANDS = (*SURVEY_COMMANDS, SAVE_MAP)


def command_of(message: dict) -> str:
    """The command a page's `{"type": "command", "name": ...}` names; raises if
    it names none of `COMMANDS`."""
    name = message["name"]
    if name not in COMMANDS:
        raise ValueError(f"not a command: {name!r}")
    return name
