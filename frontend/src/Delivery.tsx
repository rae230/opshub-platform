import { useEffect, useState } from "react";
type Run = {
	id: number;
	sha: string;
	branch: string;
	state: string;
	created: string;
};
type Image = { image: string; sha: string; digest: string };
type Result = Run | Image;
const repo = "https://github.com/rae230/opshub-platform";
type Props = {
	images: boolean;
	api: <T>(path: string) => Promise<T>;
};
export function Delivery(props: Props) {
	const [attempt, retry] = useState(0);
	return (
		<Results key={attempt} {...props} refresh={() => retry(attempt + 1)} />
	);
}
function Results({ images, api, refresh }: Props & { refresh: () => void }) {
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
			<small>GitHub / rae230 / opshub-platform</small>
			<div className="row">
				<h1>{images ? "Container registry" : "CI/CD Studio"}</h1>
				<button type="button" disabled={!rows && !error} onClick={refresh}>
					Refresh
				</button>
			</div>
			<p>
				{images
					? "Manifest digests for the latest successful main push. Deployed versions may differ."
					: "Eight most recent Verify runs. Open a run to inspect its jobs on GitHub."}{" "}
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
							<a href={`${repo}/actions/runs/${row.id}`}>Verify #{row.id}</a>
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
			<section className="card">
				<button type="button" disabled>
					{images ? "Publish images" : "Run workflow"}
				</button>
				<p>
					{images
						? "Publication is restricted to the approved main push workflow. OpsHub has no package write credential."
						: "Verify accepts pushes and pull requests only. Manual dispatch is unavailable."}
				</p>
			</section>
			<details className="card">
				<summary>Technical details</summary>
				<p>
					GET /api/v1/{path} reads public GitHub Actions data.
					{images &&
						" The API uses anonymous pull access to check both manifests on GHCR."}
				</p>
			</details>
		</>
	);
}
