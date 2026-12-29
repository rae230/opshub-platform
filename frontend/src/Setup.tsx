import { useState } from "react";
import type { RecoveryStatus } from "./Recovery";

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
					<p>Repository · {workspace.repository ?? "Not connected"}</p>
					{workspace.repository && (
						<p>Delivery access · {workspace.minimum} and above</p>
					)}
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
					{workspace.repository && !workspace.lab && (
						<p>
							Company mode is read-only for repository access. Registry, hosted
							dispatch and repository changes are disabled. The reference
							workflow is verify.yml on main.
						</p>
					)}
				</section>
			)}
			{workspace && !workspace.lab ? (
				<CompanyChecks api={api} workspace={workspace} />
			) : (
				<>
					<p>
						Test each read path before requesting an operation. Delivery results
						may be cached. Configure credentials privately on the API host. A
						successful read does not verify write permissions.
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
			)}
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

type PilotReport = {
	checkedAt: string;
	transport: string;
	signIn: string;
	reviews: string;
	workflows: string;
	archives: string;
	share: string;
};

async function deliveryCheck(api: Api, path: string) {
	try {
		const rows = await api<unknown>(path);
		if (!Array.isArray(rows)) return "Unexpected response";
		return rows.length ? "Records returned" : "No records returned";
	} catch {
		return "Read unavailable";
	}
}

async function recoveryCheck(api: Api) {
	try {
		const data = await api<RecoveryStatus>("operations/recovery");
		return {
			archives: data.reason
				? "Disabled or unreachable"
				: data.archives.length
					? "Archive records returned"
					: "Connected · no archives",
			share: data.share ? "Adapter configured" : "Adapter unavailable",
		};
	} catch {
		return { archives: "Status unavailable", share: "Status unavailable" };
	}
}

function CompanyChecks({ api, workspace }: { api: Api; workspace: Workspace }) {
	const [report, setReport] = useState<PilotReport>();
	const [busy, setBusy] = useState(false);
	const transport =
		location.protocol === "https:" ? "HTTPS" : "HTTP · local testing only";
	const signIn = workspace.entra
		? "Entra enabled · verify MFA separately"
		: "Local accounts";
	async function check() {
		setBusy(true);
		setReport(undefined);
		const [reviews, workflows, recovery] = await Promise.all([
			workspace.repository
				? deliveryCheck(api, "delivery/reviews")
				: "Not connected",
			workspace.repository
				? deliveryCheck(api, "delivery/runs")
				: "Not connected",
			recoveryCheck(api),
		]);
		setReport({
			checkedAt: new Date().toISOString(),
			transport,
			signIn,
			reviews,
			workflows,
			...recovery,
		});
		setBusy(false);
	}
	return (
		<section aria-label="Company onboarding">
			<h2>Company onboarding</h2>
			<p>
				{workspace.repository
					? "Check repository reads and recovery status without requesting changes. Repository results can be cached for five minutes."
					: "Check recovery status. You can use the incident desk without a repository account."}
			</p>
			<div className="row">
				<button type="button" onClick={check} disabled={busy}>
					{busy ? "Checking…" : "Run onboarding checks"}
				</button>
				{report && (
					<a
						download="opshub-onboarding.json"
						href={`data:application/json;charset=utf-8,${encodeURIComponent(JSON.stringify(report, null, 2))}`}
					>
						Download status summary
					</a>
				)}
			</div>
			<p role="status">
				{busy
					? "Reading integration status…"
					: report
						? `Checked at ${report.checkedAt}`
						: "Integration checks have not run."}
			</p>
			<section className="card">
				<h3>1. Identity and access</h3>
				<p>Browser connection · {transport}</p>
				<p>Account policy · {signIn}</p>
				<p>
					{workspace.entra
						? "Verify assignments and MFA in the tenant sign-in logs."
						: "Use a dedicated HTTPS workspace before enabling Microsoft Entra ID."}{" "}
					Test ending an operator session in a separate browser.
				</p>
				<a href="#people">Manage people</a>
			</section>
			<section className="card">
				<h3>2. Repository access</h3>
				{workspace.repository ? (
					<>
						<p>Reviews · {report?.reviews ?? "Unchecked"}</p>
						<p>Workflow runs · {report?.workflows ?? "Unchecked"}</p>
						<p>
							Compare with a known review and Verify run. If unavailable, ask
							the deployment administrator to check the read-only service
							account and verify.yml on main.
						</p>
						<div className="row">
							<a href="#repository">Open repository</a>
							<a href="#runs">Open CI/CD Studio</a>
						</div>
					</>
				) : (
					<p>
						Optional. To connect a public GitHub repository, run{" "}
						<code>python3 opshub.py start --repository owner/project</code> on
						the host.
					</p>
				)}
			</section>
			<section className="card">
				<h3>3. Recovery</h3>
				<p>Incident archives · {report?.archives ?? "Unchecked"}</p>
				<p>Network share · {report?.share ?? "Unchecked"}</p>
				<p>
					These checks do not test an NFS or SMB mount, transfer files or
					restore data. Verify an approved backup and restore on a separate host
					before using company data.
				</p>
				<a href="#recovery">Open backup and recovery</a>
			</section>
		</section>
	);
}
