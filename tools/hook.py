"""Optional Stop hook. Purely advisory, off until registered by the user."""

import json
import os
from pathlib import Path
import subprocess
import sys


def main():
    if os.getenv("WORKSPACE_HOOK_DISABLED") == "1":
        return
    # The event can include private text. Never persist it or pass it to the CLI.
    event = json.load(sys.stdin)
    if not isinstance(event, dict) or event.get("hook_event_name") != "Stop":
        return
    try:
        result = subprocess.run(
            [sys.executable, "-B", Path(__file__).with_name("agent.py"), "check"],
            capture_output=True, stdin=subprocess.DEVNULL, timeout=5)
        if not result.returncode:
            return
        message = "Workspace checks failed. Review python -B tools/agent.py check."
    except subprocess.TimeoutExpired:
        message = "Workspace checks timed out. Run python -B tools/agent.py check separately."
    print(json.dumps({"systemMessage": message}))


if __name__ == "__main__":
    main()
