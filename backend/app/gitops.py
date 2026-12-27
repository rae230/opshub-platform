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
        "89b3d24d5bde764419698b0600ec79dddff9112354a00bbb7db6aeb482c0cc0f",
    ),
    "staging": (
        "values-staging.yaml",
        "4d8c2b719ec2785c2037f03e87a1254765ce6dd220f8b22e3eb1ceda9cf97ebd",
    ),
}


def change(values: dict, files: dict[str, bytes] | None = None) -> tuple[str, str, str]:
    data = Helm(
        environment=values["environment"],
        targets=values["slaHours"],
        **values["autoscaling"],
    )
    # Development defaults must never flow through to an unpinned staging overlay.
    sources = {}
    for env, (name, digest) in BASES.items():
        try:
            raw = (CHART / name).read_bytes() if files is None else files[name]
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
    return path, before, after


def patch(values: dict, files: dict[str, bytes] | None = None) -> str:
    path, before, after = change(values, files)
    return "".join(
        unified_diff(
            before.splitlines(True), after.splitlines(True), "a/" + path, "b/" + path
        )
    )
