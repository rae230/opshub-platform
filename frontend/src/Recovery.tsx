import { BackupReminder } from "./Builders";
import { useEffect, useState } from "react";
type Counts = { incidents: number; events: number };
type Archive = Counts & { id: string; captured: string };
type Status = { archives: Archive[]; reason: string | null };
type Preview = Counts & {
	action: "backup" | "restore";
	fingerprint: string;
	archive?: string;
};
type Props = { api: <T>(path: string, body?: unknown) => Promise<T> };
export function Recovery({ api }: Props) {
	const [status, show] = useState<Status>();
	const [error, fail] = useState("");
	const [busy, lock] = useState(false);
	const [plan, preview] = useState<Preview & { key: string }>();
	const path = "operations/recovery";
	useEffect(() => {
		let live = true;
		api<Status>(path)
			.then((value) => {
				if (live) show(value);
			})
			.catch((e) => {
				if (live) fail(e.message);
			});
		return () => {
			live = false;
		};
	}, [api]);
	async function inspect(id?: string) {
		lock(true);
		fail("");
		preview(undefined);
		try {
			const result = await api<Preview>(
				id ? `${path}/preview?archive=${id}` : `${path}/preview`,
			);
			preview({ ...result, key: crypto.randomUUID() });
		} catch (e) {
			fail(e instanceof Error ? e.message : "Preview failed");
		} finally {
			lock(false);
		}
	}
	async function submit() {
		if (
			!plan ||
			!window.confirm(
				`Request ${plan.action} of ${plan.incidents} incidents for independent approval?`,
			)
		)
			return;
		lock(true);
		fail("");
		try {
			await api(path, {
				key: plan.key,
				confirmed: true,
				archive: plan.archive,
				fingerprint: plan.fingerprint,
			});
			location.hash = "operations";
		} catch (e) {
			fail(e instanceof Error ? e.message : "Request failed");
		} finally {
			lock(false);
		}
	}
	return (
		<>
			<small>Application database / Recovery</small>
			<h1>Backup and recovery</h1>
			<p>
				Archive incidents and their timeline entries in a separate PostgreSQL
				database. Restores create a new isolated copy. The application database
				stays unchanged.
			</p>
			<p>
				Accounts, sessions and platform audit events are excluded. The lab
				selector does not change the source.
			</p>
			{error && <p role="alert">{error}</p>}
			{!status && !error && <progress aria-label="Checking archive store" />}
			{status?.reason && <p role="alert">{status.reason}</p>}
			<button
				type="button"
				disabled={!status || !!status.reason || busy}
				onClick={() => inspect()}
			>
				Preview backup
			</button>
			{plan && (
				<section className="card wrap-anywhere">
					<h2>Review {plan.action}</h2>
					<p>
						{plan.incidents} incidents · {plan.events} timeline entries
					</p>
					{plan.archive && <p>Source archive · {plan.archive}</p>}
					<details>
						<summary>Snapshot fingerprint</summary>
						<code>{plan.fingerprint}</code>
					</details>
					<p>
						Execution requires approval from a different administrator. A
						changed snapshot requires a fresh review.
					</p>
					<button type="button" disabled={busy} onClick={submit}>
						Request {plan.action}
					</button>
				</section>
			)}
			<h2>Latest archives</h2>
			{status && !status.reason && !status.archives.length && (
				<p>No archives yet.</p>
			)}
			{status?.archives.map((item) => (
				<article className="card wrap-anywhere" key={item.id}>
					<small>{new Date(item.captured).toLocaleString()}</small>
					<p>
						{item.incidents} incidents · {item.events} timeline entries
					</p>
					<p>
						<code>{item.id}</code>
					</p>
					<button
						type="button"
						disabled={busy}
						onClick={() => inspect(item.id)}
					>
						Preview restore
					</button>
				</article>
			))}
			<BackupReminder />
		</>
	);
}
