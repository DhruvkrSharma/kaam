"""Score generated audio through Kaam's public Sarvam STT client."""

import json
from pathlib import Path
import sys

from metrics import cer, should_flag, wer

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))
LANG = {"hi": ("hi-IN", None), "hinglish": ("hi-IN", "translit"), "en": ("en-IN", None)}


def stt(path: str, language_code: str, mode: str | None) -> tuple[str, int, dict]:
    from sarvam import stt as public_stt

    return public_stt(path, language_code=language_code, mode=mode)


def _read_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _write_jsonl(path: Path, records: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(record, ensure_ascii=False) + "\n" for record in records), encoding="utf-8")


def score() -> tuple[list[dict], list[dict]]:
    cases = _read_jsonl(ROOT / "cases.jsonl")
    generation = {record["id"]: record for record in _read_jsonl(ROOT / "results" / "generation.jsonl")}
    missing_audio = [
        case["id"] for case in cases
        if not generation.get(case["id"], {}).get("audio_file")
        or not (ROOT / "audio" / generation[case["id"]]["audio_file"]).exists()
    ]
    if missing_audio:
        raise RuntimeError(f"Generated audio is missing for {len(missing_audio)} core cases; generate before scoring")
    prior_flags = {record["id"]: record for record in _read_jsonl(ROOT / "results" / "flags.jsonl")}
    scores = []
    flags = []
    audio_dir = ROOT / "audio"

    for case in cases:
        generated = generation.get(case["id"], {})
        audio_file = generated.get("audio_file", "")
        record = {
            "id": case["id"], "category": case["category"], "language": case["language"],
            "reference": case["text"], "hypothesis": "", "wer": 1.0, "cer": 1.0,
            "baseline_wer": "", "stt_latency_ms": "", "error": "",
        }
        try:
            if not audio_file or not (audio_dir / audio_file).exists():
                raise FileNotFoundError("Generated audio is missing")
            language_code, mode = LANG[case["language"]]
            transcript, latency_ms, _ = stt(str(audio_dir / audio_file), language_code, mode)
            record.update({"hypothesis": transcript, "wer": wer(case["text"], transcript), "cer": cer(case["text"], transcript), "stt_latency_ms": latency_ms})
        except Exception as error:
            record["error"] = type(error).__name__ + ": " + str(error)
        scores.append(record)
        if should_flag(case["category"], case["text"], record["hypothesis"], record["wer"], record["cer"]):
            flag = {
                "id": case["id"], "category": case["category"], "language": case["language"],
                "reference": case["text"], "hypothesis": record["hypothesis"],
                "wer": record["wer"], "cer": record["cer"], "label": "",
            }
            if case["id"] in prior_flags:
                flag["label"] = prior_flags[case["id"]].get("label", "")
            flags.append(flag)

    _write_jsonl(ROOT / "results" / "scores.jsonl", scores)
    _write_jsonl(ROOT / "results" / "flags.jsonl", flags)
    print(f"Scored: {len(scores)}; flagged: {len(flags)}")
    return scores, flags


if __name__ == "__main__":
    score()