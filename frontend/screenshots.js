import { expect } from "@playwright/test";

// Only invoked by the isolated browser harness after the normal workflow passes.
export async function captureScreenshots(page) {
	if (
		process.env.STACK_URL ||
		new URL(page.url()).origin !== "http://localhost:15173"
	)
		throw Error("Requires the isolated Vite test server");
	const request = page.context().request;
	const headers = { "X-OpsHub": "1" };
	for (const [title, severity, states] of [
		[
			"Nightly backup verification delayed",
			3,
			["investigating", "resolved", "archived"],
		],
		["Worker queue backlog", 2, ["investigating", "resolved"]],
		["Elevated memory on reporting nodes", 3, []],
		["Checkout service returning 503", 1, ["investigating"]],
	]) {
		const data = {
			title,
			severity,
			priority: severity,
			description: "Synthetic incident for the local demonstration.",
		};
		const created = await request.post("/api/v1/incidents", { headers, data });
		expect(created.status()).toBe(201);
		const { id } = await created.json();
		for (const status of states) {
			const result = await request.put(`/api/v1/incidents/${id}`, {
				headers,
				data: { ...data, status },
			});
			expect(result.status()).toBe(200);
		}
	}
	await page.setViewportSize({ width: 1280, height: 960 });
	await page.goto("/#incidents");
	await page.reload();
	await expect(page.locator(".item")).toHaveCount(5);
	await expect(page.getByText("100% met")).toBeVisible();
	await expect(
		page.locator(".item").getByText("Target met", { exact: true }).first(),
	).toBeVisible();
	await expect(page.getByText("Checkout service returning 503")).toBeVisible();
	await page.screenshot({ path: "../docs/images/desk.png", fullPage: true });
	await page.getByText("Worker queue backlog").click();
	await expect(page.getByText(/investigating -> resolved/)).toBeVisible();
	await page.screenshot({
		path: "../docs/images/timeline.png",
		fullPage: true,
	});
	await page.setViewportSize({ width: 375, height: 812 });
	expect(
		await page.evaluate(
			() => document.documentElement.scrollWidth - innerWidth,
		),
	).toBe(0);
}
