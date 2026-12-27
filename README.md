# reminder-agent

Texts me each morning with what matters on my Google Calendar. Claude Code reads the calendar and decides what's worth mentioning, and a short Python script sends it as an iMessage.

## Setup

Needs a Mac signed in to iMessage, [uv](https://docs.astral.sh/uv/), and Claude Code with the Google Calendar connector signed in.

1. Run `uv sync`.
2. Copy `.env.example` to `.env` and set `REMINDER_PHONE` to the number to text, like `+15195550123`.

## Run it

Send the text now:

```bash
uv run --env-file .env main.py
```

See what it would say without sending anything:

```bash
uv run python -c "import main; print(main.ask_claude())"
```

To change what it texts about or how it sounds, edit `prompt.md`.

## Run it every morning at 8

The paths in `com.evan.reminder-agent.plist` are absolute, so update them if the folder moves.

Turn it on:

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

If the Mac is asleep at 8, it runs on wake. If it's shut down, that day is skipped. Errors go to `~/Library/Logs/reminder-agent.log`.
