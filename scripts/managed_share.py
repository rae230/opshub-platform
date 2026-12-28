"""Fixed-path adapter for the trusted checkout. No interactive input or shell."""

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from uuid import UUID

import share_backup as storage


def run(root, team, action, receipt, job, expected):
    if not re.fullmatch("[a-z][a-z0-9]{0,23}", team):
        raise ValueError
    if not root.is_absolute() or root.resolve(strict=True) != root:
        raise ValueError
    if root.stat().st_mode & 0o077 or root.stat().st_uid != os.getuid():
        raise ValueError
    key = root / "transfer.key"
    if (
        key.is_symlink()
        or not key.is_file()
        or key.stat().st_size not in (64, 65)
        or key.stat().st_mode & 0o077
        or key.stat().st_uid != os.getuid()
    ):
        raise ValueError
    if not re.fullmatch(rb"[a-f0-9]{64}\n?", key.read_bytes()):
        raise ValueError
    share = root / "network"
    with (
        storage.directory(root, network=False),
        storage.directory(share, network=True) as fd,
    ):
        info = os.fstat(fd)
        destination = hashlib.sha256(
            f"{info.st_dev}:{info.st_ino}:{root}".encode()
        ).hexdigest()
    version = key.stat()
    generation = hashlib.sha256(
        f"{version.st_ino}:{version.st_ctime_ns}".encode()
    ).hexdigest()
    plan = {
        "action": action,
        "team": team,
        "destination": destination,
        "key_generation": generation,
    }
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        if action == "send" and receipt is None:
            source = root / "prepared.dump"
            if (
                source.is_symlink()
                or not source.is_file()
                or source.stat().st_mode & 0o077
            ):
                raise ValueError
            local = source
            if job:
                local = Path(tmp) / "snapshot.dump"
                shutil.copyfile(source, local)
            with local.open("rb") as stream:
                if stream.read(5) != b"PGDMP":
                    raise ValueError
                stream.seek(0)
                plan.update(
                    bytes=os.fstat(stream.fileno()).st_size,
                    sha256=storage.digest(stream),
                )
        elif action == "fetch" and re.fullmatch(
            "[a-f0-9]{32}:[a-f0-9]{64}", receipt or ""
        ):
            plan["receipt"] = receipt
            local = root / f"retrieved-{UUID(job)}.dump" if job else None
        else:
            raise ValueError
        if not job:
            return plan
        if expected != plan:
            raise ValueError
        private = Path(tmp) / "transfer.key"
        private.write_bytes(key.read_bytes())
        private.chmod(0o600)
        if key.stat().st_ctime_ns != version.st_ctime_ns:
            raise ValueError
        return storage.transfer(
            action,
            share,
            team,
            local,
            private,
            root,
            receipt,
            mount=(info.st_dev, info.st_ino),
        )


if __name__ == "__main__":
    try:
        data = json.load(sys.stdin)
        data["root"] = Path(data["root"])
        print(json.dumps(run(**data)))
    except (OSError, ValueError, TypeError, subprocess.SubprocessError):
        sys.exit(1)
