// Exercise a previously bootstrapped operator. Keep credentials and cookies in memory.
import { readFileSync } from "node:fs";
const endpoint = "https://127.0.0.1:18443/api/v1/";
const headers = {"X-OpsHub":"1","Content-Type":"application/json"};
async function check(path, status, method="GET", body) {
  const result = await fetch(endpoint+path, {
    method, headers, body, redirect:"error", signal:AbortSignal.timeout(10000),
  });
  if (result.status !== status) throw Error(path+" returned "+result.status);
  return result;
}
const login = await check("login",200,"POST",JSON.stringify({
  email:"member@example.org",
  password:readFileSync(".tools/stage-member","utf8").trim(),
}));
const cookies = login.headers.getSetCookie();
if (cookies.length !== 2 || !cookies.every(c =>
  /; Secure/i.test(c) && /; HttpOnly/i.test(c) && /; SameSite=strict/i.test(c)
)) throw Error("Cookie flags missing");
headers.Cookie = cookies.map(c => c.split(";")[0]).join("; ");
if ((await (await check("me",200)).json()).role !== "operator") throw Error("Role mismatch");
await check("audit",403);
if (!(await (await check("incidents",200)).json()).length) throw Error("Missing fixture");
await check("logout",200,"POST");
await check("me",401);
console.log("HTTPS login, role boundary, retained incident and revocation passed");
