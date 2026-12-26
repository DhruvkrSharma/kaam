# Beta Testers: Sarvam TTS Evaluation

The primary submission is `tts-eval/`, a small, reproducible harness evaluating Sarvam's latest TTS model on 40 fixed Hindi, Hinglish, and English sentences. It keeps five diagnostic probes separate, scores round-trip transcripts through public Sarvam STT, and uses human listening to adjudicate whether a flagged error came from TTS, STT, both, or is unclear.

Kaam is the supporting live demo: [kaam-agent.onrender.com](https://kaam-agent.onrender.com). It remains on public STT and LLM services; preview TTS is used only by the local harness.

## Quick Start

You need Python 3.10 or newer, Git, and a Sarvam API key. The commands are the same on Windows, macOS, and Linux:

```bash
git clone https://github.com/abhinav-123457/kaam
cd kaam
python run.py
```

The first run installs everything and creates `.env`. Put your key in `.env` as `SARVAM_API_KEY`, run `python run.py` again, and open `http://localhost:8000`. Press Ctrl+C to stop. If port 8000 is busy, run `python run.py --port 8001` and open that port instead. If `python` is not found, use `py` on Windows or `python3` on macOS and Linux.

| Command | What it does | What it needs |
| --- | --- | --- |
| `python run.py` | Starts the demo | API key |
| `python run.py test` | Runs the offline tests | No API key |
| `python run.py generate --limit 1` | Generates one clip | API key, preview access, `TTS_MODEL_NAME` in `.env` |
| `python run.py generate` | Generates the remaining clips | Same as above |
| `python run.py score` | Scores the clips | API key, clips for all 40 cases |
| `python run.py hooks` | Installs the secrecy git hooks | Only needed to commit |

Generated audio is cached, so a second `generate` run should report zero API calls.

Before committing with the hooks installed, set `TTS_MODEL_NAME` and `PREVIEW_HOST` in your terminal. The hooks do not read `.env`, and they block the commit if either is unset. Keep these values and your API key out of tracked files and commit messages.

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
| Numbers | 8 | 0.312 | 0.298 | — | — |
| Code-switching | 8 | 0.025 | 0.000 | — | — |
| Names | 8 | 0.076 | 0.010 | — | — |
| Long | 8 | 0.019 | 0.009 | — | — |
| Control | 8 | 0.000 | 0.000 | — | — |
| **Headline** | **40** | 0.086 | 0.063 | — | **—** |

Generation latency (49 clips): median 598 ms; p95 1246 ms; max 1437 ms. Errors: 0.

Adjudication by ear is pending. The Numbers scores overstate errors: in the flagged clips the transcription often wrote numbers out as words, which the metric counts as wrong.

## Architecture

`generate.py` reads the model identifier from the environment or `.env`, calls TTS, and caches audio by case ID. `score.py` sends generated audio to the existing public `sarvam.stt` client with language-specific modes. `metrics.py` normalizes and scores transcripts. `results/flags.jsonl` is the blind-listening queue; labels are filled by raters. Audio and generation logs stay local and ignored by git, while scores and flags remain tracked.

The web demo is a separate FastAPI app. Browser audio goes to public Sarvam STT, then task and message intents are handled by the public LLM integration. The app does not call the preview TTS endpoint.

## Known Limits

One voice per language (a Hindi voice for Hindi and Hinglish, an English voice for English) and 40 core sentences provide a small, descriptive sample; per-category differences are not significance claims. Round-trip WER/CER mix TTS and STT errors, so flagged items need ear-based adjudication. The baseline is a reference rather than a correction, and conclusions depend on two raters and their agreement.
