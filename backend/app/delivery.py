"""Bounded, read-only access to the public project. No user-supplied URLs."""

import re
from threading import Lock
from time import monotonic
from typing import Literal

import httpx
from fastapi import APIRouter, HTTPException

from app.auth import DB, Actor

router = APIRouter(prefix="/api/v1/delivery")
RUNS = "https://api.github.com/repos/rae230/opshub-platform/actions/workflows/verify.yml/runs"
ACCEPT = (
    "application/vnd.oci.image.index.v1+json, "
    "application/vnd.docker.distribution.manifest.v2+json, "
    "application/vnd.oci.image.manifest.v1+json"
)


def revision(value: str) -> str:
    if not re.fullmatch("[a-f0-9]{40}", value):
        raise ValueError
    return value


def workflows(client: httpx.Client) -> list[dict]:
    runs = client.get(RUNS, params={"per_page": 8}).raise_for_status().json()
    return [
        {
            "id": int(run["id"]),
            "sha": revision(run["head_sha"]),
            "branch": run["head_branch"],
            "state": run["conclusion"] or run["status"],
            "created": run["created_at"],
        }
        for run in runs["workflow_runs"][:8]
    ]


def registry(client: httpx.Client) -> list[dict]:
    response = (
        client.get(
            RUNS,
            params={
                "branch": "main",
                "event": "push",
                "status": "success",
                "per_page": 1,
            },
        )
        .raise_for_status()
        .json()
    )
    if not response["workflow_runs"]:
        return []
    sha = revision(response["workflow_runs"][0]["head_sha"])
    images = []
    for part in ("api", "web"):
        repo = f"rae230/opshub-{part}"
        token = (
            client.get(
                "https://ghcr.io/token",
                params={"service": "ghcr.io", "scope": f"repository:{repo}:pull"},
            )
            .raise_for_status()
            .json()["token"]
        )
        manifest = client.head(
            f"https://ghcr.io/v2/{repo}/manifests/{sha}",
            headers={"Authorization": f"Bearer {token}", "Accept": ACCEPT},
        ).raise_for_status()
        digest = manifest.headers["docker-content-digest"]
        if not re.fullmatch("sha256:[0-9a-f]{64}", digest):
            raise ValueError
        images.append({"image": f"ghcr.io/{repo}", "sha": sha, "digest": digest})
    return images


class Snapshot:
    """Coalesce simultaneous reads and throttle failures per process."""

    def __init__(self, loader):
        self.loader = loader
        self.lock = Lock()
        self.until = 0.0
        self.reason = ""
        self.rows: list[dict] | None = None

    def read(self) -> list[dict]:
        if not self.lock.acquire(blocking=False):
            raise HTTPException(409, "Check in progress. Retry shortly.")
        try:
            if monotonic() >= self.until:
                self.rows = None
                self.until = monotonic() + 130
                try:
                    with httpx.Client(
                        timeout=4, trust_env=False, follow_redirects=False
                    ) as client:
                        self.rows = self.loader(client)
                except httpx.HTTPStatusError as exc:
                    provider = "GHCR" if exc.request.url.host == "ghcr.io" else "GitHub"
                    self.reason = (
                        f"{provider} returned HTTP {exc.response.status_code}."
                    )
                except httpx.TimeoutException:
                    self.reason = "Provider request timed out."
                except httpx.HTTPError:
                    self.reason = "Provider connection failed."
                except (LookupError, ValueError, TypeError):
                    self.reason = "Unexpected provider response."
            if self.rows is None:
                raise HTTPException(
                    424,
                    f"{self.reason} Retry after 130 seconds.",
                )
            return self.rows
        finally:
            self.lock.release()


sources = {"runs": Snapshot(workflows), "images": Snapshot(registry)}


@router.get("/{source}")
def delivery(source: Literal["runs", "images"], actor: Actor, db: DB):
    # Release the read transaction before waiting for external services.
    db.close()
    return sources[source].read()
