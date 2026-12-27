"""Generate reviewable values only. This module has no execution credentials."""

from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException
from pydantic import Field

from app.auth import Actor, Form, require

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
