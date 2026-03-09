# Voice-to-Task AI Automation System — End-to-End Verification Guide

This guide provides the complete steps to verify that the system works exactly as defined in the **Product Roadmap**.

---

## 🛠️ Phase 1: Environment & Database
**1. Start PostgreSQL Service**
```bash
brew services start postgresql@17
```
**2. Check Records (Optional)**
Check if the seeded users exist with their Telegram IDs:
```bash
/opt/homebrew/opt/postgresql@17/bin/psql -d voice_task_db -c "SELECT full_name, role, telegram_user_id FROM users;"
```

---

## 🚀 Phase 2: Start the Services
You need **three** terminal windows.

### Terminal 1: Backend (FastAPI)
```bash
source venv/bin/activate
cd backend
python main.py
```
*   Wait for: `✅ Database tables created/verified successfully`.

### Terminal 2: Frontend (Dashboard)
```bash
cd frontend
npm run dev
```
*   Open [http://localhost:3000](http://localhost:3000)

### Terminal 3: Database UI (pgweb)
```bash
pgweb --url "postgres://shalini@localhost:5432/voice_task_db?sslmode=disable"
```
*   Open [http://localhost:8081](http://localhost:8081)

---

## 🧪 Phase 3: Testing the Telegram Bot (AI Pipeline)
Since you are testing locally, you can simulate a Telegram voice note using the **Swagger UI**.

1.  Open **[http://localhost:8000/docs](http://localhost:8000/docs)**.
2.  Find the `POST /webhook` endpoint.
3.  Click **Try it out** and paste this JSON to simulate a voice note from **Saran** (Telegram ID `123456789`):
```json
{
  "update_id": 100,
  "message": {
    "message_id": 1,
    "from": {
      "id": 123456789,
      "first_name": "Saran"
    },
    "voice": {
      "file_id": "ABC123MOCK"
    }
  }
}
```
4.  **Click Execute**.
5.  **What to expect**:
    *   The backend will use the **AIPipelineService** to "transcribe" and "extract" a task.
    *   It will automatically create a task in the database.
    *   Go to your **Dashboard (Port 3000)** and refresh — you will see a new task: **"Prepare Proposal - Synnect"** created by "Saran" and labeled as **"Created by AI"**.

---

## 📊 Phase 4: Dashboard & Role-Based Testing

### 1. Leadership View (Saran)
*   **Login**: `saran` / `Saran@123`
*   **Action**: You can see ALL tasks across all teams. You can use filters to find tasks.
*   **Create Task**: Click "Create Task" in the menu and manually assign a task to **Vikesh**.

### 2. Assignee View (Vikesh)
*   **Logout** and **Login**: `vikesh` / `User@123`
*   **Action**: Vikesh can **only** see tasks assigned to him.
*   **Restriction**: The "Create Task" button is gone.

---

## 📝 Credentials Summary
| Role | Username | Password | Telegram ID (for bot test) |
| :--- | :--- | :--- | :--- |
| **Leadership** | `saran` | `Saran@123` | `123456789` |
| **Assignee** | `vikesh` | `User@123` | `444444444` |

---

## 📁 Technical Roadmap Status
*   [x] **Phase 3 (AI Pipeline)**: Implemented in `services/ai_pipeline_service.py` (Whisper/LLM integration).
*   [x] **Phase 4 (Backend)**: FastAPI + PostgreSQL + Alembic completed.
*   [x] **Phase 5 (Dashboard)**: React + Tailwind + Lucide Icons completed.
*   [x] **Phase 6 (Notifications)**: Implemented in `services/notification_service.py`.