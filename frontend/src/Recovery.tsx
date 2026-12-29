import { useEffect, useState } from "react";
import { BackupReminder } from "./Builders";

type Counts = { incidents: number; events: number };
type Archive = Counts & { id: string; captured: string; restores: number };
export type RecoveryStatus = {
	share?: string | null;
	schedule?: {
		state: string;
		completed: number;
		total: number;
		next: string | null;
	} | null;
	archives: Archive[];
	reason: string | null;
};
type Preview = Counts & {
	action: "backup" | "restore";
	fingerprint: string;
	archive?: string;
};
type Props = { api: <T>(path: string, body?: unknown) => Promise<T> };
export function Recovery({ api }: Props) {
	const [status, show] = useState<RecoveryStatus>();
	const [error, fail] = useState("");
	const [busy, lock] = useState(false);
	const [plan, preview] = useState<Preview & { key: string }>();
	const path = "operations/recovery";
	useEffect(() => {
		let live = true;
		api<RecoveryStatus>(path)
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
				Incident archives exclude accounts, sessions and platform audit events.
				The lab selector does not change the source.
			</p>
			{error && <p role="alert">{error}</p>}
			{!status && !error && <progress aria-label="Checking archive store" />}
			{status &&
				(status.share ? (
					<ShareTransfer api={api} team={status.share} />
				) : (
					<details className="card">
						<summary>Encrypted database transfers · Disabled</summary>
						<p>
							A deployment administrator can connect a private NFS or SMB share.
							This is optional and separate from incident backups.
						</p>
					</details>
				))}
			{status?.reason && <p role="alert">{status.reason}</p>}
			<section className="card">
				<h2>Automatic backups</h2>
				{status && !status.schedule && <p>No approved schedule on record.</p>}
				{status?.schedule && (
					<>
						<p>
							Schedule · {status.schedule.state} · {status.schedule.completed}{" "}
							of {status.schedule.total} verified
						</p>
						{status.schedule.next ? (
							<p>
								Next backup window ·{" "}
								{new Date(status.schedule.next).toUTCString()}
							</p>
						) : (
							<p>
								No further backups scheduled. Review Operations before
								requesting a new schedule.
							</p>
						)}
					</>
				)}
				<button
					type="button"
					className="quiet"
					disabled={busy || (!status && !error)}
					onClick={async () => {
						lock(true);
						preview(undefined);
						fail("");
						try {
							show(await api<RecoveryStatus>(path));
						} catch (e) {
							show(undefined);
							fail(
								e instanceof Error ? e.message : "Could not refresh recovery",
							);
						} finally {
							lock(false);
						}
					}}
				>
					Refresh recovery status
				</button>
			</section>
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
					<p>Isolated restores · {item.restores}</p>
					<button
						type="button"
						disabled={busy}
						onClick={() => inspect(item.id)}
					>
						Preview restore
					</button>
				</article>
			))}
			{status && !status.reason && status.schedule?.state !== "scheduled" && (
				<Schedule api={api} />
			)}
			<BackupReminder />
		</>
	);
}

function Schedule({ api }: Props) {
	const [hour, pick] = useState((new Date().getUTCHours() + 2) % 24);
	const [frequency, select] = useState("daily");
	const [error, fail] = useState("");
	const [busy, lock] = useState(false);
	const [key, renew] = useState(() => crypto.randomUUID());
	const first = new Date();
	first.setUTCHours(hour, 0, 0, 0);
	if (first.getTime() <= Date.now()) first.setUTCDate(first.getUTCDate() + 1);
	const dates = Array.from({ length: 4 }, (_, i) =>
		new Date(
			first.getTime() + 86400000 * i * (frequency === "daily" ? 1 : 7),
		).toUTCString(),
	);
	return (
		<section className="card">
			<h2>Automatic incident backups</h2>
			<p>
				A different administrator must approve these four runs before the first
				start. Each run captures the incidents and timeline entries present at
				that time. Archives are retained. Cancel future runs in Operations.
			</p>
			<div className="row">
				<label>
					Backup frequency
					<select
						disabled={busy}
						value={frequency}
						onChange={(e) => {
							select(e.target.value);
							renew(crypto.randomUUID());
						}}
					>
						<option value="daily">Daily</option>
						<option value="weekly">Weekly</option>
					</select>
				</label>
				<label>
					Start hour (UTC)
					<select
						disabled={busy}
						value={hour}
						onChange={(e) => {
							pick(Number(e.target.value));
							renew(crypto.randomUUID());
						}}
					>
						{Array.from({ length: 24 }, (_, i) => i).map((i) => (
							<option key={i} value={i}>
								{String(i).padStart(2, "0")}:00
							</option>
						))}
					</select>
				</label>
			</div>
			<ol>
				{dates.map((d) => (
					<li key={d}>{d}</li>
				))}
			</ol>
			<p>
				The API worker must be online during the selected hour. Missing a window
				stops the schedule.
			</p>
			{error && <p role="alert">{error}</p>}
			<button
				type="button"
				disabled={busy}
				onClick={async () => {
					if (
						!window.confirm(
							"Request approval for four automatic backups of current and future incident data?",
						)
					)
						return;
					lock(true);
					fail("");
					try {
						await api("operations/schedule", {
							first: first.toISOString(),
							key,
							confirmed: true,
							hour,
							frequency,
						});
						location.hash = "operations";
					} catch (e) {
						fail(e instanceof Error ? e.message : "Could not schedule backups");
					} finally {
						lock(false);
					}
				}}
			>
				Request backup schedule
			</button>
		</section>
	);
}

type Transfer = {
	action: "send" | "fetch";
	team: string;
	receipt?: string;
	bytes?: number;
	sha256?: string;
	destination: string;
};
function ShareTransfer({ api, team }: Props & { team: string }) {
	const [receipt, setReceipt] = useState("");
	const [plan, review] = useState<{ plan: Transfer; key: string }>();
	const [error, fail] = useState("");
	const [busy, lock] = useState(false);
	async function inspect(action: Transfer["action"]) {
		lock(true);
		fail("");
		review(undefined);
		try {
			const result = await api<Transfer>("operations/share/preview", {
				action,
				receipt: action === "fetch" ? receipt.trim() : undefined,
			});
			review({ plan: result, key: crypto.randomUUID() });
		} catch (e) {
			fail(e instanceof Error ? e.message : "Preview unavailable");
		} finally {
			lock(false);
		}
	}
	async function submit() {
		if (
			!plan ||
			!window.confirm(
				`Request independent approval to ${plan.plan.action} the database dump for ${team}?`,
			)
		)
			return;
		lock(true);
		fail("");
		try {
			await api("operations/share", {
				...plan,
				action: plan.plan.action,
				receipt: plan.plan.receipt,
				confirmed: true,
			});
			location.hash = "operations";
		} catch (e) {
			fail(e instanceof Error ? e.message : "Request failed");
		} finally {
			lock(false);
		}
	}
	return (
		<section className="card wrap-anywhere">
			<small>Network share · {team}</small>
			<h2>Encrypted database transfers</h2>
			<p>
				The staged PostgreSQL dump can include accounts and audit history. A
				second administrator must approve each transfer in Operations.
			</p>
			<button type="button" disabled={busy} onClick={() => inspect("send")}>
				Preview encrypted upload
			</button>
			<p>
				Retrieve a copy to the API host for inspection. The live database stays
				unchanged.
			</p>
			<label>
				Transfer receipt
				<input
					value={receipt}
					disabled={busy}
					maxLength={97}
					onChange={(e) => {
						setReceipt(e.target.value);
						review(undefined);
					}}
				/>
			</label>
			<button
				type="button"
				disabled={busy || !receipt.trim()}
				onClick={() => inspect("fetch")}
			>
				Preview retrieval
			</button>
			{error && <p role="alert">{error}</p>}
			{plan && (
				<>
					<h3>
						{plan.plan.action === "send"
							? "Upload staged dump"
							: "Retrieve verified copy"}
					</h3>
					{plan.plan.sha256 && (
						<p>
							{plan.plan.bytes} bytes · SHA-256 <code>{plan.plan.sha256}</code>
						</p>
					)}
					{plan.plan.receipt && (
						<p>
							Receipt · <code>{plan.plan.receipt}</code>
						</p>
					)}
					<p>
						Share identifier · <code>{plan.plan.destination}</code>
					</p>
					<button type="button" disabled={busy} onClick={submit}>
						Request transfer
					</button>
				</>
			)}
		</section>
	);
}
