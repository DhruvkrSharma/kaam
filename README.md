# Beta Testers: Sarvam TTS Evaluation

The primary submission is `tts-eval/`, a small, reproducible harness evaluating Sarvam's latest TTS model on 40 fixed Hindi, Hinglish, and English sentences. It keeps five diagnostic probes separate, scores round-trip transcripts through public Sarvam STT, and uses human listening to adjudicate whether a flagged error came from TTS, STT, both, or is unclear.

Kaam is the supporting live demo: [kaam-agent.onrender.com](https://kaam-agent.onrender.com). It remains on public STT and LLM services; preview TTS is used only by the local harness.

## Method

- Eight items in each of five categories: numbers, code-switching, names, long utterances, and controls.
- Unicode NFC normalization, Devanagari-digit conversion, and punctuation/symbol removal that preserves combining marks.
- WER and CER take the minimum over quantity, digit-by-digit, and year number readings on both reference and transcript.
- Flag candidates above WER 0.20 or CER 0.15, all number cases, and any digit-run mismatch. Number cases are mandatory listens because the permissive minimum can hide a single wrong digit.
- The headline is the adjudicated TTS-error count, not raw round-trip WER. Probe results are reported separately.
- A 10-clip self-read baseline is a reference column only; it is never subtracted from the synthetic-speech scores.
- Generation latency is reported as median, p95, and maximum. Two blind, shuffled raters independently label flagged clips and report agreement.

## Results

| Category | n | Round-trip WER | Round-trip CER | Baseline WER (reference) | Adjudicated TTS errors |
| --- | ---: | ---: | ---: | ---: | ---: |
| Numbers | 8 | — | — | — | — |
| Code-switching | 8 | — | — | — | — |
| Names | 8 | — | — | — | — |
| Long | 8 | — | — | — | — |
| Control | 8 | — | — | — | — |
| **Headline** | **40** | — | — | — | **—** |

Generation latency: median — ms; p95 — ms; max — ms. Errors: —.

## Architecture

`generate.py` reads the model identifier and preview endpoint from runtime environment variables, calls TTS, and caches audio by case ID. `score.py` sends generated audio to the existing public `sarvam.stt` client with language-specific modes. `metrics.py` normalizes and scores transcripts. `results/flags.jsonl` is the blind-listening queue; labels are filled by raters. Audio and generation logs stay local and ignored by git, while scores and flags remain tracked.

The web demo is a separate FastAPI app. Browser audio goes to public Sarvam STT, then task and message intents are handled by the public LLM integration. The app does not call the preview TTS endpoint.

## Run Locally

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
bash tts-eval/hooks/install.sh
```

Set `TTS_MODEL_NAME`, `PREVIEW_HOST`, and `SARVAM_API_KEY` in the runtime environment before running the harness. Keep their values out of tracked files and commit messages. Run the offline suite before any API call:

```bash
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv/bin/pytest -q tests/test_tts_eval.py
python tts-eval/generate.py --limit 1
python tts-eval/generate.py
python tts-eval/score.py
```

The second generation run should report zero API calls because successful audio is cached. Install the hooks locally; they fail closed if either secrecy variable is unset.

For the supporting demo, configure `SARVAM_API_KEY` and run `.venv/bin/uvicorn app:app --reload --port 8000`, then open `http://localhost:8000`.

## Known Limits

One speaker and 40 core sentences provide a small, descriptive sample; per-category differences are not significance claims. Round-trip WER/CER mix TTS and STT errors, so flagged items need ear-based adjudication. The baseline is a reference rather than a correction, and conclusions depend on two raters and their agreement.
