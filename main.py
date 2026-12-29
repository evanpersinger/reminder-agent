"""Ask Claude what matters on the calendar today, then send it to me on Telegram."""

import os
import subprocess
import sys
import time
from datetime import date, datetime
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

ROOT = Path(__file__).parent
# One reminder per line, like "2026-12-31 email prof" or "2026-12-31 17:00 call dentist".
REMINDERS = ROOT / "reminders.txt"
CALENDAR = "mcp__claude_ai_Google_Calendar__"
FAILED = "reminder-agent broke this morning. Check ~/Library/Logs/reminder-agent.log"


def wait_until_awake() -> None:
    # A sleeping Mac wakes for a few seconds at a time with graphics off. launchd can start
    # this job then, and the calendar connection dies when the Mac goes back to sleep.
    command = ["pmset", "-g", "systemstate"]
    while "Graphics" not in subprocess.run(
        command, capture_output=True, text=True, check=True
    ).stdout:
        time.sleep(30)


def ask_claude(message: str, prompt: str, tools: str = "") -> str:
    result = subprocess.run(
        [
            "claude",
            "-p",
            f"It is {datetime.now():%A, %B %d, %Y at %H:%M}. {message}",
            "--system-prompt",
            (ROOT / prompt).read_text(),
            "--model",
            "sonnet",
            "--no-session-persistence",
            # Only the tools passed in are allowed, every other tool is refused.
            # Without ToolSearch, Claude loads every connected MCP tool upfront (6x the usage).
            "--tools",
            "ToolSearch",
            "--allowedTools",
            tools,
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
        check=False,
    )
    if result.returncode != 0 or not result.stdout.strip():
        raise RuntimeError(f"claude exited {result.returncode}: {result.stdout}{result.stderr}")
    return result.stdout.strip()


def send_text(token: str, chat_id: str, message: str) -> None:
    data = urlencode({"chat_id": chat_id, "text": message}).encode()
    urlopen(f"https://api.telegram.org/bot{token}/sendMessage", data, timeout=30).close()


def read_reminders() -> list[str]:
    lines = REMINDERS.read_text().splitlines() if REMINDERS.exists() else []
    return [line for line in lines if line.strip()]


def remove_reminders(done: list[str]) -> None:
    if done:
        REMINDERS.write_text("\n".join(line for line in read_reminders() if line not in done))


def alert_time(line: str) -> datetime | None:
    """When to ping for a reminder, or None if it only has a date."""
    try:
        return datetime.fromisoformat(line[:16])
    except ValueError:
        return None


def due_reminders() -> list[str]:
    # Includes past dates, so a day my Mac was off doesn't lose anything.
    return [line for line in read_reminders() if line[:10] <= date.today().isoformat()]


def morning_message(reminders: list[str]) -> str:
    texted = "\n".join(reminders) or "none"
    message = ask_claude(
        f"Write today's text. Reminders he texted you:\n{texted}",
        "prompt.md",
        f"{CALENDAR}list_calendars,{CALENDAR}list_events",
    )
    return f"{date.today():%A, %b %d}\n{message}"


def main() -> None:
    token = os.environ["TELEGRAM_BOT_TOKEN"]
    chat_id = os.environ["TELEGRAM_CHAT_ID"]
    wait_until_awake()
    due = due_reminders()
    try:
        message = morning_message(due)
    except (RuntimeError, OSError, subprocess.TimeoutExpired) as error:
        print(error, file=sys.stderr)
        message = FAILED
        due = []  # They weren't sent, so keep them for tomorrow.
    send_text(token, chat_id, message)
    # Ones with a time stay saved, inbox.py still has to ping for them.
    remove_reminders([line for line in due if not alert_time(line)])


if __name__ == "__main__":
    main()
