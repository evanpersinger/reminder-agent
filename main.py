"""Ask Claude what matters on the calendar today, then send it to me on Telegram."""

import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

CALENDAR = "mcp__claude_ai_Google_Calendar__"
READ_ONLY = f"{CALENDAR}list_calendars,{CALENDAR}list_events"
FAILED = "reminder-agent broke this morning. Check ~/Library/Logs/reminder-agent.log"


def ask_claude(
    message: str = "Write today's text.", prompt: str = "prompt.md", tools: str = READ_ONLY
) -> str:
    result = subprocess.run(
        [
            "claude",
            "-p",
            f"It is {datetime.now():%A, %B %d, %Y at %H:%M}. {message}",
            "--system-prompt",
            (Path(__file__).parent / prompt).read_text(),
            "--model",
            "sonnet",
            "--no-session-persistence",
            # Only the calendar tools passed in are allowed, every other tool is refused.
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
    )
    if result.returncode != 0 or not result.stdout.strip():
        raise RuntimeError(f"claude exited {result.returncode}: {result.stdout}{result.stderr}")
    return result.stdout.strip()


def send_text(token: str, chat_id: str, message: str) -> None:
    data = urlencode({"chat_id": chat_id, "text": message}).encode()
    urlopen(f"https://api.telegram.org/bot{token}/sendMessage", data, timeout=30).close()


def main() -> None:
    token = os.environ["TELEGRAM_BOT_TOKEN"]
    chat_id = os.environ["TELEGRAM_CHAT_ID"]
    try:
        message = ask_claude()
    except (RuntimeError, OSError, subprocess.TimeoutExpired) as error:
        print(error, file=sys.stderr)
        message = FAILED
    send_text(token, chat_id, message)


if __name__ == "__main__":
    main()
