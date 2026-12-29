# Kaam · Product feedback for Sarvam

Team retro · Beta Testers · Hindi and Hinglish

## A transcript match can hide a consonant issue

Replay long-02 from 5.52 s and codeswitch-01 from 2.40 s. The intended final word is “bhejna”. In informal listening it sounded closer to “bhegna”. The returned transcripts preserved “bhejna”. For long-02 the recorded round-trip word error rate was zero. We would like to compare the same phrase with “भेजना” under identical settings and repeat the pair with more voices. A span-level pronunciation override would let a writer keep familiar Roman-script text on screen.

## A high error score can preserve the instruction

The train announcement numbers-08 retained 12951, platform 4 and 6:20 in the transcript using Hindi number words. WER was 66.7%. This result prompted a change in our evaluation. Kaam now asks listeners to recover those three facts before seeing the intended text. A listener miss could reflect noise, attention, recall or pronunciation. Please consider returning a normalized spoken form alongside audio for debugging.

## Number language and long inputs

All three digit-bearing Hinglish core prompts used Hindi number words. We would like to request a number language and reading style for an individual identifier while leaving the surrounding speech natural. An example is an English digit sequence for a train ID followed by a Hindi departure time.

The team separately observed HTTP 400 for input above 500 characters. The archived recordings do not establish the boundary. The stress screen can send controlled requests of 499, 500 and 501 ASCII characters. Please expose accepted length and normalized character count in validation errors, and consider optional sentence-aware splitting.

## Follow-up experiment for support calls

Use the corrected parcel reference 007042 to test whether the leading zeros survive both a natural confirmation and a digit-by-digit confirmation. Compare the caller transcript, extracted value, audio and recovered value. Report each run separately with the listener observation. This is a proposed experiment.

## Scope

The original run covered 40 core clips and nine probes. The listening notes are exploratory. No controlled human error rate, new noisy-condition results or improvement from alternate spellings is claimed here. Attach the reviewed session export for additional observations. Exclude synthetic demonstration attempts from real participant results.
