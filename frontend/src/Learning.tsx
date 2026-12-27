const topics = {
	"Incident response":
		"Open an incident, assign an owner and move it to investigating. Record evidence in team comments before resolving. Inspect the timeline after reload to check persistence.",
	SRE: "Compare the resolution SLA on the desk with the HTTP error budget. One measures incident deadlines, the other counts failed requests. A quiet service may have no usable error ratio.",
	Monitoring:
		"Prometheus scrapes counters and latency histograms. Compare request volume with errors before interpreting a spike in error percentage.",
	Logging:
		"Use a request ID to correlate a response with its structured API log in Loki. Keep credentials and private payloads out of searches.",
	Alerting:
		"The lab drill changes only the drill Service selector. Check Alertmanager for firing and resolution after restoration. A unit test alone cannot confirm delivery.",
	"CI/CD":
		"Follow a commit through GitHub Actions verification, image publication and a separate reviewed promotion. Check the commit and digest at each step.",
	Docker:
		"The frontend build stage compiles static assets. The runtime image serves them through non-root nginx and proxies API requests.",
	Kubernetes:
		"Deployments reconcile replicas. Services select pods by label. Check readiness and endpoints when a healthy process receives no traffic.",
	Helm: "Compare the chart defaults with staging values. Rendering resolves templates locally. Only a cluster check establishes whether pods become ready.",
	GitOps:
		"Argo CD compares Git with live resources. Roll back by reviewing a change to the desired image digest. A manual edit can be reconciled away.",
	Terraform:
		"Formatting checks layout and validation checks configuration. A plan also depends on state and provider access. Cloud execution is disabled here.",
	AWS: "Trace the reference network from public ingress to private workloads and the database. Review security group boundaries and recurring costs before provisioning.",
	DevSecOps:
		"Gitleaks checks for exposed credentials and Trivy scans dependencies and images. Review findings against the exact revision and image digest.",
};
export function Learning() {
	return (
		<>
			<small>Workspace / Guides</small>
			<h1>Learning centre</h1>
			{Object.entries(topics).map(([title, body]) => (
				<details key={title} className="card">
					<summary>{title}</summary>
					<p>{body}</p>
				</details>
			))}
		</>
	);
}
