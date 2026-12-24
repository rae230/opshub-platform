import { capturePortfolio } from "./portfolio.js";
import { test, expect } from "@playwright/test";
test("access form validates short passwords", async ({ page }) => {
	await page.goto("/");
	await page.getByLabel("Password").fill("short");
	await expect(page.getByRole("alert")).toHaveCount(0);
	expect(
		await page.getByLabel("Password").evaluate((e) => e.validity.tooShort),
	).toBe(true);
});
test("registration, admin approval, incident and reload", async ({ page }) => {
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
			const c = cookies.find(item => item.name === name);
			expect(c?.secure && c.httpOnly && c.sameSite === "Strict" && c.path === "/api/v1").toBe(true);
		}
	}
	const member = page.locator("form").filter({ hasText: "Member" });
	await member.getByLabel("Active").check();
	await member.getByLabel("Role").selectOption("operator");
	await member.getByRole("button").click();
	await expect(page.getByRole("alert")).toContainText("updated");
	await click("Sign out");
	await credentials("member@example.org");
	await click("Sign in");
	await click("New incident");
	await fill("Title", "API latency");
	await click("Save incident");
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
	await click("Post comment");
	await expect(page.getByText(/Comment: Tracing/)).toBeVisible();
	await expect(page).toHaveURL(/#incidents\/\d+$/);
	await page.reload();
	await expect(page.getByText(/open -> investigating/)).toBeVisible();
	await expect(page.getByText(/Comment: Tracing/)).toBeVisible();
	if (process.env.OPSHUB_DEMO === "1") await capturePortfolio(page);
	await click("Sign out");
	await page.goto("/#people");
	await expect(page.getByRole("button", { name: "Sign in" })).toBeVisible();
	await expect(page.getByText("Member · member@example.org")).toHaveCount(0);
});
