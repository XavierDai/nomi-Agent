"""Start Nomi's shared backend with still-screenshot observation enabled."""
# SPDX-License-Identifier: Apache-2.0

import os
import runpy
from pathlib import Path


os.environ["AGENT_SCREEN_MODE"] = "screenshot"
runpy.run_path(
    str(Path(__file__).with_name("NomiAgent.py")),
    run_name="__main__",
)
