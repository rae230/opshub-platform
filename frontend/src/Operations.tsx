import { ReviewAction } from "./Repository";
import { useEffect, useState } from "react";

type Step = { at: string; state: string; message: string; actor: number };
type Job = {
	id: string;
	target: string;
	state: string;
	requester: number;
	reviewer: number | null;
	payload: Record<string, unknown>;
	history: Step[];
};
type Props = {
	api: <T>(path: string, body?: unknown) => Promise<T>;
	admin: boolean;
	user: number;
};

export function Operations({ api, admin, user }: Props) {
	const [jobs, show] = useState<Job[]>();
	const [error, fail] = useState("");
	const [busy, lock] = useState(false);
	const [cursor, page] = useState({ offset: 0 });
	const offset = cursor.offset;

	useEffect(() => {
		let alive = true;
		let timer: number;
		let stream: EventSource | undefined;
		function resume() {
			stream?.close();
			if (alive) timer = window.setTimeout(poll, 1500);
		}
		async function poll() {
			try {
				const rows = await api<Job[]>(`operations?offset=${cursor.offset}`);
				if (alive) {
					show(rows);
					if (
						rows.some((row) => ["running", "queued"].includes(row.state)) &&
						typeof EventSource !== "undefined"
					) {
						stream = new EventSource(
							`/api/v1/operations/stream?offset=${cursor.offset}`,
						);
						stream.onmessage = (event) => {
							if (alive) show(JSON.parse(event.data));
						};
						stream.addEventListener("finished", resume);
						stream.onerror = resume;
					} else {
						timer = window.setTimeout(poll, 6000);
					}
				}
			} catch (e) {
				if (alive) fail(e instanceof Error ? e.message : "History unavailable");
			}
		}
		poll();
		return () => {
			alive = false;
			stream?.close();
			clearTimeout(timer);
		};
	}, [cursor, api]);
	async function act(job: Job, action: string) {
		if (
			!window.confirm(
				`${action} ${job.target} requested by user ${job.requester}?`,
			)
		)
			return;
		lock(true);
		fail("");
		try {
			await api(`operations/${job.id}/decision`, { action, confirmed: true });
			page({ offset });
		} catch (e) {
			fail(e instanceof Error ? e.message : "Decision failed");
		} finally {
			lock(false);
		}
	}
	return (
		<>
			<small>Governance / {admin ? "Team" : "My requests"}</small>
			<div className="row">
				<h1>Operations</h1>
				<button
					type="button"
					onClick={() => {
						fail("");
						page({ offset });
					}}
				>
					Refresh
				</button>
			</div>
			<p>
				Release, configuration and recovery requests need independent
				administrator approval. Status updates automatically.
			</p>
			{error && <p role="alert">{error}</p>}
			{!jobs && !error && <progress aria-label="Loading requests" />}
			{jobs?.length === 0 && (
				<p className="card">
					No requests on this page. Validate Helm values to request a review.
				</p>
			)}
			{jobs?.map((job) => (
				<article key={job.id} className="card wrap-anywhere">
					<div className="row">
						<h2>{job.target}</h2>
						<strong role="status">{job.state}</strong>
					</div>
					<p>
						Requested by user {job.requester}
						{job.reviewer && ` · Reviewed by user ${job.reviewer}`}
					</p>
					<code>{job.id}</code>
					{job.target === "github/review" &&
					typeof job.payload.diff === "string" ? (
						<>
							<p>
								Open a branch against main at{" "}
								<code>{String(job.payload.base)}</code>
							</p>
							<pre>{job.payload.diff}</pre>
						</>
					) : (
						<pre>{JSON.stringify(job.payload, null, 2)}</pre>
					)}
					<ol>
						{job.history.map((step) => (
							<li key={step.at}>
								<time dateTime={step.at}>
									{new Date(step.at).toLocaleString()}
								</time>{" "}
								· {step.message}
							</li>
						))}
					</ol>
					<div className="row">
						{job.state === "pending" && admin && job.requester !== user && (
							<>
								<button
									type="button"
									disabled={busy}
									onClick={() => act(job, "approve")}
								>
									Approve
								</button>
								<button
									type="button"
									disabled={busy}
									onClick={() => act(job, "reject")}
								>
									Reject
								</button>
							</>
						)}
						{(["pending", "queued", "scheduled"].includes(job.state) ||
							(job.target === "checks/local" && job.state === "running")) && (
							<button
								type="button"
								className="quiet"
								disabled={busy}
								onClick={() => act(job, "cancel")}
							>
								Cancel request
							</button>
						)}
						{job.state === "succeeded" && job.target.startsWith("helm/") && (
							<>
								<a
									href={`/api/v1/operations/${job.id}/artifact`}
									download={`approved-${job.id}.json`}
								>
									Download approved values
								</a>
								<button
									type="button"
									className="quiet"
									onClick={async () => {
										try {
											const response = await fetch(
												`/api/v1/operations/${job.id}/patch`,
											);
											if (!response.ok) {
												window.alert(
													(await response.json()).detail || "Patch unavailable",
												);
												return;
											}
											const link = document.createElement("a");
											link.href = URL.createObjectURL(await response.blob());
											link.download = `approved-${job.id}.patch`;
											link.click();
											setTimeout(() => URL.revokeObjectURL(link.href), 10000);
										} catch {
											window.alert("Patch unavailable");
										}
									}}
								>
									Download Git patch
								</button>
							</>
						)}
					</div>
					{job.state === "succeeded" &&
						(job.target.startsWith("helm/") ||
							job.target.startsWith("monitor/")) && (
							<ReviewAction
								api={api}
								id={job.id}
								done={() => page({ offset: 0 })}
							/>
						)}
					{job.target === "github/review" && (
						<a href="#repository">Track repository reviews</a>
					)}
					{job.target === "github/verify" && (
						<a href="#runs">Inspect verification results</a>
					)}
				</article>
			))}
			<div className="row">
				<button
					type="button"
					disabled={!offset}
					onClick={() => {
						show(undefined);
						page({ offset: offset - 25 });
					}}
				>
					Previous
				</button>
				<button
					type="button"
					disabled={jobs?.length !== 25}
					onClick={() => {
						show(undefined);
						page({ offset: offset + 25 });
					}}
				>
					Next
				</button>
			</div>
		</>
	);
}
