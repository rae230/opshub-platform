"""Open a new branch for one immutable configuration artifact. Never update existing refs."""

import json
from difflib import unified_diff
from uuid import UUID

import httpx
from fastapi import HTTPException

from app import gitops
from app.core.config import settings
from app.delivery import revision
from app.dispatch import HEADERS, REPO
from app.previews import Monitor

ERRORS = (httpx.HTTPError, LookupError, ValueError, TypeError, AttributeError)


def enabled():
    return bool(
        settings.lab_delivery
        and settings.REVIEW_TOKEN
        and settings.REVIEW_TOKEN.get_secret_value()
    )


def client():
    if not enabled() or not settings.REVIEW_TOKEN:
        raise ValueError
    return httpx.Client(
        timeout=5,
        trust_env=False,
        follow_redirects=False,
        headers={
            **HEADERS,
            "Authorization": f"Bearer {settings.REVIEW_TOKEN.get_secret_value()}",
        },
    )


def plan(session: httpx.Client, key: UUID, values: dict):
    base = session.get(f"{REPO}/commits/main").raise_for_status().json()
    sha = revision(base["sha"])
    tree = revision(base["commit"]["tree"]["sha"])
    if "manifest" in values:
        config = Monitor.model_validate(values["inputs"])
        path = f"deploy/sre/proposals/{config.environment}-{key}.json"
        listing = (
            session.get(f"{REPO}/git/trees/{tree}", params={"recursive": "1"})
            .raise_for_status()
            .json()
        )
        if listing["truncated"] or any(
            entry["path"] == path for entry in listing["tree"]
        ):
            raise HTTPException(
                409, "Cannot confirm a new proposal path. Review existing proposals."
            )
        content = json.dumps(values["manifest"], indent=2, sort_keys=True) + "\n"
        diff = "".join(
            unified_diff([], content.splitlines(True), "/dev/null", "b/" + path)
        )
        return (
            {
                "artifact": str(key),
                "branch": f"opshub/monitor-{key}",
                "base": sha,
                "path": path,
                "diff": diff,
            },
            tree,
            content,
        )
    files = {
        name: session.get(
            f"{REPO}/contents/deploy/chart/{name}",
            params={"ref": sha},
            headers={"Accept": "application/vnd.github.raw+json"},
        )
        .raise_for_status()
        .content
        for name, _ in gitops.BASES.values()
    }
    path, _, content = gitops.change(values, files)
    return (
        {
            "artifact": str(key),
            "branch": f"opshub/helm-{key}",
            "base": sha,
            "path": path,
            "diff": gitops.patch(values, files),
        },
        tree,
        content,
    )


def preview(key: UUID, values: dict):
    if not settings.lab_delivery:
        raise HTTPException(424, "Company repository connections are read-only.")
    if not enabled():
        raise HTTPException(
            424,
            "Repository reviews need a dedicated server credential. Ask the platform administrator to configure REVIEW_TOKEN.",
        )
    try:
        with client() as session:
            return plan(session, key, values)[0]
    except ERRORS:
        raise HTTPException(
            424,
            "Could not read the reviewed main revision. Check repository permissions and connectivity.",
        ) from None


def publish(session: httpx.Client, payload: dict, values: dict):
    expected, tree, content = plan(session, UUID(payload["artifact"]), values)
    if payload != expected:
        raise ValueError

    def post(path, data):
        return session.post(f"{REPO}/{path}", json=data).raise_for_status().json()

    new_tree = revision(
        post(
            "git/trees",
            {
                "base_tree": tree,
                "tree": [
                    {
                        "path": expected["path"],
                        "mode": "100644",
                        "type": "blob",
                        "content": content,
                    }
                ],
            },
        )["sha"]
    )
    title = (
        f"Review {values['inputs']['environment']} monitoring proposal"
        if "manifest" in values
        else f"Review {values['environment']} scaling and incident targets"
    )
    commit = revision(
        post(
            "git/commits",
            {"message": title, "tree": new_tree, "parents": [expected["base"]]},
        )["sha"]
    )
    ref = post("git/refs", {"ref": "refs/heads/" + expected["branch"], "sha": commit})
    if ref["object"]["sha"] != commit:
        raise ValueError
    pr = post(
        "pulls",
        {
            "title": title,
            "head": expected["branch"],
            "base": "main",
            "body": "Approved OpsHub artifact " + expected["artifact"],
        },
    )
    number = int(pr["number"])
    result = session.get(f"{REPO}/pulls/{number}").raise_for_status().json()
    if (
        result["head"]["sha"] != commit
        or result["base"]["sha"] != expected["base"]
        or result["base"]["ref"] != "main"
        or result["state"] != "open"
    ):
        raise ValueError
    return number


def execute(payload: dict, values: dict):
    try:
        with client() as session:
            return publish(session, payload, values)
    except (*ERRORS, HTTPException):
        return None
