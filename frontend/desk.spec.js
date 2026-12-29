import { readFile } from "node:fs/promises";
import { expect, test } from "@playwright/test";
import { captureScreenshots } from "./screenshots.js";

test("access form validates short passwords", async ({ page }) => {
	await page.goto("/");
	await page.getByLabel("Password").fill("short");
	await expect(page.getByRole("alert")).toHaveCount(0);
	expect(
		await page.getByLabel("Password").evaluate((e) => e.validity.tooShort),
	).toBe(true);
});
test("registration, admin approval, incident and reload", async ({ page }) => {
	test.setTimeout(45000);
	const click = (name) => page.getByRole("button", { name }).click();
	const fill = (name, value) => page.getByLabel(name).fill(value);
	const credentials = async (email) => {
		await fill("Email", email);
		await fill(
			"Password",
			email.startsWith("lead@")
				? process.env.TEST_LOGIN
				: process.env.TEST_MEMBER || process.env.TEST_LOGIN,
		);
	};
	await page.goto("/");
	await click("Request access");
	await fill("Full name", "Member");
	await credentials("member@example.org");
	await click("Register");
	await expect(page.getByRole("alert")).toContainText("approval");
	await credentials("lead@example.org");
	await click("Sign in");
	await click("People");
	if (process.env.STAGING_PIN) {
		const cookies = await page.context().cookies();
		for (const name of ["access", "refresh"]) {
			const c = cookies.find((item) => item.name === name);
			expect(
				c?.secure &&
					c.httpOnly &&
					c.sameSite === "Strict" &&
					c.path === "/api/v1",
			).toBe(true);
		}
	}
	const member = page.locator("form").filter({ hasText: "Member" });
	await member.getByLabel("Active").check();
	await member.getByLabel("Role").selectOption("operator");
	page.once("dialog", (dialog) => dialog.accept());
	await member.getByRole("button").click();
	await expect(page.getByRole("alert")).toContainText("updated");
	await click("Sign out");
	await credentials("member@example.org");
	await click("Sign in");
	await click("Workspace help");
	await expect(page.getByText("Respond to an incident")).toBeVisible();
	await expect(page.getByText("Manage the workspace")).toHaveCount(0);
	await page.getByRole("link", { name: "incident desk" }).click();
	await click("New incident");
	await expect(page.getByLabel("Investigate incident")).toHaveCount(0);
	await fill("Title", "API latency");
	await click("Save incident");
	await page.getByText("Service review by severity").click();
	const table = page.getByRole("table", {
		name: "Resolution targets by severity",
	});
	await expect(table).toBeVisible();
	const download = page.waitForEvent("download");
	await page.getByText("Download service review CSV").click();
	const file = await download;
	const csv = await readFile(await file.path(), "utf8");
	expect(csv).toContain("Unassigned active,Met,Missed,Unknown");
	expect(csv).toContain("\r\nS1,");
	expect(csv).not.toContain("API latency");
	await page.getByText("Service review by severity").click();
	await click(/API latency/);
	await page
		.getByRole("combobox", { name: "Status", exact: true })
		.selectOption("investigating");
	await click("Save incident");
	await expect(page.getByText("API latency")).toBeVisible();
	await expect(page.locator(".item .deadline")).toHaveText("On track");
	await page.reload();
	await click(/API latency/);
	await expect(page.getByText(/open -> investigating/)).toBeVisible();
	await fill("Team comment", "Tracing the slow request");
	const source = page.getByLabel("Investigate incident");
	await page.route("**/lab/development/gitops", (route) =>
		route.fulfill({ json: { sync: "OutOfSync", health: "Degraded" } }),
	);
	await source.selectOption("gitops");
	await expect(page.getByText("OutOfSync · Degraded")).toBeVisible();
	await expect(page.getByText("Prepare a change")).toHaveCount(0);
	await page.route("**/lab/development/cluster", (route) =>
		route.fulfill({
			json: {
				replicas: { api: { available: 1, desired: 3 } },
				up: 0,
				rate: null,
				ratio: null,
				burn_alert: false,
			},
		}),
	);
	await source.selectOption("cluster");
	await expect(page.getByText("Target down")).toBeVisible();
	await expect(page.getByText("Request autoscaling changes")).toHaveCount(0);
	await page.route("**/lab/development/logs", (route) =>
		route.fulfill({
			json: [{ route: "/test", status: 503, id: "trace-example", time: 1 }],
		}),
	);
	await source.selectOption("logs");
	await expect(page.getByText("503 · /test")).toBeVisible();
	await click("Close investigation");
	await expect(page.getByText("OutOfSync · Degraded")).toHaveCount(0);
	await expect(page.getByLabel("Team comment")).toHaveValue(
		"Tracing the slow request",
	);
	await click("Post comment");
	await expect(page.getByText(/Comment: Tracing/)).toBeVisible();
	await expect(page).toHaveURL(/#incidents\/\d+$/);
	await page.reload();
	await expect(page.getByText(/open -> investigating/)).toBeVisible();
	await expect(page.getByText(/Comment: Tracing/)).toBeVisible();
	if (process.env.OPSHUB_DEMO === "1") await captureScreenshots(page);
	const profile = "**/delivery/workspace/profile";
	await page.route(profile, (route) =>
		route.fulfill({
			json: { company: "Example", repository: "example/demo", lab: false },
		}),
	);
	await page.route("**/delivery/runs", (route) =>
		route.fulfill({
			json: [
				{
					id: 12,
					attempt: 1,
					sha: "0123456789",
					state: "failure",
					branch: "sample-change",
					created: "2026-01-01T00:00:00Z",
				},
			],
		}),
	);
	await page.reload();
	await source.selectOption("runs");
	const panel = page.getByRole("region", { name: "Incident investigation" });
	await expect(panel.getByText("sample-change")).toBeVisible();
	await expect(
		panel.getByRole("button", {
			name: /request verification|run local checks|dispatch/i,
		}),
	).toHaveCount(0);
	await page.unroute(profile);
	await page.route(profile, (route) =>
		route.fulfill({
			json: { company: "Example", repository: null, lab: false },
		}),
	);
	await page.reload();
	await expect(source).toBeVisible();
	await expect(source.locator('option[value="runs"]')).toHaveCount(0);
	await page.unroute(profile);
	await click("Sign out");
	await page.goto("/#people");
	await expect(page.getByRole("button", { name: "Sign in" })).toBeVisible();
	await expect(page.getByText("Member · member@example.org")).toHaveCount(0);
});

test("access form switches modes without submitting", async ({ page }) => {
	await page.goto("/");
	await page.getByRole("button", { name: "Request access" }).click();
	await expect(page.getByLabel("Full name")).toBeVisible();
	await page.getByRole("button", { name: "Back to sign in" }).click();
	await expect(page.getByLabel("Full name")).toHaveCount(0);
});

for (const status of [429, 502]) {
	test(`login handles HTML proxy error ${status}`, async ({ page }) => {
		await page.route("**/api/v1/login", (route) =>
			route.fulfill({
				status,
				contentType: "text/html",
				body: "<h1>Proxy</h1>",
			}),
		);
		await page.goto("/");
		await page.getByLabel("Email").fill("synthetic@example.org");
		await page.getByLabel("Password").fill(crypto.randomUUID());
		await page.getByRole("button", { name: "Sign in" }).click();
		await expect(page.getByRole("alert")).toContainText(
			status === 429 ? "Too many requests" : "temporarily unavailable",
		);
		await expect(page.getByRole("button", { name: "Sign in" })).toBeEnabled();
	});
}

test("workspace navigation and live diagnostics", async ({ page }) => {
	test.skip(
		!!process.env.LEGACY_RELEASE,
		"Pinned image predates the workspace",
	);
	await page.goto("/");
	await page.getByLabel("Email").fill("lead@example.org");
	await page.getByLabel("Password").fill(process.env.TEST_LOGIN);
	await page.getByRole("button", { name: "Sign in" }).click();
	await expect(
		page.getByRole("heading", { name: "Operations overview" }),
	).toBeVisible();
	await expect(page.getByText(/PostgreSQL 17 query succeeded/)).toBeVisible();
	await page.getByRole("button", { name: "Refresh overview" }).click();
	await expect(page.getByText(/PostgreSQL 17 query succeeded/)).toBeVisible();
	await page.getByRole("button", { name: "Toggle sidebar" }).click();
	await page.keyboard.press("Control+k");
	await page.getByLabel("Find a command").fill("catalogue");
	await page.keyboard.press("Enter");
	await expect(page.getByText(/PostgreSQL 17/)).toBeVisible();
	await page.getByRole("button", { name: "Database manager" }).click();
	await expect(page.getByText("Outside recovery")).toBeVisible();
	await page.getByRole("button", { name: "Monitoring setup" }).click();
	await page
		.getByRole("button", { name: "Validate monitoring inputs" })
		.click();
	await expect(page.locator("pre")).toContainText("PrometheusRule");
	await page.getByLabel("Minimum 5xx").fill("8");
	await expect(page.locator("pre")).toHaveCount(0);
	await page.getByRole("button", { name: "Backup and recovery" }).click();
	await page.getByText("Schedule a backup review").click();
	await page.getByRole("button", { name: "Preview reminder" }).click();
	await expect(page.locator("pre")).toContainText("RRULE:FREQ=DAILY");
	await page.getByRole("button", { name: "Integration setup" }).click();
	await page.getByRole("button", { name: "Test GitHub verification" }).click();
	await expect(page.getByText(/No dedicated Actions/)).toBeVisible();
	await page.getByRole("button", { name: "Audit history" }).click();
	await expect(
		page.getByRole("heading", { name: "Audit history" }),
	).toBeVisible();
	await page.setViewportSize({ width: 375, height: 812 });
	await page.getByRole("button", { name: "Workspace help" }).click();
	await expect(page.getByText("Manage the workspace")).toBeVisible();
	await page.getByRole("link", { name: "People", exact: true }).click();
	await expect(page).toHaveURL(/#people$/);
	await page.getByRole("button", { name: "Incidents", exact: true }).click();
	await page.locator('.stats [data-status="open"]').click();
	await expect(page.getByLabel("Filter status")).toHaveValue("open");
	expect(
		await page.evaluate(() => document.documentElement.scrollWidth),
	).toBeLessThanOrEqual(375);
});

if (process.env.OPSHUB_PUBLIC_CHECKS === "1") {
	test("read live public Actions runs and GHCR digests", async ({ page }) => {
		test.setTimeout(60000);
		await page.goto("/");
		await page.getByLabel("Email").fill("lead@example.org");
		await page.getByLabel("Password").fill(process.env.TEST_LOGIN);
		await page.getByRole("button", { name: "Sign in" }).click();
		await page.getByRole("button", { name: "Security centre" }).click();
		await expect(page.getByText("Dependency and image gates")).toBeVisible({
			timeout: 12000,
		});
		await expect(page.locator("main .card b")).toHaveCount(5);
		await expect(page.getByText("unreported", { exact: true })).toHaveCount(0);
		await page.getByRole("button", { name: "CI/CD Studio" }).click();
		await expect(
			page
				.locator("summary")
				.filter({ hasText: /Verify #\d+/ })
				.first(),
		).toBeVisible({ timeout: 12000 });
		await page
			.locator("summary")
			.filter({ hasText: /Verify #\d+/ })
			.first()
			.click();
		await expect(page.locator(".run-details h3").first()).toBeVisible({
			timeout: 15000,
		});
		const refreshed = page.waitForResponse(
			(r) => r.url().endsWith("/delivery/runs") && r.status() === 200,
		);
		await page.getByRole("button", { name: "Refresh" }).click();
		await refreshed;
		await page.getByRole("button", { name: "Repository", exact: true }).click();
		await expect(page.locator("article h2").first()).toBeVisible({
			timeout: 12000,
		});
		await page.getByRole("button", { name: "Releases", exact: true }).click();
		await expect(page.getByText("v3.3.0", { exact: true })).toBeVisible({
			timeout: 12000,
		});
		await page.getByRole("button", { name: "Container registry" }).click();
		await expect(page.getByText(/^sha256:[a-f0-9]{64}$/)).toHaveCount(2, {
			timeout: 30000,
		});
	});
}
if (process.env.LAB_OBSERVE === "true") {
	test("local lab snapshots and environment switching", async ({ page }) => {
		await page.goto("/");
		await page.getByLabel("Email").fill("lead@example.org");
		await page.getByLabel("Password").fill(process.env.TEST_LOGIN);
		await page.getByRole("button", { name: "Sign in" }).click();
		await page.getByRole("button", { name: "Kubernetes & SRE" }).click();
		await expect(page.getByText("All targets up")).toBeVisible();
		await expect(page.getByText("1 / 1", { exact: true })).toHaveCount(2);
		await page.getByRole("button", { name: "GitOps centre" }).click();
		await expect(page.getByText("Synced · Healthy")).toBeVisible();
		await page.getByLabel("Lab environment").selectOption("staging");
		await expect(page.getByText("Local lab / staging")).toBeVisible();
		await expect(page.getByText("Synced · Healthy")).toBeVisible();
		await page.getByRole("button", { name: "Log explorer" }).click();
		await expect(page.getByRole("alert")).toContainText(
			"only monitors development",
		);
		await page.getByLabel("Lab environment").selectOption("development");
		await expect(page.locator("article").first()).toBeVisible();
		await page.getByRole("searchbox").fill("no-match");
		await expect(page.locator("article")).toHaveCount(0);
	});
}

test("validate environment-specific infrastructure and chart previews", async ({
	page,
}) => {
	test.skip(
		!!process.env.LEGACY_RELEASE,
		"Pinned image predates the workspace",
	);
	const click = (name) =>
		page.getByRole("button", { name, exact: true }).click();
	await page.goto("/");
	await page.getByLabel("Email").fill("lead@example.org");
	await page.getByLabel("Password").fill(process.env.TEST_LOGIN);
	await click("Sign in");
	await click("Helm values");
	await page.getByLabel("Minimum replicas").fill("2");
	await page.getByLabel("Maximum replicas").fill("1");
	await click("Validate inputs");
	await expect(page.getByRole("alert")).toContainText("exceed");
	await page.getByLabel("Maximum replicas").fill("3");
	await click("Validate inputs");
	await expect(page.locator("pre")).toContainText('"minimum": 2');
	const download = page.waitForEvent("download");
	await page.getByRole("link", { name: "Download values.json" }).click();
	expect((await download).suggestedFilename()).toBe("values.json");
	await page.getByLabel("Lab environment").selectOption("staging");
	await expect(page.locator("pre")).toHaveCount(0);
	await click("Infrastructure studio");
	await page.getByLabel("Kubernetes version").fill("1.33");
	await click("Validate inputs");
	await expect(page.locator("pre")).toContainText('"environment": "stage"');
	if (process.env.OPSHUB_PLAN_TEST === "1") {
		test.setTimeout(100000);
		await click("Run mock plan");
		await expect(page.getByText(/Mock plan · 36 proposed/)).toBeVisible({
			timeout: 85000,
		});
		await expect(
			page.getByText("aws_db_instance", { exact: true }),
		).toBeVisible();
	}
});

test("independent configuration approval survives reload", async ({ page }) => {
	test.skip(
		!!process.env.LEGACY_RELEASE,
		"The pinned release predates the operation queue",
	);
	test.setTimeout(35000);
	const click = (name) =>
		page.getByRole("button", { name, exact: true }).click();
	async function credentials(email) {
		await page.getByLabel("Email").fill(email);
		await page.getByLabel("Password").fill(process.env.TEST_LOGIN);
	}
	await page.goto("/");
	await click("Request access");
	await page.getByLabel("Full name").fill("Release operator");
	await credentials("review@example.org");
	await click("Register");
	await expect(page.getByRole("alert")).toContainText("approval");
	await credentials("lead@example.org");
	await click("Sign in");
	await click("People");
	const member = page.locator("form").filter({ hasText: "Release operator" });
	await member.getByLabel("Active").check();
	await member.getByLabel("Role").selectOption("operator");
	page.on("dialog", (dialog) => dialog.accept());
	await member.getByRole("button").click();
	await expect(page.getByRole("alert")).toContainText("updated");
	await click("Sign out");
	await credentials("review@example.org");
	await click("Sign in");
	await click("Helm values");
	await page.getByLabel("Minimum replicas").fill("2");
	await click("Validate inputs");
	await click("Request review");
	await expect(page.getByText("pending", { exact: true })).toBeVisible();
	await expect(page.getByRole("button", { name: "Approve" })).toHaveCount(0);
	await click("Sign out");
	await credentials("lead@example.org");
	await click("Sign in");
	await click("Operations");
	await expect(page.locator("pre")).toContainText('"minimum": 2');
	await click("Approve");
	await expect(page.getByText("succeeded", { exact: true })).toBeVisible({
		timeout: 12000,
	});
	await page.reload();
	await expect(page.getByText("succeeded", { exact: true })).toBeVisible();
	const download = page.waitForEvent("download");
	await page.getByText("Download approved values").click();
	expect((await download).suggestedFilename()).toContain("approved-");
	if (process.env.STACK_URL) {
		const alert = page.waitForEvent("dialog");
		await click("Download Git patch");
		expect((await alert).message()).toContain("Reviewed chart unavailable");
		return;
	}
	await click("Preview repository change");
	await expect(page.getByText(/Repository reviews need/)).toBeVisible();
	const patch = page.waitForEvent("download");
	await click("Download Git patch");
	expect((await patch).suggestedFilename()).toMatch(/\.patch$/);
});

if (process.env.LOCAL_CHECKS === "true") {
	test("run the real local source verification pipeline", async ({ page }) => {
		test.setTimeout(90000);
		await page.goto("/");
		await page.getByLabel("Email").fill("lead@example.org");
		await page.getByLabel("Password").fill(process.env.TEST_LOGIN);
		await page.getByRole("button", { name: "Sign in" }).click();
		await page.getByRole("button", { name: "CI/CD Studio" }).click();
		await expect(
			page.getByRole("button", { name: "Dispatch on GitHub" }),
		).toBeDisabled();
		await expect(page.getByText(/No dedicated Actions/)).toBeVisible();
		page.once("dialog", (dialog) => dialog.accept());
		await page.getByRole("button", { name: "Run local checks" }).click();
		const job = page
			.getByRole("article")
			.filter({ hasText: "checks/local" })
			.first();
		await expect(job.getByText("succeeded", { exact: true })).toBeVisible({
			timeout: 80000,
		});
		await expect(job.getByText(/Staging render: passed/)).toBeVisible();
	});
}

if (process.env.OPSHUB_MONITOR_TEST === "1") {
	test("submit and cancel a monitoring proposal in the GUI", async ({
		page,
	}) => {
		await page.goto("/");
		await page.getByLabel("Email").fill("lead@example.org");
		await page.getByLabel("Password").fill(process.env.TEST_LOGIN);
		const click = (name) =>
			page.getByRole("button", { name, exact: true }).click();
		await click("Sign in");
		await click("Monitoring setup");
		await click("Validate monitoring inputs");
		page.on("dialog", (dialog) => dialog.accept());
		await click("Request monitoring review");
		const proposal = page
			.getByRole("article")
			.filter({ hasText: "monitor/development" })
			.first();
		await expect(proposal).toContainText("OpsHubApiErrorThreshold");
		await proposal.getByRole("button", { name: "Cancel request" }).click();
		await expect(
			proposal.getByText("cancelled", { exact: true }),
		).toBeVisible();
	});
}

if (process.env.OPSHUB_TEST_RECOVERY === "1") {
	test("People ends another user's sessions without disabling login", async ({
		browser,
		page,
	}) => {
		const member = await browser.newPage();
		async function login(tab, email) {
			await tab.goto("/");
			await tab.getByLabel("Email").fill(email);
			await tab.getByLabel("Password").fill(process.env.TEST_LOGIN);
			await tab.getByRole("button", { name: "Sign in" }).click();
			await expect(tab.getByRole("button", { name: "Sign out" })).toBeVisible();
		}
		await login(member, "archive@example.org");
		await login(page, "lead@example.org");
		await page.getByRole("button", { name: "People" }).click();
		const row = page.locator("form").filter({ hasText: "archive@example.org" });
		const end = row.getByRole("button", { name: "End all sessions" });
		page.once("dialog", (d) => d.dismiss());
		await end.click();
		await expect(end).toBeVisible();
		page.once("dialog", (d) => d.accept());
		await end.click();
		await expect(row).toContainText("Active sessions · 0");
		await member.reload();
		await expect(member.getByRole("button", { name: "Sign in" })).toBeVisible();
		await login(member, "archive@example.org");
		await member.close();
	});

	test("back up and restore incident rows in a separate database", async ({
		page,
	}) => {
		test.setTimeout(50000);
		const click = (name) =>
			page.getByRole("button", { name, exact: true }).click();
		async function login(email) {
			await page.getByLabel("Email").fill(email);
			await page.getByLabel("Password").fill(process.env.TEST_LOGIN);
			await click("Sign in");
		}
		page.on("dialog", (dialog) => dialog.accept());
		await page.goto("/");
		for (const action of ["backup", "restore"]) {
			await login("archive@example.org");
			await click("Backup and recovery");
			await click(`Preview ${action}`);
			await click(`Request ${action}`);
			await expect(page.getByText("pending", { exact: true })).toBeVisible();
			await click("Sign out");
			await login("lead@example.org");
			await click("Operations");
			await click("Approve");
			const row = page
				.getByRole("article")
				.filter({ hasText: "incident-recovery" })
				.first();
			await expect(row.getByText("succeeded", { exact: true })).toBeVisible({
				timeout: 10000,
			});
			await expect(
				row.getByText(
					action === "backup" ? /archive verified/ : /compared every incident/,
				),
			).toBeVisible();
			await click("Sign out");
		}
		await login("archive@example.org");
		await click("Backup and recovery");
		await expect(page.getByText("Isolated restores · 1")).toBeVisible();
		await page.getByLabel("Backup frequency").selectOption("weekly");
		await click("Request backup schedule");
		await expect(page.getByText("pending", { exact: true })).toBeVisible();
		await click("Sign out");
		await login("lead@example.org");
		await click("Operations");
		await click("Approve");
		await expect(page.getByText("scheduled", { exact: true })).toBeVisible();
		await click("Backup and recovery");
		await expect(page.getByText(/Next backup window/)).toBeVisible();
		await click("Refresh recovery status");
		await expect(page.getByText(/0 of 4 verified/)).toBeVisible();
		await click("Operations");
		await click("Cancel request");
		await expect(page.getByText("cancelled", { exact: true })).toBeVisible();
	});
}

if (
	process.env.OPSHUB_ROLLOUT_TEST === "1" &&
	!process.env.STACK_URL &&
	process.env.REHEARSAL_ENABLED === "true"
) {
	test("approved rehearsal web deployment lifecycle", async ({ page }) => {
		test.setTimeout(480000);
		const click = (name) =>
			page.getByRole("button", { name, exact: true }).click();
		async function login(email) {
			await page.getByLabel("Email").fill(email);
			await page.getByLabel("Password").fill(process.env.TEST_LOGIN);
			await click("Sign in");
		}
		page.on("dialog", (dialog) => dialog.accept());
		await page.goto("/");
		for (const action of [
			"deployment",
			"scaling",
			"restart",
			"rollback",
			"promotion",
			"scaling",
		]) {
			await login("archive@example.org");
			await click("Deployment centre");
			if (action === "deployment")
				await expect(
					page.getByText("0 available", { exact: true }),
				).toBeVisible();
			await click(`Preview ${action}`);
			await click("Request change");
			await expect(page.getByText("pending", { exact: true })).toBeVisible();
			await click("Sign out");
			await login("lead@example.org");
			await click("Operations");
			const job = page
				.getByRole("article")
				.filter({ hasText: "rehearsal/web" })
				.first();
			await job.getByRole("button", { name: "Approve" }).click();
			await expect(job.getByText("succeeded", { exact: true })).toBeVisible({
				timeout: 100000,
			});
			await expect(job.getByText(/Verified image/)).toBeVisible();
			await click("Sign out");
		}
	});
}

if (process.env.OPSHUB_COMPANY_TEST === "1") {
	test("company workspace limits repository access and registration", async ({
		browser,
		page,
	}) => {
		const click = (name) =>
			page.getByRole("button", { name, exact: true }).click();
		const credentials = async (email) => {
			await page.getByLabel("Email").fill(email);
			await page.getByLabel("Password").fill(process.env.TEST_LOGIN);
		};
		await page.goto("/");
		await click("Request access");
		await page.getByLabel("Full name").fill("Outside user");
		await credentials("member@outsider.example.org");
		await click("Register");
		await expect(page.getByRole("alert")).toContainText(
			"approved company domain",
		);
		await click("Back to sign in");
		await credentials("archive@example.org");
		await click("Sign in");
		await expect(
			page.getByText("Example Operations", { exact: true }),
		).toBeVisible();
		await expect(
			page.getByRole("button", { name: "Repository", exact: true }),
		).toHaveCount(0);
		await page.goto("/#repository");
		await expect(page.getByText("Incident desk")).toBeVisible();
		await page.goto("/#setup");
		await expect(page.getByText("Incident desk")).toBeVisible();
		await expect(
			page.getByRole("button", { name: "Run onboarding checks" }),
		).toHaveCount(0);
		await click("Workspace help");
		await expect(page.getByText("Respond to an incident")).toBeVisible();
		await expect(page.getByText("Manage the workspace")).toHaveCount(0);
		await page.getByRole("link", { name: "incident desk" }).click();
		await click("New incident");
		await page.getByLabel("Title").fill("Pilot handover");
		await click("Save incident");
		await page.getByRole("button", { name: /Pilot handover/ }).click();
		await page
			.getByRole("combobox", { name: "Status", exact: true })
			.selectOption("investigating");
		await click("Save incident");
		await page.getByRole("button", { name: /Pilot handover/ }).click();
		await expect(page.getByText(/open -> investigating/)).toBeVisible();
		await page.getByLabel("Team comment").fill("Ready for review");
		await click("Post comment");
		await expect(page.getByText(/Comment: Ready for review/)).toBeVisible();
		await page.reload();
		await expect(page.getByText(/open -> investigating/)).toBeVisible();
		await expect(page.getByText(/Comment: Ready for review/)).toBeVisible();

		const admin = await browser.newPage();
		await admin.goto("/");
		await admin.getByLabel("Email").fill("lead@example.org");
		await admin.getByLabel("Password").fill(process.env.TEST_LOGIN);
		await admin.getByRole("button", { name: "Sign in" }).click();
		await admin.getByRole("button", { name: "Integration setup" }).click();
		await expect(
			admin.getByText(/Repository · example-org\/service/),
		).toBeVisible();
		await expect(admin.getByText(/Company mode is read-only/)).toBeVisible();
		await expect(
			admin.getByRole("button", { name: "Container registry" }),
		).toHaveCount(0);

		await expect(
			admin.getByRole("button", { name: "Test Review requests" }),
		).toHaveCount(0);
		const onboarding = admin.getByRole("region", {
			name: "Company onboarding",
		});
		await expect(onboarding.getByText("Reviews · Unchecked")).toBeVisible();
		await admin.route("**/api/v1/delivery/reviews", (route) =>
			route.fulfill({ json: [{ title: "Private test review" }] }),
		);
		await admin.route("**/api/v1/delivery/runs", (route) =>
			route.fulfill({ status: 424, json: { detail: "Private error detail" } }),
		);
		const check = onboarding.getByRole("button", {
			name: "Run onboarding checks",
		});
		await check.click();
		await expect(
			onboarding.getByText("Workflow runs · Read unavailable"),
		).toBeVisible();
		const archiveStatus =
			process.env.OPSHUB_TEST_RECOVERY === "1"
				? "Connected · no archives"
				: "Disabled or unreachable";
		await expect(
			onboarding.getByText(`Incident archives · ${archiveStatus}`),
		).toBeVisible();
		const downloaded = admin.waitForEvent("download");
		await onboarding
			.getByRole("link", { name: "Download status summary" })
			.click();
		const summary = JSON.parse(
			await readFile(await (await downloaded).path(), "utf8"),
		);
		expect(summary).toEqual({
			checkedAt: expect.stringMatching(/^\d{4}-.*Z$/),
			transport: "HTTP · local testing only",
			signIn: "Local accounts",
			reviews: "Records returned",
			workflows: "Read unavailable",
			archives: archiveStatus,
			share: "Adapter unavailable",
		});
		await admin.route("**/api/v1/delivery/reviews", (route) =>
			route.fulfill({ json: [] }),
		);
		await admin.route("**/api/v1/operations/recovery", (route) =>
			route.fulfill({ json: { archives: [], share: "test", reason: null } }),
		);
		await check.click();
		await expect(
			onboarding.getByText("Reviews · No records returned"),
		).toBeVisible();
		await expect(
			onboarding.getByText("Network share · Adapter configured"),
		).toBeVisible();
		await expect(
			onboarding.getByText("Incident archives · Connected · no archives"),
		).toBeVisible();

		await admin.getByRole("button", { name: "People" }).click();
		const row = admin
			.locator("form")
			.filter({ hasText: "archive@example.org" });
		admin.once("dialog", (dialog) => dialog.accept());
		await row.getByRole("button", { name: "End all sessions" }).click();
		await expect(row).toContainText("Active sessions · 0");
		await page.reload();
		await expect(page.getByRole("button", { name: "Sign in" })).toBeVisible();
		await admin.close();
	});
}

if (process.env.OPSHUB_TEST_SERVER === "1") {
	test("Entra mode offers only Microsoft and clears denied callback", async ({
		page,
	}) => {
		await page.route("**/api/v1/entra/mode", (route) =>
			route.fulfill({ json: { enabled: true } }),
		);
		await page.goto("/#error=access_denied&state=synthetic");
		await expect(page.getByRole("alert")).toContainText("cancelled or denied");
		expect(new URL(page.url()).hash).toBe("");
		await expect(page.getByLabel("Password")).toHaveCount(0);
		await page.route("**/api/v1/entra/start", (route) =>
			route.fulfill({ json: { url: "/provider-test" } }),
		);
		await page.route("**/provider-test", (route) =>
			route.fulfill({ body: "Test identity provider" }),
		);
		await page
			.getByRole("button", { name: "Continue with Microsoft Entra ID" })
			.click();
		await expect(page).toHaveURL(/provider-test$/);
	});
}

if (process.env.TEAM_TARGET) {
	test("team workspace switch opens an independent sign-in", async ({
		page,
	}) => {
		await page.goto("/");
		await page.getByLabel("Email").fill("lead@example.org");
		await page.getByLabel("Password").fill(process.env.TEAM_PASSWORD);
		await page.getByRole("button", { name: "Sign in" }).click();
		await page.getByText(/^Team · red/).click();
		await page.getByRole("link", { name: /Open blue/ }).click();
		await expect(page).toHaveURL(process.env.TEAM_TARGET + "/");
		await expect(page.getByLabel("Password")).toBeVisible();
	});
}

if (process.env.OPSHUB_TEST_SERVER === "1") {
	test("network transfer preview and approval request with a simulated share", async ({
		page,
	}) => {
		const click = (name) =>
			page.getByRole("button", { name, exact: true }).click();
		await page.route("**/api/v1/operations/recovery", (route) =>
			route.fulfill({ json: { archives: [], reason: null, share: "red" } }),
		);
		await page.route("**/api/v1/operations/share/preview", (route) =>
			route.fulfill({
				json: {
					...route.request().postDataJSON(),
					team: "red",
					destination: "test share",
				},
			}),
		);
		let submitted;
		await page.route("**/api/v1/operations/share", (route) => {
			submitted = route.request().postDataJSON();
			return route.fulfill({ json: { id: submitted.key } });
		});
		await page.goto("/");
		await page.getByLabel("Email").fill("lead@example.org");
		await page.getByLabel("Password").fill(process.env.TEST_LOGIN);
		await click("Sign in");
		await click("Backup and recovery");
		await click("Preview encrypted upload");
		await expect(page.getByText("Upload staged dump")).toBeVisible();
		page.once("dialog", (d) => d.dismiss());
		await click("Request transfer");
		expect(submitted).toBeUndefined();
		const receipt = "a".repeat(32) + ":" + "b".repeat(64);
		await page.getByLabel("Transfer receipt").fill(receipt);
		await expect(page.getByText("Upload staged dump")).toHaveCount(0);
		await click("Preview retrieval");
		page.once("dialog", (d) => d.accept());
		await click("Request transfer");
		await expect(page).toHaveURL(/#operations$/);
		expect(submitted).toMatchObject({
			action: "fetch",
			confirmed: true,
			receipt,
		});
	});
}

if (process.env.FAILOVER_TEST === "1") {
	test("Service catalogue shows an API replica outage", async ({ page }) => {
		await page.goto("/");
		await page.getByLabel("Email").fill("lead@example.org");
		await page.getByLabel("Password").fill(process.env.TEST_LOGIN);
		await page.getByRole("button", { name: "Sign in" }).click();
		await page.getByRole("button", { name: "Service catalogue" }).click();
		await expect(
			page.getByText("Team API · 1 of 2 replicas ready"),
		).toBeVisible();
		await expect(page.getByText(/Running on one replica/)).toBeVisible();
	});
}

if (process.env.OPSHUB_TEST_SERVER === "1") {
	test("Database manager refreshes the endpoint label from simulated routing status", async ({
		page,
	}) => {
		let endpoint = "preferred";
		await page.route("**/api/v1/database", async (route) => {
			const response = await route.fetch();
			await route.fulfill({
				response,
				json: { ...(await response.json()), endpoint },
			});
		});
		await page.goto("/");
		await page.getByLabel("Email").fill("lead@example.org");
		await page.getByLabel("Password").fill(process.env.TEST_LOGIN);
		await page.getByRole("button", { name: "Sign in" }).click();
		await page.getByRole("button", { name: "Database manager" }).click();
		await expect(
			page.getByText("Connected to the preferred endpoint"),
		).toBeVisible();
		endpoint = "alternate";
		await page.getByRole("button", { name: "Refresh", exact: true }).click();
		await expect(
			page.getByText("Connected to the alternate endpoint"),
		).toBeVisible();
	});
}

test("viewer help supports existing bookmarks without management links", async ({
	page,
}) => {
	await page.route("**/api/v1/me", (route) =>
		route.fulfill({
			json: {
				id: 12,
				role: "viewer",
				full_name: "Reader",
				email: "reader@example.org",
			},
		}),
	);
	await page.route("**/api/v1/delivery/workspace/profile", (route) =>
		route.fulfill({
			json: { company: "Example", repository: null, lab: false },
		}),
	);
	await page.route("**/api/v1/incidents?*", (route) =>
		route.fulfill({ json: [] }),
	);
	await page.route("**/api/v1/incidents/summary", (route) =>
		route.fulfill({ json: {} }),
	);
	await page.route("**/api/v1/incidents/analytics", (route) =>
		route.fulfill({
			json: {
				counts: {},
				targets: {},
				completed: 0,
				compliance: null,
				mean_seconds: null,
			},
		}),
	);
	await page.goto("/#learn");
	await expect(page.getByText(/Viewers have read-only access/)).toBeVisible();
	await expect(page.getByRole("link", { name: "incident desk" })).toBeVisible();
	await expect(
		page.getByRole("link", {
			name: /Create an incident|CI\/CD runs|People|Integration setup/,
		}),
	).toHaveCount(0);
});
