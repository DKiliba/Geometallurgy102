"""Backward-compatible entry point — use danalytica_analytics.py instead.

Always loads the analytics file that sits next to this script, so the folder
can be copied to another computer without a fixed drive path.
"""

import os
import runpy
from pathlib import Path

ROOT = Path(__file__).resolve().parent
os.chdir(ROOT)
TARGET = ROOT / "danalytica_analytics.py"
if not TARGET.is_file():
    raise FileNotFoundError(
        f"danalytica_analytics.py was not found next to this file:\n{ROOT}"
    )
runpy.run_path(str(TARGET), run_name="__main__")
