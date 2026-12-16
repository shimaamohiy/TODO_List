
# TODO List Backend

Backend API for the TODO List application built with FastAPI and SQLAlchemy.

## Technologies
- Python
- FastAPI
- SQLAlchemy
- SQLite
- JWT Authentication
- Pydantic
- Pytest

## Features
- User Registration
- User Login
- JWT Authentication
- Task CRUD Operations
- Task Search
- Filter Completed and Pending Tasks
- User Data Isolation
- Input Validation

## Project Structure

```text
backend/
├── routers/
├── tests/
├── main.py
├── database.py
├── models.py
├── schemas.py
├── security.py
└── requirements.txt
```

## Installation

```bash
python -m venv venv
```

Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Run the API

```bash
uvicorn main:app --reload
```

## Run Tests

```bash
python -m pytest tests -v
```

## API Endpoints

### Authentication

| Method | Endpoint | Description |
|---|---|---|
| POST | /auth/register | Register |
| POST | /auth/login | Login |
| GET | /auth/me | Current user |

### Tasks

| Method | Endpoint | Description |
|---|---|---|
| POST | /tasks | Create task |
| GET | /tasks | Get all tasks |
| GET | /tasks/{task_id} | Get task |
| PATCH | /tasks/{task_id} | Update task |
| DELETE | /tasks/{task_id} | Delete task |

All task endpoints require JWT authentication.
