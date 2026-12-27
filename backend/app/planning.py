"""Bounded Terraform test with a mock provider, no cloud environment or state."""

import hashlib
import json
import subprocess
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Lock

from fastapi import HTTPException

from app.checks import ROOT
from app.core.config import settings

PINS = {
    "main.tf": "c1d677c18bb1a293e19007c59bc8135b510c280c7386bd0f36c77a7c40a65805",
    "services.tf": "0afac32b28dcb17bd4f0977da31302038adb19c733cefd20ce77cae1acfafd43",
    "modules/network/flow_logs.tf": "7c024db5833b518fb1c658ef9d8cd354fec75abff228beee7696f8996e29c0ef",
    "modules/network/main.tf": "4705ce33d86ace176e7e8c6df9f2cc31492a38fa8dd6417fbe4f057fbd1476c3",
    ".terraform.lock.hcl": "6e189db9735b171d00a70610fd6822e8aac8a2f82ace9a7879185c4d793f24f0",
}
LOCK = Lock()
TF = ROOT / ".tools/terraform"
SOURCE = ROOT / "infra"


def run(inputs: dict):
    if (
        not settings.LOCAL_CHECKS
        or not TF.is_file()
        or not (SOURCE / ".terraform/providers").is_dir()
    ):
        raise HTTPException(
            424,
            "Offline planning needs local checks, Terraform and the initialized reference module on the API host.",
        )
    if not LOCK.acquire(blocking=False):
        raise HTTPException(409, "Another preview is running.")
    try:
        with TemporaryDirectory() as tmp:
            dest = Path(tmp)
            for name, digest in PINS.items():
                raw = (SOURCE / name).read_bytes()
                if hashlib.sha256(raw).hexdigest() != digest:
                    raise HTTPException(
                        409,
                        "Reference module changed. Review its files before enabling previews.",
                    )
                (dest / name).parent.mkdir(exist_ok=True, parents=True)
                (dest / name).write_bytes(raw)
            modules = dest / ".terraform/modules"
            modules.mkdir(parents=True)
            (modules / "modules.json").write_text(
                json.dumps(
                    {
                        "Modules": [
                            {"Key": "", "Source": "", "Dir": "."},
                            {
                                "Key": "network",
                                "Source": "./modules/network",
                                "Dir": "modules/network",
                            },
                        ]
                    }
                )
            )
            (dest / ".terraform/providers").symlink_to(SOURCE / ".terraform/providers")
            template = Path(__file__).with_name("preview.tftest.hcl").read_text()
            (dest / "preview.tftest.hcl").write_text(
                template.replace("REGION", inputs["region"])
                .replace("ENVIRONMENT", inputs["environment"])
                .replace("VERSION", inputs["kubernetes_version"])
            )
            result = subprocess.run(  # noqa: S603
                [TF, "test", "-json", "-verbose"],
                cwd=tmp,
                timeout=75,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                check=True,
                env={
                    "HOME": tmp,
                    "PATH": "/usr/bin:/bin",
                    "CHECKPOINT_DISABLE": "1",
                    "AWS_EC2_METADATA_DISABLED": "true",
                },
            )
            for line in result.stdout.splitlines():
                event = json.loads(line)
                if event.get("type") == "test_plan":
                    resources = Counter(
                        row["type"]
                        for row in event["test_plan"]["resource_changes"]
                        if row["change"]["actions"] == ["create"]
                    )
                    if resources:
                        return {
                            "resources": dict(sorted(resources.items())),
                            "total": sum(resources.values()),
                            "mode": "mock",
                        }
            raise ValueError
    except (OSError, subprocess.SubprocessError, LookupError, TypeError, ValueError):
        raise HTTPException(
            424,
            "Mock plan unavailable. Check the reviewed module and local provider installation.",
        ) from None
    finally:
        LOCK.release()
