import os
import secrets
import tempfile
from pathlib import Path
from uuid import uuid4

from test_engine import account, decide, work_once

from app import transfers
from app.core.config import settings


def test_approved_transfers(monkeypatch):
    admin, _ = account("admin")
    operator, _ = account("operator")
    viewer, _ = account("viewer")
    path = "operations/share"
    preview = path + "/preview"
    send = {"action": "send"}
    assert viewer.post(preview, json=send).status_code == 403
    assert operator.post(preview, json=send).status_code == 424
    assert operator.post(preview, json={**send, "path": "/tmp"}).status_code == 422
    assert (
        operator.post(preview, json={"action": "fetch", "receipt": "bad"}).status_code
        == 422
    )
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        monkeypatch.setattr(settings, "SHARE_ROOT", tmp)
        monkeypatch.setattr(settings, "SHARE_TEAM", "red")
        mount = root / "network"
        mount.mkdir()
        key = root / "transfer.key"
        key.touch(mode=0o600)
        key.write_text(secrets.token_hex(32))
        source = root / "prepared.dump"
        source.touch(mode=0o600)
        source.write_bytes(b"PGDMP synthetic")
        assert operator.post(preview, json=send).status_code == 424
        monkeypatch.syspath_prepend(str(transfers.HELPER.parent))
        import managed_share

        actual = managed_share.storage.filesystem

        def filesystem(fd):
            return (
                "nfs4" if os.path.samestat(os.fstat(fd), mount.stat()) else actual(fd)
            )

        monkeypatch.setattr(managed_share.storage, "filesystem", filesystem)

        def invoke(action, receipt, job=None):
            return managed_share.run(
                root,
                "red",
                action,
                receipt,
                job.id if job else None,
                job.payload if job else None,
            )

        monkeypatch.setattr(transfers, "invoke", invoke)

        def approve(data):
            plan = operator.post(preview, json=data).json()
            assert "synthetic" not in str(plan) and tmp not in str(plan)
            cmd = {**data, "key": str(uuid4()), "confirmed": True, "plan": plan}
            assert (
                operator.post(
                    path, json={**cmd, "plan": {**plan, "team": "blue"}}
                ).status_code
                == 409
            )
            assert operator.post(path, json=cmd).status_code == 200
            assert operator.post(path, json=cmd).json() == {"id": cmd["key"]}
            assert decide(operator, cmd).status_code == 403
            assert decide(admin, cmd).status_code == 200
            return cmd["key"]

        approve(send)
        source.write_bytes(b"PGDMP changed")
        assert work_once()
        assert operator.get("operations").json()[0]["state"] == "failed"
        assert not list(mount.iterdir())
        approve(send)
        assert work_once()
        job = operator.get("operations").json()[0]
        assert job["state"] == "succeeded"
        receipt = job["history"][-1]["message"].split()[-1]
        uid = approve({"action": "fetch", "receipt": receipt})
        assert work_once()
        assert (root / f"retrieved-{uid}.dump").read_bytes() == source.read_bytes()
