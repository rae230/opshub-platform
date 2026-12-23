# Trust boundaries
Public input is untrusted. Pending accounts cannot log in. Admins must independently verify identities before activation because email ownership is not verified. The HTTP-only Strict cookies use Secure by default. No cross-origin grants are configured. Require X-OpsHub on writes so cross-origin form submissions fail. This does not protect against same-origin script execution. Never allow arbitrary credentialed origins.

Signed access expires within ten minutes. Sessions expire after one day. Rotation locks the login row. Reusing an old valid refresh JWT revokes the family, including when two legitimate tabs race. Serialize refresh attempts. Account policy changes invalidate existing sessions. Rotate JWT_SECRET to invalidate all tokens.

The development .env still holds owner credentials for migrations. Runtime connections use opshub_runtime when RUNTIME_PASSWORD is set. Separate credentials at the process boundary before deployment. The runtime cannot delete events but can insert them. Audit records are not tamper-proof. Add authentication rate and concurrency limits before exposure. Only local use is supported.
