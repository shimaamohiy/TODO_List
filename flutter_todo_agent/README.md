# Flutter TODO Agent

Flutter client for the shared FastAPI backend.

## Features

- Register and sign in with JWT authentication
- Persist the login token across app restarts
- View, search, filter, create, complete, and delete tasks
- Arabic/English AI task assistant with conversation history and delete confirmation
- Useful server/connection error messages instead of hiding API failures

## Configure the backend address

1. Connect the computer and physical Android phone to the same Wi-Fi.
2. Start FastAPI from `../backend` with `--host 0.0.0.0 --port 8000`.
3. Find the computer's IPv4 address using `ipconfig` (Wi-Fi adapter).
4. Run Flutter with that address:

```powershell
flutter pub get
flutter run --dart-define=API_BASE_URL=http://192.168.x.x:8000
```

Replace `192.168.x.x` with the computer's actual IPv4 address. The default is the last address used during development (`192.168.100.10`), but it may change when the Wi-Fi network changes.

For the Android emulator use:

```powershell
flutter run --dart-define=API_BASE_URL=http://10.0.2.2:8000
```

If a physical phone cannot connect, allow Python/Uvicorn through Windows Defender Firewall on the **Private network** and confirm the backend terminal says it is listening on `0.0.0.0:8000`.

The Android manifest currently permits cleartext HTTP for local development. Use HTTPS and remove the cleartext exception before a production release.

## Tests

```powershell
flutter test
flutter analyze
```
