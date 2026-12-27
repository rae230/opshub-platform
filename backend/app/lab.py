"""Read fixed local lab metrics. Never proxy raw queries or log lines."""

import json
import math
import re
from typing import Literal

import httpx
from fastapi import APIRouter, HTTPException
from prometheus_client.parser import text_string_to_metric_families

from app.auth import DB, Actor, require
from app.core.config import settings

router = APIRouter(prefix="/api/v1/lab")
Environment = Literal["development", "staging"]


def metric(client: httpx.Client, expression: str) -> float | None:
    result = (
        client.get("http://127.0.0.1:19090/api/v1/query", params={"query": expression})
        .raise_for_status()
        .json()["data"]["result"]
    )
    if not result:
        return None
    value = float(result[0]["value"][1])
    return value if math.isfinite(value) else None


def cluster(client: httpx.Client, namespace: str):
    job = f"{namespace}-api"
    replicas = {}
    for name in ("api", "web"):
        labels = f'namespace="{namespace}",deployment="{name}"'
        replicas[name] = {
            "available": metric(
                client, f"max(kube_deployment_status_replicas_available{{{labels}}})"
            ),
            "desired": metric(
                client, f"max(kube_deployment_spec_replicas{{{labels}}})"
            ),
        }
    return {
        "replicas": replicas,
        "up": metric(client, f'min(up{{job="{job}"}})'),
        "rate": metric(client, f'opshub:business_requests:rate5m{{job="{job}"}}'),
        "ratio": metric(client, f'opshub:failure_ratio:5m{{job="{job}"}}'),
        "burn_alert": metric(
            client,
            f'ALERTS{{job="{job}",alertname="OpsHubBudgetBurn",alertstate="firing"}}',
        )
        == 1,
    }


def gitops(client: httpx.Client, namespace: str):
    response = client.get("http://127.0.0.1:18082/metrics").raise_for_status()
    for family in text_string_to_metric_families(response.text):
        if family.name == "argocd_app_info":
            for sample in family.samples:
                if sample.labels.get("name") == namespace:
                    return {
                        "health": sample.labels.get("health_status"),
                        "sync": sample.labels.get("sync_status"),
                    }
    return None


def log_rows(client: httpx.Client):
    result = (
        client.get(
            "http://127.0.0.1:13100/loki/api/v1/query_range",
            params={"query": '{service_name="opshub"} |= "route"', "limit": 100},
        )
        .raise_for_status()
        .json()["data"]["result"]
    )
    rows = []
    for stream in result:
        for timestamp, line in stream["values"]:
            try:
                event = json.loads(line)
                route = event["route"]
                status = int(event["status"])
                rid = event["id"]
                if not re.fullmatch(r"[a-f0-9]{32}", rid) or not 100 <= status <= 599:
                    continue
                if not re.fullmatch(
                    r"/(?:health(?:/database)?|ready|live|metrics|api/v1/(?:login|logout|register|refresh|me|users|audit|incidents)(?:/\{[a-z]+\}|/summary|/analytics|/comments)*)",
                    route,
                ):
                    continue
                rows.append(
                    {
                        "time": int(timestamp) // 1000000,
                        "id": rid,
                        "route": route,
                        "status": status,
                    }
                )
            except (ValueError, KeyError, TypeError, OverflowError):
                continue
    return sorted(rows, key=lambda row: row["time"], reverse=True)[:100]


@router.get("/{environment}/{source}")
def read_lab(
    environment: Environment,
    source: Literal["cluster", "gitops", "logs"],
    actor: Actor,
    db: DB,
):
    require(actor, ("operator", "admin"))
    if not settings.LAB_OBSERVE:
        raise HTTPException(
            424,
            "Lab access is disabled. Start scripts/lab-observe.sh and enable LAB_OBSERVE on the local API.",
        )
    if source == "logs" and environment == "staging":
        raise HTTPException(424, "The lab log collector only monitors development.")
    db.close()
    namespace = "opshub" if environment == "development" else "opshub-staging"
    try:
        with httpx.Client(timeout=2, trust_env=False, follow_redirects=False) as client:
            if source == "logs":
                return log_rows(client)
            if source == "gitops":
                return gitops(client, namespace)
            return cluster(client, namespace)
    except (httpx.HTTPError, LookupError, TypeError, ValueError, AttributeError):
        raise HTTPException(
            424, "Lab query failed. Check the local forwards and monitoring services."
        ) from None
