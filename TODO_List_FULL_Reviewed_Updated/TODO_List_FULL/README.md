# TaskFlow — TODO List with AI Agent

A multi-client task management project with one shared FastAPI backend:

| Component | Folder | Main technology |
|---|---|---|
| Native Android app | `app/` | Kotlin, Jetpack Compose, Room |
| Backend and AI Agent | `backend/` | FastAPI, SQLAlchemy, JWT, Gemini |
| Flutter client | `flutter_todo_agent/` | Flutter, Dart |

## Where each requirement is implemented

| Requirement | Where |
|---|---|
| Agentic support | `backend/agent.py`: Gemini chooses and chains the list, create, update and delete tools. Used from `ChatScreen.kt` and `chat_screen.dart` |
| Flutter | `flutter_todo_agent/`: a separate project that uses the same backend |
| JUnit + Mockito | `app/src/test/`: repository sync, task, chat and login view models |
| UI and database tests | `app/src/androidTest/`: Compose UI and Room |

## Getting started

Follow **[SETUP_GUIDE.md](SETUP_GUIDE.md)**. It covers installing the project on a new computer, running it on a phone or emulator, using the apps, and fixing common problems.

## Tests

```powershell
# Backend
cd backend
.\venv\Scripts\python -m pytest tests -v

# Flutter
cd ..\flutter_todo_agent
flutter test
flutter analyze

# Native Android (from project root)
.\gradlew.bat testDebugUnitTest          # JUnit + Mockito
.\gradlew.bat connectedDebugAndroidTest  # Room and Compose UI tests, needs a phone or emulator
```

The agent can list, create, update, and delete only the signed-in user's tasks. It understands due dates such as "tomorrow at 5". Deletion requires explicit confirmation, which the backend enforces. Live Gemini tests are opt-in and require a working API key.

## Security and deployment notes

- Never commit `.env`, API keys, JWT secrets, database files, or signing keys.
- Local HTTP is for development on a trusted private network only. Use HTTPS for deployment.
- Review the release build, app signing, database migrations, backup policy, and production logging before publishing.
