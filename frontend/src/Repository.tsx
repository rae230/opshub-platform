import { useState, useEffect } from "react";
type Api = <T>(path: string, body?: unknown) => Promise<T>;
type Step = { name: string; state: string };
type Job = Step & { steps: Step[] };
type Review = {
	number: number;
	title: string;
	branch: string;
	base: string;
	sha: string;
	state: string;
	updated: string;
};
type Release = { tag: string; name: string; date: string; preview: boolean };

export function RunDetails({
	api,
	id,
	attempt,
}: {
	api: Api;
	id: number;
	attempt: number;
}) {
	const [rows, show] = useState<Job[]>();
	const [error, fail] = useState("");
	const [busy, lock] = useState(false);
	return (
		<details
			className="run-details"
			onToggle={async (e) => {
				if (!e.currentTarget.open || rows || busy) return;
				lock(true);
				fail("");
				try {
					show(await api<Job[]>(`delivery/runs/${id}/${attempt}`));
				} catch (e) {
					fail(e instanceof Error ? e.message : "Jobs unavailable");
				} finally {
					lock(false);
				}
			}}
		>
			<summary>
				Verify #{id} · Attempt {attempt}
			</summary>
			{busy && <progress aria-label="Loading jobs" />}
			{error && <p role="alert">{error}</p>}
			{rows?.length === 0 && <p>No jobs reported yet.</p>}
			{rows?.map((job) => (
				<section className="card" key={job.name}>
					<h3>
						{job.name} · {job.state}
					</h3>
					{job.steps.map((step) => (
						<div className="row" key={step.name}>
							<span>{step.name}</span>
							<strong>{step.state}</strong>
						</div>
					))}
				</section>
			))}
		</details>
	);
}

export function Repository({
	api,
	repository,
}: {
	api: Api;
	repository?: string | null;
}) {
	const [view, select] = useState({ tab: "reviews" });
	const { tab } = view;
	const [rows, show] = useState<(Review | Release)[]>();
	const [error, fail] = useState("");
	const [search, filter] = useState("");
	useEffect(() => {
		let active = true;
		show(undefined);
		fail("");
		api<(Review | Release)[]>(`delivery/${view.tab}`)
			.then((data) => {
				if (active) show(data);
			})
			.catch((e) => {
				if (active) fail(e.message);
			});
		return () => {
			active = false;
		};
	}, [api, view]);
	const visible = rows?.filter((row) =>
		Object.values(row)
			.join(" ")
			.toLowerCase()
			.includes(search.trim().toLowerCase()),
	);
	return (
		<>
			<small>Delivery / {repository}</small>
			<div className="row">
				<h1>Repository</h1>
				<button
					type="button"
					disabled={!rows && !error}
					onClick={() => select({ tab })}
				>
					Refresh
				</button>
			</div>
			<p>
				Review published changes and match their revisions to verification
				results. Snapshots are cached for five minutes.
			</p>
			<div className="row">
				{["reviews", "releases"].map((t) => (
					<button
						key={t}
						type="button"
						aria-pressed={tab === t}
						className={tab === t ? "" : "quiet"}
						onClick={() => {
							select({ tab: t });
							filter("");
						}}
					>
						{t === "reviews" ? "Recent reviews" : "Releases"}
					</button>
				))}
				<label>
					Filter {tab}
					<input
						type="search"
						value={search}
						onChange={(e) => filter(e.target.value)}
					/>
				</label>
			</div>
			{error ? (
				<p role="alert">{error}</p>
			) : !visible ? (
				<progress aria-label="Loading repository" />
			) : !visible.length ? (
				<p>No matching {tab}.</p>
			) : (
				visible.map((row) =>
					"number" in row ? (
						<article className="card wrap-anywhere" key={row.number}>
							<div className="row">
								<strong>
									#{row.number} · {row.state}
								</strong>
								<time>{new Date(row.updated).toLocaleString()}</time>
							</div>
							<h2>{row.title}</h2>
							<p>
								{row.branch} → {row.base}
							</p>
							<code>{row.sha}</code>
						</article>
					) : (
						<article className="card" key={row.tag}>
							<small>
								{row.preview ? "Preview" : "Published"} ·{" "}
								{new Date(row.date).toLocaleDateString()}
							</small>
							<h2>{row.name}</h2>
							<code>{row.tag}</code>
						</article>
					),
				)
			)}
		</>
	);
}

type Plan = { branch: string; base: string; diff: string };
export function ReviewAction({
	api,
	id,
	done,
}: {
	api: Api;
	id: string;
	done: () => void;
}) {
	const [plan, show] = useState<Plan>();
	const [busy, lock] = useState(false);
	const [error, fail] = useState("");
	const [key] = useState(() => crypto.randomUUID());
	const path = `operations/${id}/review`;
	async function request() {
		if (
			plan &&
			!window.confirm(
				"Request independent approval to open this change against main? No merge will be performed.",
			)
		)
			return;
		lock(true);
		fail("");
		try {
			if (!plan) show(await api<Plan>(path));
			else {
				await api(path, { base: plan.base, key, confirmed: true });
				show(undefined);
				done();
			}
		} catch (e) {
			fail(e instanceof Error ? e.message : "Unable to request review");
			show(undefined);
		} finally {
			lock(false);
		}
	}
	return (
		<section className="card wrap-anywhere">
			<h3>Repository review</h3>
			{plan && (
				<>
					<p>
						{plan.branch} → main · {plan.base}
					</p>
					<pre>{plan.diff}</pre>
				</>
			)}
			{error && <p role="alert">{error}</p>}
			<button type="button" disabled={busy} onClick={request}>
				{plan ? "Request approval to open review" : "Preview repository change"}
			</button>
			{plan && (
				<button
					type="button"
					disabled={busy}
					className="quiet"
					onClick={() => show(undefined)}
				>
					Discard preview
				</button>
			)}
		</section>
	);
}
