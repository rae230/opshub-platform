"""Dispatch just the reviewed main verification workflow, at most once per request."""

import hashlib

import httpx

from app.core.config import settings
from app.delivery import ACTIONS, revision

REPO = ACTIONS.removesuffix("/actions")
WORKFLOW = f"{ACTIONS}/workflows/verify.yml"
REVIEWED_SHA256 = "d0b0bd25d037c81ce11201dde523aa1483de12685b737f7bb6c54937bf7726d1"
HEADERS = {
    "X-GitHub-Api-Version": "2026-03-10",
    "Accept": "application/vnd.github+json",
}


def enabled():
    return bool(
        settings.lab_delivery
        and settings.ACTIONS_DISPATCH_TOKEN
        and settings.ACTIONS_DISPATCH_TOKEN.get_secret_value()
    )


def inspect_main(client: httpx.Client):
    sha = revision(client.get(f"{REPO}/commits/main").raise_for_status().json()["sha"])
    response = client.get(
        f"{REPO}/contents/.github/workflows/verify.yml",
        params={"ref": sha},
        headers={"Accept": "application/vnd.github.raw+json"},
    ).raise_for_status()
    if hashlib.sha256(response.content).hexdigest() != REVIEWED_SHA256:
        raise ValueError
    return sha


def preview():
    if not settings.lab_delivery:
        return {"reason": "Hosted dispatch is disabled for company repositories."}
    if not enabled():
        return {
            "reason": "No dedicated Actions dispatch credential is configured. The reviewed trigger must also be present on main."
        }
    try:
        with httpx.Client(
            timeout=5, trust_env=False, follow_redirects=False, headers=HEADERS
        ) as client:
            return {"sha": inspect_main(client), "reason": None}
    except (
        httpx.HTTPError,
        LookupError,
        AttributeError,
        TypeError,
        ValueError,
    ):
        return {
            "reason": "Cannot verify the approved_sha dispatch trigger on main. Check the merged workflow and public API availability."
        }


def send(client: httpx.Client, sha: str):
    token = settings.ACTIONS_DISPATCH_TOKEN
    if not enabled() or not token or inspect_main(client) != sha:
        raise ValueError
    response = client.post(
        f"{WORKFLOW}/dispatches",
        headers={"Authorization": f"Bearer {token.get_secret_value()}"},
        json={"ref": "main", "inputs": {"approved_sha": sha}},
    ).raise_for_status()
    run_id = int(response.json()["workflow_run_id"])
    run = client.get(f"{ACTIONS}/runs/{run_id}").raise_for_status().json()
    if (
        run["id"] != run_id
        or run["event"] != "workflow_dispatch"
        or run["head_sha"] != sha
        or run["path"] != ".github/workflows/verify.yml"
        or run["head_branch"] != "main"
    ):
        raise ValueError
    return run_id


def execute(payload):
    try:
        with httpx.Client(
            timeout=6, trust_env=False, follow_redirects=False, headers=HEADERS
        ) as client:
            return send(client, revision(payload["sha"]))
    except (
        httpx.HTTPError,
        LookupError,
        AttributeError,
        TypeError,
        ValueError,
    ):
        return None
