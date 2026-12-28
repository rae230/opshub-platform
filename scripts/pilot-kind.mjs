// A fresh browser session on each revision. Only the synthetic ID leaves stdout.
import { readFileSync } from "node:fs";
import { chromium } from "../frontend/node_modules/playwright/index.mjs";

const input = JSON.parse(readFileSync(0, "utf8"));
const browser = await chromium.launch();
try {
  const page = await browser.newPage();
  await page.goto("http://127.0.0.1:" + input.port);
  const id = await page.evaluate(async ({ password, ticket, step }) => {
    async function call(path, body, status = 200) {
      const result = await fetch("/api/v1/" + path, {
        method: body ? "POST" : "GET",
        headers: { "X-OpsHub": "1", "Content-Type": "application/json" },
        body: JSON.stringify(body),
        signal: AbortSignal.timeout(10000),
      });
      if (result.status !== status) throw Error(path + " returned " + result.status);
      return result;
    }
    await call("login", { email: "lead@example.org", password });
    await call("me");
    if (step === 0) {
      const created = await call("incidents", {
        title: "Staging rehearsal", description: "Synthetic", priority: 1, severity: 2,
      }, 201);
      ticket = (await created.json()).id;
    } else {
      await call("incidents/" + ticket + "/comments", { text: "stage " + step }, 201);
    }
    const detail = await (await call("incidents/" + ticket)).json();
    const expected = ["created"];
    for (let i = 1; i <= step; i++) expected.push("Comment: stage " + i);
    if (detail.incident.title !== "Staging rehearsal" ||
        JSON.stringify(detail.timeline.map(e => e.action)) !== JSON.stringify(expected))
      throw Error("Unexpected incident timeline");
    await call("logout", {});
    await call("me", undefined, 401);
    return ticket;
  }, input);
  console.log(id);
} finally {
  await browser.close();
}
