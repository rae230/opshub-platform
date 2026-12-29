"""Interactive first-run administrator setup inside the restricted API container."""

import sys
from getpass import getpass

from pydantic import ValidationError
from sqlalchemy import select

from app.auth import Registration
from app.bootstrap import create_admin
from app.db.database import SessionLocal
from app.models import User


def main():
    with SessionLocal() as db:
        if db.scalar(select(User.id).where(User.role == "admin")):
            return
    if not sys.stdin.isatty():
        raise SystemExit("Run first-time setup from an interactive terminal.")
    print("Create your OpsHub administrator. Use 12 to 128 password characters.")
    while True:
        name = input("Full name: ")
        email = input("Email: ")
        password = getpass("Password: ")
        if password != getpass("Repeat password: "):
            print("Passwords did not match. Try again.")
            continue
        try:
            data = Registration(full_name=name, email=email, password=password)
        except ValidationError:
            print("Check your name, email address and password length. Try again.")
            continue
        create_admin(data)
        return


if __name__ == "__main__":
    main()
