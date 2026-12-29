import { useState } from "react";
import { Lab } from "./Lab";
import { Delivery } from "./Delivery";

type Props = {
	environment: string;
	repository?: string | null;
	api: <T>(path: string, body?: unknown) => Promise<T>;
};

export function Investigation({ environment, repository, api }: Props) {
	const [source, select] = useState("");
	return (
		<section className="card" aria-label="Incident investigation">
			<label>
				Investigate incident
				<select value={source} onChange={(event) => select(event.target.value)}>
					<option value="">Choose a read-only source</option>
					<option value="cluster">Kubernetes health · {environment}</option>
					<option value="gitops">GitOps reconciliation · {environment}</option>
					<option value="logs">Request logs · {environment}</option>
					{repository && (
						<option value="runs">CI/CD runs · {repository}</option>
					)}
				</select>
			</label>
			{source && (
				<>
					<p>
						Current snapshot, not historical evidence. Confirm the affected
						service and time before drawing conclusions. Only share findings
						suitable for all incident readers.
					</p>
					<button type="button" className="quiet" onClick={() => select("")}>
						Close investigation
					</button>
					{source === "runs" ? (
						repository && (
							<Delivery
								api={api}
								images={false}
								repository={repository}
								canRun={false}
								investigation
							/>
						)
					) : (
						<Lab
							key={source + environment}
							api={api}
							environment={environment}
							source={source}
							investigation
						/>
					)}
				</>
			)}
		</section>
	);
}
