# Findings

## Results by Category

| Category | n | Round-trip WER | Round-trip CER | Baseline WER (reference only) | Adjudicated TTS errors |
| --- | ---: | ---: | ---: | ---: | ---: |
| Numbers | 8 | 0.312 | 0.298 | — | — |
| Code-switching | 8 | 0.025 | 0.000 | — | — |
| Names | 8 | 0.076 | 0.010 | — | — |
| Long | 8 | 0.019 | 0.009 | — | — |
| Control | 8 | 0.000 | 0.000 | — | — |
| **Total / headline** | **40** | 0.086 | 0.063 | — | **—** |

Adjudication by ear is pending. The Numbers scores overstate errors: in the flagged clips the transcription often wrote numbers out as words, which the metric counts as wrong.

Baseline is a reference column and is never subtracted. Per-category results are descriptive only.

## Five Worst Failures

| Rank | Case ID | Category | Reference text | What was heard | Rater labels | Adjudicated label |
| ---: | --- | --- | --- | --- | --- | --- |
| 1 | — | — | — | — | — | — |
| 2 | — | — | — | — | — | — |
| 3 | — | — | — | — | — | — |
| 4 | — | — | — | — | — | — |
| 5 | — | — | — | — | — | — |

## Latency

Median: 598 ms; p95: 1246 ms; maximum: 1437 ms; generation errors: 0 (49 clips).

## Adjudication

Headline: **— TTS errors out of 40**.

| Label | Count |
| --- | ---: |
| `tts` | — |
| `stt` | — |
| `both` | — |
| `unclear` | — |

Two blind, shuffled raters: agreement —; adjudication notes —.

## Product Requests

1. —
2. —
3. —

API usability note: —.

## Limits

One voice per language (Hindi voice for Hindi and Hinglish, English voice for English); 40 core sentences with eight per category; round-trip scoring mixes TTS and STT errors; two raters. Probe results are separate from the 40-case headline. Number cases are mandatory listens because min-over-modes scoring can understate a wrong digit.