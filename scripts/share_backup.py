"""Transfer an encrypted PostgreSQL dump through a mounted Linux NFS or SMB share."""

import argparse
import hashlib
import os
import re
import secrets
import shutil
import stat
import subprocess
import tempfile
from contextlib import contextmanager
from pathlib import Path

HELPER = Path(__file__).with_name("portable-dump.sh")
NETWORK = {"nfs", "nfs4", "cifs", "smb3"}


def filesystem(fd):
    # Inspect the open directory itself. A disconnected mount must never fall
    # back to a local directory with the same path.
    info = Path(f"/proc/self/fdinfo/{fd}").read_text().splitlines()
    mount = next(line.split()[1] for line in info if line.startswith("mnt_id:"))
    with Path("/proc/self/mountinfo").open() as mounts:
        for line in mounts:
            if line.split()[0] == mount:
                return line.split(" - ", 1)[1].split()[0]
    raise OSError("Mount no longer available")


@contextmanager
def directory(path, *, network):
    if not path.is_absolute() or path.resolve(strict=True) != path:
        raise ValueError("Use an absolute directory without symbolic links")
    fd = os.open(path, os.O_DIRECTORY | os.O_NOFOLLOW | os.O_RDONLY)
    try:
        if (filesystem(fd) in NETWORK) != network:
            raise ValueError(
                "Expected a mounted NFS or SMB share"
                if network
                else "Use local storage for staging"
            )
        yield fd
    finally:
        os.close(fd)


def digest(stream):
    return hashlib.file_digest(stream, "sha256").hexdigest()


def transfer(action, share, team, local, key, staging, receipt=None, *, mount=None):
    if not re.fullmatch("[a-z][a-z0-9]{0,23}", team):
        raise ValueError("Invalid team ID")
    if action == "fetch" and not re.fullmatch(
        "[a-f0-9]{32}:[a-f0-9]{64}", receipt or ""
    ):
        raise ValueError("Expected the original backup receipt")
    if local.is_symlink() or key.is_symlink():
        raise ValueError("Use direct local paths for the dump and key")
    with (
        directory(local.parent, network=False),
        directory(key.parent, network=False),
        directory(share, network=True) as fd,
        directory(staging, network=False),
        tempfile.TemporaryDirectory(dir=staging) as scratch,
    ):
        info = os.fstat(fd)
        if mount is not None and mount != (info.st_dev, info.st_ino):
            raise ValueError("Destination changed")
        env = {**os.environ, "TMPDIR": scratch}
        copy = Path(scratch) / "backup.gpg"
        if action == "send":
            subprocess.run(
                ["bash", HELPER, "seal", local, copy, key], check=True, env=env
            )
            with copy.open("rb") as src:
                expected = digest(src)
            ident = secrets.token_hex(16)
        else:
            ident, expected = receipt.split(":")
        name = f"{team}-{ident}.dump.gpg"
        if action == "send":
            out = os.open(
                name,
                os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                0o600,
                dir_fd=fd,
            )
            with os.fdopen(out, "wb") as target, copy.open("rb") as source:
                shutil.copyfileobj(source, target)
                target.flush()
                os.fsync(target.fileno())
        remote = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fd)
        with os.fdopen(remote, "rb") as source:
            if not stat.S_ISREG(os.fstat(remote).st_mode):
                raise ValueError("Expected a regular backup file")
            if action == "fetch":
                with copy.open("xb") as target:
                    shutil.copyfileobj(source, target)
                with copy.open("rb") as saved:
                    actual = digest(saved)
            else:
                actual = digest(source)
        if actual != expected:
            raise ValueError("Encrypted copy failed verification")
        if action == "fetch":
            subprocess.run(
                ["bash", HELPER, "open", copy, local, key], check=True, env=env
            )
        return f"{ident}:{expected}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("send", "fetch"))
    parser.add_argument("share", type=Path)
    parser.add_argument("team")
    parser.add_argument("local", type=Path, help="Local source dump or new output")
    parser.add_argument("key", type=Path)
    parser.add_argument("--receipt")
    parser.add_argument("--staging", type=Path, default=Path("/tmp"))
    args = parser.parse_args()
    if (args.action == "fetch") != bool(args.receipt):
        parser.error("Supply a receipt only for fetch")
    try:
        print(transfer(**vars(args)))
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        parser.exit(
            1,
            f"{exc if isinstance(exc, ValueError) else 'Transfer failed. Check mount, files and permissions.'}\n",
        )


if __name__ == "__main__":
    main()
