# Kaam · Voice Vault

Team retro | Abhinav Shakya and Dhruv Kumar | Sarvam Year-End Hackathon · Beta Testers

**Can your friend unlock a message using only their ears?** Hide a surprise on a virtual cassette. A friend follows three spoken clues on the same device. The game records where a listener missed a detail and lets the team inspect the exact wording that caused confusion.

## Play your first round

1. Choose **Play the mystery**. Play each note to the end, then pick the detail you heard. Unlock all three to reveal Side B. The local demo uses saved Sarvam speech. Public practice uses English eSpeak NG clips and a device voice for the ending where available.
2. Choose **Make one for a friend**. Record up to 20 seconds locally or let Sarvam’s latest TTS model speak a fictional message. Hand the device to another player. A recording stays in that tab. A typed message goes to Sarvam and may be cached on the local server. The game does not encrypt or deliver private messages. Use fictional details.
3. For a new Hinglish round, set TTS_LANG=hi-IN and enable generated clues. The game varies a locker code, a corrected gate and a deadline. Each new clue and alternate reading can cost a synthesis request under normal chunk settings. The built-in demo is available without a key.
4. After a miss, slow the clip down or try alternative wording with preview access. Read the report on Side B. Add listening notes, suggest a change and download the Markdown. The export includes all session feedback but excludes the game reward. Clear old feedback before starting an independent review.
5. First-try score counts clues answered correctly on the first selection, including replays. Repeated guesses and elimination can improve the score. A miss cannot by itself identify a model error or establish a pronunciation improvement.

## 60-second team demo

Record “Dhruv, humne finally ship kar diya!” out of earshot. Give Dhruv the laptop and ask him to unlock the tape. Show a clue, his choice and the surprise. Open Feedback and explain which details were difficult to hear. Show the original and revised wording if a retry happened. Keep private preview media within authorized channels.

The same app includes a single-turn support simulator under Agent QA, plus Recall, Compose, Recordings, Stress tests and Feedback. All calls are fictional.

## Run privately

Extract the folder somewhere new, open a terminal in the folder containing run.py, and use Python 3.10+.

```sh
python run.py
```

Windows also supports `py run.py`. The first launch installs dependencies into .venv and requires internet. Open [Kaam](http://127.0.0.1:8000). If the port is occupied use `python run.py --port 8001`. Stop with Ctrl+C.

The original 49 preview recordings work locally without an API key. The launcher copies .env.example to .env on first launch. To make new speech, use your authorized local SARVAM_API_KEY and TTS_MODEL_NAME or TTS_MODEL_ID in that file, then restart. Keep the preview identifier, private docs, credentials and WAVs off public channels. No external key is included. The only active app is this FastAPI project.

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

## Explore without credentials

Start with **Inspect recording** on the home screen. Listen to the end of long-02, log a timestamped observation, then check the exported report. The saved clips predate the agent tests. They provide evidence about speech quality only.

1. Give a listener the **Recall** screen. Choose Train departure, Delivery window, Payment notice or Callback number. The listener hears the audio, then fills in the fields. Blank means missed. The score is saved to Feedback automatically. Try clean audio first. A repeated attempt is practice because the answers have already been revealed.
2. To vary conditions use **PA speaker** or **Noisy PA**. Both simulate a restricted frequency range with a short echo. Noisy PA adds reproducible synthetic noise. No API call is required for an existing clip.
3. Choose **Create announcement** to test a fictional last-minute platform change. Specify an ID, old platform, new platform and time. With local credentials, generate the clip in the configured language and hand the screen to a different listener. Ask for the new platform. Without credentials this custom test uses English device speech if available. A browser voice may rely on an online service. Use fictional data.
4. **Compose** lets you compare A and B, keeping time and platform fixed while changing just the ID reading. Script pair uses two saved recordings in the private package. For a controlled comparison use the same current settings on both sides. Select Regenerate both only when you intend to spend credits. An English rewrite is a suggestion and may not change pronunciation. Check the actual audio.
5. **Recordings** offers 49 original waveforms and scores where available. Play the ending of long-02 or codeswitch-01. Add a note including the timestamp. **Stress tests** contains 12 paired prompts, five repeat durations and an optional 499/500/501-character check with up to three live requests. Compare voices can send up to six chunks per side. The editor splits text at 480 characters or fewer and inserts 200 ms between chunks. The raw limit check bypasses splitting.

## What the scores mean

The original Sarvam run included 40 core prompts and nine diagnostic recordings. See [results](tts-eval/FINDINGS.md) and [protocol](tts-eval/prereg.md). Numbers-08 scored 66.7% round-trip word error while retaining the train ID, platform and time. Long-02 scored zero, yet a listener raised a pronunciation concern. Both are candidates for investigation.

Recall measures matching fields per attempt. Time entries like 06:20 and 6:20 match. Devanagari digits are accepted. Leading zeros on identifiers matter. The original clean WER never changes when simulated noise is enabled. These are different measures. The session groups results by playback condition and audio source, counting every attempt. No sample of independent participants, prevalence estimate or TTS error rate is implied.

The PA simulation uses first-order filtering around 320–3200 Hz and 90 ms echo feedback. In Noisy PA, seeded white noise is scaled to approximately +6 dB signal-to-noise ratio relative to filtered full-clip RMS. This is a controlled stress condition, not a calibrated station recording. Generalize only after testing multiple listeners, equivalent unseen prompts and counterbalanced conditions.

## Public deployment

Use the standard uvicorn app:app launch with KAAM_LOCAL unset. Render also disables private routes. The four English WAVs in practice/ were generated with eSpeak NG purely to demonstrate the interaction outside the private environment. Practice scores must stay separate from Sarvam findings. Dynamic English browser demos use device speech. Public mode cannot synthesize with the preview key or serve original preview WAVs. The bundled public UI still contains derived measurements, inputs and transcripts. Check sharing permissions before publishing those materials.

**Never upload the whole private ZIP.** Git and Docker ignore preview audio, generation logs, .env and the cache. Review staged files before publishing. Keep live testing on the authorized local machine.

## Reproduce

- `python run.py test` runs offline regression tests, including simulated API responses.
- `python run.py hooks` installs the original repository guards in a Git checkout. Set TTS_MODEL_NAME and PREVIEW_HOST in your terminal for those hooks.
- The original `python run.py generate` and `python run.py score` commands are for maintenance only and can spend credits. The UI uses a fixed snapshot of this run and verifies original hashes. Replacing a run requires refreshing the embedded data. Keep the original copies.
