# Kaam · When the numbers survive a high word error rate

**Team retro · Sarvam Year-End Hackathon · Beta Testers**

Three of our 20 Hinglish core prompts contained digits. In all three recordings, Sarvam’s latest TTS model used Hindi number words. The phone number, percentages and train details remained intact in the listening check, even though the round-trip word error rates ranged from 41.7% to 66.7%.

This is an observation about three prompts with one voice. We did not ask for English pronunciation, so the language choice alone does not count as a synthesis error. We did not measure whether listeners wrote anything down incorrectly.

## Three prompts, six numeric fields

| Core case | Input | Audio check | Round-trip WER |
|---|---|---|---:|
| numbers-02 | Phone 9876543210 | “nau aath saat chhe paanch chaar teen do ek shunya” in order | 55.6% |
| numbers-05 | 78.5% versus 100% | “athhattar point paanch” and “ek sau”. The contrast “nahi, poore” is audible. | 41.7% |
| numbers-08 | Train 12951, platform 4, time 6:20 | “ek do nau paanch ek”, “chaar”, “chhe bajkar bees minute” | 66.7% |

The identifiers are spoken digit by digit. The same model reads the percentage as a quantity and the departure time as a clock time. That distinction matters for an API control. An English digit option should apply to the phone or train number while allowing a natural Hindi reading of the time.

![Mean round-trip word error by category and numeric examples](kaam-results.svg)

## What the screen caught

| Category | Cases | Mean WER | Mean character error | Flags |
|---|---:|---:|---:|---:|
| Numbers | 8 | 31.20% | 29.83% | 8 |
| Code-switching | 8 | 2.50% | 0.00% | 0 |
| Names | 8 | 7.63% | 0.99% | 1 |
| Long | 8 | 1.88% | 0.88% | 0 |
| Controls | 8 | 0.00% | 0.00% | 0 |
| Overall | 40 | 8.64% | 6.34% | 9 |

These are arithmetic means of the saved per-clip scores. The 40 prompts comprise 20 Hinglish, 12 Hindi and 8 English examples. The rule flags every number case, any digit-run mismatch, WER above 20% or character error above 15%. This explains why numbers-04 was flagged despite scoring zero on both metrics. The remaining flag, names-02, splits Indiranagar into two words with no character difference after normalization.

## Listening evidence and limits

An AI-assisted, non-blind listening pass covered the 40 core recordings and nine probes using the supplied prompts and transcripts. It is exploratory. No completed human labels or self-read baseline were included. The adjudicated TTS error rate and inter-rater agreement are pending.

A team member confirmed the pronunciation concern in informal listening. Two unflagged utterances warrant independent replay. In codeswitch-01 (last 1.2 seconds) and long-02 (last 1.6 seconds), the final “bhejna” sounds closer to “bhegna” in the listening pass. The recognizer returned “bhejna” in both cases. In long-02 the entire transcript scored zero WER. Confirm the consonant with Hindi speakers before attributing a fault. A follow-up test could compare “bhejna”, “bhej dena” and “भेजना” in an otherwise identical sentence.

## Diagnostic probes and latency

Nine probes were excluded from the core metrics. The two script versions of the reminder last 3.28 and 2.96 seconds. The acronym probe reads UPI and PDF letter by letter and vocalizes the percentage and rupee amount. The punctuation probe has an extended initial s sound after “Ruko”. These observations do not establish a general script or punctuation effect.

Five different recordings of “Aaj shaam ko ghar par milte hain” last 1.60, 1.60, 1.68, 1.92 and 1.52 seconds. Duration varies by 0.40 seconds, including silence. The 49 WAV files have distinct hashes and represent 45 distinct input strings.

Across the 49 logged final attempts, generation latency was 598 ms median, 1,246 ms nearest-rank p95 and 1,437 ms maximum. Total recorded audio was 197.20 seconds. The timings describe one run. No separate stress-test traces were included in this analysis.

## Requests for Sarvam

1. Let developers choose the spoken language and reading style per identifier. Test that the phone number keeps all ten digits and that an adjacent Hindi time remains natural.
2. Offer an optional normalized spoken form alongside synthesis. This would let a developer compare the intended expansion with the recording and the recognition output.
3. Document the request limit for each model and offer sentence-aware chunking that protects codes, amounts and times. Our team separately observed HTTP 400 above 500 characters in the preview. This is a team-reported integration observation outside the 49-file run.

The core data, scoring protocol and original flags are in cases.jsonl, prereg.md and results/. The comparison is descriptive, with eight items per category.
