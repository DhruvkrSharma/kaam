# Pre-registration: TTS Evaluation Protocol

## Scope
This document pre-registers the evaluation protocol for **Sarvam's latest TTS model** under the Sarvam Year-End Hackathon **Beta Testers** track. The Kaam web app is a supporting demo only; the headline deliverable is this reproducible evaluation harness.

## Datasets
- `cases.jsonl`: **40 sentences** (8 per category):
  - `numbers` (OTPs, phone numbers, currency, dates, quantities, decimals)
  - `codeswitch` (Hindi–English Hinglish mixes)
  - `names` (Indian personal names, places, organizations)
  - `long` (multi-clause sentences)
  - `control` (clean, single-clause sentences)
- `probes.jsonl`: **Separate diagnostic probes** (never mixed into the 40-case headline denominator):
  - Same-sentence Roman + Devanagari pair
  - Acronyms and symbols (`UPI`, `PDF`, `78%`, `₹`)
  - Punctuation and pause handling (`Ruko... sunno!`)
  - 5-sentence repeat stability run

## Scoring & Thresholds
- Text normalization (`metrics.norm`): Unicode NFC, Devanagari digits → ASCII, casefold, category-based punctuation stripping that **preserves** combining marks (`Mn`/`Mc`).
- Number canonicalization: `MODES = ("qty", "digits", "year")`.
- `wer` / `cer`: minimum over `itertools.product(MODES, MODES)` applied to **both** reference and hypothesis.
- Language-to-STT mapping (`score.LANG`):
  - `hi` → `("hi-IN", None)` (Devanagari gold compared to Devanagari transcript)
  - `hinglish` → `("hi-IN", "translit")` (Roman gold compared to Roman transcript)
  - `en` → `("en-IN", None)`
- **Flag rule**: An item is added to `results/flags.jsonl` if ANY of the following hold:
  - `wer > 0.2`
  - `cer > 0.15`
  - `category == "numbers"` (**mandatory-listen** because min-over-modes is lenient and a single wrong digit can fall below WER/CER thresholds)
  - Digit-run mismatch between normalized reference and hypothesis

## Adjudication & Labels
Every flagged clip is listened to by ear and assigned one label:
- `tts` — TTS mispronounced, skipped, hallucinated, or distorted the text
- `stt` — TTS audio was correct; round-trip STT made the error
- `both` — Both TTS and STT contributed errors
- `unclear` — Ambiguous after repeated listening

**Headline metric**: adjudicated `tts`-error count (out of 40 `cases.jsonl` items).

## Baseline Reference
A 10-clip self-read baseline is recorded across categories and passed through the same public STT endpoint. Baseline WER is reported as a **reference column only** and is **never subtracted** from TTS round-trip scores.

## Latency & Human Rating
- Generation latency is reported as **median / p95 / max** (ms) plus error count.
- Two blind, shuffled raters score flagged items independently; inter-rater agreement is reported alongside adjudicated counts.

## Known Limits
- One voice per language (Hindi voice for `hi` and `hinglish`, English voice for `en`; fixed on 2026-12-26, before generation) and 40 core sentences provide a small descriptive sample; per-category n=8 does not support significance claims.
- Round-trip WER/CER combine TTS and STT errors, so flagged items require ear-based adjudication.
- The 10-clip self-read baseline is a reference column only and is never subtracted.
- The final adjudicated count depends on two raters; report their agreement and any unresolved labels.
