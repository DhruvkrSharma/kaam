import json, pathlib, time
from tts_adapter import tts

HERE = pathlib.Path(__file__).parent
AUDIO = HERE / "audio"
AUDIO.mkdir(exist_ok=True)
RES = HERE / "results"
RES.mkdir(exist_ok=True)
LOG = RES / "generation.jsonl"

LANG_MAP = {"hi": "hi-IN", "hinglish": "hi-IN", "en": "en-IN"}

log = {}
if LOG.exists():
    for line in LOG.read_text(encoding="utf-8").splitlines():
        if line.strip():
            r = json.loads(line)
            log[r["id"]] = r

api_calls = 0
errors = 0

for file in [HERE / "cases.jsonl", HERE / "probes.jsonl"]:
    if not file.exists(): continue
    for line in file.read_text(encoding="utf-8").splitlines():
        if not line.strip(): continue
        c = json.loads(line)
        cid = c["id"]
        
        # Skip if already successfully generated
        if cid in log and "error" not in log[cid] and any(AUDIO.glob(cid + ".*")):
            continue

        lang_code = LANG_MAP.get(c.get("language", "en"), "en-IN")
        
        t0 = time.perf_counter()
        audio_bytes, meta = tts(c["text"], language_code=lang_code)
        ms = int((time.perf_counter() - t0) * 1000)
        api_calls += 1

        if "error" in meta or not audio_bytes:
            errors += 1
            log[cid] = {"id": cid, "error": meta.get("error", "empty audio"), "ms": ms}
        else:
            ext = meta.get("format", "wav")
            (AUDIO / f"{cid}.{ext}").write_bytes(audio_bytes)
            log[cid] = {"id": cid, "ms": ms, "bytes": len(audio_bytes), "request_id": meta.get("request_id")}

LOG.write_text("\n".join(json.dumps(r) for r in log.values()), encoding="utf-8")
print(f"API calls this run: {api_calls}")
print(f"Errors: {errors}")
