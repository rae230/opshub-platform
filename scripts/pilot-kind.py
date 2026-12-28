"""Exercise a local candidate package in a new single-node kind cluster."""

import json
import os
import re
import secrets
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import yaml

KIND = os.getenv("KIND", "kind")
HELM = os.getenv("HELM", "helm")
NODE = "kindest/node:v1.37.0@sha256:a1ed56cfb0e7b93589bdf97c8cd566405a265939e3620fc4f5de89adff580ae5"
NS = "opshub-staging"
STABLE = "bb80e95a9f0ceb9a7a44568301f86e071f5c89ea"


def run(*args, **kwargs):
    return subprocess.run(args, text=True, check=True, **kwargs)


def output(*args):
    return run(*args, stdout=subprocess.PIPE).stdout.strip()


def exercise(name, package, work):
    kube = ["kubectl", "--context", "kind-" + name, "-n", NS]
    helm = [HELM, "--kube-context", "kind-" + name, "-n", NS]
    run(*kube, "create", "namespace", NS)

    def create(resource):
        run(*kube, "create", "-f", "-", input=json.dumps(resource))

    password = secrets.token_hex(24)
    for key, data in {
        "owner": {
            "POSTGRES_USER": "owner",
            "POSTGRES_PASSWORD": secrets.token_hex(24),
            "POSTGRES_DB": "opshub",
        },
        "runtime": {
            "POSTGRES_PASSWORD": secrets.token_hex(24),
            "JWT_SECRET": secrets.token_hex(48),
        },
    }.items():
        create(
            {
                "apiVersion": "v1",
                "kind": "Secret",
                "metadata": {"name": key},
                "stringData": data,
            }
        )

    image = "opshub-postgres:" + name
    run("docker", "build", "-q", "-t", image, "database")
    run(KIND, "load", "docker-image", image, "--name", name)
    service, stateful = yaml.safe_load_all(Path("deploy/db.yaml").read_text())
    stateful["spec"]["template"]["spec"]["containers"][0]["image"] = image
    create(service)
    create(stateful)
    run(*kube, "rollout", "status", "sts/db", "--timeout=150s")
    claim = [*kube, "get", "pvc", "data-db-0", "-o", "jsonpath={.metadata.uid}"]
    uid = output(*claim)
    assert uid
    baseline = work / "stable"
    baseline.mkdir()
    archive = work / "stable.tar"
    run("git", "archive", "-o", archive, STABLE + ":deploy/chart")
    run("tar", "-xf", archive, "-C", baseline)
    stable = yaml.safe_load((baseline / "values-staging.yaml").read_text())
    candidate = yaml.safe_load((package / "values-staging.yaml").read_text())
    assert (
        candidate["images"]
        == yaml.safe_load(Path("deploy/pilot/v4.yaml").read_text())["images"]
    )
    job = yaml.safe_load(Path("deploy/migrate.yaml").read_text())
    job["spec"]["template"]["spec"]["containers"][0]["image"] = stable["images"]["api"]
    create(job)
    run(
        *kube,
        "wait",
        "--for=condition=complete",
        "job/" + job["metadata"]["name"],
        "--timeout=180s",
    )

    ticket = None
    for step, values in enumerate([stable, candidate, stable, candidate]):
        if step == 2:
            run(*helm, "rollback", "opshub", "1", "--wait", "--timeout", "180s")
        else:
            chart = baseline if step == 0 else package / "opshub-4.0.0-rc.1.tgz"
            run(
                *helm,
                "install" if step == 0 else "upgrade",
                "opshub",
                chart,
                "-f",
                (package if step else baseline) / "values-staging.yaml",
                "--wait",
                "--timeout",
                "180s",
            )
        for app in ("api", "web"):
            run(*kube, "rollout", "status", "deploy/" + app, "--timeout=120s")
            spec = output(
                *kube,
                "get",
                "deploy/" + app,
                "-o",
                "jsonpath={.spec.template.spec.containers[0].image}",
            )
            assert spec == values["images"][app]
        if step == 1:
            pod = [*kube, "get", "pod/db-0", "-o", "jsonpath={.metadata.uid}"]
            original = output(*pod)
            run(*kube, "rollout", "restart", "sts/db")
            run(*kube, "rollout", "status", "sts/db", "--timeout=150s")
            replacement = output(*pod)
            assert original and replacement and replacement != original
            run(*kube, "wait", "--for=condition=Ready", "pod/db-0", "--timeout=120s")
            run(
                *kube,
                "wait",
                "--for=condition=Ready",
                "pod",
                "-l",
                "app=api",
                "--timeout=120s",
            )
            print("PostgreSQL pod replaced", flush=True)
        assert output(*claim) == uid
        if step == 0:
            code = """import sys
from unittest.mock import patch
from app.bootstrap import bootstrap
with patch('builtins.input',side_effect=['Lead','lead@example.org']), patch('app.bootstrap.getpass',return_value=sys.stdin.read()):
    bootstrap()"""
            run(
                *kube,
                "exec",
                "-i",
                "deploy/api",
                "--",
                "python",
                "-c",
                code,
                input=password,
            )
        with subprocess.Popen(
            [*kube, "port-forward", "--address", "127.0.0.1", "svc/web", ":8080"],
            stdout=subprocess.PIPE,
            text=True,
        ) as forward:
            try:
                port = re.search(
                    r"127\.0\.0\.1:(\d+)", forward.stdout.readline()
                ).group(1)
                result = run(
                    "node",
                    "scripts/pilot-kind.mjs",
                    input=json.dumps(
                        {
                            "password": password,
                            "port": port,
                            "step": step,
                            "ticket": ticket,
                        }
                    ),
                    stdout=subprocess.PIPE,
                )
                ticket = int(result.stdout)
            finally:
                forward.terminate()
        print(
            f"Verified stage {step} {values['releaseLabel']} with original PVC",
            flush=True,
        )


def main(package):
    if not __debug__:
        raise SystemExit("Run without optimization")
    run("sha256sum", "-c", "SHA256SUMS", cwd=package)
    name = "opshub-rc-" + secrets.token_hex(6)
    with TemporaryDirectory() as folder:
        work = Path(folder)
        for key in list(os.environ):
            if key.startswith("HELM_KUBE"):
                del os.environ[key]
        os.environ["KUBECONFIG"] = str(work / "config")
        run(
            KIND, "create", "cluster", "--name", name, "--image", NODE, "--wait", "120s"
        )
        try:
            exercise(name, package, work)
        finally:
            run(KIND, "delete", "cluster", "--name", name)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
