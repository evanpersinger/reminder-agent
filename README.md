# reminder-agent

[![CI](https://github.com/evanpersinger/reminder-agent/actions/workflows/ci.yml/badge.svg)](https://github.com/evanpersinger/reminder-agent/actions/workflows/ci.yml)

Texts me each morning with what matters on my Google Calendar. Claude Code reads the calendar and decides what's worth mentioning, and a short Python script sends it through a Telegram bot.

I can also text the bot something like "remind me to email my prof Thursday". It saves that as a dated note in `reminders.txt`, and Thursday's message includes it. If I give it a time, like "at 5pm" or "in 20 minutes", it also messages me then. It only ever reads my calendar, it never adds to it.

## Setup

Needs a Mac, a Telegram account, [uv](https://docs.astral.sh/uv/), and Claude Code with the Google Calendar connector signed in.

1. Run `uv sync`.
2. In Telegram, message `@BotFather`, send `/newbot`, and follow the steps to get a bot token.
3. Open the new bot's chat and send it any message. Bots can't message you first.
4. Open `https://api.telegram.org/bot<token>/getUpdates` in a browser and copy the number after `"chat":{"id":`.
5. Copy `.env.example` to `.env` and fill in the token and chat ID. Keep the token private, anyone who has it can control the bot.

## Run it

Send the text now:

```bash
uv run --env-file .env main.py
```

See what it would say without sending anything:

```bash
uv run python -c "import main; print(main.morning_message(main.due_reminders()))"
```

Send any timed reminders that are due and check for new texts now:

```bash
uv run --env-file .env inbox.py
```

To change what it texts about or how it sounds, edit `prompt.md`. To change how it saves reminders, edit `inbox.md`. To see, change or delete saved reminders, open `reminders.txt`.

## Tests

```bash
uv run pytest
```

They use a fake Claude and a fake Telegram, so they're free and never send anything. GitHub Actions runs them on every push.

## Run it on a schedule

There are two `launchd` jobs:

- `com.evan.reminder-agent` sends the message every morning at 7.
- `com.evan.reminder-agent-inbox` sends timed reminders and checks for new texts every minute. It only uses Claude when there's a new text.

The paths in both `.plist` files are absolute, so update them if the folder moves.

Turn one on:

```bash
cp com.evan.reminder-agent.plist ~/Library/LaunchAgents/
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.evan.reminder-agent.plist
```

Trigger it right away, to test:

```bash
launchctl kickstart gui/$(id -u)/com.evan.reminder-agent
```

Turn it off:

```bash
launchctl bootout gui/$(id -u)/com.evan.reminder-agent
rm ~/Library/LaunchAgents/com.evan.reminder-agent.plist
```

For the other one, use `com.evan.reminder-agent-inbox` in the same commands.

If the Mac is asleep, both catch up on wake. The morning message waits for a full wake, so if the lid is closed at 7, it comes when I open it. If it's shut down at 7, that day's message is skipped. Telegram drops texts nobody has picked up after 24 hours. Errors go to `~/Library/Logs/reminder-agent.log`.
