# OpsHub architecture
The local platform has one business API and one relational store per environment. The web image serves static React assets and forwards only /api to the API. Compose publishes the web service on loopback and leaves the API internal. Kubernetes uses ClusterIP services with a private ingress controller. Each environment owns its credentials. Compose data and kind data are separate.

```mermaid
flowchart LR
    Dev[Pull request] --> CI[GitHub Actions]
    Dev -->|Owner merges| Main[main]
    Main --> CI
    Main --> Argo[Argo CD]
    Argo --> Chart[Helm workloads]
    Chart --> Web
    Chart --> API
    User --> Edge[Traefik]
    Edge --> Web[Nginx and React]
    Web --> API[FastAPI]
    API --> DB[(PostgreSQL PVC)]
    Job[Alembic Job] --> DB
    Prom[Prometheus] --> API
    Prom --> Kubelet
    Prom --> AM[Alertmanager]
    Alloy -->|Pod logs| API
    Alloy --> Loki
    Grafana --> Loki
    Grafana --> Prom
```

## Write path
```mermaid
sequenceDiagram
  participant B as Browser
  participant A as API
  participant D as PostgreSQL
  B->>A: PUT incident with cookies and application header
  A->>D: Resolve session, user and current role
  alt Missing session or insufficient role
    A-->>B: 401 or 403
  else Operator or admin
    A->>D: Lock incident and validate transition
    A->>D: Commit edit and timeline event together
    A-->>B: Updated incident and request identifier
  end
```

The API locks the current row for transitions. The full PUT form has no client version precondition. Two stale forms can overwrite unrelated fields. Consider ETags before collaborative editing at larger scale. Audit events record actors and changed fields, not full document revisions.

## Release boundaries
The CI runner verifies the checked-out revision with temporary services. The V3.0 development chart selects reviewed GHCR digests. The database is managed separately from the chart and uses a scanned, preloaded local digest. The separate opshub-staging Application uses a pinned commit, GHCR manifest digests and manual sync with a preloaded fallback. Its database, runtime credentials and PVC are namespace-local. The loopback TLS test harness is separate from development ingress. Argo renders deploy/chart only. It does not publish images, provision the database or configure the monitoring stack. Git sync is independent of CI status. AWS Terraform is a separate static reference. No AWS resources participate in this diagram.

## Network boundaries

```mermaid
flowchart TB
    Browser[Local browser] -->|Loopback| Ingress[Traefik]
    Ingress --> DevWeb
    Test[Isolated browser test] -->|Loopback HTTPS| Proxy[Temporary TLS proxy]
    Proxy -->|Port forward| StageWeb
    subgraph Development
      DevWeb[Web] -->|8000| DevAPI[API]
      DevAPI -->|5432| DevDB[(Development PostgreSQL)]
    end
    subgraph Staging
      StageWeb[Web] -->|8000| StageAPI[API]
      StageAPI -->|5432| StageDB[(Staging PostgreSQL)]
    end
    subgraph Monitoring
      Grafana --> Prometheus
      Grafana --> Loki
      Alloy --> Loki
      Prometheus --> Alertmanager
    end
    Prometheus -->|Scrape| DevAPI
    Prometheus -->|Scrape| StageAPI
```

Both namespaces share one node. They have separate credentials and persistent volumes. The diagram shows application traffic and selected monitoring flows. The [ingress policies](../deploy/policies.yaml) allow same-namespace API pods to reach their database and allow web pods and selected Prometheus pods to reach the API. The database rule blocks direct web access. These rules do not implement general egress isolation. The staging proxy closes after each HTTPS exercise.

Compose runs separately with a loopback web endpoint on port 8080 and a named database volume. Neither Kubernetes environment reads the Compose database.
