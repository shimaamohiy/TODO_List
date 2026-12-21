# TaskFlow Project Review and Update

## Reviewed project layout

- `app/`: native Android client (Kotlin, Jetpack Compose, Room, Retrofit, WorkManager, reminders, share intents).
- `backend/`: FastAPI, SQLAlchemy, JWT authentication, task CRUD, Gemini task agent, pytest tests.
- `flutter_todo_agent/`: Flutter client for the same backend.
- `TODO_List_ACM_Format.docx`: project paper/specification.

## Changes made

### Backend
- Converted `requirements.txt` from UTF-16 to UTF-8 so standard pip tooling can read it reliably.
- Loaded `SECRET_KEY` from `backend/.env` as well as the Gemini configuration; documented a unique 32+ character key.
- Normalized registered and login email addresses to lowercase.
- Added whitespace normalization and stricter task update validation.
- Added `/health`.
- Return a clear HTTP 503 explanation if the AI Agent is called without `GEMINI_API_KEY`.
- Changed the default Gemini model to `gemini-2.5-flash`, still configurable using `GEMINI_MODEL`.
- Added backend tests for health, email normalization, and invalid task update priority.

### Flutter
- Added the release INTERNET permission and local-development cleartext HTTP setting to the main Android manifest.
- Added API URL configuration through `--dart-define=API_BASE_URL=...`.
- Added useful HTTP/connection error messages; API errors are no longer silently converted into generic registration failures.
- Added request timeouts.
- Added token persistence with `shared_preferences` and session restoration on app startup.
- Added logout.
- Added task create, edit, delete, due date, search, status filter, and surfaced API errors.
- Added Flutter API tests for registration error detail, create, and update operations.

### Native Android
- Added configurable API base URL using Gradle property `-PAPI_BASE_URL=...`.
- Enabled generated `BuildConfig` for the configured URL.
- Changed OkHttp logging so request/response bodies (including passwords and tokens) are not written to Logcat.
- Changed unique WorkManager sync policy to `APPEND_OR_REPLACE` so subsequent local changes are not silently skipped while a previous sync is pending.

### Documentation and packaging
- Rewrote the root, Backend, and Flutter READMEs with correct physical-device and emulator setup.
- Included the GitHub Actions workflow and Gradle wrapper.
- Excluded local databases, `.env`, `local.properties`, virtual environments, build outputs, IDE caches, and Python bytecode from the updated archive.

## Important setup for the Redmi physical phone

1. Connect the phone and PC to the same Wi-Fi.
2. In `backend`, activate the virtual environment and install `requirements.txt`.
3. Copy `.env.example` to `.env`, set `SECRET_KEY`, and add a valid `GEMINI_API_KEY`.
4. Run:
   `python -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload`
5. Run `ipconfig` on Windows and find the PC's Wi-Fi IPv4 address.
6. From `flutter_todo_agent`, run:
   `flutter pub get`
   `flutter run --dart-define=API_BASE_URL=http://YOUR_PC_IPV4:8000`
7. If Windows Firewall asks, allow Python/Uvicorn on the Private network.

For Android Emulator, use `http://10.0.2.2:8000` instead.

For the native Android app, build with:
`gradlew.bat assembleDebug -PAPI_BASE_URL=http://YOUR_PC_IPV4:8000/`

## Verification status and limits

- Python source files passed `compileall` syntax compilation.
- The backend pytest suite could not be executed in this review container because `pwdlib` is not installed here. Install the project's `requirements.txt` in the project's own virtual environment and rerun the tests.
- Flutter tests/analyzer and Android Gradle tests were not run in this review container because Flutter/Dart and the Android SDK/Gradle toolchain are not available here.
- The project therefore still needs a full local build/test pass on the Windows development machine after `flutter pub get`. This archive is an updated source package, not a claim that all platform builds have been executed successfully.

## Remaining production work

- Use HTTPS and remove the development cleartext HTTP allowance before release.
- Replace the development JWT secret with a private random secret.
- Add database migrations (for example Alembic) before changing deployed SQLAlchemy models.
- Review token storage hardening, backup/restore, rate limiting, and account deletion before production deployment.
- Confirm Gemini model access/quota with the API key used in `backend/.env`.

## Second review (December 2026)

### Bugs fixed
- Backend: registration always failed with a server error (`normalized_email` was never defined), so nobody could create an account.
- Backend: the default model `gemini-2.5-flash` was retired on 1 December 2026. The default is now Google's replacement, `gemini-3.5-flash-lite`.
- Android: tasks deleted by the AI agent, or on another device, stayed on the phone. Sync now removes them.
- Android: editing or deleting a task that was already gone from the server blocked sync forever.
- Android: a task completed before its first sync came back as not completed.
- Android: clearing a due date was undone by the next sync.
- Android: two syncs running at once could upload the same task twice.
- Flutter: closing the add/edit task dialog could crash the app.
- Flutter: editing a task with a category outside the fixed list crashed the app.
- Flutter: the task list now shows due dates.
- Flutter: cancelling the add dialog showed "title required". The message now appears in the dialog when saving without a title.

### Language
- Both apps and the backend messages are now in English. The agent still answers in the language the user writes in.

### Tests
- The JUnit tests failed on Java 23 and the on-device chat tests did not compile. Both are fixed.

### AI agent
- Can read, set, change and remove due dates.
- Deletion is refused by the code, not only by the prompt, unless the user was asked in the previous message.
- Categories are limited to the ones the apps can show.
- Tests now run the agent with a scripted model, with no API key needed.
