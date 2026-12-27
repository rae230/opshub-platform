"""Generate reviewable values only. This module has no execution credentials."""

from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException
from pydantic import Field

from app.auth import DB, Actor, Form, require

router = APIRouter(prefix="/api/v1/previews")
Environment = Literal["development", "staging"]
Replica = Annotated[int, Field(strict=True, ge=1, le=3)]
Hours = Annotated[int, Field(strict=True, ge=1, le=8760)]


class Helm(Form):
    environment: Environment
    minimum: Replica
    maximum: Replica
    targets: tuple[Hours, Hours, Hours, Hours]


class Terraform(Form):
    environment: Environment
    region: Literal["eu-west-2", "eu-west-1"]
    kubernetes_version: str = Field(pattern=r"^1\.[1-9][0-9]$")


@router.post("/helm")
def helm(data: Helm, actor: Actor):
    require(actor, ("admin", "operator"))
    if data.minimum > data.maximum:
        raise HTTPException(422, "Minimum replicas cannot exceed maximum replicas.")
    if sorted(data.targets) != list(data.targets):
        raise HTTPException(
            422, "Resolution targets must be nondecreasing from S1 to S4."
        )
    return {
        "environment": data.environment,
        "autoscaling": {"minimum": data.minimum, "maximum": data.maximum},
        "slaHours": data.targets,
    }


@router.post("/terraform")
def terraform(data: Terraform, actor: Actor):
    require(actor)
    return {
        "environment": "dev" if data.environment == "development" else "stage",
        "region": data.region,
        "kubernetes_version": data.kubernetes_version,
    }


class Monitor(Form):
    environment: Environment
    interval: Literal["5s", "15s", "30s"]
    errors: Annotated[int, Field(strict=True, ge=1, le=100)]
    duration: Literal["30s", "1m", "5m"]


@router.post("/monitor")
def monitor(data: Monitor, actor: Actor):
    require(actor, ("operator", "admin"))
    namespace = "opshub" if data.environment == "development" else "opshub-staging"
    job = namespace + "-api"
    metadata = {
        "name": job,
        "namespace": "monitoring",
        "labels": {"release": "monitor"},
    }
    endpoint = {
        "portNumber": 8000,
        "interval": data.interval,
        "relabelings": [{"targetLabel": "job", "replacement": job}],
    }
    rule = {
        "alert": "OpsHubApiErrorThreshold",
        "expr": f'sum(increase(opshub_http_seconds_count{{job="{job}",status=~"5.."}}[1m])) >= {data.errors}',
        "for": data.duration,
        "labels": {"severity": "warning", "environment": data.environment},
        "annotations": {"summary": f"Check {job} errors and readiness"},
    }
    return {
        "apiVersion": "v1",
        "kind": "List",
        "items": [
            {
                "apiVersion": "monitoring.coreos.com/v1",
                "kind": "PodMonitor",
                "metadata": {**metadata, "name": namespace},
                "spec": {
                    "namespaceSelector": {"matchNames": [namespace]},
                    "selector": {"matchLabels": {"app": "api"}},
                    "podMetricsEndpoints": [endpoint],
                },
            },
            {
                "apiVersion": "monitoring.coreos.com/v1",
                "kind": "PrometheusRule",
                "metadata": metadata,
                "spec": {"groups": [{"name": job, "rules": [rule]}]},
            },
        ],
    }


@router.post("/plan")
def offline_plan(data: Terraform, actor: Actor, db: DB):
    from app.planning import run

    inputs = terraform(data, actor)
    db.close()
    return run(inputs)
