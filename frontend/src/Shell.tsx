import type { Workspace } from "./Setup";
import { useEffect, useCallback, useState, useRef } from "react";
import {
	Activity,
	LayoutDashboard,
	Rocket,
	Archive,
	ListChecks,
	SlidersHorizontal,
	Cloud,
	ShieldCheck,
	Database,
	Server,
	GitBranch,
	ScrollText,
	Workflow,
	Package,
	BookOpen,
	ClipboardList,
	Users,
	Layers,
	Search,
	PanelLeft,
	LogOut,
	Bell,
	CircleAlert,
	UserCircle,
} from "lucide-react";

export function Shell({
	workspace,
	name,
	role,
	signOut,
	overdue,
	active,
	environment,
	choose,
}: {
	workspace?: Workspace;
	name: string;
	role: string;
	signOut: () => void;
	overdue?: number;
	active: string;
	environment: string;
	choose: (value: string) => void;
}) {
	const [compact, toggle] = useState(false);
	const [query, search] = useState("");
	const palette = useRef<HTMLDialogElement>(null);
	const commands = [
		{ id: "overview", label: "Overview", icon: LayoutDashboard },
		{ id: "incidents", label: "Incidents", icon: CircleAlert },
		{ id: "services", label: "Service catalogue", icon: Activity },
		...(workspace?.repository
			? [
					{ id: "repository", label: "Repository", icon: GitBranch },
					{ id: "runs", label: "CI/CD Studio", icon: Workflow },
					...(workspace.lab
						? [{ id: "images", label: "Container registry", icon: Package }]
						: []),
					{ id: "checks", label: "Security centre", icon: ShieldCheck },
				]
			: []),
		...(role === "viewer"
			? []
			: [
					{ id: "cluster", label: "Kubernetes & SRE", icon: Server },
					{ id: "monitor", label: "Monitoring setup", icon: Activity },
					{ id: "helm", label: "Helm values", icon: SlidersHorizontal },
					{ id: "operations", label: "Operations", icon: ListChecks },
					{ id: "release", label: "Deployment centre", icon: Rocket },
					{ id: "recovery", label: "Backup and recovery", icon: Archive },
					{ id: "gitops", label: "GitOps centre", icon: GitBranch },
					{ id: "logs", label: "Log explorer", icon: ScrollText },
				]),
		...(role === "admin"
			? [
					{ id: "setup", label: "Integration setup", icon: SlidersHorizontal },
					{ id: "people", label: "People", icon: Users },
					{ id: "database", label: "Database manager", icon: Database },
					{ id: "terraform", label: "Infrastructure studio", icon: Cloud },
					{ id: "audit", label: "Audit history", icon: ClipboardList },
				]
			: []),
		{ id: "help", label: "Workspace help", icon: BookOpen },
	];
	const open = useCallback(() => {
		search("");
		palette.current?.showModal();
	}, []);
	useEffect(() => {
		function shortcut(e: KeyboardEvent) {
			if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
				e.preventDefault();
				open();
			}
		}
		window.addEventListener("keydown", shortcut);
		return () => window.removeEventListener("keydown", shortcut);
	}, [open]);
	const results = [
		...commands,
		...(role === "viewer"
			? []
			: [{ id: "new", label: "New incident", icon: CircleAlert }]),
	].filter((c) => c.label.toLowerCase().includes(query.trim().toLowerCase()));
	function go(id: string) {
		palette.current?.close();
		location.hash = id;
	}
	return (
		<>
			<header data-compact={compact}>
				<strong>
					<Layers />{" "}
					<span className="wrap-anywhere">
						{workspace?.company || "OpsHub"}
					</span>
				</strong>
				<nav aria-label="Workspace">
					<button
						type="button"
						aria-label="Toggle sidebar"
						className="collapseMenu"
						onClick={() => toggle(!compact)}
					>
						<PanelLeft />
						<span>Collapse</span>
					</button>
					{commands.map(({ id, label, icon: Icon }) => (
						<button
							type="button"
							key={id}
							aria-current={active === id ? "page" : undefined}
							aria-label={label}
							title={label}
							onClick={() => go(id)}
						>
							<Icon />
							<span>{label}</span>
						</button>
					))}
				</nav>
			</header>
			<div className="toolbar flex flex-wrap items-center gap-3">
				<button type="button" onClick={open}>
					<Search /> Search <kbd>Ctrl K</kbd>
				</button>
				{role !== "viewer" && (
					<select
						aria-label="Lab environment"
						className="environment"
						value={environment}
						onChange={(e) => choose(e.target.value)}
					>
						<option value="development">Lab · Development</option>
						<option value="staging">Lab · Staging</option>
					</select>
				)}
				<span className="grow" />
				{workspace?.team && (
					<details>
						<summary>Team · {workspace.team}</summary>
						<div className="popup">
							<b>Team workspaces</b>
							<p>
								Each team has separate access. Save your work before switching.
							</p>
							{Object.entries(workspace.directory ?? {}).map(([team, url]) => (
								<p key={team}>
									<a href={url} rel="noreferrer">
										Open {team}
									</a>
								</p>
							))}
						</div>
					</details>
				)}
				<details>
					<summary>
						<Bell /> Alerts
					</summary>
					<div className="popup">
						{overdue === undefined
							? "Deadline data unavailable"
							: overdue === 0
								? "No overdue incidents"
								: `${overdue} overdue incidents`}
						<p>Last incident refresh</p>
					</div>
				</details>
				<details>
					<summary>
						<UserCircle /> Profile
					</summary>
					<div className="popup">
						{name} · {role}
						<p>{location.host}</p>
					</div>
				</details>
				<button type="button" onClick={signOut}>
					<LogOut /> Sign out
				</button>
			</div>
			<dialog ref={palette} aria-label="Command palette">
				<form
					onSubmit={(e) => {
						e.preventDefault();
						if (results[0]) go(results[0].id);
					}}
				>
					<input
						aria-label="Find a command"
						value={query}
						onChange={(e) => search(e.target.value)}
						placeholder="Find a command"
					/>
					{results.map(({ id, label }) => (
						<button type="button" key={id} onClick={() => go(id)}>
							{label}
						</button>
					))}
					{!results.length && <p>No matching commands</p>}
					<button
						type="button"
						className="quiet"
						onClick={() => palette.current?.close()}
					>
						Close
					</button>
				</form>
			</dialog>
		</>
	);
}
