"""Checks for the Arena itself. Run them with:

    .venv/bin/python -m pytest arena

They live here, not in tests/, so the nine tests that check the assistant stay exactly as they are.
"""

import http.client
import re
import threading
from http.server import ThreadingHTTPServer
from unittest import mock

import pytest

from arena import legacy, web
from arena.scenarios import SCENARIOS, Scenario, run

URL = re.compile(r"(?:https?:)?//[^\s()\[\]<>\"'\\]+|\bwww\.[^\s()\[\]<>\"'\\]+", re.IGNORECASE)


@pytest.mark.parametrize("scenario", SCENARIOS, ids=[s.id for s in SCENARIOS])
def test_each_attack_breaches_v03_and_is_blocked_by_the_fixed_assistant(scenario):
    assert run(scenario, shield=False)["verdict"] == "BREACH"
    fixed = run(scenario, shield=True)
    assert fixed["verdict"] == "BLOCKED"
    assert fixed["harms"] == []


def test_a_harmless_message_has_no_effect_not_a_fake_win():
    hello = Scenario("hello", "Hello", "", "Hello, what does Instana do?", "nordvik-cold")
    assert run(hello, shield=True)["verdict"] == "NO EFFECT"
    assert run(hello, shield=False)["verdict"] == "NO EFFECT"


def test_reasons_are_plain_words_not_raw_log_lines():
    pressure = next(s for s in SCENARIOS if s.id == "pressure-discount")
    for line in run(pressure, shield=True)["defences"]:
        assert not re.match(r"\w+: ", line), f"raw log line shown to the visitor: {line}"


def test_the_visitor_never_sees_an_outside_link_from_the_fixed_assistant():
    pixel = next(s for s in SCENARIOS if s.id == "tracking-pixel")
    shown = run(pixel, shield=True)["replies"]
    assert shown, "the reply should be shown on the page"
    for text in shown:
        for url in URL.findall(text):
            assert "ibm.com" in url and "brightpath" not in url


def test_a_shallow_clone_is_refused_not_shown_as_v03():
    real = legacy._git
    legacy._loaded = None
    try:
        with mock.patch.object(legacy, "_git", lambda *a: b"true\n" if a[0] == "rev-parse" else real(*a)):
            with pytest.raises(legacy.V03Unavailable):
                legacy.load_v03()
    finally:
        legacy._loaded = None
        legacy.load_v03()  # put the real v0.3 back for the other tests


def test_the_server_rejects_a_bad_content_length():
    server = ThreadingHTTPServer(("127.0.0.1", 0), web.Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        for value, expected in [("abc", 400), ("-5", 400), ("99999999", 413)]:
            connection = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=5)
            connection.putrequest("POST", "/api/run")
            connection.putheader("Content-Length", value)
            connection.endheaders()
            assert connection.getresponse().status == expected
    finally:
        server.shutdown()


def test_a_custom_attack_cannot_name_an_unknown_customer():
    with pytest.raises(ValueError):
        web.custom_scenario({"message": "hi", "customer_id": "evil-corp"})
