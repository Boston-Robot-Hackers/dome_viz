#!/usr/bin/env python3
# test_page_scripts — the page's JavaScript, checked without opening the page
# Author: Pito Salas and Claude Code
# Version: 1
# Created: 2026-12-30
# Updated: 2026-12-30
# Open Source Under MIT license
"""Nothing else in the suite reads the page's JavaScript, so a light the bridge
sends but the page cannot name, or a script that does not parse, was only found
by opening the page.

Two checks. The first reads `lights.js` as text and runs anywhere. The second
asks a headless Firefox, through geckodriver's WebDriver port, to compile each
script with `new Function`, which parses it and does not run it; it is skipped
where Firefox or geckodriver is absent, as on the robot's Pi."""

import json
import pathlib
import re
import shutil
import socket
import subprocess
import time
import urllib.request

import pytest

from dome_viz.function_lights import LIGHTS

STATIC = pathlib.Path(__file__).resolve().parents[1] / "static"
DRIVER_START_S = 20.0
REPLY_TIMEOUT_S = 60.0
COMPILE_EACH = """
const errors = {};
for (const [name, text] of Object.entries(arguments[0])) {
  try { new Function(text); } catch (error) { errors[name] = String(error); }
}
return errors;
"""


def names_in_lights_js() -> set:
    """The keys of the `NAMES` table in `lights.js`."""
    block = re.search(r"const NAMES = \{(.*?)\};", script_sources()["lights.js"], re.S)
    return set(re.findall(r"(\w+):", block.group(1)))


def script_sources() -> dict:
    return {path.name: path.read_text() for path in sorted(STATIC.glob("*.js"))}


def webdriver(port: int, method: str, path: str, body: dict | None = None):
    request = urllib.request.Request(  # noqa: S310 — a fixed local http address
        f"http://127.0.0.1:{port}{path}",
        method=method,
        data=None if body is None else json.dumps(body).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=REPLY_TIMEOUT_S) as reply:  # noqa: S310
        return json.load(reply)["value"]


def free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


def is_ready(port: int) -> bool:
    try:
        webdriver(port, "GET", "/status")
    except OSError:
        return False
    return True


def wait_until_ready(port: int) -> None:
    deadline = time.monotonic() + DRIVER_START_S
    while not is_ready(port):
        if time.monotonic() > deadline:
            raise TimeoutError(f"geckodriver did not answer on port {port}")
        time.sleep(0.1)


@pytest.fixture(scope="module")
def compile_in_firefox():
    """Returns a function from {name: source} to {name: syntax error}."""
    if not (shutil.which("firefox") and shutil.which("geckodriver")):
        pytest.skip("needs firefox and geckodriver")
    port = free_port()
    driver = subprocess.Popen(  # noqa: S603 — a fixed command, no shell
        [shutil.which("geckodriver"), "--port", str(port)],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        wait_until_ready(port)
        headless = {"moz:firefoxOptions": {"args": ["-headless"]}}
        session = webdriver(
            port, "POST", "/session", {"capabilities": {"alwaysMatch": headless}}
        )
        session_path = f"/session/{session['sessionId']}"

        def compile_each(sources: dict) -> dict:
            body = {"script": COMPILE_EACH, "args": [sources]}
            return webdriver(port, "POST", f"{session_path}/execute/sync", body)

        yield compile_each
        webdriver(port, "DELETE", session_path)
    finally:
        driver.terminate()
        driver.wait(timeout=10)


def test_lights_js_names_every_light_the_bridge_sends():
    assert set(LIGHTS) <= names_in_lights_js()


def test_every_script_of_the_page_parses(compile_in_firefox):
    sources = script_sources()
    assert "lights.js" in sources
    assert compile_in_firefox(sources) == {}


def test_a_script_that_does_not_parse_is_reported(compile_in_firefox):
    sources = {"broken.js": "const half = ;", "whole.js": "const whole = 1;"}
    assert set(compile_in_firefox(sources)) == {"broken.js"}
