// Run through scripts/staging-browser.sh with the existing synthetic operator.
import { readFileSync } from "node:fs";
import { chromium } from "@playwright/test";

const pin = process.env.STAGING_PIN;
if (!pin) throw new Error("Missing ephemeral staging certificate pin");
const browser = await chromium.launch({
	args: [`--ignore-certificate-errors-spki-list=${pin}`],
});
try {
	const page = await browser.newPage();
	page.setDefaultTimeout(15000);
	await page.goto("https://127.0.0.1:18443/");
	await page.getByLabel("Email").fill("member@example.org");
	await page
		.getByLabel("Password")
		.fill(readFileSync("../.tools/stage-member", "utf8").trim());
	await page.getByRole("button", { name: "Sign in" }).click();
	const response = page.waitForResponse(
		(r) => new URL(r.url()).pathname === "/api/v1/operations",
	);
	await page.getByRole("button", { name: "Operations", exact: true }).click();
	const result = await response;
	if (!result.ok() || !Array.isArray(await result.json()))
		throw new Error("Operation history unavailable");
	await page
		.getByRole("heading", { name: "Operations", exact: true })
		.waitFor();
	await page.getByRole("button", { name: "Sign out" }).click();
	await page.getByRole("button", { name: "Sign in" }).waitFor();
	console.log(
		"Chromium operator sign-in, Operations history and sign-out passed",
	);
} finally {
	await browser.close();
}
