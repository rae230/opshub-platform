from contextlib import contextmanager
from threading import BoundedSemaphore

from fastapi import HTTPException
from pwdlib import PasswordHash

password_hash = PasswordHash.recommended()
# Limit concurrent Argon2 work within each 512 MiB API container.
slots = BoundedSemaphore(2)


@contextmanager
def hashing_slot():
    if not slots.acquire(blocking=False):
        raise HTTPException(429, "Authentication busy", headers={"Retry-After": "2"})
    try:
        yield
    finally:
        slots.release()


def hash_password(password: str) -> str:
    with hashing_slot():
        return password_hash.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    with hashing_slot():
        return password_hash.verify(plain_password, hashed_password)
