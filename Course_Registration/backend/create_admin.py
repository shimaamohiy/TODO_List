
from getpass import getpass

from database import SessionLocal
from models import User
from pwdlib import PasswordHash


password_hash = PasswordHash.recommended()


def create_admin():
    db = SessionLocal()

    try:
        print("=== Create Admin Account ===")

        full_name = input("Admin full name: ").strip()
        email = input("Admin email: ").strip().lower()
        password = getpass("Admin password: ")
        confirm_password = getpass("Confirm password: ")

        if not full_name or not email:
            print("Name and email are required.")
            return

        if len(password) < 8:
            print("Password must be at least 8 characters.")
            return

        if password != confirm_password:
            print("Passwords do not match.")
            return

        existing_user = db.query(User).filter(
            User.email == email
        ).first()

        if existing_user:
            print("This email is already registered.")
            return

        admin = User(
            full_name=full_name,
            email=email,
            password_hash=password_hash.hash(password),
            role="admin",
            is_active=True
        )

        db.add(admin)
        db.commit()
        db.refresh(admin)

        print("\nAdmin created successfully!")
        print(f"Admin ID: {admin.id}")
        print(f"Admin Email: {admin.email}")
        print(f"Admin Role: {admin.role}")

    except Exception as error:
        db.rollback()
        print(f"Error creating admin: {error}")

    finally:
        db.close()


if __name__ == "__main__":
    create_admin()
