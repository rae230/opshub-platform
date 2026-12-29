"""Exercise a local candidate package in a new single-node kind cluster."""

import argparse
import copy
import hashlib
import json
import os
import re
import secrets
import subprocess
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


def install_edge(chart, helm, kube, work, create):
    if (
        hashlib.sha256(chart.read_bytes()).hexdigest()
        != "dab046af32b64911ab9be7f5406aefef7547f6a47b226362967c56577a9d4142"
    ):
        raise SystemExit("Unexpected Traefik chart")
    run(
        *helm,
        "install",
        "edge",
        chart,
        "-f",
        "deploy/edge-values.yaml",
        "--set",
        f"providers.kubernetesIngress.namespaces[0]={NS}",
        "--wait",
        "--timeout",
        "180s",
    )
    cert, key = work / "cert.pem", work / "key.pem"
    host = "opshub.localhost"
    run(
        "openssl",
        "req",
        "-x509",
        "-newkey",
        "rsa:2048",
        "-nodes",
        "-days",
        "1",
        "-subj",
        f"/CN={host}",
        "-addext",
        f"subjectAltName=DNS:{host}",
        "-keyout",
        key,
        "-out",
        cert,
        stderr=subprocess.DEVNULL,
    )
    run(*kube, "create", "secret", "tls", "pilot-tls", f"--cert={cert}", f"--key={key}")
    ingress = yaml.safe_load(Path("deploy/edge.yaml").read_text())
    ingress["metadata"]["namespace"] = NS
    ingress["metadata"]["annotations"] = {
        "traefik.ingress.kubernetes.io/router.entrypoints": "websecure",
        "traefik.ingress.kubernetes.io/router.tls": "true",
    }
    ingress["spec"]["tls"] = [{"hosts": [host], "secretName": "pilot-tls"}]
    create(ingress)
    return str(cert)


def restore(kube, work, create, job, stateful, uid, api):
    def login_count(pod):
        return int(
            output(
                *kube,
                "exec",
                pod,
                "--",
                "psql",
                "-U",
                "owner",
                "-d",
                "opshub",
                "-Atc",
                "SELECT count(*) FROM logins",
            )
        )

    assert login_count("db-0") > 0

    dump, sealed, opened, key = [
        work / name for name in ("snapshot", "backup.gpg", "restored", "backup-key")
    ]
    key.touch(mode=0o600)
    key.write_text(secrets.token_hex(32))
    with dump.open("xb") as stream:
        run(
            *kube,
            "exec",
            "db-0",
            "--",
            "pg_dump",
            "-U",
            "owner",
            "-Fc",
            "--exclude-table-data=public.logins",
            "opshub",
            stdout=stream,
        )
    run("bash", "scripts/portable-dump.sh", "seal", dump, sealed, key)
    dump.unlink()
    run("bash", "scripts/portable-dump.sh", "open", sealed, opened, key)
    recovered = copy.deepcopy(stateful)
    recovered["metadata"]["name"] = "recovered"
    spec = recovered["spec"]
    spec["selector"]["matchLabels"]["app"] = "recovered"
    spec["template"]["metadata"]["labels"]["app"] = "recovered"
    create(recovered)
    run(*kube, "rollout", "status", "sts/recovered", "--timeout=150s")
    new_uid = output(
        *kube, "get", "pvc", "data-recovered-0", "-o", "jsonpath={.metadata.uid}"
    )
    assert new_uid and new_uid != uid
    with opened.open("rb") as stream:
        run(
            *kube,
            "exec",
            "-i",
            "recovered-0",
            "--",
            "pg_restore",
            "-U",
            "owner",
            "-d",
            "opshub",
            "--no-owner",
            "--no-acl",
            "--single-transaction",
            "--exit-on-error",
            stdin=stream,
        )
    opened.unlink()
    run(*kube, "scale", "sts/db", "--replicas=0")
    run(*kube, "wait", "--for=delete", "pod/db-0", "--timeout=120s")
    run(
        *kube,
        "patch",
        "service/db",
        "--type=merge",
        "-p",
        '{"spec":{"selector":{"app":"recovered"}}}',
    )
    grants = copy.deepcopy(job)
    grants["metadata"]["name"] = "recovery-grants"
    grants["spec"]["template"]["spec"]["containers"][0]["image"] = api
    create(grants)
    run(
        *kube,
        "wait",
        "--for=condition=complete",
        "job/recovery-grants",
        "--timeout=150s",
    )
    assert login_count("recovered-0") == 0
    run(*kube, "rollout", "restart", "deploy/api")
    run(*kube, "rollout", "status", "deploy/api", "--timeout=150s")
    print("Restored on distinct PVC with source offline", flush=True)


def exercise(name, package, work, edge):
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

    cert = install_edge(edge, helm, kube, work, create) if edge else None
    ticket = None
    stages = [stable, candidate, stable, candidate]
    if edge:
        stages.append(candidate)
    for step, values in enumerate(stages):
        if step == 4:
            restore(kube, work, create, job, stateful, uid, candidate["images"]["api"])
        elif step == 2:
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
            [
                *kube,
                "port-forward",
                "--address",
                "127.0.0.1",
                "svc/edge-traefik" if cert else "svc/web",
                ":443" if cert else ":8080",
            ],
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
                            "cert": cert,
                        }
                    ),
                    stdout=subprocess.PIPE,
                )
                ticket = int(result.stdout)
            finally:
                forward.terminate()
        print(
            f"Verified stage {step} {values['releaseLabel']} on {'restored' if step == 4 else 'original'} PVC",
            flush=True,
        )


def main(package, edge):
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
            exercise(name, package, work, edge)
        finally:
            run(KIND, "delete", "cluster", "--name", name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("package", type=Path)
    parser.add_argument(
        "--edge-chart",
        type=Path,
        help="Run HTTPS ingress and database recovery using Traefik 43.3.1",
    )
    args = parser.parse_args()
    main(args.package, args.edge_chart)
