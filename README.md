# reminder-agent

Texts me each morning with what matters on my Google Calendar. Claude Code reads the calendar and decides what's worth mentioning, and a short Python script sends it through a Telegram bot.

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
