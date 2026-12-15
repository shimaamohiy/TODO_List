
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from main import app
from database import Base
from models import User
from auth import get_db as auth_get_db, create_access_token

from routers.courses import get_db as courses_get_db
from routers.sections import get_db as sections_get_db
from routers.users import get_db as users_get_db
from routers.enrollments import get_db as enrollments_get_db
from routers.completed_courses import get_db as completed_courses_get_db
from routers.prerequisites import get_db as prerequisites_get_db


test_engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool
)

TestingSessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=test_engine
)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture
def client():

    Base.metadata.create_all(bind=test_engine)

    dependencies = [
        courses_get_db,
        sections_get_db,
        users_get_db,
        enrollments_get_db,
        completed_courses_get_db,
        prerequisites_get_db,
        auth_get_db
    ]

    for dependency in dependencies:
        app.dependency_overrides[dependency] = override_get_db

    # Create test admin
    db = TestingSessionLocal()

    test_admin = User(
        full_name="Test Admin",
        email="admin@test.com",
        password_hash="test-password",
        role="admin",
        is_active=True
    )

    db.add(test_admin)
    db.commit()
    db.refresh(test_admin)

    admin_token = create_access_token({
        "sub": str(test_admin.id),
        "role": test_admin.role
    })

    db.close()

    with TestClient(app) as test_client:

        test_client.headers.update({
            "Authorization": f"Bearer {admin_token}"
        })

        yield test_client

    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=test_engine)
