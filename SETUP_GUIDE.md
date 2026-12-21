# TaskFlow setup and user guide

TaskFlow has three parts. The **backend** must be running before either app can sign in or use the AI assistant.

| Part | Folder | What it is |
|---|---|---|
| Backend | `backend/` | Server with the database and the AI agent |
| Android app | `app/` | Kotlin app |
| Flutter app | `flutter_todo_agent/` | Separate Flutter app that uses the same backend |

You only need one of the two apps. Both show the same tasks when you sign in with the same account.

The commands are for Windows PowerShell. Start each step from the project's main folder.

## 1. Install the tools on a new computer

| Tool | Needed for | Tested with |
|---|---|---|
| [Python](https://www.python.org/downloads/) (tick **Add to PATH**) | Backend | 3.12 |
| [Android Studio](https://developer.android.com/studio) (latest version) | Both apps | Android SDK 37 |
| [Flutter](https://docs.flutter.dev/get-started/install) | Flutter app only | 3.50.3 |

Copy the project folder to the computer, or clone it from GitHub. Do not copy `venv`, `build`, `.gradle` or `.dart_tool` folders from another computer, because they only work on the computer that made them.

`.env` is not on GitHub, so each new computer needs its own (step 2).

## 2. Start the backend

First time only:

```powershell
cd backend
py -m venv venv
.\venv\Scripts\python -m pip install -r requirements.txt
Copy-Item .env.example .env
.\venv\Scripts\python -c "import secrets; print(secrets.token_hex(32))"
```

The last command prints a random key. Open `backend\.env` in a text editor and set:

- `SECRET_KEY`: the random key you just printed.
- `GEMINI_API_KEY`: a key from [Google AI Studio](https://aistudio.google.com/apikey). Without it everything works except the AI assistant.

Every time, from the `backend` folder:

```powershell
.\venv\Scripts\python -m uvicorn main:app --host 0.0.0.0 --port 8000
```

Keep this window open. To check that it works, open <http://127.0.0.1:8000/health> on the computer. It should show `{"status":"ok"}`.

If Windows asks about the firewall, allow access on **Private networks**.

## 3. Find the backend address for your device

| Where the app runs | Address to use |
|---|---|
| Android emulator on the same computer | `http://10.0.2.2:8000` |
| Real phone | `http://YOUR_PC_IP:8000` |

For a real phone:

1. Connect the phone and the computer to the same Wi-Fi.
2. Run `ipconfig` on the computer and find **IPv4 Address** under the Wi-Fi adapter, for example `192.168.1.20`.
3. Open `http://192.168.1.20:8000/health` in the phone's browser, with your own address. Continue only when it shows `{"status":"ok"}`.

The address is built into the app. If the computer's IP address changes, build and install the app again.

When testing a real phone, keep the backend window open and keep the computer connected to the same Wi-Fi. If the health page does not load from the phone, temporarily disable or reconfigure the firewall rule for Python, then confirm it works again before continuing.

## 4. Prepare the phone or emulator

- **Real phone:** in Settings, open About phone and tap the build number seven times (on Xiaomi and Redmi, tap the OS or MIUI version). Then turn on **USB debugging** in Developer options, connect the USB cable, and accept the message on the phone. Xiaomi and Redmi phones also need **Install via USB**.
- **Emulator:** in Android Studio open Device Manager, create a device, and start it.

## 5. Run an app

Replace the address with yours from step 3.

### Android app (Kotlin)

Open the project's main folder in Android Studio once and let it finish syncing. This also creates `local.properties`, which tells the build where the Android SDK is. Then:

```powershell
.\gradlew.bat installDebug -PAPI_BASE_URL=http://10.0.2.2:8000
```

Open **TODO_List** on the device.

To use the Run button in Android Studio instead, add `API_BASE_URL=http://10.0.2.2:8000` on a new line in `gradle.properties` first.

### Flutter app

```powershell
cd flutter_todo_agent
flutter pub get
flutter run --dart-define=API_BASE_URL=http://10.0.2.2:8000
```

The first build of each app downloads a lot and can take several minutes.

### Install on another phone without a cable

Build an APK file, send it to the phone, and open it there. The phone will ask you to allow installing from that source.

| App | Command | APK file |
|---|---|---|
| Kotlin | `.\gradlew.bat assembleDebug -PAPI_BASE_URL=http://YOUR_PC_IP:8000` | `app\build\outputs\apk\debug\app-debug.apk` |
| Flutter (run inside `flutter_todo_agent`) | `flutter build apk --debug --dart-define=API_BASE_URL=http://YOUR_PC_IP:8000` | `build\app\outputs\flutter-apk\app-debug.apk` |

That phone must be on the same Wi-Fi as the computer running the backend.

## 6. Use the apps

1. **Create an account** with your name, email, and a password of at least 8 characters. You are signed in right away.
2. **Add a task** with the **+** button. Set its title, description, priority, category and due date.
3. **Complete, edit or delete** tasks from the list.
4. **Find tasks** with the search box and the filters.
5. **Ask the AI assistant** in the **AI Chat** tab (Kotlin) or the **AI Assistant** tab (Flutter).

In the Kotlin app, **Home** shows only unfinished tasks due today. All tasks are under **Tasks**. It also works offline and sends your changes when the connection returns. The Flutter app always needs the backend.

Things you can ask the assistant:

- `Add a high priority task to study networks tomorrow at 5 pm`
- `Show my unfinished tasks`
- `Move it to Friday` (it remembers the conversation)
- `Mark the gym task as done`
- `Delete the gym task` (it asks first, then you press **Confirm delete**)

The assistant also understands Arabic and answers in the language you write in.

## 7. Run the tests

```powershell
# Backend
cd backend
.\venv\Scripts\python -m pytest tests

# Flutter, from flutter_todo_agent
flutter test

# Kotlin app, from the main folder
.\gradlew.bat testDebugUnitTest           # JUnit and Mockito
.\gradlew.bat connectedDebugAndroidTest   # screens and database, needs a phone or emulator
```

No Gemini key is needed. The five live AI tests are skipped unless you turn them on (see `backend/README.md`).

## 8. Fix common problems

| Problem | Solution |
|---|---|
| The app cannot connect to the server | Check that the backend window is open, then repeat the browser check in step 3. If it fails, check the Wi-Fi and the Windows firewall. If it works, the app was built with a different address: build it again. |
| The browser check fails on university or public Wi-Fi | These networks often block devices from reaching each other. Use a phone hotspot, connect the computer to it, and look up the IP address again. |
| `AI Agent is not configured` | Add `GEMINI_API_KEY` to `backend\.env` and restart the backend. |
| The assistant says something went wrong | Read the error in the backend window. It is usually a wrong key, a used-up quota, or no internet. |
| `SDK location not found` | Open the main folder in Android Studio once, or create `local.properties` there with `sdk.dir=C\:\\Users\\YOU\\AppData\\Local\\Android\\Sdk`. |
| Flutter cannot find or install the NDK | In Android Studio open SDK Manager, then SDK Tools, and install **NDK (Side by side)** with the version named in the error. |
| `SECRET_KEY must contain at least 32 characters` | Set a longer key in `backend\.env`. |
| Everyone was signed out | `SECRET_KEY` changed. Sign in again. |

Accounts and tasks are stored in `backend\todo.db`. Copy that file to move them to another computer. Delete it only if you want to start empty. The Kotlin app mirrors the server, so starting empty also removes tasks from the phone that were already synced.

Use this setup on a private network only: the apps talk to the backend over plain HTTP.
