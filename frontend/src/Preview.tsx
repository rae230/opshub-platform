import { useState } from "react";

type Props = {
	api: <T>(path: string, body: unknown) => Promise<T>;
	environment: string;
	cloud: boolean;
};
export function Preview({ api, environment, cloud }: Props) {
	const [submission, prepare] = useState<{ inputs: unknown; key: string }>();
	const [output, show] = useState("");
	const [error, fail] = useState("");
	const [busy, setBusy] = useState(false);
	const filename = cloud ? "opshub.tfvars.json" : "values.json";
	return (
		<>
			<small>Configuration / {environment}</small>
			<h1>{cloud ? "Infrastructure studio" : "Helm values"}</h1>
			<p>
				{cloud
					? "Prepare inputs for the AWS reference module. Version availability must be checked separately."
					: "Prepare an overlay for the matching environment values. The autoscaler manages only the API."}
			</p>
			<form
				className="card"
				onChange={() => {
					show("");
					fail("");
				}}
				onSubmit={async (e) => {
					e.preventDefault();
					const form = new FormData(e.currentTarget);
					const data = cloud
						? {
								environment,
								region: form.get("region"),
								kubernetes_version: form.get("version"),
							}
						: {
								environment,
								minimum: Number(form.get("min")),
								maximum: Number(form.get("max")),
								targets: form.getAll("hours").map(Number),
							};
					setBusy(true);
					show("");
					fail("");
					try {
						const result = await api(
							cloud ? "previews/terraform" : "previews/helm",
							data,
						);
						if (!cloud) prepare({ inputs: data, key: crypto.randomUUID() });
						show(JSON.stringify(result, null, 2));
					} catch (e) {
						fail(e instanceof Error ? e.message : "Preview unavailable");
					} finally {
						setBusy(false);
					}
				}}
			>
				<fieldset disabled={busy}>
					{cloud ? (
						<div className="row">
							<label>
								Region
								<select name="region">
									<option>eu-west-2</option>
									<option>eu-west-1</option>
								</select>
							</label>
							<label>
								Kubernetes version
								<input
									name="version"
									placeholder="1.xx"
									pattern="1[.][1-9][0-9]"
									required
								/>
							</label>
						</div>
					) : (
						<>
							<div className="row">
								<label>
									Minimum replicas
									<input
										required
										name="min"
										type="number"
										min={1}
										max={3}
										defaultValue={1}
									/>
								</label>
								<label>
									Maximum replicas
									<input
										required
										name="max"
										type="number"
										min={1}
										max={3}
										defaultValue={3}
									/>
								</label>
							</div>
							<div className="row">
								{[1, 4, 24, 72].map((v, i) => (
									<label key={v}>
										S{i + 1} hours
										<input
											required
											name="hours"
											type="number"
											min={1}
											max={8760}
											defaultValue={v}
										/>
									</label>
								))}
							</div>
						</>
					)}
					<button type="submit">Validate inputs</button>
				</fieldset>
			</form>
			{error && <p role="alert">{error}</p>}
			{output && (
				<section className="card">
					<small>Input validation passed · {filename}</small>
					<pre>{output}</pre>
					<p>
						{cloud
							? "Review the target environment, region and cluster version. No plan or apply was run."
							: "Review the API replica limits and resolution targets against the target branch. No release was changed."}
					</p>
					<a
						href={`data:application/json;charset=utf-8,${encodeURIComponent(output)}`}
						download={filename}
					>
						Download {filename}
					</a>
					{!cloud && submission && (
						<div>
							<p>
								Request an independently approved copy of these values. Approval
								does not deploy them.
							</p>
							<button
								type="button"
								disabled={busy}
								onClick={async () => {
									if (
										!window.confirm(
											`Submit ${environment} values for administrator review?`,
										)
									)
										return;
									setBusy(true);
									fail("");
									try {
										await api("operations/helm", {
											...submission,
											confirmed: true,
										});
										location.hash = "operations";
									} catch (e) {
										fail(e instanceof Error ? e.message : "Unable to submit");
									} finally {
										setBusy(false);
									}
								}}
							>
								Request review
							</button>
						</div>
					)}
				</section>
			)}
		</>
	);
}
