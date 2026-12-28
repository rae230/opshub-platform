"""Local integration fixtures. No external share or production data."""

import os
import secrets

import pytest
import share_backup as backup


def test_unmounted(tmp_path):
    share = tmp_path / "share"
    share.mkdir()
    with pytest.raises(ValueError, match="mounted NFS"):
        backup.transfer(
            "send", share, "red", tmp_path / "dump", tmp_path / "key", tmp_path
        )
    assert not list(share.iterdir())


@pytest.mark.parametrize("kind", ["nfs4", "cifs"])
def test_transfer(tmp_path, monkeypatch, kind):
    share = tmp_path / "share"
    share.mkdir()
    local = tmp_path / "source.dump"
    local.write_bytes(b"PGDMP synthetic file")
    target = tmp_path / "retrieved.dump"
    key = tmp_path / "key"
    key.touch(mode=0o600)
    key.write_text(secrets.token_hex(32) + "\n")
    actual = backup.filesystem

    def fixture(fd):
        return kind if os.path.samestat(os.fstat(fd), share.stat()) else actual(fd)

    monkeypatch.setattr(backup, "filesystem", fixture)
    receipt = backup.transfer("send", share, "red", local, key, tmp_path)
    (remote,) = share.iterdir()
    assert remote.read_bytes() != local.read_bytes()
    with pytest.raises(FileNotFoundError):
        backup.transfer("fetch", share, "blue", target, key, tmp_path, receipt)
    with pytest.raises(ValueError, match="local storage"):
        backup.transfer(
            "fetch", share, "red", share / "plaintext", key, tmp_path, receipt
        )
    backup.transfer("fetch", share, "red", target, key, tmp_path, receipt)
    assert target.read_bytes() == local.read_bytes()
    remote.write_bytes(b"incomplete")
    with pytest.raises(ValueError, match="failed verification"):
        backup.transfer("fetch", share, "red", tmp_path / "bad", key, tmp_path, receipt)
    assert not (tmp_path / "bad").exists()
