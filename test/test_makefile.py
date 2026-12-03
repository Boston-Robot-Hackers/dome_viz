#!/usr/bin/env python3
# test_makefile — the make targets run in a terminal that sourced no workspace
# Author: Pito Salas and Claude Code
# Version: 1
# Created: 2026-12-03
# Updated: 2026-12-03
# Open Source Under MIT license
"""Runs the real Makefile in a throwaway workspace.

Its `install/setup.bash` puts stub `bl` and `ros2` commands on the PATH, so
nothing is launched. The stubs are reachable only by sourcing that file, as
`bl` is in a fresh terminal.
"""

import shutil
import subprocess
from pathlib import Path

import pytest

MAKEFILE = Path(__file__).parent.parent / "Makefile"
BARE_ENV = {"PATH": "/usr/bin:/bin"}


def write_stub(path: Path, body: str):
    path.write_text(f"#!/bin/bash\n{body}\n")
    path.chmod(0o755)


@pytest.fixture
def workspace(tmp_path):
    package = tmp_path / "src" / "dome_viz"
    stubs = tmp_path / "stubs"
    install = tmp_path / "install"
    for folder in (package, stubs, install):
        folder.mkdir(parents=True)
    shutil.copy(MAKEFILE, package)
    write_stub(stubs / "bl", f'echo "$@" >> "{tmp_path}/launched"')
    write_stub(stubs / "ros2", "echo /map")
    (install / "setup.bash").write_text(f'export PATH="{stubs}:$PATH"\n')
    return tmp_path


def run_make(workspace: Path, target: str) -> int:
    """Run a target from outside the package; return make's exit status."""
    command = ["make", "-C", str(workspace / "src" / "dome_viz"), target]
    return subprocess.run(
        command, env=BARE_ENV, cwd="/", capture_output=True, timeout=20
    ).returncode


def launched(workspace: Path) -> str:
    log = workspace / "launched"
    return log.read_text().strip() if log.exists() else ""


@pytest.mark.parametrize(
    ("target", "launch"),
    [
        ("view", "dome_viz remote.launch.py"),
        ("drive", "dome_viz remote.launch.py --teleop True"),
    ],
)
def test_live_targets_source_the_workspace(workspace, target, launch):
    assert run_make(workspace, target) == 0
    assert launched(workspace) == launch


@pytest.mark.parametrize("target", ["view", "drive"])
def test_live_targets_refuse_while_a_clock_is_published(workspace, target):
    write_stub(workspace / "stubs" / "ros2", "echo /clock")
    assert run_make(workspace, target) != 0
    assert launched(workspace) == ""


def test_unbuilt_workspace_is_an_error(workspace):
    (workspace / "install" / "setup.bash").unlink()
    assert run_make(workspace, "view") != 0
    assert launched(workspace) == ""
