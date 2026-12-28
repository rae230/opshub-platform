import { RunDetails } from "./Repository";
import { useState, useEffect } from "react";

type Gate = {
	id: number;
	attempt: number;
	sha: string;
	gate: string;
	state: string;
};
type Stats = {
	endpoint?: "preferred" | "alternate" | "unknown";
	bytes: number;
	recovering: boolean;
	read_only: boolean;
	connections: number;
	deadlocks: number;
	stats_reset: string | null;
};
type Props = { api: <T>(path: string) => Promise<T>; database: boolean };
export function Assurance({ api, database }: Props) {
	const [result, setResult] = useState<Gate[] | Stats>();
	const [error, fail] = useState("");
	const [loading, setLoading] = useState(true);
	const path = database ? "database" : "delivery/checks";
	useEffect(() => {
		if (!loading) return;
		let active = true;
		api<Gate[] | Stats>(path)
			.then((data) => {
				if (active) setResult(data);
			})
			.catch((e) => {
				if (active) fail(e.message);
			})
			.finally(() => {
				if (active) setLoading(false);
			});
		return () => {
			active = false;
		};
	}, [loading, path, api]);
	return (
		<>
			<small>
				{database ? "Operations / Current database" : "GitHub / Verify / main"}
			</small>
			<div className="row">
				<h1>{database ? "Database manager" : "Security centre"}</h1>
				<button
					type="button"
					disabled={loading}
					onClick={() => {
						fail("");
						setResult(undefined);
						setLoading(true);
					}}
				>
					Refresh
				</button>
			</div>
			{loading && <progress aria-label="Loading diagnostics" />}
			{error && <p role="alert">{error}</p>}
			{result &&
				(Array.isArray(result) ? (
					<>
						<p>
							Latest completed main push · five-minute cache. Each status covers
							a workflow step. Expand the run for job and step outcomes. Raw
							scanner logs are excluded.
						</p>
						{!result.length ? (
							<p>No completed runs.</p>
						) : (
							<>
								<code>{result[0].sha.slice(0, 8)}</code>
								<RunDetails
									api={api}
									id={result[0].id}
									attempt={result[0].attempt}
								/>
								{result.map((g) => (
									<div className="card row" key={g.gate}>
										<span>{g.gate}</span>
										<b
											className={
												g.state === "success"
													? "text-emerald-300"
													: g.state === "failure"
														? "text-red-300"
														: "text-violet-300"
											}
										>
											{g.state}
										</b>
									</div>
								))}
							</>
						)}
						<details className="card">
							<summary>What do these checks cover?</summary>History scanning
							uses Gitleaks. Dependency and image checks include npm audit and
							Trivy. Infrastructure validation runs without AWS credentials. A
							skipped or unreported check supplies no assurance.
						</details>
					</>
				) : (
					<>
						<div className="stats">
							<div className="card">
								<small>Database size</small>
								<h2>{(result.bytes / 1048576).toFixed(1)} MiB</h2>
							</div>
							<div className="card">
								<small>Connections</small>
								<h2>{result.connections}</h2>
							</div>
							<div className="card">
								<small>Deadlocks</small>
								<h2>{result.deadlocks}</h2>
							</div>
						</div>
						<section className="card">
							{result.endpoint && (
								<>
									<small>Database routing</small>
									<p role="status">
										{result.endpoint === "alternate"
											? "Connected to the alternate endpoint"
											: result.endpoint === "preferred"
												? "Connected to the preferred endpoint"
												: "Endpoint unavailable"}
									</p>
									<p>
										This reports the current connection. Check replication
										health separately before maintenance.
									</p>
								</>
							)}
							<h2>{result.recovering ? "In recovery" : "Outside recovery"}</h2>
							<p>
								{result.read_only
									? "Read-only transaction"
									: "Read-write transaction"}
							</p>
							<p>
								Statistics reset ·{" "}
								{result.stats_reset
									? new Date(result.stats_reset).toLocaleString()
									: "Unknown"}
							</p>
						</section>
						<details className="card">
							<summary>Technical details</summary>GET /api/v1/database reads
							PostgreSQL statistics for the application database. Backup and
							restore require separate recovery credentials and an approval
							workflow. Open Backup and recovery to check availability.
						</details>
					</>
				))}
		</>
	);
}
