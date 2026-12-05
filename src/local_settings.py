"""Read allowlisted local configuration and optionally launch the private copilot."""

import os
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]


def local_settings(names, path=ROOT / ".env"):
    """Read plain assignments, without shell execution or credential output."""
    settings = {key: "" for key in names}
    if path.is_file():
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            match = re.fullmatch(r"\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*?)\s*", line)
            if match and match[1] in settings:
                value = match[2]
                if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
                    value = value[1:-1]
                settings[match[1]] = value
    for key in names:
        settings[key] = os.getenv(key, settings[key]).strip()
        if any(ord(char) < 32 or ord(char) > 126 for char in settings[key]):
            raise ValueError(f"{key} must contain printable ASCII without control characters.")
    return settings


if __name__ == "__main__":
    try:
        configured = local_settings(("GENAI_API_KEY", "GENAI_MODEL"))
        if any(" " in value for value in configured.values()):
            raise ValueError("Purdue key and model ID must not contain spaces.")
    except (OSError, ValueError):
        raise SystemExit("Could not load local Purdue settings. Check the assignment format in your private file.")
    os.execve(sys.executable, [sys.executable, "-m", "streamlit", "run", str(ROOT / "app.py")],
              dict(os.environ, **{name: value for name, value in configured.items() if value}))
