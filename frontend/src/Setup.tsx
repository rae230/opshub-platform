import { useState } from "react";

type Api = <T>(path: string) => Promise<T>;
type Probe = { reason?: string; ready?: boolean } | unknown[] | null;

export type Workspace = {
	company: string;
	team?: string;
	directory?: Record<string, string>;
	repository: string | null;
	lab: boolean;
	minimum?: string;
	domain?: string | null;
	entra?: boolean;
	registration?: boolean;
};
export function Setup({
	api,
	environment,
	workspace,
}: {
	api: Api;
	environment: string;
	workspace?: Workspace;
}) {
	const probes = [
		[
			"Repository reads",
			"delivery/reviews",
			"repository",
			"Check authorized review history with no personal sign-in.",
		],
		[
			"Review requests",
			"operations/review-status",
			"operations",
			"Requires a dedicated server token scoped to this project. The check verifies access to main without creating a branch.",
		],
		[
			"Local pipeline",
			"operations/checks",
			"runs",
			"Install Ruff, Gitleaks and Helm on a trusted checkout and enable local checks.",
		],
		[
			"GitHub verification",
			"operations/dispatch",
			"runs",
			"Install the reviewed trigger on main and supply a dedicated server credential. This tests the public revision only.",
		],
		[
			"Incident archives",
			"operations/recovery",
			"recovery",
			"Configure the separate recovery database and grant its archive role.",
		],
		[
			"Rehearsal",
			"operations/release",
			"release",
			"Initialize the isolated namespace once and renew the limited deployment session.",
		],
		[
			"Actions history",
			"delivery/runs",
			"runs",
			"Allow HTTPS to the GitHub API.",
		],
		[
			"Image manifests",
			"delivery/images",
			"images",
			"Allow access to the public GHCR packages.",
		],
		[
			"Prometheus",
			`lab/${environment}/cluster`,
			"cluster",
			"Enable lab observation and start the local metrics forward.",
		],
		[
			"Argo CD",
			`lab/${environment}/gitops`,
			"gitops",
			"Check the application and the Argo CD metrics forward.",
		],
		[
			"Loki",
			`lab/${environment}/logs`,
			"logs",
			"Check log collection and the Loki forward. Coverage depends on the environment.",
		],
	];
	return (
		<>
			<small>Administrator / {environment}</small>
			<h1>Integration setup</h1>
			{workspace && (
				<section className="card wrap-anywhere">
					<small>Organization</small>
					<h2>{workspace.company}</h2>
					<p>
						Sign-in ·{" "}
						{workspace.entra ? "Microsoft Entra ID" : "Local accounts"}
					</p>
					<p>Repository · {workspace.repository}</p>
					<p>Delivery access · {workspace.minimum} and above</p>
					<p>
						Registration ·{" "}
						{workspace.registration
							? workspace.domain
								? "Requests from " + workspace.domain
								: "Requests from any domain"
							: "Closed"}
					</p>
					<p>
						Administrators must verify identity before activation. Domain
						matching does not verify email ownership.
					</p>
					{!workspace.lab && (
						<p>
							Company mode is read-only. Registry, hosted dispatch and
							repository changes are disabled. The reference workflow is
							verify.yml on main.
						</p>
					)}
				</section>
			)}
			<p>
				Test each read path before requesting an operation. Delivery results may
				be cached. Configure credentials privately on the API host. A successful
				read does not verify write permissions.
			</p>
			{probes.map(([name, path, view, help]) => (
				<Connection
					key={path}
					api={api}
					name={name}
					path={path}
					view={view}
					help={help}
				/>
			))}
		</>
	);
}

function Connection({
	name,
	path,
	view,
	help,
	api,
}: {
	name: string;
	path: string;
	view: string;
	help: string;
	api: Api;
}) {
	const [result, setResult] = useState("Unchecked");
	const [busy, setBusy] = useState(false);
	async function check() {
		setBusy(true);
		try {
			const data = await api<Probe>(path);
			if (data === null || (Array.isArray(data) && !data.length))
				setResult("No data returned");
			else if (Array.isArray(data)) setResult("Read succeeded");
			else
				setResult(
					data.reason ||
						(data.ready === false
							? "Connected · workload is not ready"
							: "Check passed"),
				);
		} catch (e) {
			setResult(e instanceof Error ? e.message : "Check failed");
		} finally {
			setBusy(false);
		}
	}
	return (
		<section className="card">
			<div className="row">
				<h2>{name}</h2>
				<a href={`#${view}`}>Open module</a>
			</div>
			<p>{help}</p>
			<div className="row">
				<button type="button" disabled={busy} onClick={check}>
					Test {name}
				</button>
				<span aria-live="polite">{busy ? "Checking…" : result}</span>
			</div>
		</section>
	);
}
