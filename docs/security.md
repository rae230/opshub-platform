# Trust boundaries
Public input is untrusted. Pending accounts cannot log in. Admins must independently verify identities before activation because email ownership is not verified. The HTTP-only Strict cookies use Secure by default. No cross-origin grants are configured. Require X-OpsHub on writes so cross-origin form submissions fail. This does not protect against same-origin script execution. Never allow arbitrary credentialed origins.

Signed access expires within ten minutes. Sessions expire after one day. Rotation locks the login row. Reusing an old valid refresh JWT revokes the family, including when two legitimate tabs race. Serialize refresh attempts. Account policy changes invalidate existing sessions. Rotate JWT_SECRET to invalidate all tokens.

The development .env still holds owner credentials for migrations. Runtime connections use opshub_runtime when RUNTIME_PASSWORD is set. Separate credentials at the process boundary before deployment. The runtime cannot delete events but can insert them. Audit records are not tamper-proof. Review proxy trust and deploy TLS before exposure. Only local use is supported.

## Hardening review
API processes permit two simultaneous Argon2 operations. Each uses 64 MiB by default. Saturation returns 429 and Retry-After. Nginx limits login and registration to ten requests per minute per source with burst eight. This limit can group users behind the same proxy. NetworkPolicy permits web and the monitoring Prometheus pods to access API. Recheck the trust model before adding workloads to either namespace. Use distinct hostnames or browser profiles for Compose and kind because cookies are shared across ports.

Runtime images use pinned base digests. Alpine upgrades resolve current distribution fixes at build time. Treat the generated SBOM and image digest as deployment evidence. Do not assume identical image bytes after an uncached rebuild. Check all severity levels before production. Current high/critical checks cover application images, rendered workloads and reference infrastructure, not every upstream controller.

## V2.7 review

- Logout also revokes a valid access session if the refresh cookie is missing. The fallback locks the login row. Both cookie deletion headers preserve the scope and flags. Rotation and revocation depend on a live database. Session expiry does not remove old database rows automatically.
- Policy activation accepts only JSON booleans. Assignments reject booleans and non-positive IDs. tests/test_boundaries.py under backend checks these boundaries plus token substitution, expiry, logout, self-administration, invalid transitions and schema constraints.
- The CI publish job is isolated from PR code, receives only package write permission and loads the archive from its own workflow run. Digest checks help detect corruption. A compromised trusted runner could still modify both archive and checksum. Protect main and review workflow changes before enabling publication.
- A local PostgreSQL image scan found high and critical issues in Alpine packages and gosu. The hardened overlay updates Alpine packages, starts as UID 70 and omits gosu. CI and disposable tests use this overlay. Staging and both development database images were upgraded after recovery rehearsals. Recheck running image IDs and schedule a maintenance window with verified backups before future changes.
- This review covers the application and its deployment path. It does not certify third-party cluster controllers, OS security, external identity, multi-tenant isolation or incident log integrity.

## V4 browser boundaries

Serve the web interface and API from the same origin. Writes require the application header. When the browser supplies Sec-Fetch-Site, the API also requires same-origin. Requests from clients that omit this browser signal still need the application header and the endpoint's normal authentication and authorization. The signal is not an identity check.

The packaged Nginx web service limits forms and resource sharing to the same origin, disables embedded objects, suppresses referrer information and denies camera, microphone and geolocation use. Check these policies at the deployed edge because another proxy can change headers. Local Vite development does not use this Nginx configuration.
