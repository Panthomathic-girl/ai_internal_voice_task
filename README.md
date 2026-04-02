# Voice-to-Task AI Automation System

This project is a dedicated AI backend for converting Telegram voice notes and text messages into structured tasks, which are then automatically created in the **Doodle 360** platform.

## 🚀 Key Features
- **Telegram Webhook Integration**: Receives and processes messages directly from a Telegram bot.
- **AI Processing (Groq)**: Uses Groq Whisper for audio transcription and Llama 3 for intelligent task extraction (Project Manager, Task Details, Priority, etc.).
- **Doodle 360 Integration**: 
  - Verifies admin users via Doodle 360 APIs.
  - Validates if a PM is allotted to the admin before task creation.
  - Formats and pushes task data to the Doodle 360 Create Task API.
- **PM Notifications**: Automatically notifies the assigned Project Manager on Telegram when a new task is created.

## 🛠️ Setup & Installation

1. **Environment Configuration**
   Update the `backend/.env` file with your credentials:
   ```env
   GROQ_API_KEY=your_groq_key
   TELEGRAM_BOT_TOKEN=your_bot_token
   ```

2. **Backend Setup**
   ```bash
   # Create and activate virtual environment
   python3 -m venv venv
   source venv/bin/activate

   # Install dependencies
   pip install -r requirements.txt

   # Start the server
   cd backend
   python main.py
   ```

## 🧪 Testing the Webhook

You can test the integration by sending a voice note or text message to your Telegram bot.

**Alternative: Testing via Swagger UI**
1.  Open **[http://localhost:8000/docs](http://localhost:8000/docs)**.
2.  Use the `POST /telegram/webhook` endpoint.
3.  Payload example (simulating an admin message):
    ```json
    {
      "update_id": 100,
      "message": {
        "message_id": 1,
        "from": {
          "id": 1952503403,
          "first_name": "Saran"
        },
        "text": "Hi Abinash, please prepare the proposal for Synnect by Friday."
      }
    }
    ```

## 📂 Project Structure
- `backend/main.py`: Entry point for the FastAPI server.
- `backend/telegram_webhook.py`: Main logic for processing Telegram updates.
- `backend/services/`:
  - `ai_pipeline_service.py`: Transcription and extraction via Groq.
  - `doodle360_service.py`: Communication with Doodle 360 APIs.
  - `notification_service.py`: Telegram notifications.
  - `telegram_identity_map.py`: Mapping for Telegram IDs and Usernames.