import { useEffect, useState } from "react";

type Workload = {
	uid: string;
	generation: number;
	replicas: number;
	image: string;
	ready: boolean;
	current: string;
	previous: string;
};
type Change = { action: string; replicas?: number };
type Plan = {
	before: Workload;
	after: { replicas: number; image: string };
	action: string;
};
type Props = { api: <T>(path: string, body?: unknown) => Promise<T> };
const path = "operations/release";
export function Release({ api }: Props) {
	const [version, refresh] = useState(0);
	return (
		<>
			<small>Local rehearsal / opshub-rehearsal / web</small>
			<div className="row">
				<h1>Deployment centre</h1>
				<button type="button" onClick={() => refresh((n) => n + 1)}>
					Refresh
				</button>
			</div>
			<p>
				This dedicated local Deployment is separate from the development and
				staging GitOps applications. The lab selector has no effect here.
			</p>
			<Actions key={version} api={api} />
		</>
	);
}
function Actions({ api }: Props) {
	const [workload, show] = useState<Workload>();
	const [plan, preview] = useState<{
		data: Plan;
		change: Change;
		key: string;
	}>();
	const [count, scale] = useState(1);
	const [busy, lock] = useState(false);
	const [error, fail] = useState("");
	useEffect(() => {
		let active = true;
		api<Workload>(path)
			.then((data) => {
				if (active) {
					show(data);
					scale(data.replicas === 1 ? 2 : 1);
				}
			})
			.catch((e) => {
				if (active) fail(e.message);
			});
		return () => {
			active = false;
		};
	}, [api]);
	async function prepare(change: Change) {
		lock(true);
		fail("");
		preview(undefined);
		try {
			const data = await api<Plan>(`${path}/preview`, change);
			preview({ change, data, key: crypto.randomUUID() });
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
				`Request ${plan.change.action} for the isolated web Deployment?`,
			)
		)
			return;
		lock(true);
		fail("");
		try {
			const { uid, generation } = plan.data.before;
			await api(path, {
				change: plan.change,
				key: plan.key,
				confirmed: true,
				uid,
				generation,
			});
			location.hash = "operations";
		} catch (e) {
			fail(e instanceof Error ? e.message : "Request failed");
		} finally {
			lock(false);
		}
	}
	if (!workload)
		return error ? (
			<p role="alert">{error}</p>
		) : (
			<progress aria-label="Reading deployment" />
		);
	return (
		<>
			<section className="card wrap-anywhere">
				<small>Generation {workload.generation}</small>
				<h2>
					{workload.ready
						? `${workload.replicas} available`
						: "Rollout in progress"}
				</h2>
				<code>{workload.image}</code>
				<fieldset disabled={busy || !workload.ready}>
					{workload.replicas === 0 ? (
						<button type="button" onClick={() => prepare({ action: "deploy" })}>
							Preview deployment
						</button>
					) : (
						<>
							<div className="row">
								<label>
									Replicas
									<select
										value={count}
										onChange={(e) => {
											scale(Number(e.target.value));
											preview(undefined);
										}}
									>
										{[1, 2, 3].map((n) => (
											<option key={n}>{n}</option>
										))}
									</select>
								</label>
								<button
									type="button"
									disabled={count === workload.replicas}
									onClick={() => prepare({ action: "scale", replicas: count })}
								>
									Preview scaling
								</button>
							</div>
							<div className="row">
								<button
									type="button"
									onClick={() => prepare({ action: "restart" })}
								>
									Preview restart
								</button>
								{workload.image === workload.current ? (
									<button
										type="button"
										onClick={() => prepare({ action: "rollback" })}
									>
										Preview rollback
									</button>
								) : (
									<button
										type="button"
										onClick={() => prepare({ action: "promote" })}
									>
										Preview promotion
									</button>
								)}
							</div>
						</>
					)}
				</fieldset>
			</section>
			{error && <p role="alert">{error}</p>}
			{plan && (
				<section className="card wrap-anywhere">
					<h2>Review {plan.data.action}</h2>
					<p>
						Replicas · {plan.data.before.replicas} → {plan.data.after.replicas}
					</p>
					<p>Target image</p>
					<code>{plan.data.after.image}</code>
					<p>
						{plan.change.action === "restart"
							? "Replace web pods with a new rollout annotation. "
							: ""}
						A different administrator must approve this request. The worker
						verifies the generation and available replicas.
					</p>
					<button type="button" disabled={busy} onClick={submit}>
						Request change
					</button>
				</section>
			)}
		</>
	);
}
