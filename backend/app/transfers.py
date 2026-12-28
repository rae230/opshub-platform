"""Server-selected workspace and credential files for independent transfer review."""

import json
import re
import subprocess
import sys

from app.checks import ROOT
from app.core.config import settings

HELPER = ROOT / "scripts" / "managed_share.py"
RECEIPT = r"^[a-f0-9]{32}:[a-f0-9]{64}$"


def enabled():
    return bool(settings.SHARE_ROOT and settings.SHARE_TEAM and HELPER.is_file())


def invoke(action, receipt, job=None):
    if not enabled():
        raise ValueError
    data = {
        "root": settings.SHARE_ROOT,
        "team": settings.SHARE_TEAM,
        "action": action,
        "receipt": receipt,
        "job": job.id if job else None,
        "expected": job.payload if job else None,
    }
    try:
        result = subprocess.run(  # noqa: S603
            [sys.executable, str(HELPER)],
            cwd=ROOT,
            env={"PATH": "/usr/bin:/bin", "HOME": "/nonexistent"},
            input=json.dumps(data),
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
            timeout=300 if job else 30,
            check=True,
        )
        return json.loads(result.stdout)
    except (OSError, subprocess.SubprocessError, ValueError):
        raise ValueError("Share unavailable") from None


def execute(job):
    action = job.payload["action"]
    result = invoke(action, job.payload.get("receipt"), job)
    if not isinstance(result, str) or not re.fullmatch(RECEIPT, result):
        raise ValueError
    if action == "send":
        return f"Verified encrypted copy. Receipt {result}"
    return f"Verified local copy retrieved-{job.id}.dump. Live database unchanged."
