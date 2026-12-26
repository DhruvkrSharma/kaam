# AGENTS.md — Kaam / Beta Testers

## Mission
Sarvam Year-End Hackathon, **Beta Testers** track. Headline deliverable is the TTS
evaluation harness in `tts-eval/`. The Kaam app is a **supporting demo** and is frozen
except the two fixes listed under Current Gaps. Preview access ends **Dec 30**.

## Non-negotiables
1. **Secrecy.** The preview TTS model's name and its preview docs URL must never appear in
   any tracked file, commit message, README, or social post — including this file. Read them
   from env `TTS_MODEL_NAME` and `PREVIEW_HOST`. Public-facing text says only
   "Sarvam's latest TTS model". Hooks fail **closed** when either var is unset.
2. **Proof, not claims.** Never report "tests pass" or "it works" without pasting the actual
   command and its real output. If you did not run it, say so.
3. **Scope.** Do not add features. Do not rewrite settled code. Do not write new spec
   documents. Do not jump to demo video or submission logistics.
4. **Perishable first.** Generating audio depends on gated access; scoring does not.
   Generate before you score.

## Current gaps (do these first)
- `tts-eval/` exists locally but is **not pushed** — remote returns 404. Push it.
- `render.yaml` startCommand lacks `--proxy-headers --forwarded-allow-ips='*'`.
- Verify a consent line exists in `static/index.html`:
  "Audio is sent to Sarvam for transcription. This app doesn't save it."
- README is product-first and mentions Hugging Face Spaces (stale — HF now requires PRO for
  compute). Reframe to Beta Testers + harness; deployment is Render.

## Order of work
1. Install hooks, export env vars, run offline tests. No API spend until they pass.
2. Fill `tts()` adapter from the guide. One test call. Confirm bytes + format.
3. Generate **all 40 cases + probes**. Rerun and confirm **zero** API calls (cache proof).
4. Commit and push.
5. Only then: baseline recordings, scoring, adjudication, ratings, FINDINGS.md.

## Recurring bug classes — check every one before claiming done
| Bug | Required fix |
|---|---|
| `[^\w\s]` or `[^\p{L}\p{N}\s]` strips Devanagari vowel signs/nukta | Strip by Unicode category `P`/`S` only; preserve `M*`. JS regex needs `\p{M}` |
| `hi` gold is Devanagari but STT run with `translit` | `LANG["hi"] = ("hi-IN", None)`; only `hinglish` uses `translit` |
| One wrong digit scores below flag thresholds | Flag if `category == "numbers"` OR digit-run mismatch, in addition to WER/CER |
| `\d` matches Devanagari digits in ISO gate | Use `[0-9]{4}-[0-9]{2}-[0-9]{2}` + `date.fromisoformat` |
| `bool("false") is True` | Require real booleans: `isinstance(x, bool)` |
| Empty gold state lets a no-op pass | Tool-set gate: expected tool set == got set (discard stray `list_tasks`) |
| Greedy multiset matching gives false negatives | Maximum bipartite matching (augmenting paths) |
| Hook scans working tree, misses staged leaks | `git grep --cached -iF`; also a `commit-msg` hook |
| Rerun overwrites latency log | Merge by id; never replace |
| Audio always saved `.wav` | Extension from `meta.format` |
| `async def` endpoint making blocking HTTP calls | Use sync `def` + `file.file.read()` |
| Untrusted text into `innerHTML` | Escape, or `textContent` |
| Recording stuck if released during mic permission prompt | `held` flag; stop tracks if released early |
| `getUserMedia` on plain-HTTP LAN IP | HTTPS or localhost only; test on laptop or via tunnel |
| Number read as quantity vs digit-by-digit vs year | Score min over `MODES=(qty,digits,year)` on both sides |
| Numbers > 10 digits crash `_u1000` | Recursive `_qty` |

## Settled — do not relitigate
- Track is Beta Testers. Kaam stays as-is; no people/nudge layer, no new tools.
- Baseline (own recordings) is a **reference column, never subtracted** — synthetic speech is
  acoustically cleaner than phone recordings, so subtraction misattributes error.
- Headline is the **adjudicated TTS-error count**, not raw round-trip WER. WER/CER only screen
  candidates; the ear decides `tts | stt | both | unclear`.
- Sarvam-STT-scoring-Sarvam-TTS is circular. Human ear is ground truth; a second recogniser is
  a cross-check on the flagged subset only.
- Probes (script pairs, acronyms/symbols, punctuation, repeat-run) are reported **separately**
  from the 40 so the headline n stays clean.
- Latency: median / p95 / max, one time of day, one connection.
- Raters: two, blind, shuffled, report agreement. One rater is a stated limit.
- Per-category n=8 is descriptive only. No category-level significance claims.
- Preview model runs **only** in the local harness. Never in the deployed public app.

## Verification gates
- Offline tests pass before any API spend: Devanagari preserved, digits converted, large
  numbers don't raise, wrong-digit OTP still flagged, `LANG["hi"]` mode is `None`, hook fails
  closed and blocks a staged leak.
- Cache proof: second `generate.py` run makes zero API calls.
- Secrecy backstop before final push:
  `git grep -iF "$TTS_MODEL_NAME"` and `git grep -iF "$PREVIEW_HOST"` (also `--cached`) → empty.

## File map
```
app.py agent.py prompts.py sarvam.py errors.py normalize.py   # Kaam app (frozen)
static/index.html tests/ render.yaml Dockerfile
tts-eval/
  cases.jsonl probes.jsonl        # 40 core (8 per category) + separate probes
  metrics.py generate.py score.py # scoring, generation, adapters
  hooks/ install.sh prereg.md
  audio/ results/generation.jsonl # gitignored
  results/scores.jsonl flags.jsonl# tracked
  FINDINGS.md                     # the submission artifact
```

## Reporting contract
After each task report: the exact command run, its real output (or traceback), what changed,
and what is now unblocked. If something was not run, say "not run" — do not infer success.