// Loopback only. Generate an ephemeral certificate and pin it in the test browser.
import https from "node:https";
import http from "node:http";
import { readFileSync } from "node:fs";
const [key, cert] = process.argv.slice(2).map(path => readFileSync(path));
https.createServer({key, cert}, (req, res) => {
  const proxy = http.request({
    hostname: "127.0.0.1", port: 18083, path: req.url,
    method: req.method, headers: req.headers,
  }, upstream => {
    res.writeHead(upstream.statusCode, upstream.headers);
    upstream.pipe(res);
  });
  proxy.on("error", () => res.writeHead(502).end());
  req.pipe(proxy);
}).listen(18443, "127.0.0.1");
