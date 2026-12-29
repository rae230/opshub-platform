export function Help({
	role,
	repository,
}: {
	role: string;
	repository: boolean;
}) {
	return (
		<>
			<h1>Workspace help</h1>
			<p>
				Your role is {role}. Choose a task to open the relevant screen. Use
				Ctrl+K to search the workspace.
			</p>
			<section className="card">
				<h2>Review service health</h2>
				<p>
					Open the <a href="#incidents">incident desk</a> to filter the queue,
					inspect a timeline or export service targets by severity. Check the{" "}
					<a href="#services">service catalogue</a> for application and database
					availability.
				</p>
				{repository && (
					<p>
						Compare <a href="#runs">CI/CD runs</a> with{" "}
						<a href="#repository">reviews and releases</a>. A successful build
						alone cannot confirm what is deployed.
					</p>
				)}
			</section>
			{role === "viewer" ? (
				<section className="card">
					<h2>Need to update a record?</h2>
					<p>
						Viewers have read-only access. Ask your workspace administrator for
						the operator role if you need to respond to incidents.
					</p>
				</section>
			) : (
				<section className="card">
					<h2>Respond to an incident</h2>
					<p>
						<a href="#new">Create an incident</a> with its impact and urgency.
						Reopen the saved record, assign an owner and choose Investigate
						incident. Confirm the environment before checking logs or cluster
						health. Add a comment with the next action and leave out secrets.
					</p>
					<p>
						Review pending requests in <a href="#operations">Operations</a>. A
						different authorised administrator must approve changes that require
						independent review.
					</p>
				</section>
			)}
			{role === "admin" && (
				<section className="card">
					<h2>Manage the workspace</h2>
					<p>
						Use <a href="#people">People</a> to review access and end sessions.
						Check <a href="#audit">Audit history</a> after changing permissions.
					</p>
					<p>
						Check <a href="#setup">Integration setup</a> for available
						connections. Incident management works without a repository. Review{" "}
						<a href="#recovery">Backup and recovery</a> before relying on a
						restore.
					</p>
				</section>
			)}
		</>
	);
}
