"""One isolated rehearsal Deployment with short-lived, namespace-scoped credentials."""

import re
import ssl
from contextlib import contextmanager
from pathlib import Path
from typing import Literal

import httpx
from pydantic import Field

from app.auth import Form
from app.core.config import settings

SESSION = Path(__file__).resolve().parents[2] / ".tools/rehearsal-session"
PATH = "/apis/apps/v1/namespaces/opshub-rehearsal/deployments/web"
CURRENT = "ghcr.io/rae230/opshub-web@sha256:8847278f66510e70e69d812d6902af73ec981e916a783476d7902faf87d396f4"
PREVIOUS = "ghcr.io/rae230/opshub-web@sha256:ad5883eb337d59798c373e6302c6726f345b4a0352efa594f88d9a2043e3528f"
MARKER = "opshub.io/request"


class Change(Form):
    action: Literal["deploy", "scale", "restart", "promote", "rollback"]
    replicas: int | None = Field(default=None, strict=True, ge=1, le=3)


@contextmanager
def client():
    if not settings.lab_delivery or not settings.REHEARSAL_ENABLED:
        raise ValueError(
            "Rehearsal disabled. Enable REHEARSAL_ENABLED on the local API after setup."
        )
    try:
        address = (SESSION / "server").read_text().strip()
        if not re.fullmatch(r"https://127\.0\.0\.1:[0-9]{1,5}", address):
            raise ValueError("Invalid rehearsal endpoint.")
        token = (SESSION / "credential").read_text().strip()
        with httpx.Client(
            base_url=address,
            headers={"Authorization": f"Bearer {token}"},
            verify=ssl.create_default_context(cafile=str(SESSION / "ca.crt")),
            timeout=4,
            trust_env=False,
            follow_redirects=False,
        ) as session:
            yield session
    except (OSError, httpx.HTTPError):
        raise ValueError(
            "Check the lab and renew the restricted rehearsal session."
        ) from None


def read(session):
    obj = session.get(PATH).raise_for_status().json()
    containers = obj["spec"]["template"]["spec"]["containers"]
    if (
        len(containers) != 1
        or containers[0]["name"] != "web"
        or containers[0]["image"] not in (CURRENT, PREVIOUS)
    ):
        raise ValueError("Rehearsal workload is outside the approved release pair.")
    return obj


def state(obj):
    return {
        "uid": obj["metadata"]["uid"],
        "generation": obj["metadata"]["generation"],
        "image": obj["spec"]["template"]["spec"]["containers"][0]["image"],
        "replicas": obj["spec"]["replicas"],
    }


def ready(obj):
    status = obj.get("status", {})
    count = obj["spec"]["replicas"]
    return status.get("observedGeneration", 0) >= obj["metadata"]["generation"] and all(
        status.get(key, 0) == count
        for key in ["availableReplicas", "updatedReplicas", "replicas", "readyReplicas"]
    )


def plan(obj, change: Change):
    before = state(obj)
    if not ready(obj):
        raise ValueError("Wait for the current rollout to finish.")
    action = change.action
    if (action == "deploy") != (before["replicas"] == 0):
        raise ValueError(
            "Deploy is only available at zero replicas. Other changes require an active release."
        )
    if (action == "scale") != (change.replicas is not None):
        raise ValueError("Only scaling accepts a replica count.")
    image = {"promote": CURRENT, "rollback": PREVIOUS}.get(action, before["image"])
    count = 1 if action == "deploy" else change.replicas or before["replicas"]
    after = {"image": image, "replicas": count}
    if action != "restart" and all(before[k] == v for k, v in after.items()):
        raise ValueError("That version or replica count is already active.")
    return {"action": action, "before": before, "after": after}


def start(job):
    with client() as session:
        obj = read(session)
        if applied(obj, job):
            return
        data = job.payload
        change = Change(
            action=data["action"],
            replicas=data["after"]["replicas"] if data["action"] == "scale" else None,
        )
        if plan(obj, change) != data:
            raise ValueError("Review is stale")
        spec = {"replicas": data["after"]["replicas"]}
        if change.action in ("promote", "rollback"):
            spec["template"] = {
                "spec": {
                    "containers": [{"name": "web", "image": data["after"]["image"]}]
                }
            }
        if change.action == "restart":
            spec["template"] = {"metadata": {"annotations": {MARKER: job.id}}}
        body = {
            "metadata": {
                "resourceVersion": obj["metadata"]["resourceVersion"],
                "annotations": {MARKER: job.id},
            },
            "spec": spec,
        }
        session.patch(
            PATH,
            json=body,
            headers={"Content-Type": "application/strategic-merge-patch+json"},
        ).raise_for_status()


def applied(obj, job):
    observed = state(obj)
    before = job.payload["before"]
    if (
        observed["uid"] != before["uid"]
        or obj["metadata"].get("annotations", {}).get(MARKER) != job.id
    ):
        return False
    if (
        job.payload["action"] == "restart"
        and obj["spec"]["template"]["metadata"].get("annotations", {}).get(MARKER)
        != job.id
    ):
        return False
    return observed["generation"] == before["generation"] + 1 and all(
        observed[k] == v for k, v in job.payload["after"].items()
    )
