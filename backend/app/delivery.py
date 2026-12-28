"""Bounded, read-only access to one host-configured project. No user-supplied URLs."""

import re
from functools import lru_cache
from threading import Lock
from time import monotonic
from typing import Literal

import httpx
from fastapi import APIRouter, HTTPException

from app.auth import DB, Actor
from app.core.config import settings

router = APIRouter(prefix="/api/v1/delivery")
REPOSITORY_URL = f"https://api.github.com/repos/{settings.DELIVERY_REPOSITORY}"
ACTIONS = f"{REPOSITORY_URL}/actions"


def authorize_read(request: httpx.Request):
    token = settings.DELIVERY_READ_TOKEN
    if (
        token
        and token.get_secret_value()
        and str(request.url).startswith(REPOSITORY_URL + "/")
        and request.method == "GET"
    ):
        request.headers["Authorization"] = f"Bearer {token.get_secret_value()}"


def check_access(actor):
    if not settings.can_read_delivery(actor.role):
        raise HTTPException(403, "Delivery access is restricted by your organization.")


@router.get("/workspace/profile")
def profile(actor: Actor):
    allowed = settings.can_read_delivery(actor.role)
    result = {
        "company": settings.COMPANY_NAME,
        "team": settings.TEAM_ID,
        "directory": settings.TEAM_DIRECTORY,
        "repository": settings.DELIVERY_REPOSITORY if allowed else None,
        "lab": settings.lab_delivery and allowed,
    }
    if actor.role == "admin":
        result.update(
            {
                "minimum": settings.minimum_access,
                "registration": settings.REGISTRATION_OPEN
                and not settings.ENTRA_ENABLED,
                "entra": settings.ENTRA_ENABLED,
                "domain": settings.REGISTRATION_DOMAIN,
            }
        )
    return result


RUNS = f"{ACTIONS}/workflows/verify.yml/runs"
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
            "attempt": int(run.get("run_attempt", 1)),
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


GATES = {
    "verify": (
        "Verify tools and scan history",
        "Python quality and database integration",
        "Dependency and image gates",
    ),
    "infrastructure": ("Static validation without AWS credentials", "Helm validation"),
}


def checks(client: httpx.Client) -> list[dict]:
    runs = (
        client.get(
            RUNS,
            params={
                "branch": "main",
                "event": "push",
                "status": "completed",
                "per_page": 1,
            },
        )
        .raise_for_status()
        .json()["workflow_runs"]
    )
    if not runs:
        return []
    run = runs[0]
    run_id = int(run["id"])
    attempt = int(run["run_attempt"])
    jobs = (
        client.get(f"{ACTIONS}/runs/{run_id}/attempts/{attempt}/jobs")
        .raise_for_status()
        .json()["jobs"]
    )
    results = {
        (job["name"], step["name"]): step["conclusion"]
        for job in jobs
        for step in job.get("steps", [])
    }
    return [
        {
            "id": run_id,
            "attempt": attempt,
            "sha": revision(run["head_sha"]),
            "gate": gate,
            "state": results.get((job, gate)) or "unreported",
        }
        for job, gates in GATES.items()
        for gate in gates
    ]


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
                self.until = monotonic() + 300
                try:
                    with httpx.Client(
                        timeout=4,
                        trust_env=False,
                        follow_redirects=False,
                        event_hooks={"request": [authorize_read]},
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
                    f"{self.reason} Retry after five minutes.",
                )
            return self.rows
        finally:
            self.lock.release()


def reviews(client: httpx.Client) -> list[dict]:
    repo = ACTIONS.removesuffix("/actions")
    pulls = (
        client.get(
            f"{repo}/pulls", params={"state": "all", "sort": "updated", "per_page": 12}
        )
        .raise_for_status()
        .json()
    )
    return [
        {
            "number": int(p["number"]),
            "title": str(p["title"])[:200],
            "sha": revision(p["head"]["sha"]),
            "branch": str(p["head"]["ref"])[:120],
            "base": str(p["base"]["ref"])[:120],
            "state": "merged"
            if p["merged_at"]
            else ("draft" if p["draft"] and p["state"] == "open" else p["state"]),
            "updated": p["updated_at"],
        }
        for p in pulls[:12]
    ]


def releases(client: httpx.Client) -> list[dict]:
    repo = ACTIONS.removesuffix("/actions")
    rows = (
        client.get(f"{repo}/releases", params={"per_page": 6}).raise_for_status().json()
    )
    return [
        {
            "tag": str(r["tag_name"])[:100],
            "name": str(r["name"])[:150],
            "date": r["published_at"],
            "preview": bool(r["prerelease"]),
        }
        for r in rows[:6]
        if not r["draft"]
    ]


def jobs(client: httpx.Client, run_id: int, attempt: int) -> list[dict]:
    data = (
        client.get(
            f"{ACTIONS}/runs/{run_id}/attempts/{attempt}/jobs", params={"per_page": 30}
        )
        .raise_for_status()
        .json()
    )
    return [
        {
            "name": str(j["name"])[:120],
            "state": j["conclusion"] or j["status"],
            "steps": [
                {"name": str(s["name"])[:150], "state": s["conclusion"] or s["status"]}
                for s in j.get("steps", [])[:60]
            ],
        }
        for j in data["jobs"][:30]
    ]


@router.get("/runs/{run_id}/{attempt}")
def run_details(run_id: int, attempt: int, actor: Actor, db: DB):
    check_access(actor)
    db.close()
    for source in ("runs", "checks"):
        if any(
            r["id"] == run_id and r["attempt"] == attempt
            for r in sources[source].read()
        ):
            return job_snapshot(run_id, attempt).read()
    raise HTTPException(
        404, "Run outside the current history window. Refresh CI/CD Studio."
    )


@lru_cache(maxsize=16)
def job_snapshot(run_id: int, attempt: int):
    return Snapshot(lambda client: jobs(client, run_id, attempt))


sources = {
    "reviews": Snapshot(reviews),
    "releases": Snapshot(releases),
    "runs": Snapshot(workflows),
    "images": Snapshot(registry),
    "checks": Snapshot(checks),
}


@router.get("/{source}")
def delivery(
    source: Literal["runs", "images", "checks", "reviews", "releases"],
    actor: Actor,
    db: DB,
):
    check_access(actor)
    if source == "images" and not settings.lab_delivery:
        raise HTTPException(424, "Registry mapping is unavailable for this workspace.")
    # Release the read transaction before waiting for external services.
    db.close()
    return sources[source].read()
