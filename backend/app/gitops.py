"""Generate a review diff from an exact, public chart baseline."""

import hashlib
import json
from difflib import unified_diff
from pathlib import Path

from fastapi import HTTPException

from app.previews import Helm

CHART = Path(__file__).resolve().parents[2] / "deploy/chart"
BASES = {
    "development": (
        "values.yaml",
        "b94a7d7e3a39286ad98c1b2cb3ae46a902693af19d000f83b3fd7feb48fe3c16",
    ),
    "staging": (
        "values-staging.yaml",
        "dcf5823d70da58ba47f3435ff9f5eb1ca31161d350f38a77bfb88e68db5763c5",
    ),
}


def patch(values: dict) -> str:
    data = Helm(
        environment=values["environment"],
        targets=values["slaHours"],
        **values["autoscaling"],
    )
    # Development defaults must never flow through to an unpinned staging overlay.
    sources = {}
    for env, (name, digest) in BASES.items():
        try:
            raw = (CHART / name).read_bytes()
        except OSError:
            raw = b""
        if hashlib.sha256(raw).hexdigest() != digest:
            raise HTTPException(
                409,
                "Reviewed chart unavailable or changed. Review the JSON against your checkout.",
            )
        sources[env] = raw.decode()
    before = sources[data.environment]
    after = (
        before.replace(
            "slaHours: [1, 4, 24, 72]", f"slaHours: {json.dumps(data.targets)}"
        )
        .replace("minimum: 1", f"minimum: {data.minimum}")
        .replace("maximum: 3", f"maximum: {data.maximum}")
    )
    if before == after:
        raise HTTPException(409, "Already matches the reviewed chart.")
    path = "deploy/chart/" + BASES[data.environment][0]
    return "".join(
        unified_diff(
            before.splitlines(True), after.splitlines(True), "a/" + path, "b/" + path
        )
    )
