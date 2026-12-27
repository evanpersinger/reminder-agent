"""Ask Claude what matters on the calendar today, then text it to me."""

import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

PROMPT = Path(__file__).parent / "prompt.md"
CALENDAR = "mcp__claude_ai_Google_Calendar__"
FAILED = "reminder-agent broke this morning. Check ~/Library/Logs/reminder-agent.log"

SEND_SCRIPT = """
on run {phone, message}
    tell application "Messages"
        send message to participant phone of (first account whose service type = iMessage)
    end tell
end run
"""


def ask_claude() -> str:
    result = subprocess.run(
        [
            "claude",
            "-p",
            f"It is {datetime.now():%A, %B %d, %Y at %H:%M}. Write today's text.",
            "--system-prompt",
            PROMPT.read_text(),
            "--model",
            "sonnet",
            "--no-session-persistence",
            # Read-only calendar access, every other tool is refused.
            "--tools",
            "",
            "--allowedTools",
            f"{CALENDAR}list_calendars,{CALENDAR}list_events",
            "--permission-mode",
            "dontAsk",
            # Keep my global hooks, CLAUDE.md and memory out of the text.
            # --setting-sources "" would be simpler, but it hides the calendar connector.
            "--settings",
            '{"disableAllHooks": true}',
        ],
        env=os.environ
        | {"CLAUDE_CODE_DISABLE_CLAUDE_MDS": "1", "CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1"},
        capture_output=True,
        text=True,
        timeout=300,
    )
    if result.returncode != 0 or not result.stdout.strip():
        raise RuntimeError(f"claude exited {result.returncode}: {result.stdout}{result.stderr}")
    return result.stdout.strip()


def send_text(phone: str, message: str) -> None:
    subprocess.run(["osascript", "-e", SEND_SCRIPT, phone, message], check=True, timeout=60)


def main() -> None:
    phone = os.environ["REMINDER_PHONE"]
    try:
        message = ask_claude()
    except (RuntimeError, OSError, subprocess.TimeoutExpired) as error:
        print(error, file=sys.stderr)
        message = FAILED
    send_text(phone, message)


if __name__ == "__main__":
    main()
