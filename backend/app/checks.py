"""Fixed, local read-only checks for an explicitly enabled trusted checkout."""

import os
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from app.core.config import settings

ROOT = Path(__file__).resolve().parents[2]
HELM = ROOT / ".tools/linux-amd64/helm"
STEPS = {
    "Python security lint": (
        ROOT / "backend/.venv/bin/ruff",
        "check",
        "--isolated",
        "--no-cache",
        "--select",
        "S",
        "backend/app",
    ),
    "API source secret scan": (
        ROOT / ".tools/gitleaks",
        "dir",
        "--no-banner",
        "--redact",
        "backend/app",
    ),
    "Helm chart lint": (HELM, "lint", "deploy/chart"),
    "Development render": (HELM, "template", "opshub", "deploy/chart", "-n", "opshub"),
    "Staging render": (
        HELM,
        "template",
        "opshub",
        "deploy/chart",
        "-n",
        "opshub-staging",
        "-f",
        "deploy/chart/values-staging.yaml",
    ),
}


def unavailable():
    if not settings.LOCAL_CHECKS:
        return "Local checks are disabled. Enable LOCAL_CHECKS on a trusted source checkout."
    if not (ROOT / "deploy/chart/Chart.yaml").is_file():
        return "The local Helm chart is unavailable."
    for name, command in STEPS.items():
        if not Path(command[0]).is_file() or not os.access(command[0], os.X_OK):
            return f"{name} requires the project-local executable."
    return None


def run_step(name: str) -> str:
    if unavailable():
        return "blocked"
    try:
        with TemporaryDirectory() as home:
            # No fragments from the request enter argv, cwd or environment.
            result = subprocess.run(  # noqa: S603
                STEPS[name],
                cwd=ROOT,
                env={"HOME": home, "PATH": "/usr/bin:/bin", "HELM_NO_PLUGINS": "1"},
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=15,
                check=False,
            )
            return "passed" if result.returncode == 0 else "failed"
    except subprocess.TimeoutExpired:
        return "timed out"
    except OSError:
        return "unavailable"
