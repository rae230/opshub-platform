# Trust boundaries
Public input is untrusted. Pending accounts cannot log in. Admins must independently verify identities before activation because email ownership is not verified. The HTTP-only Strict cookies use Secure by default. No cross-origin grants are configured. Require X-OpsHub on writes so cross-origin form submissions fail. This does not protect against same-origin script execution. Never allow arbitrary credentialed origins.

Signed access expires within ten minutes. Sessions expire after one day. Rotation locks the login row. Reusing an old valid refresh JWT revokes the family, including when two legitimate tabs race. Serialize refresh attempts. Account policy changes invalidate existing sessions. Rotate JWT_SECRET to invalidate all tokens.

The development .env still holds owner credentials for migrations. Runtime connections use opshub_runtime when RUNTIME_PASSWORD is set. Separate credentials at the process boundary before deployment. The runtime cannot delete events but can insert them. Audit records are not tamper-proof. Review proxy trust and deploy TLS before exposure. Only local use is supported.

## Hardening review
API processes permit two simultaneous Argon2 operations. Each uses 64 MiB by default. Saturation returns 429 and Retry-After. Nginx limits login and registration to ten requests per minute per source with burst eight. This limit can group users behind the same proxy. NetworkPolicy permits web and the monitoring Prometheus pods to access API. Recheck the trust model before adding workloads to either namespace. Use distinct hostnames or browser profiles for Compose and kind because cookies are shared across ports.

Runtime images use pinned base digests. Alpine upgrades resolve current distribution fixes at build time. Treat the generated SBOM and image digest as deployment evidence. Do not assume identical image bytes after an uncached rebuild. Check all severity levels before production. Current high/critical checks cover application images, rendered workloads and reference infrastructure, not every upstream controller.
