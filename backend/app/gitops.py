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
        "d10539302039717553831b38e3fa7dc68f1ddc538f00771416d0bc583e21f805",
    ),
    "staging": (
        "values-staging.yaml",
        "bebbe0fab872028d4f95c72fbf015740fa847dba1385abfb65f015548249d20c",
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
