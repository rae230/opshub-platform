# Demonstration and interview practice
Begin with the service boundary in architecture.md. Demonstrate one user story, one infrastructure change and one recovered failure. For each claim show a command, a result and its limit.

**What did the original database failure teach you?** A green process endpoint says little about dependencies. Compare /live and /ready during the isolated pause. Preserve the volume before touching containers.

**How do you prevent privilege escalation?** Registration forbids undeclared inputs and creates an inactive viewer. Routes check the current database role. An approval invalidates existing sessions. The admin CLI runs locally once. Identity verification remains an operational step.

**What does your CI evidence prove?** A specific checked-out commit passed the jobs listed in that hosted run. It cannot prove a production deployment, continuous availability or that a later commit passed.

**How did you prove policy enforcement?** Establish connectivity first, apply the policy, repeat from the denied source, and include a positive control using the same client and another authorized source. An object listing alone proves only admission.

**How would you distinguish an outage from a failed scraper?** Compare service up, individual replica metrics, HTTP response codes and an independent request through the ingress. Compare correlated logs and readiness before changing the deployment.

**Why retain manual promotion?** Local kind can use a scanned image loaded without publishing credentials. For shared environments introduce protected CI promotion by digest, registry access controls and approval.

**What would you change before production?** Enforce TLS, rotate secrets through a managed store, isolate migration owners, require reviewed delivery branches, make backups durable, test restoration, provide external notification routing and validate availability across failure domains.
