"""Tests run in a temporary home folder.

No test can touch the real settings or the instance file in ~/.retrohubby.
"""

import os
import tempfile
from pathlib import Path

REAL_HOME = Path.home()  # browsers for tests/browser.py stay installed here
_HOME = Path(tempfile.mkdtemp(prefix="smileyy-tests-home-"))
os.environ["HOME"] = str(_HOME)
os.environ["USERPROFILE"] = str(_HOME)
os.environ["APPDATA"] = str(_HOME / "AppData" / "Roaming")
os.environ["LOCALAPPDATA"] = str(_HOME / "AppData" / "Local")
os.environ["XDG_CONFIG_HOME"] = str(_HOME / ".config")
