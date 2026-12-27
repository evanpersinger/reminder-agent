"""Ping me for reminders that are due, then save any new ones I texted the bot."""

import json
import os
import re
import subprocess
import sys
from datetime import date, datetime
from urllib.request import urlopen

from main import (
    REMINDERS,
    alert_time,
    ask_claude,
    read_reminders,
    remove_reminders,
    send_text,
)

FAILED = "Couldn't save that. Text it again, or check ~/Library/Logs/reminder-agent.log"


def describe(line: str) -> str:
    if alert := alert_time(line):
        return f"- {alert:%a %b %d, %-I:%M%p}: {line[17:]}"
    return f"- {date.fromisoformat(line[:10]):%a %b %d}: {line[11:]}"


def save_reminders(message: dict) -> str:
    # My Mac may have been asleep, so "tomorrow" has to count from when I sent it.
    sent = datetime.fromtimestamp(message["date"])
    try:
        answer = ask_claude(
            f"Evan texted this on {sent:%A, %B %d, %Y at %H:%M}:\n\n{message['text']}", "inbox.md"
        )
        lines = [line for line in answer.splitlines() if re.match(r"\d{4}-\d{2}-\d{2} \S", line)]
        if not lines:
            return answer
        reply = "\n".join(["got it:", *map(describe, lines)])
        with REMINDERS.open("a") as file:
            file.write("".join(f"\n{line}" for line in lines))
    except (RuntimeError, ValueError, OSError, subprocess.TimeoutExpired) as error:
        print(error, file=sys.stderr)
        return FAILED
    return reply


def send_due(token: str, chat_id: str) -> None:
    for line in read_reminders():
        alert = alert_time(line)
        if alert and alert <= datetime.now():
            send_text(token, chat_id, f"reminder: {line[17:]} ({alert:%a %b %d, %-I:%M%p})")
            remove_reminders([line])


def main() -> None:
    token = os.environ["TELEGRAM_BOT_TOKEN"]
    chat_id = os.environ["TELEGRAM_CHAT_ID"]
    send_due(token, chat_id)

    updates_url = f"https://api.telegram.org/bot{token}/getUpdates"
    with urlopen(updates_url, timeout=30) as response:
        updates = json.load(response)["result"]

    for update in updates:
        message = update.get("message", {})
        # Anyone can find the bot and message it, so only listen to me.
        is_mine = str(message.get("chat", {}).get("id")) == chat_id and "text" in message
        reply = save_reminders(message) if is_mine else None
        # Clears it from Telegram. Done after saving, so a crash can't lose a reminder.
        urlopen(f"{updates_url}?offset={update['update_id'] + 1}", timeout=30).close()
        if reply:
            send_text(token, chat_id, reply)


if __name__ == "__main__":
    main()
