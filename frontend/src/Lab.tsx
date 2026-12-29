import { useState, useEffect } from "react";
type Cluster = {
	replicas: Record<
		string,
		{ available: number | null; desired: number | null }
	>;
	up: number | null;
	rate: number | null;
	ratio: number | null;
	burn_alert: boolean;
};
type GitOps = { sync: string; health: string };
type Entry = { id: string; time: number; route: string; status: number };
type Props = {
	investigation?: boolean;
	environment: string;
	source: string;
	api: <T>(path: string) => Promise<T>;
};
export function Lab(props: Props) {
	const [generation, refresh] = useState(0);
	return (
		<>
			<div className="row">
				<small>Local lab / {props.environment}</small>
				<button type="button" onClick={() => refresh(generation + 1)}>
					Refresh
				</button>
			</div>
			<Snapshot key={generation} {...props} />
		</>
	);
}
function Snapshot({ investigation, environment, source, api }: Props) {
	const [data, show] = useState<Cluster | GitOps | Entry[] | null>();
	const [error, fail] = useState("");
	const [query, search] = useState("");
	const path = `lab/${environment}/${source}`;
	useEffect(() => {
		let active = true;
		api<Cluster | GitOps | Entry[] | null>(path)
			.then((rows) => {
				if (active) show(rows);
			})
			.catch((e) => {
				if (active) fail(e.message);
			});
		return () => {
			active = false;
		};
	}, [api, path]);
	if (error) return <p role="alert">{error}</p>;
	if (data === undefined) return <progress aria-label="Reading lab" />;
	if (data === null) return <p>No application metrics found.</p>;
	if (Array.isArray(data)) {
		const results = data.filter((r) =>
			[r.route, r.id, String(r.status)].some((field) =>
				field.includes(query.trim()),
			),
		);
		return (
			<>
				<h1>Log explorer</h1>
				<label>
					Filter by route, request ID or status
					<input
						type="search"
						value={query}
						onChange={(e) => search(e.target.value)}
					/>
				</label>
				<p>
					{results.length} matches among {data.length} recent API events · Loki
				</p>
				{results.map((row) => (
					<article key={row.id} className="card wrap-anywhere">
						<small>{new Date(row.time).toLocaleString()}</small>
						<h2>
							{row.status} · {row.route}
						</h2>
						<code>{row.id}</code>
					</article>
				))}
			</>
		);
	}
	if ("sync" in data)
		return (
			<>
				<h1>GitOps centre</h1>
				<section className="card">
					<small>Argo CD · Application controller</small>
					<h2>
						{data.sync} · {data.health}
					</h2>
				</section>
				{!investigation && (
					<>
						<button type="button" disabled>
							Synchronise
						</button>
						<p>
							Direct sync needs controller permissions.{" "}
							<a href="#helm">Prepare a change</a> or{" "}
							<a href="#repository">check review status</a>.
						</p>
					</>
				)}
			</>
		);
	return (
		<>
			<h1>Kubernetes & SRE</h1>
			<div className="stats">
				{Object.entries(data.replicas).map(([name, r]) => (
					<section key={name} className="card">
						<small>{name} · Available / desired</small>
						<h2>
							{r.available ?? "—"} / {r.desired ?? "—"}
						</h2>
					</section>
				))}
			</div>
			<section className="card">
				<small>Prometheus · API targets</small>
				<h2>
					{data.up === null
						? "No samples"
						: data.up === 1
							? "All targets up"
							: "Target down"}
				</h2>
				<p>
					Five-minute request rate ·{" "}
					{data.rate === null ? "No samples" : `${data.rate.toFixed(3)} / sec`}
				</p>
				<p>
					Failure ratio ·{" "}
					{data.ratio === null
						? "No measured traffic"
						: `${(data.ratio * 100).toFixed(2)}%`}
				</p>
				<p>
					Budget burn ·{" "}
					{data.ratio === null
						? "Unavailable"
						: `${(data.ratio / 0.001).toFixed(2)}×`}
				</p>
				<p>
					{data.burn_alert
						? "Budget alert firing"
						: "No firing budget alert observed"}
				</p>
			</section>
			{!investigation && (
				<p>
					<a href="#helm">Request autoscaling changes</a> for this environment.
					Use <a href="#release">Deployment centre</a> for scale, restart and
					rollback in the isolated rehearsal.
				</p>
			)}
		</>
	);
}
