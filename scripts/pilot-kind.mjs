// A fresh browser session on each revision. Only the synthetic ID leaves stdout.
import { readFileSync } from "node:fs";
import { createHash, X509Certificate } from "node:crypto";
import { connect } from "node:tls";
import { once } from "node:events";
import { chromium } from "../frontend/node_modules/playwright/index.mjs";

const input = JSON.parse(readFileSync(0, "utf8"));
const args = [];
let origin = "http://127.0.0.1:" + input.port;
if (input.cert) {
  const ca = readFileSync(input.cert);
  const servername = "opshub.localhost";
  const socket = connect({ host: "127.0.0.1", port: +input.port, ca, servername });
  try {
    await once(socket, "secureConnect", { signal: AbortSignal.timeout(10000) });
    if (!socket.authorized) throw Error("Ingress certificate rejected");
  } finally {
    socket.destroy();
  }
  const key = new X509Certificate(ca).publicKey.export({ format: "der", type: "spki" });
  const pin = createHash("sha256").update(key).digest("base64");
  args.push("--ignore-certificate-errors-spki-list=" + pin);
  origin = "https://" + servername + ":" + input.port;
}
const browser = await chromium.launch({ args });
try {
  const page = await browser.newPage();
  const pageResponse = await page.goto(origin);
  if (pageResponse.status() !== 200 || new URL(page.url()).origin !== origin)
    throw Error("Unexpected web endpoint");
  await page.exposeFunction("checkSessionFlags", async () => {
    const cookies = await page.context().cookies();
    if (cookies.length !== 2 || !cookies.every(c => c.secure && c.httpOnly && c.sameSite === "Strict"))
      throw Error("Unexpected session cookie policy");
  });
  const id = await page.evaluate(async ({ password, ticket, step, cert }) => {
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
    if (cert) await window.checkSessionFlags();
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
    // Leave one live login in the source to test backup exclusion.
    if (cert && step === 3) await call("login", { email: "lead@example.org", password });
    return ticket;
  }, input);
  console.log(id);
} finally {
  await browser.close();
}
