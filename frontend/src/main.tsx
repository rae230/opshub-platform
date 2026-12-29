import { Investigation } from "./Investigation";
import { Repository } from "./Repository";
import { Monitor } from "./Builders";
import { Setup, type Workspace } from "./Setup";
import { Release } from "./Release";
import { Recovery } from "./Recovery";
import { Operations } from "./Operations";
import { Preview } from "./Preview";
import { Assurance } from "./Assurance";
import { Lab } from "./Lab";
import { Delivery } from "./Delivery";
import { Shell } from "./Shell";
import { Help } from "./Help";
import { useEffectEvent, useEffect, useState, type FormEvent } from "react";
import { createRoot } from "react-dom/client";
import "./style.css";
type User = {
	id: number;
	full_name: string;
	role: string;
	email: string;
	is_active: boolean;
	sessions?: number;
};
const levels = {
	on_track: "On track",
	at_risk: "At risk",
	overdue: "Overdue",
	met: "Target met",
	missed: "Target missed",
	unknown: "Unknown",
};
type Level = keyof typeof levels;
type Analytics = {
	by_severity?: Record<
		string,
		Partial<Record<Level, number>> & { unassigned: number }
	>;
	counts: Partial<Record<Level, number>>;
	targets: Record<string, number>;
	completed: number;
	compliance: number | null;
	mean_seconds: number | null;
};
function SeverityReport({ report }: { report: Analytics }) {
	const breakdown = report.by_severity;
	if (!breakdown) return null;
	const columns = [
		"Severity",
		"Target (h)",
		"On track",
		"At risk",
		"Overdue",
		"Unassigned active",
		"Met",
		"Missed",
		"Unknown",
	];
	const rows = Object.entries(report.targets).map(([severity, hours]) => {
		const counts = breakdown[severity];
		return [
			`S${severity}`,
			hours,
			counts.on_track ?? 0,
			counts.at_risk ?? 0,
			counts.overdue ?? 0,
			counts.unassigned,
			counts.met ?? 0,
			counts.missed ?? 0,
			counts.unknown ?? 0,
		];
	});
	const csv = [columns, ...rows].map((row) => row.join(",")).join("\r\n");
	return (
		<details className="severity-report">
			<summary>Service review by severity</summary>
			<p>
				All incidents, regardless of queue filters. Unassigned active incidents
				also appear under their deadline status. Met and missed cover all time.
				Unknown means no resolution time is available.
			</p>
			<div className="severity-scroll">
				<table aria-label="Resolution targets by severity">
					<thead>
						<tr>
							{columns.map((title) => (
								<th key={title} scope="col">
									{title}
								</th>
							))}
						</tr>
					</thead>
					<tbody>
						{rows.map((row) => (
							<tr key={row[0]}>
								<th scope="row">{row[0]}</th>
								{row.slice(1).map((value, i) => (
									<td key={columns[i + 1]}>{value}</td>
								))}
							</tr>
						))}
					</tbody>
				</table>
			</div>
			<a
				download="opshub-service-review.csv"
				href={`data:text/csv;charset=utf-8,${encodeURIComponent(csv)}`}
			>
				Download service review CSV
			</a>
		</details>
	);
}
function ServiceReport({ report }: { report: Analytics }) {
	const { counts, completed, mean_seconds, compliance } = report;
	return (
		<section className="report" aria-label="Resolution analytics">
			<div>
				<small>Resolution SLA</small>
				<h2>{compliance === null ? "No results" : `${compliance}% met`}</h2>
				<span>{completed} completed · all time</span>
			</div>
			<div>
				<small>Mean resolution</small>
				<h2>
					{mean_seconds === null
						? "—"
						: mean_seconds < 60
							? "< 1 min"
							: `${Math.floor(mean_seconds / 3600)}h ${Math.floor(mean_seconds / 60) % 60}m`}
				</h2>
				<span>From incident creation</span>
			</div>
			<div>
				<small>Active deadlines</small>
				<h2>{counts.overdue ?? 0} overdue</h2>
				<span>
					{counts.at_risk ?? 0} at risk · {counts.on_track ?? 0} on track
				</span>
			</div>
			<div>
				<small>Targets by severity</small>
				<div className="targets">
					{Object.entries(report.targets).map(([level, h]) => (
						<span key={level}>
							S{level} · {h}h
						</span>
					))}
				</div>
			</div>
		</section>
	);
}
type Snapshot = {
	ready_replicas?: number | null;
	postgres_major: number;
	requests: number;
	server_errors: number;
	mean_ms: number | null;
};
function Overview({
	data,
	report,
	counts,
	role,
	repository,
	environment,
	refresh,
	busy,
}: {
	data?: Snapshot;
	report?: Analytics;
	counts: Record<string, number>;
	role: string;
	repository?: string | null;
	environment: string;
	refresh: () => void;
	busy: boolean;
}) {
	const operator = role === "admin" || role === "operator";
	return (
		<>
			<div className="row">
				<h1>Operations overview</h1>
				<button type="button" disabled={busy} onClick={refresh}>
					Refresh overview
				</button>
			</div>
			<section className="card">
				<div className="row">
					<h2>Platform health</h2>
					<a href="#services">Service details</a>
				</div>
				{data ? (
					<>
						<p>
							OpsHub API responded · PostgreSQL {data.postgres_major} query
							succeeded
						</p>
						{data.ready_replicas !== undefined && (
							<p>
								{data.ready_replicas === null
									? "Replica count unavailable"
									: `${data.ready_replicas} of 2 API replicas ready`}
							</p>
						)}
						<div className="stats">
							<div>
								<small>API requests</small>
								<h2>{data.requests}</h2>
							</div>
							<div>
								<small>Server errors</small>
								<h2>{data.server_errors}</h2>
							</div>
							<div>
								<small>Mean latency</small>
								<h2>{data.mean_ms === null ? "—" : `${data.mean_ms} ms`}</h2>
							</div>
						</div>
						<small>
							Current API worker since startup · refresh for a new snapshot
						</small>
					</>
				) : (
					<p>
						{busy ? "Checking platform health…" : "Platform health unavailable"}
					</p>
				)}
			</section>
			<div className="overview-grid">
				<section className="card">
					<h2>Incident response</h2>
					<p>
						{counts.open ?? 0} open · {counts.investigating ?? 0} investigating
					</p>
					{report && (
						<p>
							{report.counts.overdue ?? 0} overdue ·{" "}
							{report.counts.at_risk ?? 0} at risk
						</p>
					)}
					<a href="#incidents">Open incident desk</a>
					{operator && (
						<p>
							<button
								type="button"
								onClick={() => {
									location.hash = "new";
								}}
							>
								New incident
							</button>
						</p>
					)}
				</section>
				<section className="card">
					<h2>Software delivery</h2>
					{repository ? (
						<>
							<p className="wrap-anywhere">{repository}</p>
							<p>
								<a href="#runs">Inspect CI/CD runs</a>
							</p>
							<a href="#repository">Review changes and releases</a>
						</>
					) : (
						<p>
							Repository access is unavailable for this workspace or role. Local
							operations work independently.
						</p>
					)}
					{role === "admin" && (
						<p>
							<a href="#setup">Check integrations</a>
						</p>
					)}
				</section>
				{operator && (
					<>
						<section className="card">
							<h2>Infrastructure</h2>
							<p>Lab environment · {environment}</p>
							<p>
								<a href="#cluster">Kubernetes health</a> ·{" "}
								<a href="#gitops">GitOps status</a>
							</p>
							<p>
								<a href="#logs">Inspect request logs</a>
							</p>
							<small>Requires configured lab services.</small>
						</section>
						<section className="card">
							<h2>Operations and recovery</h2>
							<p>
								<a href="#operations">Review operation requests</a>
							</p>
							<p>
								<a href="#recovery">Check backup and recovery</a>
							</p>
							{role === "admin" && <a href="#people">Manage access</a>}
						</section>
					</>
				)}
			</div>
			<p>
				<a href="#help">Find tasks for your role</a>
			</p>
		</>
	);
}
function Services({ data }: { data: Snapshot }) {
	return (
		<>
			<section className="card">
				<small>FastAPI · API responded</small>
				<h2>OpsHub API</h2>
				{data.ready_replicas !== undefined && (
					<div>
						<strong>
							Team API ·{" "}
							{data.ready_replicas === null
								? "Replica status unavailable"
								: `${data.ready_replicas} of 2 replicas ready`}
						</strong>
						{data.ready_replicas === 1 && (
							<p role="status">
								Running on one replica. Check the other API instance before
								maintenance.
							</p>
						)}
						{data.ready_replicas === 0 && (
							<p role="alert">The router reports no ready replicas.</p>
						)}
					</div>
				)}
				<p>Business requests since this worker started</p>
				<div className="stats">
					<div>
						Requests<h2>{data.requests}</h2>
					</div>
					<div>
						Server errors<h2>{data.server_errors}</h2>
					</div>
					<div>
						Mean latency
						<h2>{data.mean_ms === null ? "—" : `${data.mean_ms} ms`}</h2>
					</div>
				</div>
			</section>
			<section className="card">
				<small>PostgreSQL · Query succeeded</small>
				<h2>Operations database</h2>PostgreSQL {data.postgres_major}
			</section>
			<details className="card">
				<summary>Technical details</summary>
				<p>
					GET /api/v1/services reads the database server version and local HTTP
					histogram. Each refresh can reach a different replica. Cluster totals
					require Prometheus.
				</p>
			</details>
		</>
	);
}
type Ticket = {
	sla?: Level;
	due_at?: string;
	id: number;
	title: string;
	description: string;
	severity: number;
	priority: number;
	assignee: number | null;
	status: string;
};
type Entry = { id: number; action: string; created_at: string; actor: number };
const states = ["open", "investigating", "resolved", "archived"];
class Expired extends Error {}
let renewal: Promise<Response> | undefined;
async function api<T>(
	path: string,
	body?: unknown,
	method = body ? "POST" : "GET",
): Promise<T> {
	const send = () =>
		fetch(`/api/v1/${path}`, {
			method,
			headers: { "Content-Type": "application/json", "X-OpsHub": "1" },
			body: JSON.stringify(body),
		}).catch(() => {
			throw Error(
				"Cannot reach the OpsHub API. Check the connection and try again.",
			);
		});
	let response = await send();
	if (
		response.status === 401 &&
		!["login", "register", "logout"].includes(path)
	) {
		renewal ??= fetch("/api/v1/refresh", {
			method: "POST",
			headers: { "X-OpsHub": "1" },
		}).finally(() => {
			renewal = undefined;
		});
		if ((await renewal).ok) response = await send();
		if (response.status === 401) {
			window.dispatchEvent(new Event("expired"));
			throw new Expired("Session expired. Please sign in again.");
		}
	}
	if (!response.ok) {
		if (response.status === 429)
			throw Error("Too many requests. Wait and try again.");
		if (response.status >= 500)
			throw Error("OpsHub is temporarily unavailable. Try again shortly.");
		const data = await response.json().catch(() => null);
		throw Error(
			typeof data?.detail === "string" ? data.detail : "Request failed",
		);
	}
	return response.json();
}
function App() {
	const [environment, choose] = useState("development");
	const [workspace, configure] = useState<Workspace>();
	const [me, setMe] = useState<User>();
	const [busy, setBusy] = useState(true);
	const [message, setMessage] = useState("");
	const [entra, setEntra] = useState<boolean>();
	const [register, setRegister] = useState(false);
	const [people, setPeople] = useState<User[]>([]);
	const [view, setView] = useState("incidents");
	const [audit, setAudit] = useState<
		(Entry & { incident_id: number | null })[]
	>([]);
	const [services, setServices] = useState<Snapshot>();
	const [report, setReport] = useState<Analytics>();
	const [counts, setCounts] = useState<Record<string, number>>({});
	const [tickets, setTickets] = useState<Ticket[]>([]);
	const [ticket, edit] = useState<Ticket>();
	const [events, history] = useState<Entry[]>([]);
	const [more, setMore] = useState(false);
	const [offset, page] = useState(0);
	const [filter, search] = useState("");
	function clear() {
		window.history.replaceState(null, "", location.pathname);
		setMe(undefined);
		configure(undefined);
		choose("development");
		edit(undefined);
		setReport(undefined);
		setCounts({});
		setTickets([]);
		setPeople([]);
		history([]);
		setView("incidents");
		setAudit([]);
		setServices(undefined);
		page(0);
		search("");
	}
	async function run(task: () => Promise<void>) {
		setBusy(true);
		setMessage("");
		try {
			await task();
		} catch (e) {
			setMessage(e instanceof Error ? e.message : "Connection failed");
		} finally {
			setBusy(false);
		}
	}
	async function list(query = filter, start = offset) {
		const data = await api<Ticket[]>(
			`incidents?limit=11&offset=${start}&${query}`,
		);
		setCounts(await api<Record<string, number>>("incidents/summary"));
		setReport(await api<Analytics>("incidents/analytics"));
		setTickets(data.slice(0, 10));
		setMore(data.length > 10);
		page(start);
		search(query);
	}
	async function route(user: User, profile = workspace) {
		const hash = location.hash;
		edit(undefined);
		const section = hash === "#learn" ? "help" : hash.slice(1) || "overview";
		const allowed = [
			"overview",
			"services",
			...(profile?.repository ? ["repository", "runs", "checks"] : []),
			...(profile?.lab ? ["images"] : []),
			...(user.role === "viewer"
				? []
				: [
						"cluster",
						"monitor",
						"logs",
						"gitops",
						"helm",
						"operations",
						"recovery",
						"release",
					]),
			"help",
			...(user.role === "admin"
				? ["setup", "people", "audit", "database", "terraform"]
				: []),
		];
		setView(allowed.includes(section) ? section : "incidents");
		setAudit([]);
		setServices(undefined);
		if (section === "audit" && user.role === "admin") {
			const rows = await api<typeof audit>("audit");
			if (location.hash === hash) setAudit(rows);
		}
		if (section === "services" || section === "overview") {
			const data = await api<Snapshot>("services");
			if (location.hash === hash) setServices(data);
		}
		if (hash === "#new" && user.role !== "viewer") {
			edit({
				id: 0,
				title: "",
				description: "",
				severity: 2,
				priority: 2,
				assignee: null,
				status: "open",
			});
		}
		const id = /^#incidents\/(\d+)$/.exec(hash)?.[1];
		if (id) {
			const d = await api<{ incident: Ticket; timeline: Entry[] }>(
				`incidents/${id}`,
			);
			if (location.hash === hash) {
				history(d.timeline);
				edit(d.incident);
			}
		}
	}
	const navigate = useEffectEvent(() => {
		if (me) run(() => route(me));
	});
	async function enter(user: User) {
		const profile = await api<Workspace>("delivery/workspace/profile");
		configure(profile);
		setMe(user);
		if (user.role !== "viewer") setPeople(await api<User[]>("users"));
		await list("", 0);
		await route(user, profile);
	}
	const initialize = useEffectEvent(() =>
		run(async () => {
			try {
				const fragment = new URLSearchParams(location.hash.slice(1));
				const callback = fragment.has("code") || fragment.has("error");
				if (callback) window.history.replaceState(null, "", location.pathname);
				const mode = await api<{ enabled: boolean }>("entra/mode");
				setEntra(mode.enabled);
				if (mode.enabled && callback) {
					if (!fragment.get("code") || !fragment.get("state"))
						throw Error(
							"Microsoft sign-in was cancelled or denied. Try again.",
						);
					await enter(
						await api<User>("entra/finish", {
							code: fragment.get("code"),
							state: fragment.get("state"),
						}),
					);
				} else await enter(await api<User>("me"));
			} catch (e) {
				if (!(e instanceof Expired)) throw e;
			}
		}),
	);
	const expire = useEffectEvent(() => clear());
	useEffect(() => {
		const expired = () => expire();
		const change = () => navigate();
		window.addEventListener("hashchange", change);
		window.addEventListener("expired", expired);
		initialize();
		return () => {
			window.removeEventListener("expired", expired);
			window.removeEventListener("hashchange", change);
		};
	}, []);
	function form(e: FormEvent<HTMLFormElement>) {
		e.preventDefault();
		return Object.fromEntries(new FormData(e.currentTarget));
	}
	const write = me?.role !== "viewer";
	const locked = !write || ticket?.status === "archived";
	return (
		<>
			{me ? (
				<Shell
					workspace={workspace}
					active={view}
					environment={environment}
					choose={choose}
					name={me.full_name}
					role={me.role}
					overdue={report ? (report.counts.overdue ?? 0) : undefined}
					signOut={() =>
						run(async () => {
							await api("logout", {});
							clear();
						})
					}
				/>
			) : (
				<header>
					<strong>◈ OpsHub</strong>
				</header>
			)}
			<main aria-busy={busy}>
				{busy && <progress aria-label="Loading" />}
				{message && <p role="alert">{message}</p>}
				{!me && entra === undefined ? (
					!busy && (
						<button type="button" onClick={() => location.reload()}>
							Retry connection
						</button>
					)
				) : !me && entra ? (
					<section className="card auth">
						<small>OPERATIONS WORKSPACE</small>
						<h1>Company sign-in</h1>
						<button
							type="button"
							disabled={busy}
							onClick={() =>
								run(async () => {
									const { url } = await api<{ url: string }>("entra/start", {});
									location.assign(url);
								})
							}
						>
							Continue with Microsoft Entra ID
						</button>
					</section>
				) : !me ? (
					<form
						className="card auth"
						onSubmit={(e) => {
							const data = form(e);
							run(async () => {
								if (register) {
									await api("register", data);
									setRegister(false);
									setMessage(
										"Registration received. Wait for administrator approval.",
									);
								} else await enter(await api<User>("login", data));
							});
						}}
					>
						<small>OPERATIONS WORKSPACE</small>
						<h1>{register ? "Request access" : "Welcome back"}</h1>
						{register && (
							<label>
								Full name
								<input name="full_name" required />
							</label>
						)}
						<label>
							Email
							<input type="email" name="email" required />
						</label>
						<label>
							Password
							<input type="password" name="password" minLength={12} required />
						</label>
						<button disabled={busy} type="submit">
							{register ? "Register" : "Sign in"}
						</button>
						<button
							type="button"
							className="quiet"
							onClick={() => setRegister(!register)}
						>
							{register ? "Back to sign in" : "Request access"}
						</button>
					</form>
				) : view === "overview" ? (
					<Overview
						data={services}
						report={report}
						counts={counts}
						role={me.role}
						repository={workspace?.repository}
						environment={environment}
						busy={busy}
						refresh={() =>
							run(async () => {
								await route(me);
								await list("", 0);
							})
						}
					/>
				) : view === "monitor" ? (
					<Monitor key={environment} api={api} environment={environment} />
				) : view === "setup" ? (
					<Setup workspace={workspace} api={api} environment={environment} />
				) : view === "release" ? (
					<Release api={api} />
				) : view === "recovery" ? (
					<Recovery api={api} />
				) : view === "operations" ? (
					<Operations api={api} admin={me.role === "admin"} user={me.id} />
				) : view === "helm" || view === "terraform" ? (
					<Preview
						key={view + environment}
						environment={environment}
						cloud={view === "terraform"}
						api={api}
					/>
				) : ["cluster", "gitops", "logs"].includes(view) ? (
					<Lab
						key={view + environment}
						source={view}
						environment={environment}
						api={api}
					/>
				) : view === "database" || view === "checks" ? (
					<Assurance key={view} database={view === "database"} api={api} />
				) : view === "runs" || view === "images" ? (
					<Delivery
						repository={workspace?.repository}
						canRun={write}
						key={view}
						images={view === "images"}
						api={api}
					/>
				) : view === "help" ? (
					<Help role={me.role} repository={!!workspace?.repository} />
				) : view === "repository" ? (
					<Repository repository={workspace?.repository} api={api} />
				) : view === "services" ? (
					<>
						<small>Operations / {location.host}</small>
						<div className="row">
							<h1>Service catalogue</h1>
							<button
								type="button"
								disabled={busy}
								onClick={() => run(() => route(me))}
							>
								Check again
							</button>
						</div>
						{services && <Services data={services} />}
					</>
				) : view === "audit" ? (
					<>
						<small>Administration / Latest 100 events</small>
						<h1>Audit history</h1>
						{!busy && !message && !audit.length && <p>No events recorded.</p>}
						{audit.map((e) => (
							<article className="card event" key={e.id}>
								<small>
									{new Date(e.created_at).toLocaleString()} · User {e.actor}
								</small>
								<p>{e.action}</p>
								{e.incident_id && (
									<a href={`#incidents/${e.incident_id}`}>
										INC-{e.incident_id}
									</a>
								)}
							</article>
						))}
					</>
				) : view === "people" ? (
					<>
						<h1>People</h1>
						{people.map((p) => (
							<form
								className="card row"
								key={p.id}
								onSubmit={(e) => {
									const data = form(e);
									if (
										!window.confirm(
											`Update access for ${p.email}?\nRole: ${p.role} → ${data.role}\nActive: ${p.is_active} → ${!!data.active}\nExisting sessions will end.`,
										)
									)
										return;
									run(async () => {
										await api(
											`users/${p.id}`,
											{ role: data.role, is_active: !!data.active },
											"PATCH",
										);
										setPeople(await api<User[]>("users"));
										setMessage("Access updated");
									});
								}}
							>
								<b>
									{p.full_name} · {p.email} · ID {p.id}
								</b>
								<label>
									Role
									<select name="role" defaultValue={p.role}>
										{["viewer", "operator", "admin"].map((r) => (
											<option key={r}>{r}</option>
										))}
									</select>
								</label>
								<label>
									<input
										type="checkbox"
										name="active"
										defaultChecked={p.is_active}
									/>{" "}
									Active
								</label>
								<button type="submit" disabled={busy || p.id === me.id}>
									Save access
								</button>
								{p.sessions !== undefined && (
									<small>Active sessions · {p.sessions}</small>
								)}
								{p.id !== me.id && !!p.sessions && (
									<button
										type="button"
										className="quiet"
										disabled={busy}
										onClick={() => {
											if (
												!window.confirm(
													`End all sessions for ${p.email}? They can sign in again. Their role and access will stay the same.`,
												)
											)
												return;
											run(async () => {
												const result = await api<{ ended: number }>(
													`users/${p.id}/sessions`,
													undefined,
													"DELETE",
												);
												setPeople(await api<User[]>("users"));
												setMessage(`Sessions ended: ${result.ended}`);
											});
										}}
									>
										End all sessions
									</button>
								)}
							</form>
						))}
					</>
				) : ticket ? (
					<>
						<button
							type="button"
							className="quiet"
							onClick={() => {
								location.hash = "#incidents";
							}}
						>
							← All incidents
						</button>
						<h1>{ticket.id ? `INC-${ticket.id}` : "New incident"}</h1>
						{ticket.sla && ticket.due_at && (
							<p className="deadline" data-sla={ticket.sla}>
								Resolution SLA · {levels[ticket.sla]} · Target{" "}
								{new Date(ticket.due_at).toLocaleString()}
							</p>
						)}
						<form
							className="card"
							onSubmit={(e) => {
								const data = form(e);
								run(async () => {
									await api(
										ticket.id ? `incidents/${ticket.id}` : "incidents",
										{
											...data,
											severity: Number(data.severity),
											priority: Number(data.priority),
											assignee: Number(data.assignee) || null,
										},
										ticket.id ? "PUT" : "POST",
									);
									window.history.replaceState(null, "", "#incidents");
									edit(undefined);
									await list("", 0);
								});
							}}
						>
							<fieldset disabled={locked}>
								<label>
									Title
									<input
										name="title"
										required
										maxLength={160}
										defaultValue={ticket.title}
									/>
								</label>
								<label>
									Description
									<textarea
										name="description"
										defaultValue={ticket.description}
									/>
								</label>
								<div className="row">
									{(["severity", "priority"] as const).map((k) => (
										<label key={k}>
											{k}
											<select name={k} defaultValue={ticket[k]}>
												{[1, 2, 3, 4].map((n) => (
													<option key={n}>{n}</option>
												))}
											</select>
										</label>
									))}
									<label>
										Assignee
										<select
											name="assignee"
											defaultValue={ticket.assignee || ""}
										>
											<option value="">Unassigned</option>
											{people.map((p) => (
												<option key={p.id} value={p.id}>
													{p.full_name}
												</option>
											))}
											{ticket.assignee &&
												!people.some((p) => p.id === ticket.assignee) && (
													<option value={ticket.assignee}>
														User {ticket.assignee}
													</option>
												)}
										</select>
									</label>
									{!!ticket.id && (
										<label>
											Status
											<select name="status" defaultValue={ticket.status}>
												{states.map((s) => (
													<option key={s}>{s}</option>
												))}
											</select>
										</label>
									)}
									{!locked && (
										<button type="submit" disabled={busy}>
											Save incident
										</button>
									)}
								</div>
							</fieldset>
						</form>
						{!!ticket.id && (
							<section>
								{write && (
									<Investigation
										key={ticket.id}
										environment={environment}
										repository={workspace?.repository}
										api={api}
									/>
								)}
								<h2>Timeline</h2>
								{!locked && (
									<form
										className="card note"
										onSubmit={(e) => {
											const node = e.currentTarget;
											const data = form(e);
											run(async () => {
												const entry = await api<Entry>(
													`incidents/${ticket.id}/comments`,
													data,
												);
												if (node.isConnected) {
													history((old) => [...old, entry]);
													node.reset();
												}
											});
										}}
									>
										<label>
											Team comment
											<textarea
												name="text"
												required
												maxLength={2000}
												placeholder="Add findings or handover notes"
											/>
										</label>
										<button type="submit" disabled={busy}>
											Post comment
										</button>
									</form>
								)}
								{events.map((x) => (
									<p className="card event" key={x.id}>
										{x.action} · User {x.actor} ·{" "}
										{new Date(x.created_at).toLocaleString()}
									</p>
								))}
							</section>
						)}
					</>
				) : (
					<>
						<small>Operations / Team overview</small>
						<div className="row">
							<h1>Incident desk</h1>
							{write && (
								<button
									type="button"
									onClick={() => {
										location.hash = "#new";
									}}
								>
									New incident
								</button>
							)}
						</div>
						<div className="stats">
							{states.map((s) => (
								<button
									type="button"
									disabled={busy}
									className="card"
									data-status={s}
									key={s}
									onClick={() => run(() => list(`status=${s}`, 0))}
								>
									<small>{s}</small>
									<h2>{counts[s] ?? 0}</h2>
									<meter
										aria-label={`${s} share`}
										min={0}
										max={Math.max(
											1,
											Object.values(counts).reduce((a, b) => a + b, 0),
										)}
										value={counts[s] ?? 0}
									/>
								</button>
							))}
						</div>
						{report && (
							<>
								<ServiceReport report={report} />
								<SeverityReport report={report} />
							</>
						)}
						<div className="queue">
							<h2>Incident queue</h2>
							<button
								type="button"
								className="quiet"
								disabled={busy}
								onClick={() => run(() => list())}
							>
								Refresh
							</button>
							<span>
								Page {offset / 10 + 1} · {tickets.length} shown
							</span>
						</div>
						<form
							className="filters"
							key={filter}
							onSubmit={(e) => {
								const data = form(e);
								const params = new URLSearchParams();
								for (const [key, value] of Object.entries(data))
									if (value) params.set(key, String(value));
								run(() => list(params.toString(), 0));
							}}
						>
							<input
								aria-label="Search incidents"
								placeholder="Search incidents"
								name="q"
								defaultValue={new URLSearchParams(filter).get("q") || ""}
							/>
							<select
								aria-label="Filter status"
								name="status"
								defaultValue={new URLSearchParams(filter).get("status") || ""}
							>
								<option value="">All statuses</option>
								{states.map((s) => (
									<option key={s}>{s}</option>
								))}
							</select>
							<select
								aria-label="Assignment"
								name="assignment"
								defaultValue={
									new URLSearchParams(filter).get("assignment") || ""
								}
							>
								<option value="">All assignments</option>
								<option value="mine">Assigned to me</option>
								<option value="unassigned">Unassigned</option>
							</select>
							<select
								aria-label="Filter severity"
								name="severity"
								defaultValue={new URLSearchParams(filter).get("severity") || ""}
							>
								<option value="">All severities</option>
								{[1, 2, 3, 4].map((n) => (
									<option key={n} value={n}>
										SEV {n}
									</option>
								))}
							</select>
							<select
								aria-label="Resolution SLA"
								name="service_level"
								defaultValue={
									new URLSearchParams(filter).get("service_level") || ""
								}
							>
								<option value="">All SLA states</option>
								{Object.entries(levels).map(([key, text]) => (
									<option key={key} value={key}>
										{text}
									</option>
								))}
							</select>
							<button type="submit">Filter</button>
						</form>
						{!tickets.length && !busy && (
							<p className="card">No incidents to display.</p>
						)}
						{tickets.map((t) => (
							<button
								type="button"
								className="card row item"
								key={t.id}
								onClick={() => {
									location.hash = `#incidents/${t.id}`;
								}}
							>
								<small>INC-{t.id}</small>
								<b>
									{t.title}
									{t.sla && (
										<span className="deadline" data-sla={t.sla}>
											{levels[t.sla]}
										</span>
									)}
								</b>
								<span data-level={t.severity}>SEV {t.severity}</span>
								<span className="owner">
									{people.find((u) => u.id === t.assignee)?.full_name ??
										(t.assignee ? `User ${t.assignee}` : "Unassigned")}
								</span>
								<span className="badge" data-status={t.status}>
									{t.status}
								</span>
							</button>
						))}
						<div className="row">
							<button
								type="button"
								disabled={!offset || busy}
								onClick={() => run(() => list(filter, offset - 10))}
							>
								Previous
							</button>
							<button
								type="button"
								disabled={!more || busy}
								onClick={() => run(() => list(filter, offset + 10))}
							>
								Next
							</button>
						</div>
					</>
				)}
			</main>
		</>
	);
}
createRoot(document.getElementById("root") as HTMLElement).render(<App />);
