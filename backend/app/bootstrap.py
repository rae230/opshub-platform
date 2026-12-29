"""Create the first administrator locally. Never promote a public registration."""

from getpass import getpass

from sqlalchemy import select, text

from app.auth import Registration, hash_password
from app.db.database import SessionLocal
from app.models import User
from app.models.operations import Event


def bootstrap():
    data = Registration(
        full_name=input("Full name: "), email=input("Email: "), password=getpass()
    )
    create_admin(data)


def create_admin(data: Registration):
    with SessionLocal.begin() as db:
        db.execute(text("LOCK TABLE users IN SHARE ROW EXCLUSIVE MODE"))
        if db.scalar(select(User.id).where(User.role == "admin")):
            raise SystemExit("An administrator exists")
        if db.scalar(select(User.id).where(User.email == data.email.lower())):
            raise SystemExit("Account already registered")
        u = User(
            email=data.email.lower(),
            full_name=data.full_name,
            hashed_password=hash_password(data.password),
            role="admin",
        )
        db.add(u)
        db.flush()
        db.add(Event(actor=u.id, action="administrator initialized"))


if __name__ == "__main__":
    bootstrap()
