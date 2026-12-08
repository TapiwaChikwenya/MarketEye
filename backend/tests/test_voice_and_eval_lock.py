"""Voice TwiML escaping and the Postgres alert-evaluation lock.

These do not open Twilio or a database. Delivery status for a missing
Twilio client stays whatever send_sms/make_call already return.
"""
import asyncio
from types import SimpleNamespace

from app.core.config import settings
from app.services.notifications import notification_service, voice_twiml
from app.workers.alerts import EVALUATION_LOCK_KEY, evaluation_lock_key


def test_voice_twiml_escapes_ampersand_and_markup():
    spoken = 'AT&T is above $20 </Say><Hangup/><Say voice="alice">'
    xml = voice_twiml(spoken)
    assert xml.startswith("<Response><Say voice=\"Polly.Joanna\">")
    assert xml.endswith("</Say></Response>")
    assert "&amp;" in xml
    assert "<Hangup" not in xml
    assert xml.count("<Say") == 1


def test_voice_twiml_collapses_blank_messages():
    assert "MarketEye alert" in voice_twiml("   \x00\n  ")


def test_voice_twiml_caps_length():
    xml = voice_twiml("A" * 2000)
    inner = xml.split(">", 2)[2]
    spoken = inner.split("</Say>", 1)[0]
    assert spoken.endswith("...")
    assert len(spoken) == 500


def test_make_call_sends_escaped_twiml(monkeypatch):
    captured = {}

    class FakeCalls:
        def create(self, twiml, to, from_):
            captured["twiml"] = twiml
            captured["to"] = to
            captured["from"] = from_
            return SimpleNamespace(sid="CA123")

    monkeypatch.setattr(settings, "TWILIO_PHONE_NUMBER", "+15550001111")
    previous = notification_service.twilio_client
    notification_service.twilio_client = SimpleNamespace(calls=FakeCalls())
    try:
        result = asyncio.run(
            notification_service.make_call("+15550002222", "S&P 500 <alert>")
        )
    finally:
        notification_service.twilio_client = previous

    assert result["status"] == "sent"
    assert result["call_id"] == "CA123"
    assert "&amp;" in captured["twiml"]
    assert "&lt;" in captured["twiml"]
    assert captured["from"] == "+15550001111"


def test_evaluation_lock_is_postgres_only():
    assert evaluation_lock_key("postgresql") == EVALUATION_LOCK_KEY
    assert evaluation_lock_key("sqlite") is None
    assert evaluation_lock_key("mysql") is None
