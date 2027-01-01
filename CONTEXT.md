# Project Context — Voice-to-Task AI Automation System

## What This Project Is

The **Voice-to-Task AI Automation System** is an internal automation backend for **Doodleblue Innovations**. It converts Telegram voice notes and text messages sent by authorized leadership into structured, validated tasks in the **Doodle 360** platform.

## Problem It Solves

Leadership frequently assigns tasks on the go via voice messages or quick chat notes. Manually transcribing those messages, verifying who owns what, resolving relative dates ("by coming Friday at 3 PM"), and logging each item into Doodle 360 is slow and error-prone. This service automates the entire loop from message intake to task creation and assignee notification.

## Who Uses It

- **Super Admins** (e.g., Saravanan Manoharan, Lokesh Kumar Sivakumar) — can assign tasks to both **PMs** and **RGT** team members returned by Doodle 360.
- **Admins** (e.g., Dinakaran S, Akash K S) — can assign tasks to their allotted PMs.
- **Authorized Creators** — explicitly allowlisted Telegram handles in `backend/telegram_webhook.py` (`ALLOWED_CREATORS`). Other verified users can still receive task assignment notifications, but cannot create tasks through the bot.
- **Project Managers (PMs) & RGT Team Members** — receive Telegram assignment notifications once a task is created for them.

## Key External Dependencies

| Service | Purpose | Auth Method |
| --- | --- | --- |
| **Telegram Bot API** | Long polling (`getUpdates`), webhook updates, audio file downloads (`getFile`), and outbound notifications (`sendMessage`) | `TELEGRAM_BOT_TOKEN` |
| **OpenAI Whisper (`whisper-1`)** | Transcribes and translates Telegram `.ogg` voice notes into English text | `OPENAI_API_KEY` |
| **OpenAI GPT-4o (`gpt-4o`)** | Extracts structured JSON task objects (assignee, title, description, priority, type, account, deadline, raw date parts) | `OPENAI_API_KEY` |
| **Doodle 360 Open API** | Verifies users, fetches allotted PMs/RGT lists, lists tasks, and creates tasks | `api-key` header (`DOODLE360_API_KEY`) |

## Operational Constraints & Gotchas

1. **Single Telegram Receiver Mode**: Telegram only allows **either** Webhook **or** Long Polling at a time. On startup, `main.py` calls `/deleteWebhook` before starting the background `getUpdates` long-polling loop.
2. **Doodle 360 IST Timestamp Compensation**: The Doodle 360 backend subtracts `5:30` from received datetime values before storing them. `_build_doodle_task_payload` pre-adds `+5:30` when both `deadline` and `deadline_time` are provided so the stored timestamp matches the intended IST time.
3. **Doodle 360 `api-key` Header**: All Doodle 360 requests use the `api-key` HTTP header (not `Authorization: Bearer`). The key is loaded from `DOODLE360_API_KEY` in `.env` (with a fallback in `backend/config.py`).
4. **Doodle 360 `telegramId` Query Param**: `POST /tasks/create` passes `?telegramId=<sender_username>` as a query parameter so created tasks remain visible in the Doodle 360 UI for both the Admin and the assigned PM.
5. **Static Telegram ID Mapping**: `backend/services/telegram_identity_map.py` maps numeric Telegram user IDs to `@username` handles and full names so the service can resolve senders lacking a username and deliver notifications to assigned PMs.
6. **Strict Date Validation**: Python-side validation in `_validate_deadline` rejects invalid calendar dates (e.g., June 31), past dates, weekday-to-date mismatches, and cases where the LLM silently alters the spoken date.
7. **Secrets Hygiene**: Never commit real `.env` values (`OPENAI_API_KEY`, `TELEGRAM_BOT_TOKEN`, production `DOODLE360_API_KEY`) to version control.

## Repository Map

```text
ai_voice_task_internal/
├── main.py                              # FastAPI entry point, routes, Telegram long-polling loop
├── requirements.txt                     # Python dependencies
├── Dockerfile                           # Container image (python:3.11-slim, port 2068)
├── README.md                            # Root project README
└── backend/
    ├── config.py                        # Environment-backed Settings class
    ├── telegram_webhook.py              # Core update processor, allowlist, PM matching, date validation, API routes
    ├── services/
    │   ├── ai_pipeline_service.py       # Telegram audio download, Whisper transcription, GPT-4o extraction
    │   ├── doodle360_service.py         # REST client for Doodle 360 Open API
    │   ├── notification_service.py      # Telegram Bot API HTML notifications
    │   └── telegram_identity_map.py     # Static numeric Telegram ID <-> @username mapping
    └── Docs/
        ├── README.md                    # Documentation overview & setup guide
        ├── CONTEXT.md                   # Project context, domain rules, and gotchas
        └── DESIGN.md                    # System architecture and component design
```

## Related Branches

- `stage` — staging environment branch on Beanstalk (`beanstalk/stage`)
- `prod` — production environment branch on Beanstalk (`beanstalk/prod`)
