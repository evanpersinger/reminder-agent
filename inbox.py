"""Pick up what I texted the bot, have Claude save it to my calendar, and reply."""

import json
import os
import subprocess
import sys
from datetime import datetime
from urllib.request import urlopen

from main import CALENDAR, ask_claude, send_text

TOOLS = f"{CALENDAR}list_calendars,{CALENDAR}create_event"
FAILED = "Couldn't save that. Text it again, or check ~/Library/Logs/reminder-agent.log"


def save_reminder(message: dict) -> str:
    # My Mac may have been asleep, so "tomorrow" has to count from when I sent it.
    sent = datetime.fromtimestamp(message["date"])
    try:
        return ask_claude(
            f"Evan texted this on {sent:%A, %B %d, %Y at %H:%M}:\n\n{message['text']}",
            "inbox.md",
            TOOLS,
        )
    except (RuntimeError, OSError, subprocess.TimeoutExpired) as error:
        print(error, file=sys.stderr)
        return FAILED


def main() -> None:
    token = os.environ["TELEGRAM_BOT_TOKEN"]
    chat_id = os.environ["TELEGRAM_CHAT_ID"]
    updates_url = f"https://api.telegram.org/bot{token}/getUpdates"
    with urlopen(updates_url, timeout=30) as response:
        updates = json.load(response)["result"]

    for update in updates:
        message = update.get("message", {})
        # Anyone can find the bot and message it, so only listen to me.
        is_mine = str(message.get("chat", {}).get("id")) == chat_id and "text" in message
        reply = save_reminder(message) if is_mine else None
        # Clears it from Telegram. Done after saving, so a crash can't lose a reminder.
        urlopen(f"{updates_url}?offset={update['update_id'] + 1}", timeout=30).close()
        if reply:
            send_text(token, chat_id, reply)


if __name__ == "__main__":
    main()
