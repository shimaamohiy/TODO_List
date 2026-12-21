# TODO List Backend

FastAPI service shared by the native Android and Flutter clients.

## Setup (Windows PowerShell)

```powershell
cd backend
py -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `.env`:
- Set `SECRET_KEY` to a unique random value of at least 32 characters.
- Set `GEMINI_API_KEY` to a valid Google AI Studio key to enable the AI Agent.
- `GEMINI_MODEL` defaults to `gemini-3.5-flash-lite` and can be overridden if your account uses another supported model.

## Run

Run from this `backend` directory so SQLite creates `todo.db` here:

```powershell
python -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

`0.0.0.0` is required for a physical phone on the same Wi-Fi to reach the computer.
Open `http://127.0.0.1:8000/docs` on the computer to inspect the API.
`GET /health` returns `{"status":"ok"}`.

## Tests

```powershell
python -m pytest tests -v
```

Live Gemini tests are opt-in:

```powershell
$env:RUN_LIVE_AGENT_TESTS = "1"
python -m pytest tests/test_agent_live.py -v
```

## API

- `POST /auth/register` — JSON `{full_name,email,password}`
- `POST /auth/login` — form fields `username` (email) and `password`; returns a JWT
- `GET /auth/me` — current authenticated user
- `/tasks` — authenticated task CRUD and filtering
- `POST /agent/chat` — authenticated Arabic/English AI task assistant

All task and agent operations are scoped to the authenticated user. Never commit `.env` or a real `todo.db`.
