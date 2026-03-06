# AutoGen API + DB + Email + Weather + Streamlit UI

A simple AutoGen project with a browser chat UI.

## Features

- OpenAI model via AutoGen AgentChat
- External API lookup tool
- SQLite customer notes database
- SMTP email sending tool with dev-mode fallback
- Weather lookup tool
- Streamlit chat UI

## Project structure

```text
autogen_api_db_email_ui/
├── app.py
├── agent_backend.py
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

## Setup

### 1. Create a virtual environment

```bash
python -m venv .venv
source .venv/bin/activate   # macOS/Linux
```

On Windows PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure environment variables

```bash
cp .env.example .env
```

Open `.env` and set:

- `OPENAI_API_KEY`
- Optional SMTP settings if you want real email sending

If SMTP is not configured, the email tool will run in development mode and return a preview instead of sending.

## Run the app

```bash
streamlit run app.py
```

Then open the local URL shown by Streamlit in your browser.

## Example prompts

- `Get user 1 from API`
- `Save note for cust-001 saying customer requested onboarding help`
- `Show notes for cust-001`
- `Send email to demo@example.com with subject "Follow Up" and summarize cust-001`
- `What's the weather in Austin?`
- `Get user 2 from API, save a note for cust-002, then email demo@example.com`

## Notes

### API tool
The app uses a simple public demo API for user data.

### Database tool
SQLite creates a local file named `app_data.db` in the project folder.

### Email tool
For Gmail, use an app password rather than your normal password.

### Weather tool
The weather tool uses a public geocoding + weather API flow.

## Suggested next improvements

- Keep a persistent conversation thread for the agent
- Add tool execution logs in the Streamlit sidebar
- Add structured forms for email and note entry
- Split tools into separate modules
- Add Docker support
