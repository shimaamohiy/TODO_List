# TaskFlow - To-Do List with AI Agent

TaskFlow is a multi-platform task management project that provides a native Android app and a Flutter app using one shared FastAPI backend.

| Component | Folder | Technology |
|---|---|---|
| Native Android app | app/ | Kotlin, Jetpack Compose, Room, Retrofit, WorkManager |
| Shared backend and AI agent | backend/ | FastAPI, SQLAlchemy, JWT, Google Gemini |
| Flutter app | flutter_todo_agent/ | Flutter and Dart |

## Features

- User registration and login with JWT authentication
- Create, edit, complete, and delete tasks
- Assign priorities, categories, descriptions, and due dates
- Search tasks and filter by status, priority, and category
- Dashboard totals and completion progress
- Device reminders and task sharing on Android
- Offline task storage and background synchronization
- A Gemini-powered assistant that manages tasks through natural-language commands
- Arabic and English AI responses based on the user's language
- Separate native Android and Flutter clients sharing the same account and tasks

## Architecture

text
Native Android <----+
                    +-- FastAPI REST API -- SQLAlchemy database
Flutter Client  <---+             |
                                +-- Gemini AI Agent


The Android app stores tasks in a local Room database and uses WorkManager to synchronize pending changes with the backend. The Flutter app stores the login session and communicates directly with the same APIs.

The AI agent can list, create, update, and delete tasks only for the signed-in user. Task deletion requires confirmation, and the backend enforces this rule independently of the AI prompt.

## Requirements

- Python 3.12
- Android Studio and Android SDK
- Flutter 3.50.3 or compatible
- A Gemini API key for AI chat only

## Getting started

Follow [SETUP_GUIDE.md](SETUP_GUIDE.md) for installation, backend startup, emulator and physical-phone configuration, app commands, and troubleshooting.

Quick backend start:

powershell
cd backend
py -m venv venv
.\venv\Scripts\python -m pip install -r requirements.txt
Copy-Item .env.example .env
.\venv\Scripts\python -m uvicorn main:app --host 0.0.0.0 --port 8000


Set SECRET_KEY and optionally GEMINI_API_KEY in backend\.env.

## Testing

powershell
# Backend
cd backend
.\venv\Scripts\python -m pytest tests -v

# Flutter
cd ..\flutter_todo_agent
flutter test
flutter analyze

# Native Android unit tests
cd ..
.\gradlew.bat testDebugUnitTest

# Native Android UI and database tests (requires a phone or emulator)
.\gradlew.bat connectedDebugAndroidTest


The live Gemini tests are skipped unless a valid API key is configured. Agent tests can run with a scripted model and do not require Gemini.

## Project tests

| Area | Location |
|---|---|
| Backend API and agent tests | backend/tests/ |
| Android JUnit and Mockito tests | app/src/test/ |
| Android Compose UI and Room tests | app/src/androidTest/ |
| Flutter API and widget tests | flutter_todo_agent/test/ |

## Security and deployment

- Never commit .env, API keys, JWT secrets, database files, or signing keys.
- The backend applies JWT authentication and limits task operations to the current account.
- Development HTTP communication should be used only on a trusted private network.
- Use HTTPS and production secret management before deployment.
- Review database migrations, token storage, backups, rate limiting, and app signing before release.