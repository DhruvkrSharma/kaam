"""Generate evaluation audio, cached by case id.

results/generation.jsonl keeps one record per id and is merged on every run,
so earlier latencies are never overwritten.
"""
import argparse
import json
import time
from pathlib import Path

from dotenv import load_dotenv

if __name__ == "__main__":  # only as a script, so importing this never loads real keys
    load_dotenv(Path(__file__).resolve().parent.parent / ".env")

from tts_adapter import tts  # reads TTS_TIMEOUT on import, so .env is loaded first

ROOT = Path(__file__).resolve().parent
LANG_MAP = {"hi": "hi-IN", "hinglish": "hi-IN", "en": "en-IN"}


def _read_jsonl(path: Path) -> list:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _save(path: Path, records: dict) -> None:
    tmp = path.with_suffix(".tmp")
    tmp.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in records.values()), encoding="utf-8")
    tmp.replace(path)


def generate(limit: int | None = None) -> tuple[int, list]:
    """Return (API calls made, records). `limit` caps the API calls."""
    audio_dir = ROOT / "audio"
    audio_dir.mkdir(exist_ok=True)
    log = ROOT / "results" / "generation.jsonl"
    log.parent.mkdir(exist_ok=True)
    records = {r["id"]: r for r in _read_jsonl(log)}
    api_calls = 0

    for case in _read_jsonl(ROOT / "cases.jsonl") + _read_jsonl(ROOT / "probes.jsonl"):
        cid = case["id"]
        record = records.get(cid, {})
        if "ms" in record:  # record written by the earlier log format
            record["latencies_ms"] = [record.pop("ms")]
        failed = "error" in record
        cached = sorted(audio_dir.glob(cid + ".*"))
        if cached and not failed:
            record.setdefault("id", cid)
            record.setdefault("audio_file", cached[0].name)
            records[cid] = record
            continue
        if limit is not None and api_calls >= limit:
            continue

        start = time.perf_counter()
        audio, meta = tts(case["text"], LANG_MAP.get(case.get("language", "en"), "en-IN"))
        ms = meta.get("latency_ms", int((time.perf_counter() - start) * 1000))
        api_calls += 1

        record.update(id=cid, category=case.get("category"), language=case.get("language"))
        if "error" in meta or not audio:
            record["error"] = meta.get("error", "empty audio")
            record.setdefault("errors", []).append(record["error"])
        else:
            ext = meta.get("format", "wav")
            (audio_dir / f"{cid}.{ext}").write_bytes(audio)
            record.pop("error", None)
            record.update(
                audio_file=f"{cid}.{ext}", format=ext, bytes=len(audio),
                request_id=meta.get("request_id"), warnings=meta.get("warnings"),
            )
            record.setdefault("latencies_ms", []).append(ms)
        records[cid] = record
        _save(log, records)  # after every call, so an interrupted run loses nothing

    _save(log, records)
    return api_calls, list(records.values())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int, help="make at most this many API calls")
    calls, records = generate(parser.parse_args().limit)
    print(f"API calls this run: {calls}")
    errors = [r["error"] for r in records if "error" in r]
    print(f"Errors: {len(errors)}")
    for message in sorted(set(errors)):
        print(f"  {message}")
