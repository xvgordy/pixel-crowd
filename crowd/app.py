"""Opens the Pixel Crowd window."""

from __future__ import annotations

import fcntl
import os
import sys
import threading
from pathlib import Path

from .api import Api, make_bridge
from .secrets import KeychainSecrets

DATA = Path.home() / "Library/Application Support/Pixel Crowd"


def web_page() -> Path:
    return Path(__file__).resolve().parent / "web" / "index.html"


def stay_awake(show) -> None:
    """macOS slows down apps it cannot see, and turns the screen off. Neither may happen in the middle of a set."""
    import time
    import Foundation as F
    info = F.NSProcessInfo.processInfo()
    keep = [info.beginActivityWithOptions_reason_(F.NSActivityUserInitiatedAllowingIdleSystemSleep | F.NSActivityLatencyCritical, "The crowd follows the music")]
    screen = None
    while True:
        on = bool(show.playing)
        if on and screen is None:
            screen = info.beginActivityWithOptions_reason_(F.NSActivityUserInitiated | F.NSActivityIdleDisplaySleepDisabled, "A set is being played")
        elif not on and screen is not None:
            info.endActivity_(screen)
            screen = None
        time.sleep(10)
        del keep[1:]


def main() -> int:
    import webview
    DATA.mkdir(parents=True, exist_ok=True)
    fd = os.open(DATA / "running.lock", os.O_CREAT | os.O_RDWR, 0o600)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        return 0  # already open
    if not web_page().exists():
        print("The screens are missing.", file=sys.stderr)
        return 1
    api = Api(DATA, KeychainSecrets())
    window = webview.create_window("Pixel Crowd", web_page().as_uri(), js_api=make_bridge(api), width=1360, height=860, min_size=(980, 660), background_color="#17121C", text_select=False)
    api.on_big = window.toggle_fullscreen
    webview.settings["OPEN_EXTERNAL_LINKS_IN_BROWSER"] = True
    threading.Thread(target=stay_awake, args=(api.show,), daemon=True).start()
    webview.start(api.begin, private_mode=True)
    api._keep_set()
    api.show.stop()
    return 0
