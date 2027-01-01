# Voice-to-Task AI Automation System

Internal AI automation backend that converts leadership **Telegram voice notes and text messages** into structured, validated tasks in **Doodle 360**. It handles speech transcription, intelligent assignee and deadline extraction, calendar validation, and instant PM notifications automatically.

## Tech Stack & Services

`Python 3.11` `FastAPI` `OpenAI Whisper` `GPT-4o` `Telegram Bot API` `Doodle 360 API` `Pydantic` `Uvicorn` `Docker`

## Key Features

- **Dual Input Modes**: Receives voice notes and text messages via **Telegram Long Polling** (default on startup) or compatible **Webhook** endpoints.
- **Voice-to-Text Intelligence**: Transcribes and translates Telegram `.ogg` voice notes to English using **OpenAI Whisper** (`whisper-1`).
- **Structured Task Extraction**: Extracts task title, description, assignee, priority, task type, account/project name, and deadline using **OpenAI GPT-4o**.
- **Doodle 360 Integration**:
  - Verifies sender identity via `/users/verify-telegram/{username}`.
  - Fetches allotted PMs (and RGT team members for Super Admins) via `/admin/{username}/allotted-pms`.
  - Creates tasks via `POST /tasks/create?telegramId={username}` using the `api-key` header.
- **Validation Guardrails**: Enforces creator allowlist checks, fuzzy PM matching, invalid calendar date checks, past-date rejection, weekday-to-date verification, and LLM drift protection.
- **Instant Telegram Notifications**: Notifies both the assigned PM and the task creator with HTML-formatted status updates.

## Documentation

- [CONTEXT.md](./CONTEXT.md) — Project purpose, user roles, external dependencies, and domain gotchas.
- [DESIGN.md](./DESIGN.md) — Architecture diagram, request lifecycle, API reference, payload schema, and configuration.

## Quick Start

### 1. Configure Environment

Create a `.env` file in the project root:

```env
OPENAI_API_KEY=<your_openai_api_key>
OPENAI_MODEL=gpt-4o
OPENAI_WHISPER_MODEL=whisper-1

TELEGRAM_BOT_TOKEN=<your_telegram_bot_token>

DOODLE360_BASE_URL=http://doodlebluelive.com:2099/api/v1/open
DOODLE360_API_KEY=<your_doodle360_api_key>
DOODLE360_TIMEOUT_SECONDS=20
```

### 2. Run Locally

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python main.py
```

The server starts on `http://127.0.0.1:2068` with interactive Swagger docs at `http://127.0.0.1:2068/docs`.

### 3. Run with Docker

```bash
docker build -t voice-to-task-ai .
docker run --env-file .env -p 2068:2068 voice-to-task-ai
```

## Testing via Swagger UI

1. Open `http://127.0.0.1:2068/docs`.
2. Call `POST /telegram/webhook` with a sample update payload:

```json
{
  "update_id": 100,
  "message": {
    "message_id": 1,
    "from": {
      "id": 934716295,
      "first_name": "Dinakaran",
      "username": "Dinakaran0"
    },
    "text": "Hi Abinash, please prepare the proposal for Synnect by Friday."
  }
}
```
