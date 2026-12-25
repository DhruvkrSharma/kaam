# Kaam — Voice Task & WhatsApp Draft Agent

Kaam is a lightweight voice-and-text task management assistant built for Indian users. It accepts Hindi, Hinglish, and English via voice or text, resolves relative dates (e.g., `kal`, `parso`, weekdays, `in N days`) into strict ISO `YYYY-MM-DD` dates in IST (`Asia/Kolkata`), manages tasks, and drafts WhatsApp messages with one-click `wa.me` links.

## Features

- **Voice & Text Input**: Record audio directly in the browser via `MediaRecorder` (`POST /turn/audio`) or submit text (`POST /turn`).
- **Sarvam AI Integration**: Uses Sarvam STT (`saaras:v4`, with optional `translit` mode for Romanized Hinglish) and Sarvam LLM (`sarvam-105b`) with function calling.
- **Deterministic Guardrails**: Enforces strict ISO `YYYY-MM-DD` date validation, boolean checks on task completion, and structured tool-call parsing with `422` / `503` error handling.
- **WhatsApp Drafts**: Generates `https://wa.me/?text=...` links and persists drafted messages in browser `localStorage`.
- **Prompt Versioning**: Switch between `v1` (baseline) and `v2` (few-shot enhanced) system prompts from the UI or API.
- **Rate Limiting**: Per-IP hourly turn limits and a configurable global daily turn cap.

## Project Structure

```text
kaam/
├── app.py              # FastAPI server, rate limiting, and session handling
├── agent.py            # Tool definitions, LLM response parsing, and tool execution
├── prompts.py          # v1 and v2 system prompt builders
├── normalize.py        # Text normalization and relative date resolution
├── sarvam.py           # Sarvam STT and Chat Completions client
├── errors.py           # Custom ParseError and Upstream exceptions
├── static/
│   └── index.html      # Self-contained frontend UI
├── tests/
│   └── test_kaam.py    # Unit and FastAPI integration tests
├── requirements.txt
├── .env.example
└── Dockerfile
```

## Quick Start (Local)

1. **Clone and enter the project**:
   ```bash
   git clone https://github.com/DhruvkrSharma/kaam.git
   cd kaam
   ```

2. **Create a virtual environment and install dependencies**:
   ```bash
   python3 -m venv .venv
   .venv/bin/pip install -r requirements.txt
   ```

3. **Configure environment variables**:
   ```bash
   cp .env.example .env
   ```
   Edit `.env` and set your `SARVAM_API_KEY`.

4. **Run the server**:
   ```bash
   .venv/bin/uvicorn app:app --reload --port 8000
   ```
   Open `http://localhost:8000` in your browser.

## API Endpoints

| Method | Path | Description |
| --- | --- | --- |
| `GET` | `/health` | Returns server status, current IST date, and daily turn count |
| `GET` | `/` | Serves the frontend UI |
| `POST` | `/turn` | Form fields: `text`, `version` (`v2` or `v1`) |
| `POST` | `/turn/audio` | Multipart form: `file`, `language_code` (`hi-IN`), `mode` (`translit` or empty), `version` |

## Docker / Hugging Face Spaces

Build and run with Docker:

```bash
docker build -t kaam-agent .
docker run -p 7860:7860 -e SARVAM_API_KEY=your_key_here kaam-agent
```

For Hugging Face Spaces (Docker SDK), add `SARVAM_API_KEY` under **Settings → Variables and secrets**, then push `main` to your Space remote.

## Running Tests

```bash
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv/bin/pytest -v
```
