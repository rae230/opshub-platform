import { useState } from "react";

export function Monitor({
	environment,
	api,
}: {
	environment: string;
	api: <T>(path: string, body: unknown) => Promise<T>;
}) {
	const [request, prepare] = useState<{ inputs: unknown; key: string }>();
	const [output, show] = useState("");
	const [error, fail] = useState("");
	const [busy, lock] = useState(false);
	return (
		<>
			<small>Service onboarding / {environment}</small>
			<h1>Monitoring setup</h1>
			<p>
				Configure the OpsHub API scrape and a warning for server errors in a
				rolling minute. Compare the exported resources with existing monitors to
				prevent duplicate scrapes. Nothing is applied here.
			</p>
			<form
				className="card"
				onChange={() => {
					show("");
					fail("");
				}}
				onSubmit={async (e) => {
					e.preventDefault();
					const data = new FormData(e.currentTarget);
					lock(true);
					show("");
					fail("");
					try {
						const inputs = {
							environment,
							interval: data.get("interval"),
							errors: Number(data.get("errors")),
							duration: data.get("duration"),
						};
						const result = await api("previews/monitor", inputs);
						prepare({ inputs, key: crypto.randomUUID() });
						show(JSON.stringify(result, null, 2));
					} catch (e) {
						fail(e instanceof Error ? e.message : "Check failed");
					} finally {
						lock(false);
					}
				}}
			>
				<fieldset disabled={busy}>
					<legend>API · port 8000</legend>
					<label>
						Scrape interval
						<select name="interval">
							{["5s", "15s", "30s"].map((t) => (
								<option key={t}>{t}</option>
							))}
						</select>
					</label>
					<label>
						Minimum 5xx responses per minute
						<input
							type="number"
							name="errors"
							min="1"
							max="100"
							defaultValue="4"
							required
						/>
					</label>
					<label>
						Condition must persist for
						<select name="duration">
							{["30s", "1m", "5m"].map((t) => (
								<option key={t}>{t}</option>
							))}
						</select>
					</label>
					<button type="submit">Validate monitoring inputs</button>
				</fieldset>
			</form>
			{error && <p role="alert">{error}</p>}
			{output && (
				<section className="card">
					<h2>Inputs validated</h2>
					<p>
						Review one PodMonitor and one PrometheusRule for {environment}.
						Validate against the target CRDs before promotion.
					</p>
					<pre>{output}</pre>
					<a
						download={`monitor-${environment}.json`}
						href={`data:application/json;charset=utf-8,${encodeURIComponent(output)}`}
					>
						Download monitoring configuration
					</a>
					{request && (
						<button
							type="button"
							disabled={busy}
							onClick={async () => {
								if (
									!window.confirm(
										"Request independent review of this monitor and alert? No cluster resources will be changed.",
									)
								)
									return;
								lock(true);
								fail("");
								try {
									await api("operations/monitor", {
										...request,
										confirmed: true,
									});
									location.hash = "operations";
								} catch (e) {
									fail(e instanceof Error ? e.message : "Unable to submit");
								} finally {
									lock(false);
								}
							}}
						>
							Request monitoring review
						</button>
					)}
				</section>
			)}
		</>
	);
}

function stamp(date: Date) {
	return date
		.toISOString()
		.replace(/[-:]/g, "")
		.replace(/\.\d{3}Z$/, "Z");
}
export function BackupReminder() {
	const [calendar, set] = useState("");
	return (
		<details className="card">
			<summary>Schedule a backup review</summary>
			<p>
				Import the reminder into your calendar. Each backup still requires a
				current preview and independent approval. No automatic database task is
				installed.
			</p>
			<form
				onChange={() => set("")}
				onSubmit={(event) => {
					event.preventDefault();
					const form = new FormData(event.currentTarget);
					const now = new Date();
					const start = new Date(now);
					start.setUTCHours(Number(form.get("hour")), 0, 0, 0);
					if (start <= now) start.setUTCDate(start.getUTCDate() + 1);
					set(
						[
							"BEGIN:VCALENDAR",
							"VERSION:2.0",
							"PRODID:-//OpsHub//Incident review//EN",
							"BEGIN:VEVENT",
							`UID:${crypto.randomUUID()}@opshub.local`,
							`DTSTAMP:${stamp(now)}`,
							`DTSTART:${stamp(start)}`,
							"DURATION:PT15M",
							`RRULE:FREQ=${form.get("frequency") === "daily" ? "DAILY" : "WEEKLY"}`,
							"SUMMARY:Review OpsHub incident backup",
							"END:VEVENT",
							"END:VCALENDAR",
							"",
						].join("\r\n"),
					);
				}}
			>
				<label>
					Repeat
					<select name="frequency">
						<option value="daily">Daily</option>
						<option value="weekly">Weekly</option>
					</select>
				</label>
				<label>
					Hour in UTC
					<input
						name="hour"
						required
						type="number"
						min="0"
						max="23"
						defaultValue="9"
					/>
				</label>
				<button type="submit">Preview reminder</button>
			</form>
			{calendar && (
				<>
					<pre>{calendar}</pre>
					<a
						download="backup-review.ics"
						href={`data:text/calendar;charset=utf-8,${encodeURIComponent(calendar)}`}
					>
						Download reminder
					</a>
				</>
			)}
		</details>
	);
}
