# OpsHub in five minutes

Use this walkthrough with the screenshots for a read-only interview demo. The application examples come from disposable PostgreSQL. The operational views come from a live, single-node kind cluster on 24 December 2026. The lab has no public endpoint.

## 1. Follow an incident

**First minute.** Open the [incident desk](images/desk.png). Five synthetic incidents cover four states. Pick **Worker queue backlog**. Its timeline records the operator moving the incident from open through investigating to resolved. The server checks each transition and commits the event with the change. A reload reads the saved history.

![Worker queue backlog with its saved investigation and resolution events](images/timeline.png)

The resolution target depends on severity. The 100% figure in the sample covers only two completed incidents. It measures incident resolution, separate from the API availability objective in Grafana.

**Show the code.** Compare [transition checks](../backend/app/incidents.py) with [negative tests](../backend/tests/test_boundaries.py). The rejected transition test checks that the attempted change leaves no extra history.

## 2. Trace the release

**Second minute.** Open the [b988179 build](https://github.com/rae230/opshub-platform/actions/runs/51649301764) and [promotion commit](https://github.com/rae230/opshub-platform/commit/5e62348). Follow three identifiers.

| Identifier | What it proves |
|---|---|
| b988179 | Source revision used to build and publish the API and web images |
| 5e62348 | Reviewed configuration revision selected for staging |
| 1b3cfcea0366 and 8847278f6651 | API and web manifest digest prefixes. Compare the full values in the [staging file](../deploy/chart/values-staging.yaml) with the running pods |

**Third minute.** In Argo CD, compare the target revisions. Development tracks main. Staging stays pinned until an explicit sync. Both can be healthy at different Git revisions while running the same application images.

![Argo CD application tiles showing two healthy, synced environments](images/argocd.png)

From the repository root on the configured lab, these checks are read-only.

```bash
export KUBECONFIG="$PWD/.tools/kubeconfig"
kubectl config current-context
kubectl -n argocd get applications
for ns in opshub opshub-staging; do
  kubectl -n "$ns" get pods -l 'app in (api,web)' \
    -o custom-columns='POD:.metadata.name,READY:.status.containerStatuses[0].ready,IMAGE:.status.containerStatuses[0].imageID'
  kubectl -n "$ns" get pvc
done
```

Expect kind-opshub-lab, two healthy applications and distinct backing volumes. Compare the digests before claiming that the desired release reached the pods. During an update, wait for old replicas to terminate.

## 3. Read the signals

**Fourth minute.** Open the [full Grafana dashboard](images/grafana.png). Start with request rate, server errors and p95 latency. Then check CPU, memory and database readiness. A live process can still be unable to query PostgreSQL.

The upward slope in staging business requests came from a short series of anonymous requests to the protected profile endpoint. They returned 401 as expected. The availability calculation counts 5xx responses as failures, so this traffic did not consume the error budget. A blank burn graph is possible when there are no requests.

To view Grafana on the lab, run the following in another terminal from the repository root. Skip the forward if the existing one is still active.

```bash
export KUBECONFIG="$PWD/.tools/kubeconfig"
kubectl -n monitoring port-forward --address 127.0.0.1 svc/monitor-grafana 3000:80
```

Open [OpsHub service health](http://127.0.0.1:3000/d/opshub/opshub-service-health) with your local Grafana account. Use the last 15 minutes. See the [monitoring guide](observability.md) for Prometheus queries and log correlation.

## 4. Explain a recovery decision

**Final minute.** Suppose readiness falls after a release. Check the image IDs, endpoints and database reachability. If the previous pair is compatible with the current schema, restore those image references using the [GitOps procedure](gitops.md). Keep persistent volumes intact. Verify login and incident history after recovery.

For evidence, show the [validation register](validation-report.md). The controlled drill observed zero, one, then zero active alerts. The separate database rehearsal restored backups into isolated containers and checked schema and row counts. Neither exercise establishes a production recovery guarantee.

## Rehearse independently

- Follow the [frontend demo](frontend.md#portfolio-demo) to regenerate the synthetic screenshots. This writes image files in the checkout.
- Run the [fresh-clone exercise](../LEARNING_GUIDE.md#fresh-clone-capstone) to reproduce the tests without a development database.
- Review the [AWS design](terraform.md) as a static reference. No AWS deployment is part of this demonstration.
