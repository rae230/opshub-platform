from types import SimpleNamespace

import pytest

from app import rollout


def deployment():
    return {
        "metadata": {"uid": "stable", "generation": 4},
        "spec": {
            "replicas": 1,
            "template": {
                "spec": {"containers": [{"name": "web", "image": rollout.CURRENT}]}
            },
        },
        "status": {
            "observedGeneration": 4,
            "availableReplicas": 1,
            "readyReplicas": 1,
            "updatedReplicas": 1,
            "replicas": 1,
        },
    }


def test_rehearsal_guards():
    obj = deployment()
    with pytest.raises(ValueError):
        rollout.plan(obj, rollout.Change(action="promote"))
    plan = rollout.plan(obj, rollout.Change(action="rollback"))
    assert plan["after"]["image"] == rollout.PREVIOUS
    job = SimpleNamespace(id="job", payload=plan)
    obj["metadata"].update(generation=5, annotations={rollout.MARKER: "job"})
    assert not rollout.ready(obj)
    assert not rollout.applied(obj, job)
    obj["spec"]["template"]["spec"]["containers"][0]["image"] = rollout.PREVIOUS
    assert rollout.applied(obj, job)
    obj["metadata"]["uid"] = "recreated"
    assert not rollout.applied(obj, job)
