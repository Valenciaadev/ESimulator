import os
from pathlib import Path


def profile_dir():
    return Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "ESimulator"
