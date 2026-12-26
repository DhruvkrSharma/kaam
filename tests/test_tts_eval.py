"""Offline regression tests for the TTS evaluation harness."""

import json
import os
import shutil
import subprocess
import tempfile
from collections import Counter
from pathlib import Path

import pytest
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tts-eval"))

from metrics import _qty, cer, norm, should_flag, wer
import generate
import score
import tts_adapter
from score import LANG

ROOT = Path(__file__).resolve().parents[1]
HOOK = ROOT / "tts-eval" / "hooks" / "pre-commit"


def test_norm_preserves_devanagari_marks_and_converts_digits():
    assert norm("कि, क़! १२३") == "कि क़ 123"


def test_qty_scales_and_recurses_for_large_numbers():
    assert _qty(1234567) == "one million two hundred thirty four thousand five hundred sixty seven"
    assert _qty(123456789012345)


def test_wrong_digit_is_low_wer_but_flagged():
    reference = "Use OTP 123456 now please"
    hypothesis = "Use OTP 123457 now please"
    word_error = wer(reference, hypothesis)
    assert word_error <= 0.2
    assert cer(reference, hypothesis) <= 0.15
    assert should_flag("numbers", reference, hypothesis, word_error, cer(reference, hypothesis))
    assert should_flag("control", reference, "Use OTP 123457 now please", 0, 0.01)


def test_core_dataset_has_eight_items_per_category():
    cases = [json.loads(line) for line in (ROOT / "tts-eval" / "cases.jsonl").read_text(encoding="utf-8").splitlines()]
    assert len(cases) == 40
    assert Counter(case["category"] for case in cases) == {
        "numbers": 8, "codeswitch": 8, "names": 8, "long": 8, "control": 8,
    }
    assert all(set(case) == {"id", "category", "language", "text"} for case in cases)
    assert all(case["language"] in {"hi", "hinglish", "en"} for case in cases)


def test_hindi_gold_uses_non_translit_stt_and_probes_are_separate():
    assert LANG["hi"] == ("hi-IN", None)
    probes = [json.loads(line) for line in (ROOT / "tts-eval" / "probes.jsonl").read_text(encoding="utf-8").splitlines()]
    assert len([probe for probe in probes if probe["category"] == "repeat-run"]) == 5
    assert {probe["category"] for probe in probes} >= {"script-pair", "acronyms-symbols", "punctuation", "repeat-run"}


def test_generation_cache_makes_no_call_and_preserves_latency(tmp_path, monkeypatch):
    monkeypatch.setattr(generate, "ROOT", tmp_path)
    (tmp_path / "cases.jsonl").write_text(json.dumps({"id": "cached-01", "category": "control", "language": "en", "text": "Hello."}) + "\n")
    (tmp_path / "probes.jsonl").write_text("")
    (tmp_path / "audio").mkdir()
    (tmp_path / "audio" / "cached-01.mp3").write_bytes(b"audio")
    (tmp_path / "results").mkdir()
    old_record = {"id": "cached-01", "category": "control", "language": "en", "audio_file": "cached-01.mp3", "format": "mp3", "latencies_ms": [321], "errors": []}
    (tmp_path / "results" / "generation.jsonl").write_text(json.dumps(old_record) + "\n")

    def unexpected_call(*args, **kwargs):
        raise AssertionError("cached generation must not call the API")

    monkeypatch.setattr(generate, "tts", unexpected_call)
    api_calls, records = generate.generate()
    assert api_calls == 0
    assert records[0]["latencies_ms"] == [321]


def test_generation_uses_response_format_for_audio_extension(tmp_path, monkeypatch):
    monkeypatch.setattr(generate, "ROOT", tmp_path)
    (tmp_path / "cases.jsonl").write_text(json.dumps({"id": "format-01", "category": "control", "language": "en", "text": "Hello."}) + "\n")
    (tmp_path / "probes.jsonl").write_text("")
    monkeypatch.setattr(generate, "tts", lambda text, language: (b"audio", {"format": "mp3", "latency_ms": 19}))

    api_calls, records = generate.generate()
    assert api_calls == 1
    assert (tmp_path / "audio" / "format-01.mp3").read_bytes() == b"audio"
    assert records[0]["latencies_ms"] == [19]


def test_scoring_requires_generated_audio_first(tmp_path, monkeypatch):
    monkeypatch.setattr(score, "ROOT", tmp_path)
    (tmp_path / "cases.jsonl").write_text(json.dumps({"id": "missing-01", "category": "control", "language": "en", "text": "Hello."}) + "\n")
    with pytest.raises(RuntimeError, match="generate before scoring"):
        score.score()


def test_tts_adapter_reads_runtime_config_and_uses_sdk(monkeypatch):
    calls = []
    client_config = {}

    class FakeClient:
        def __init__(self, *, environment, api_subscription_key, timeout):
            client_config.update({"environment": environment, "api_subscription_key": api_subscription_key, "timeout": timeout})
            self.text_to_speech = self

        def convert(self, **kwargs):
            calls.append(kwargs)
            return type("Response", (), {
                "audios": ["Y2xpcA=="],
                "warnings": ["sample warning"],
                "request_id": "request-test",
            })()

    monkeypatch.delenv("TTS_MODEL_NAME", raising=False)
    monkeypatch.setenv("TTS_MODEL_ID", "test-model-id")
    monkeypatch.setenv("PREVIEW_HOST", "preview.invalid")
    monkeypatch.setenv("SARVAM_API_KEY", "test-key")
    monkeypatch.setenv("TTS_SPEAKER", "test-speaker")
    monkeypatch.setenv("TTS_LANG", "en-IN")
    monkeypatch.setattr(tts_adapter, "SarvamAI", FakeClient)
    monkeypatch.setattr(tts_adapter, "_SDK_CLIENT", None)
    monkeypatch.setattr(tts_adapter, "_SDK_CONFIG", None)

    audio, metadata = tts_adapter.tts("नमस्ते", "hi")

    assert audio == b"clip"
    assert client_config["environment"].base == "https://preview.invalid"
    assert client_config["timeout"] == 90
    assert calls[0]["model"] == "test-model-id"
    assert calls[0]["language_code"] == "hi-IN"
    assert calls[0]["speaker"] == "test-speaker"
    assert calls[0]["enable_preprocessing"] is True
    assert metadata["format"] == "wav"
    assert metadata["request_id"] == "request-test"
    assert metadata["warnings"] == ["sample warning"]


def test_tts_adapter_splits_oversized_text(monkeypatch):
    calls = []

    class FakeClient:
        def __init__(self, **kwargs):
            self.text_to_speech = self

        def convert(self, **kwargs):
            calls.append(kwargs)
            return type("Response", (), {"audios": ["Y2xpcA=="], "warnings": [], "request_id": None})()

    monkeypatch.setenv("TTS_MODEL_NAME", "test-model-name")
    monkeypatch.delenv("TTS_MODEL_ID", raising=False)
    monkeypatch.setenv("PREVIEW_HOST", "https://preview.invalid")
    monkeypatch.setenv("SARVAM_API_KEY", "test-key")
    monkeypatch.setattr(tts_adapter, "SarvamAI", FakeClient)
    monkeypatch.setattr(tts_adapter, "_SDK_CLIENT", None)
    monkeypatch.setattr(tts_adapter, "_SDK_CONFIG", None)

    audio, metadata = tts_adapter.tts("x" * 501, "en")

    assert len(calls) == 2
    assert all(len(call["text"]) <= 500 for call in calls)
    assert metadata["parts"] == 2
    assert audio == b"clipclip"


def test_tts_adapter_uses_tts_lang_for_direct_single_argument_call(monkeypatch):
    calls = []

    class FakeClient:
        def __init__(self, **kwargs):
            self.text_to_speech = self

        def convert(self, **kwargs):
            calls.append(kwargs)
            return type("Response", (), {"audios": ["Y2xpcA=="], "warnings": [], "request_id": None})()

    monkeypatch.setenv("TTS_MODEL_NAME", "test-model-name")
    monkeypatch.delenv("TTS_MODEL_ID", raising=False)
    monkeypatch.setenv("PREVIEW_HOST", "preview.invalid")
    monkeypatch.setenv("SARVAM_API_KEY", "test-key")
    monkeypatch.setenv("TTS_LANG", "en-IN")
    monkeypatch.setattr(tts_adapter, "SarvamAI", FakeClient)
    monkeypatch.setattr(tts_adapter, "_SDK_CLIENT", None)
    monkeypatch.setattr(tts_adapter, "_SDK_CONFIG", None)

    tts_adapter.tts("Hello from the local test.")
    assert calls[0]["language_code"] == "en-IN"


@pytest.mark.parametrize("missing", ["TTS_MODEL_NAME", "PREVIEW_HOST"])
def test_precommit_fails_closed_when_either_environment_value_is_unset(missing):
    with tempfile.TemporaryDirectory() as directory:
        subprocess.run(["git", "init", "-q"], cwd=directory, check=True)
        environment = os.environ.copy()
        environment["TTS_MODEL_NAME"] = "sentinel-model"
        environment["PREVIEW_HOST"] = "preview.invalid"
        environment.pop(missing)
        result = subprocess.run([shutil.which("bash") or "bash", str(HOOK)], cwd=directory, env=environment, capture_output=True)
        assert result.returncode != 0
        assert b"must be set" in result.stderr


def test_precommit_fails_closed_when_environment_is_unset():
    with tempfile.TemporaryDirectory() as directory:
        subprocess.run(["git", "init", "-q"], cwd=directory, check=True)
        environment = os.environ.copy()
        environment.pop("TTS_MODEL_NAME", None)
        environment.pop("PREVIEW_HOST", None)
        result = subprocess.run([shutil.which("bash") or "bash", str(HOOK)], cwd=directory, env=environment, capture_output=True)
        assert result.returncode != 0
        assert b"must be set" in result.stderr


def test_precommit_blocks_a_staged_leak():
    with tempfile.TemporaryDirectory() as directory:
        subprocess.run(["git", "init", "-q"], cwd=directory, check=True)
        secret_text = Path(directory) / "leak.txt"
        secret_text.write_text("sentinel-model-for-test")
        subprocess.run(["git", "add", "leak.txt"], cwd=directory, check=True)
        environment = os.environ.copy()
        environment["TTS_MODEL_NAME"] = "sentinel-model-for-test"
        environment["PREVIEW_HOST"] = "preview.invalid"
        result = subprocess.run([shutil.which("bash") or "bash", str(HOOK)], cwd=directory, env=environment, capture_output=True)
        assert result.returncode != 0
        assert b"Staged files" in result.stderr

def test_generate_output_is_scorable_and_limit_is_honoured(tmp_path):
    """Run the real generate.py with a fake adapter, then check what score.py needs."""
    import json, shutil, subprocess, sys
    from pathlib import Path

    src = Path(__file__).resolve().parent.parent / "tts-eval"
    for name in ("generate.py", "cases.jsonl", "probes.jsonl"):
        shutil.copy(src / name, tmp_path / name)
    (tmp_path / "tts_adapter.py").write_text(
        "def tts(text, language_code='en-IN'):\n    return b'RIFF', {'format': 'wav'}\n"
    )

    def run(*args):
        return subprocess.run(
            [sys.executable, "generate.py", *args],
            cwd=tmp_path, capture_output=True, text=True, check=True,
        ).stdout

    def log():
        lines = (tmp_path / "results" / "generation.jsonl").read_text(encoding="utf-8").splitlines()
        return [json.loads(line) for line in lines]

    assert "API calls this run: 1" in run("--limit", "1")
    assert "API calls this run: 48" in run()

    # A log written before audio_file existed is repaired without new API calls.
    old = "\n".join(json.dumps({k: v for k, v in r.items() if k != "audio_file"}) for r in log())
    (tmp_path / "results" / "generation.jsonl").write_text(old, encoding="utf-8")
    assert "API calls this run: 0" in run()
    assert all((tmp_path / "audio" / r["audio_file"]).exists() for r in log())
