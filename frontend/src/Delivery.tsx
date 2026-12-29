import { RunDetails } from "./Repository";
import { useEffect, useState } from "react";
type Run = {
	id: number;
	attempt: number;
	sha: string;
	branch: string;
	state: string;
	created: string;
};
type Image = { image: string; sha: string; digest: string };
type Result = Run | Image;

type Props = {
	investigation?: boolean;
	repository?: string | null;
	images: boolean;
	api: <T>(path: string, body?: unknown) => Promise<T>;
	canRun: boolean;
};
export function Delivery(props: Props) {
	const [attempt, retry] = useState(0);
	return (
		<Results key={attempt} {...props} refresh={() => retry(attempt + 1)} />
	);
}
function Results({
	investigation,
	repository,
	images,
	api,
	canRun,
	refresh,
}: Props & { refresh: () => void }) {
	const [rows, setRows] = useState<Result[]>();
	const [error, fail] = useState("");

	const path = images ? "delivery/images" : "delivery/runs";
	useEffect(() => {
		let active = true;
		setRows(undefined);
		fail("");
		api<Result[]>(path)
			.then((data) => {
				if (active) setRows(data);
			})
			.catch((e) => {
				if (active) fail(e.message);
			});
		return () => {
			active = false;
		};
	}, [path, api]);
	return (
		<>
			<small>GitHub / {repository}</small>
			<div className="row">
				<h1>{images ? "Container registry" : "CI/CD Studio"}</h1>
				<button type="button" disabled={!rows && !error} onClick={refresh}>
					Refresh
				</button>
			</div>
			{!images && canRun && <LocalChecks api={api} />}
			<p>
				{images
					? "Manifest digests for the latest successful main push. Deployed versions may differ."
					: "Eight most recent Verify runs. Expand a run for job and step results."}{" "}
				Results are cached for five minutes per API worker.
			</p>
			{error ? (
				<p role="alert">{error}</p>
			) : !rows ? (
				<progress aria-label="Checking provider" />
			) : !rows.length ? (
				<p>No matching runs.</p>
			) : (
				rows.map((row) =>
					"digest" in row ? (
						<article className="card wrap-anywhere" key={row.image}>
							<small>Manifest found</small>
							<h2>{row.image}</h2>
							<code>{row.digest}</code>
							<p>Tag · {row.sha}</p>
						</article>
					) : (
						<article className="card row wrap-anywhere" key={row.id}>
							<RunDetails api={api} id={row.id} attempt={row.attempt} />
							<b
								className={
									row.state === "success"
										? "text-emerald-300"
										: row.state === "failure"
											? "text-red-300"
											: "text-violet-300"
								}
							>
								{row.state}
							</b>
							<span>{row.branch}</span>
							<code>{row.sha.slice(0, 8)}</code>
							<time dateTime={row.created}>
								{new Date(row.created).toLocaleString()}
							</time>
						</article>
					),
				)
			)}
			{investigation ? null : images ? (
				<section className="card">
					<button type="button" disabled>
						Publish images
					</button>
					<p>Publication is restricted to the approved main push workflow.</p>
				</section>
			) : canRun ? (
				<Dispatch api={api} />
			) : (
				<p>Only operators and administrators can request verification.</p>
			)}
			<details className="card">
				<summary>Technical details</summary>
				<p>
					GET /api/v1/{path} reads authorized GitHub Actions data.
					{images &&
						" The API uses anonymous pull access to check both manifests on GHCR."}
				</p>
			</details>
		</>
	);
}

function LocalChecks({ api }: Pick<Props, "api">) {
	const [template, select] = useState("all");
	const [preview, show] = useState<{
		templates: Record<string, string[]>;
		reason: string | null;
	}>();
	const [error, fail] = useState("");
	const [busy, setBusy] = useState(false);
	const [key] = useState(() => crypto.randomUUID());
	useEffect(() => {
		let active = true;
		api<{ templates: Record<string, string[]>; reason: string | null }>(
			"operations/checks",
		)
			.then((data) => {
				if (active) show(data);
			})
			.catch((e) => {
				if (active) fail(e.message);
			});
		return () => {
			active = false;
		};
	}, [api]);
	return (
		<section className="card">
			<small>Local source checkout</small>
			<h2>Verification pipeline</h2>
			<label>
				Pipeline template
				<select
					value={template}
					disabled={busy}
					onChange={(e) => select(e.target.value)}
				>
					<option value="all">Full verification</option>
					<option value="security">API security</option>
					<option value="chart">Chart validation</option>
				</select>
			</label>
			<p>{preview?.templates[template].join(" · ")}</p>
			{preview?.reason && <p>{preview.reason}</p>}
			{error && <p role="alert">{error}</p>}
			<button
				type="button"
				disabled={!preview || !!preview.reason || busy}
				onClick={async () => {
					if (
						!window.confirm(
							"Run these checks on the local checkout? No images will be published.",
						)
					)
						return;
					setBusy(true);
					try {
						await api("operations/checks", { key, confirmed: true, template });
						location.hash = "operations";
					} catch (e) {
						fail(e instanceof Error ? e.message : "Request failed");
					} finally {
						setBusy(false);
					}
				}}
			>
				Run local checks
			</button>
		</section>
	);
}
function Dispatch({ api }: Pick<Props, "api">) {
	const [preview, show] = useState<{
		sha?: string;
		reason: string | null;
	}>();
	const [error, fail] = useState("");
	const [busy, setBusy] = useState(false);
	const [key] = useState(() => crypto.randomUUID());
	useEffect(() => {
		let active = true;
		api<{ sha?: string; reason: string | null }>("operations/dispatch")
			.then((data) => {
				if (active) show(data);
			})
			.catch((e) => {
				if (active) fail(e.message);
			});
		return () => {
			active = false;
		};
	}, [api]);
	return (
		<section className="card">
			<small>GitHub · main</small>
			<h2>Request Verify</h2>
			<p>
				Independent approval required. This workflow does not publish images.
			</p>
			{preview?.sha && <code>{preview.sha}</code>}
			{preview?.reason && <p>{preview.reason}</p>}
			{error && <p role="alert">{error}</p>}
			<button
				type="button"
				disabled={!preview?.sha || !!preview.reason || busy}
				onClick={async () => {
					if (
						!window.confirm(
							"Request approval to run Verify on this main revision?",
						)
					)
						return;
					setBusy(true);
					try {
						await api("operations/dispatch", {
							key,
							confirmed: true,
							sha: preview?.sha,
						});
						location.hash = "operations";
					} catch (e) {
						fail(e instanceof Error ? e.message : "Request failed");
					} finally {
						setBusy(false);
					}
				}}
			>
				Dispatch on GitHub
			</button>
		</section>
	);
}
