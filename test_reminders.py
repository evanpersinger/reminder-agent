"""Covers the parts where a bug would quietly lose a reminder. Claude and Telegram are faked."""

import io
import json
import subprocess
from datetime import datetime, timedelta

import pytest

import inbox
import main

ME = 42
STRANGER = 99


def at(**offset: int) -> str:
    return f"{datetime.now() + timedelta(**offset):%Y-%m-%d %H:%M}"


def fake_texts(monkeypatch, *texts: tuple[int, str]) -> None:
    updates = [
        {"update_id": i, "message": {"chat": {"id": chat}, "date": 0, "text": text}}
        for i, (chat, text) in enumerate(texts)
    ]
    body = json.dumps({"result": updates}).encode()
    monkeypatch.setattr(inbox, "urlopen", lambda url, timeout: io.BytesIO(body))


def claude_crashes(*args) -> str:
    raise RuntimeError("claude broke")


@pytest.fixture
def sent(monkeypatch, tmp_path) -> list[str]:
    """Every message the bot would have sent."""
    messages: list[str] = []
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "token")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", str(ME))
    for module in (main, inbox):
        monkeypatch.setattr(module, "REMINDERS", tmp_path / "reminders.txt")
        monkeypatch.setattr(module, "send_text", lambda token, chat, text: messages.append(text))
    monkeypatch.setattr(main, "wait_until_awake", lambda: None)
    fake_texts(monkeypatch)
    return messages


def test_waits_until_the_mac_is_fully_awake(monkeypatch):
    states = iter(["CPU Network", "CPU Network", "CPU Graphics Audio Network"])
    naps: list[int] = []
    monkeypatch.setattr(
        main.subprocess,
        "run",
        lambda command, **kwargs: subprocess.CompletedProcess(command, 0, stdout=next(states)),
    )
    monkeypatch.setattr(main.time, "sleep", naps.append)
    main.wait_until_awake()
    assert len(naps) == 2


def test_saves_a_reminder_i_text(monkeypatch, sent):
    fake_texts(monkeypatch, (ME, "email prof thursday"))
    monkeypatch.setattr(inbox, "ask_claude", lambda *args: "2026-12-31 email prof")
    inbox.main()
    assert main.read_reminders() == ["2026-12-31 email prof"]
    assert sent == ["got it:\n- Thu Dec 31: email prof"]


def test_ignores_texts_from_anyone_else(monkeypatch, sent):
    fake_texts(monkeypatch, (STRANGER, "email prof thursday"))
    monkeypatch.setattr(inbox, "ask_claude", lambda *args: pytest.fail("read a stranger's text"))
    inbox.main()
    assert main.read_reminders() == []
    assert sent == []


def test_timed_reminder_goes_off_at_its_time_and_not_before(sent):
    due, later = f"{at(minutes=-1)} call dentist", f"{at(minutes=5)} stretch"
    main.REMINDERS.write_text(f"{due}\n{later}")
    inbox.main()
    assert len(sent) == 1
    assert "call dentist" in sent[0]
    assert main.read_reminders() == [later]


def test_reminder_stays_saved_if_sending_fails(monkeypatch, sent):
    def offline(*args):
        raise OSError("offline")

    monkeypatch.setattr(inbox, "send_text", offline)
    due = f"{at(minutes=-1)} call dentist"
    main.REMINDERS.write_text(due)
    with pytest.raises(OSError):
        inbox.main()
    assert main.read_reminders() == [due]


def test_morning_message_clears_notes_but_keeps_timed_and_future_ones(monkeypatch, sent):
    # The first note is left over from a day my Mac was off.
    old, today = f"{at(days=-1)[:10]} buy milk", f"{at()[:10]} do laundry"
    timed, future = f"{at()[:10]} 23:59 call mom", f"{at(days=3)[:10]} email prof"
    main.REMINDERS.write_text(f"{old}\n{today}\n{timed}\n{future}")
    monkeypatch.setattr(main, "morning_message", lambda reminders: "\n".join(reminders))
    main.main()
    assert sent == [f"{old}\n{today}\n{timed}"]
    assert main.read_reminders() == [timed, future]


def test_nothing_is_lost_if_claude_crashes_in_the_morning(monkeypatch, sent):
    today = f"{at()[:10]} do laundry"
    main.REMINDERS.write_text(today)
    monkeypatch.setattr(main, "morning_message", claude_crashes)
    main.main()
    assert sent == [main.FAILED]
    assert main.read_reminders() == [today]


def test_tells_me_if_a_text_could_not_be_saved(monkeypatch, sent):
    fake_texts(monkeypatch, (ME, "email prof thursday"))
    monkeypatch.setattr(inbox, "ask_claude", claude_crashes)
    inbox.main()
    assert sent == [inbox.FAILED]


def test_a_title_starting_with_a_number_is_not_a_time():
    assert main.alert_time("2026-12-31 1000 pushups") is None
    assert main.alert_time("2026-12-31 17:00 call dentist") == datetime(2026, 12, 31, 17)
