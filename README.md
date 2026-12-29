# Kaam · Voice Vault

**Can you catch a train number, platform and departure time better than AI?**

Team retro · Abhinav Shakya and Dhruv Kumar · Sarvam Year-End Hackathon · Beta Testers

A transcript can look wrong while preserving every detail a passenger needs. In [our exploratory run](tts-eval/FINDINGS.md), the train example had 66.7% round-trip word error, yet a listening check recovered all three details. Voice Vault lets you try that task yourself. The public examples use fictional announcements and a separate set of voices and prompts.

## Play the public edition

1. Choose **Human vs AI**, select a language and listen. Both you and Saaras receive the same audio. Write the train number, platform and time. Each detail earns one point.
2. **Lock in answers** to see the original key, your answers and the named opponent’s answers. Open **How the models read it** for the script, transcript and available model results. Try **Copy challenge link** to challenge a friend on the same prompt.
3. Try **Blind voice battle** to compare a parcel code with spelled-out digits. **Recall** compares clean audio, a PA speaker and a noisy PA speaker. **Play solo** and **2 players** use three audio clues to unlock Side B on one device.

Human vs AI has one authored prompt each in Hindi, Bengali, Tamil, Telugu, Marathi, Gujarati, Kannada, Malayalam, Punjabi and Odia. Other public games are in English. The UI accepts local digits and ASCII digits. Repeated attempts are practice. The answer key is available in browser data, so play on trust. Feedback stays in browser storage until cleared or exported by the listener.

## Build a public site from a clean clone

Use Python 3.12. Run commands in the directory containing `run.py`. The launcher installs dependencies in `.venv`. For a first run, copy `.env.example` to `.env` and set `SARVAM_API_KEY` to your own key for the public Sarvam APIs. A separate `SARVAM_PUBLIC_KEY` takes priority if configured. Keep both private. No preview credentials, microphone, uploaded files or local audio collection are needed.

```sh
python run.py test
python run.py export --quick --preview
```

The quick build makes up to 13 paid API requests for the English games and Hindi challenge. Use Ctrl+C to stop the local preview. To build all languages, run the following command.

```sh
python run.py export --preview
```

A fresh full build makes up to 67 requests. Successful calls are cached in `.private/release-v1`. Retry the same command after a rate limit or temporary failure. Check the printed list of completed languages and successful products. For an offline rebuild, run `python run.py export --cached-only --preview`. It uses zero API requests. To fill only missing 105B scores from cached transcripts, use `python run.py export --retry-105b --preview` (up to one paid request per language). If 105B is unavailable, a valid Gemma 4 result becomes the named opponent. The export omits stations without either reader. A required English track failure or zero complete station runs stops publication. Optional missing results stay absent.

Publish **only the printed `dist` directory** at a site's root, for example via [Netlify Drop](https://app.netlify.com/drop). Keep the generated `_headers` alongside `index.html` for Netlify security headers. Rebuild after editing inline scripts because the policy hashes their exact content. The site contains browser assets and public game data, including generated audio, expected answers and model outputs. The public link plays pre-generated results. Visitors use no API credits. Test the link in a fresh browser session. Opening `index.html` directly from disk will prevent media loading.

## What uses Sarvam

| Feature | Implementation in [release.py](release.py) |
| --- | --- |
| Bulbul | Speaks authored scripts in WAV format for every public mode. |
| Saaras | Transcribes the exact station audio sent to the listener. |
| Sarvam 105B | Extracts train, platform and time from the transcript without seeing the answer key. |
| Token Factory | Gemma 4 independently extracts the same three fields for comparison. |
| Sarvam Prism | Estimates whether missing or ambiguous transcript details warrant a repeat. This is a model judgment, separate from the score. |
| Mayura / Sarvam Translate | Translates the original script into English for review after the player submits. |

[The player](static/deck/station.js) compares all answers with the authored fields. A miss can arise during synthesis, transcription or extraction. The optional second reader, translation and repeat suggestion appear only when the corresponding request succeeds.

## Alternative hosting on Render

Deploy [render.yaml](render.yaml) from the updated source with `SARVAM_PUBLIC_KEY` stored as a secret. This launches `hosted:app` with one worker. The same entry point is used by the Dockerfile. Use `/health` to check the server, then play a round to verify provider access.

[hosted.py](hosted.py) accepts only fixed public challenge IDs. It can make paid calls when a visitor opens an uncached challenge. One process admits 20 media requests per direct peer and 120 total in a rolling minute. The launch commands ignore forwarded headers. Multiple players behind a proxy may share the same allowance. Two requests can generate media concurrently. Uncached upstream attempts are capped at 24 per rolling minute and 80 per process. A temporary limit responds with HTTP 429 and Retry-After. These are application limits, not provider billing caps. Cache and budget can reset on restart or redeploy. These are separate from the private lab limits. Use the static build for predictable spend.

## Private lab on your laptop

```sh
python run.py --port 8011
```

Open [the local game](http://127.0.0.1:8011). On first start the launcher creates `.env` if needed. Without credentials, clearly labeled English practice clips use eSpeak NG. Local live speech uses your authorized settings below. Choose **Change** for the audio source. Replaying a clue reuses the clip. New clues and retries can use credits. A two-player game shares one device. Custom messages, Agent QA, Compose and stress tests stay local. Keep private material out of public demos.


## Local API settings

Run `python run.py settings` from the app directory or edit `.env` directly. Restart after saving. Existing shell variables take precedence. The wizard preserves existing values when you press Enter and hides private fields. Use a trusted terminal. Keep the plaintext file private.

- Set SARVAM_API_KEY and the authorized TTS_MODEL_NAME or TTS_MODEL_ID. ID wins when both are present. PREVIEW_HOST is a forbidden string for the Git hooks, never an API routing override. The TTS SDK uses its default endpoint.
- **Set TTS_LANG=hi-IN for the Hinglish scenarios.** The original template defaults to en-IN for English. This controls live web synthesis and recognition. Recorded prompts and the separate fixed-language benchmark retain their original conditions. Leave TTS_SPEAKER blank for automatic selection or use an authorized speaker. TTS_TIMEOUT is in seconds.
- MAX_TURNS_PER_HOUR and DAILY_TURN_CAP use rolling 1-hour and 24-hour windows. One unit is a submitted QA test, a microphone transcription, an uncached composition chunk, or a confirmed boundary batch. A recorded QA test therefore takes two units. Failed upstream attempts count. One unit can make several API calls. CLI benchmarks are outside these limits. Local timestamps persist in .private/usage.sqlite3. Deleting that file resets the counters.
- MAX_AUDIO_BYTES limits microphone file size. MAX_TEXT_CHARS limits typed caller text and individual composition chunks, with a 500-character ceiling for composition. The explicit boundary experiment bypasses chunking. PORT sets the local launcher port. An explicit --port overrides it.
- SARVAM_BASE_URL, STT_PATH, CHAT_PATH, STT_MODEL and CHAT_MODEL configure speech recognition and chat. Leave the template values unless your account instructions differ. Use only trusted endpoints because they receive your credentials.

## Run the correction test

1. Open **Agent QA** and choose Callback time, Parcel ID or Order quantity. Type the caller's line or record up to 15 seconds. Check the transcript before continuing. Recording sends audio to Sarvam speech-to-text. Use fictional details throughout.
2. Set the expected answer independently. Use 05:00 for a bare five o'clock in this exercise. For the parcel example, 007042 must keep both leading zeros.
3. Choose **Test spoken reply**. A Sarvam LLM extracts the final value without seeing the answer key. Kaam builds a confirmation or requests clarification. Sarvam’s latest TTS model speaks the response. Sarvam speech-to-text transcribes it and a fresh LLM call extracts what came back. A complete typed test uses four API calls. Recording adds one. Retests consume additional credits.
4. Play the reply and compare the expected value, the agent's value and the recovered value. A mismatch after synthesis could come from speech generation, recognition or interpretation. Listen before assigning a cause. If the caller transcript changed the number, record that separately.
5. Choose **Test clearer wording** on the same case. For a parcel ID this spells out each digit. Compare both traces including their initial interpretations. Save what you heard and a suggested improvement. One pair cannot establish an improvement rate.
6. Open **Feedback** to inspect the records and export Markdown for review. The local browser retains feedback text across reloads, including test inputs. Clear it on shared machines. Live reply playback is limited to recent turns in the current session. The report excludes raw audio. Nothing is submitted automatically. Delete WAV files inside .private/ to clear cached compositions.

The workflow uses direct API calls with custom agent logic. It does not require a hosted Voice Agents deployment or Document AI.

## What the scores mean

The original Sarvam run included 40 core prompts and nine diagnostic recordings. See [results](tts-eval/FINDINGS.md) and [protocol](tts-eval/prereg.md). Numbers-08 scored 66.7% round-trip word error while retaining the train ID, platform and time. Long-02 scored zero, yet a listener raised a pronunciation concern. Both are candidates for investigation.

Recall measures matching fields per attempt. Time entries like 06:20 and 6:20 match. Devanagari digits are accepted. Leading zeros on identifiers matter. The original clean WER never changes when simulated noise is enabled. These are different measures. The session groups results by playback condition and audio source, counting every attempt. No sample of independent participants, prevalence estimate or TTS error rate is implied.

The PA simulation uses first-order filtering around 320–3200 Hz and 90 ms echo feedback. In Noisy PA, seeded white noise is scaled to approximately +6 dB signal-to-noise ratio relative to filtered full-clip RMS. This is a controlled stress condition, not a calibrated station recording. Generalize only after testing multiple listeners, equivalent unseen prompts and counterbalanced conditions.

## Reproduce

- `python run.py test` runs offline regression tests, including simulated API responses.
- `python run.py hooks` installs the original repository guards in a Git checkout. Set TTS_MODEL_NAME and PREVIEW_HOST in your terminal for those hooks.
- The original `python run.py generate` and `python run.py score` commands are for maintenance only and can spend credits. The UI uses a fixed snapshot of this run and verifies original hashes. Replacing a run requires refreshing the embedded data. Keep the original copies.


## Game regression checks

Run `python run.py test` for the Python suite. To run the optional browser checks, use an environment with the project requirements and Playwright installed, then run `python -m playwright install chromium` and `python tests/browser_deck.py`. Set CHROMIUM_PATH to an existing Chromium executable if needed. The checks use temporary storage, a fake microphone and mocked speech. No API credit is required. A separate test sends an SDK request through a mock HTTP transport to verify the request payload. Run `python tests/browser_release.py` to exercise the static game and `python tests/browser_station.py` for the local listening challenge.
