# System Design — Voice-to-Task AI Automation System

## Architecture Overview

The backend is a lightweight **FastAPI** service that runs **Telegram Long Polling** in the background alongside HTTP endpoints for health checks, backward-compatible webhook delivery, and task listing.

```mermaid
flowchart TD
    A["Leadership (Telegram Voice Note / Text)"] --> B["main.py (Long Polling /getUpdates) or POST /telegram/webhook"]
    B --> C["Identity Resolution (telegram_identity_map.py)"]
    C --> D["Doodle 360 User Verification (/users/verify-telegram/{username})"]
    D --> E{"In ALLOWED_CREATORS?"}
    E -- No --> X["Ignore task creation & return status"]
    E -- Yes --> F["Fetch Allotted PMs/RGT (/admin/{username}/allotted-pms)"]
    F --> G{"Voice or Text?"}
    G -- Voice --> H["Download .ogg -> OpenAI Whisper (translations)"]
    G -- Text --> I["Use message text directly"]
    H --> J["OpenAI GPT-4o JSON Task Extraction"]
    I --> J
    J --> K["PM Matching (ID -> AI match -> fuzzy SequenceMatcher >= 0.75)"]
    K --> L["Strict Deadline Validation (_validate_deadline)"]
    L -- Invalid --> N1["Notify sender of validation error"]
    L -- Valid --> M["POST /tasks/create?telegramId={username} (+5:30 IST offset)"]
    M --> N2["Notify assigned PM via Telegram"]
    M --> N3["Send confirmation summary to leadership"]
```

## End-to-End Request Lifecycle

1. **Ingestion**
   - **Primary mode (Long Polling)**: `main.py` removes any existing Telegram webhook on startup and launches `_run_long_polling()` as an `asyncio` background task calling `GET /getUpdates` (`timeout=30`, client timeout `35s`).
   - **Webhook mode (Compatible API)**: `POST /telegram/webhook`, `POST /ai/webhook`, `POST /telegram/telegram-webhook`, and `POST /ai/telegram-webhook` all route to `_process_update(update)`.

2. **Identity & Authorization**
   - Resolves the sender's `@username` from the update payload or falls back to `USER_MAPPING` in `telegram_identity_map.py`.
   - Calls `Doodle360Service.verify_telegram_user(username)` (`GET /users/verify-telegram/{username}`).
   - Checks whether the normalized sender username or Doodle 360 `telegramId` is in `ALLOWED_CREATORS`.

3. **Team Scope Lookup**
   - Calls `Doodle360Service.get_allotted_pms(username)` (`GET /admin/{username}/allotted-pms`).
   - Normalizes both response shapes:
     - **Super Admin**: `{"PMs": [...], "RGT": [...]}` merged into one list.
     - **Admin**: flat list `[...]`.

4. **AI Processing (`AIPipelineService`)**
   - **Voice note**: Downloads the `.ogg` file from Telegram to `/tmp/{file_id}.ogg`, transcribes/translates to English with **OpenAI Whisper** (`client.audio.translations.create`), and deletes the temp file in a `finally` block.
   - **Text message**: Skips download/transcription and ignores slash commands (`/...`).
   - **Structured extraction**: Injects an **8-day upcoming calendar reference table** and the sender's allotted PM list into the **GPT-4o** prompt (`temperature=0.1`, `response_format={"type": "json_object"}`).
   - Returns an array of task objects containing matched PM hints, `task_title`, `description`, `priority`, `task_type`, `account_name`, `deadline`, `deadline_time`, and raw spoken date fields (`mentioned_day`, `mentioned_date_number`, `mentioned_month`, `mentioned_year`).

5. **Validation & Matching**
   - **PM Resolution** (in priority order):
     1. Exact ID match (`doodle_id` or `id`)
     2. Fuzzy match on AI's `matched_pm_name` (`SequenceMatcher` >= `0.75`, substring boost to `0.95`)
     3. Fuzzy match on `mentioned_pm_name`
   - **Deadline Validation (`_validate_deadline`)**:
     - Rejects invalid calendar dates (e.g., June 31).
     - Rejects past dates (evaluated on the user's raw spoken date when available).
     - Rejects weekday/date mismatches (e.g., "Monday, June 2" when June 2 is a Tuesday).
     - Rejects date discrepancies where the LLM altered the user's explicitly spoken date.

6. **Task Creation (`Doodle360Service`)**
   - Builds the payload in `_build_doodle_task_payload`.
   - Applies `+5:30` IST offset when both `deadline` and `deadline_time` are provided to cancel the Doodle 360 server's `-5:30` adjustment.
   - Sends `POST /tasks/create?telegramId=<sender_username>` with a single-element JSON list `[payload]` and the `api-key` header.

7. **Notifications (`NotificationService`)**
   - Sends HTML-formatted Telegram messages (`parse_mode: "HTML"`):
     - Success message per created task to the sender.
     - Assignment notification to the PM (if a numeric Telegram ID is present on the PM object or in `USER_MAPPING`).
     - Summary count confirmation (`confirm_to_leadership`) after processing all extracted tasks.
     - Explicit rejection/error messages for unresolvable PMs, invalid dates, or API failures.

## API Endpoints

| Method | Path | Description |
| --- | --- | --- |
| `GET` | `/` | Root status response (`service`, `version`, `mode`, `docs`) |
| `GET` | `/health` | Health check (`{"status": "healthy", "mode": "long_polling"}`) |
| `POST` | `/telegram/webhook` | Backward-compatible Telegram webhook endpoint |
| `POST` | `/telegram/telegram-webhook` | Doodle 360 integration input endpoint |
| `GET` | `/telegram/tasks` | Lists tasks from Doodle 360 (`/tasks/list`) |
| `POST` | `/ai/webhook` | Alias of `/telegram/webhook` |
| `POST` | `/ai/telegram-webhook` | Alias of `/telegram/telegram-webhook` |
| `GET` | `/ai/tasks` | Alias of `/telegram/tasks` |
| `GET` | `/docs` | Swagger UI interactive API documentation |

## Doodle 360 Task Payload Schema

```json
[
  {
    "task_title": "Prepare Synnect proposal",
    "date_assigned": "2026-11-18",
    "team": "Dinakaran",
    "account_name": "Synnect",
    "task_type": "Proposal",
    "task_description": "Prepare and share the proposal for Synnect",
    "assigned_to": "Abinash Baskar",
    "priority": "High",
    "deadline": "2026-11-20T20:30:00",
    "status": "Pending",
    "last_updated": "2026-11-18",
    "comments": "",
    "translation": "Hi Abinash, please prepare the proposal for Synnect by Friday at 3 PM.",
    "task_health": "On Track"
  }
]
```

## Supported Task Types

`Pre-sales Call/Meeting`, `RFP`, `Proposal`, `Delivery`, `Escalation`, `Email Reply`, `Profile Sourcing`, `Resource Allocation`, `Sign off`, `Contracts`, `Payment follow up`, `Kick off Meeting`, `Client Meeting setup/Invite`, `Follow up`, `Project Status`, `Approach/Plan`, `Prototype`.

## Configuration (`backend/config.py`)

| Variable | Default | Description |
| --- | --- | --- |
| `OPENAI_API_KEY` | `None` | OpenAI API key (enables mock fallbacks if unset) |
| `OPENAI_MODEL` | `gpt-4o` | Chat model used for structured task extraction |
| `OPENAI_WHISPER_MODEL` | `whisper-1` | Audio model used for transcription/translation |
| `TELEGRAM_BOT_TOKEN` | `None` | Telegram Bot token for polling, file download, and notifications |
| `DOODLE360_BASE_URL` | `http://doodlebluelive.com:2099/api/v1/open` | Base URL for Doodle 360 Open API |
| `DOODLE360_API_KEY` | Fallback configured in `config.py` | Value sent in the `api-key` header |
| `DOODLE360_TIMEOUT_SECONDS` | `20` | HTTP request timeout for Doodle 360 calls |

## Deployment

- **Container**: Built from `Dockerfile` using `python:3.11-slim`.
- **Runtime**: `uvicorn main:app --host 0.0.0.0 --port 2068`.
- **Exposed Port**: `2068`.
