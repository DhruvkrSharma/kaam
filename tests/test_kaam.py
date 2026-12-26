"""Unit and integration tests for Kaam."""
import json
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import agent
import app as kaam_app
from errors import ParseError, Upstream
from normalize import iso_only, norm_text, resolve_date
from prompts import format_task_list, get_system_prompt


def test_norm_text_preserves_devanagari_and_converts_digits():
    assert norm_text("दूध लाना! १२३") == "दूध लाना 123"
    assert norm_text("  Kal   Subah!! ") == "kal subah"


def test_resolve_date():
    freeze = "2026-12-26"  # Saturday
    assert resolve_date("today", freeze) == "2026-12-26"
    assert resolve_date("tomorrow", freeze) == "2026-12-27"
    assert resolve_date("day after tomorrow", freeze) == "2026-12-28"
    assert resolve_date("in 3 days", freeze) == "2026-12-29"
    assert resolve_date("monday", freeze) == "2026-12-28"
    assert resolve_date("saturday", freeze) == "2027-01-02"
    assert resolve_date("2026-12-31", freeze) == "2026-12-31"
    assert resolve_date("someday", freeze) is None


def test_iso_only():
    assert iso_only("2026-12-26") is True
    assert iso_only("2026-02-30") is False
    assert iso_only("tomorrow") is False


def test_prompts():
    empty = format_task_list([])
    assert empty == "(no tasks)"
    p1 = get_system_prompt("v1", "2026-12-26", [])
    p2 = get_system_prompt("v2", "2026-12-26", [{"id": "t1", "title": "milk", "due": "2026-12-27", "done": False}])
    assert "Saturday" in p1
    assert "✓" not in p2 and "○ [t1] milk - Due: 2026-12-27" in p2


def test_parse_calls_native_and_fallback():
    native = {
        "choices": [
            {
                "message": {
                    "tool_calls": [
                        {
                            "function": {
                                "name": "add_task",
                                "arguments": json.dumps({"title": "doodh lana", "due": "2026-12-27"}),
                            }
                        }
                    ]
                }
            }
        ]
    }
    assert agent.parse_calls(native) == [
        {"tool": "add_task", "args": {"title": "doodh lana", "due": "2026-12-27"}}
    ]

    fallback = {
        "choices": [
            {
                "message": {
                    "content": 'Here is the call: {"tool": "list_tasks", "args": {}}'
                }
            }
        ]
    }
    assert agent.parse_calls(fallback) == [{"tool": "list_tasks", "args": {}}]


def test_plain_answer_is_a_reply_and_changes_nothing():
    def chat(content):
        return lambda messages, tools: ({"choices": [{"message": {"content": content}}]}, 5)

    tasks = [{"id": "t1", "title": "milk", "due": "2026-12-27", "done": False}]
    calls, store, msgs, _, _ = agent.run_agent("hello", "v2", "2026-12-26", tasks, chat("Haan, boliye!"))
    assert calls == [{"tool": "reply", "args": {"text": "Haan, boliye!"}}]
    assert store == tasks and msgs == []

    # An empty answer, or a tool call written out as text, is still an error
    for bad in ("", 'add_task(title="milk", due="2026-12-27")'):
        with pytest.raises(ParseError):
            agent.run_agent("x", "v2", "2026-12-26", [], chat(bad))


def test_run_agent_workflow_and_guardrails():
    def fake_add(messages, tools):
        return (
            {
                "choices": [
                    {
                        "message": {
                            "tool_calls": [
                                {
                                    "function": {
                                        "name": "add_task",
                                        "arguments": json.dumps({"title": "doodh lana", "due": "2026-12-27"}),
                                    }
                                }
                            ]
                        }
                    }
                ],
                "usage": {"total_tokens": 42},
            },
            15,
        )

    calls, store, msgs, ms, usage = agent.run_agent("kal doodh lana", "v2", "2026-12-26", [], fake_add)
    assert len(store) == 1
    assert store[0]["title"] == "doodh lana"
    assert store[0]["done"] is False
    assert ms == 15
    assert usage["total_tokens"] == 42

    # Non-ISO due raises ParseError
    def bad_due(messages, tools):
        return (
            {
                "choices": [
                    {
                        "message": {
                            "tool_calls": [
                                {
                                    "function": {
                                        "name": "add_task",
                                        "arguments": json.dumps({"title": "x", "due": "tomorrow"}),
                                    }
                                }
                            ]
                        }
                    }
                ]
            },
            5,
        )

    with pytest.raises(ParseError):
        agent.run_agent("x", "v2", "2026-12-26", [], bad_due)


def test_fastapi_endpoints(monkeypatch):
    kaam_app.SESS.clear()
    kaam_app.HITS.clear()
    kaam_app.DAY.update(date=None, n=0)

    client = TestClient(kaam_app.app)

    r_health = client.get("/health")
    assert r_health.status_code == 200
    assert r_health.json()["ok"] is True

    r_index = client.get("/")
    assert r_index.status_code == 200
    assert "Kaam" in r_index.text

    def mock_chat(messages, tools):
        return (
            {
                "choices": [
                    {
                        "message": {
                            "tool_calls": [
                                {
                                    "function": {
                                        "name": "draft_message",
                                        "arguments": json.dumps({"contact": "Riya", "body": "main late aaunga"}),
                                    }
                                }
                            ]
                        }
                    }
                ],
                "usage": {},
            },
            20,
        )

    monkeypatch.setattr(kaam_app.sarvam, "chat", mock_chat)
    r_turn = client.post("/turn", data={"text": "Riya ko bol do main late aaunga", "version": "v2"})
    assert r_turn.status_code == 200
    body = r_turn.json()
    assert body["messages"][0]["contact"] == "Riya"
    assert body["messages"][0]["wa_link"].startswith("https://wa.me/?text=")

    def mock_stt(path, language_code="hi-IN", mode=None, mime=None):
        return "Riya ko bol do main late aaunga", 30, {}

    monkeypatch.setattr(kaam_app.sarvam, "stt", mock_stt)
    r_audio = client.post(
        "/turn/audio",
        files={"file": ("clip.webm", b"fake-audio-bytes", "audio/webm")},
        data={"language_code": "hi-IN", "mode": "translit", "version": "v2"},
    )
    assert r_audio.status_code == 200
    assert r_audio.json()["telemetry"]["stt_ms"] == 30

    def mock_upstream_fail(messages, tools):
        raise Upstream("down")

    monkeypatch.setattr(kaam_app.sarvam, "chat", mock_upstream_fail)
    r_err = client.post("/turn", data={"text": "hello", "version": "v2"})
    assert r_err.status_code == 503
