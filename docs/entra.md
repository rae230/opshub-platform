# Microsoft Entra ID pilot

OpsHub defaults to local accounts. Enabling Entra switches the entire installation to one Microsoft public-cloud tenant. Password login and registration close, including for administrators. Each approved Microsoft object ID maps to an existing active OpsHub user. Email addresses and Microsoft roles never grant OpsHub privileges.

## Before switching

1. Use an isolated HTTPS pilot with a dedicated database. Deploy matching API and web builds. The HTTP development desk and default Compose stack are unsuitable for this mode.
2. Verify the existing pilot accounts in **People**. Record the numeric ID of each approved account, including two administrators. Verify each directory object independently. Keep an authorized deployment operator available to recover from a mapping error.
3. Register a single-tenant **Web** application using the exact HTTPS root of the OpsHub web origin, including the trailing slash. Use the [Microsoft authorization code flow](https://learn.microsoft.com/en-us/entra/identity-platform/v2-oauth2-auth-code-flow). Leave implicit grants disabled. The API redeems the code using PKCE and a confidential client secret.
4. Restrict application assignments to the pilot group. Have the identity team configure and test [Conditional Access MFA](https://learn.microsoft.com/en-us/entra/identity/conditional-access/policy-all-users-mfa-strength) for the app. Verify applied policy and authentication details in Entra sign-in logs. OpsHub cannot attest that MFA was required by the tenant.

## API deployment configuration

Supply these values to every API replica through the deployment environment. Keep credentials in the deployment secret store. Never paste secrets into chat, source control or support tickets.

| Variable | Value |
|---|---|
| ENTRA_ENABLED | true |
| COOKIE_SECURE | true |
| ENTRA_TENANT | Directory tenant UUID |
| ENTRA_CLIENT | Application client UUID |
| ENTRA_SECRET | Current client secret value |
| ENTRA_REDIRECT | Registered origin such as https://ops.example.org/ |
| ENTRA_USERS | JSON object mapping [user object IDs](https://learn.microsoft.com/en-us/entra/identity-platform/id-token-claims-reference) to numeric local IDs, for example `{"11111111-1111-4111-8111-111111111111":42}` |

Review mappings before every rollout. Each local ID may appear once. Keep all replicas consistent. The application cannot check the mapping against the directory at startup. Provision accounts before the pilot. Automatic provisioning and team isolation are pending.

## Acceptance and recovery

- In a private browser choose **Continue with Microsoft Entra ID**. Check the assigned role, **Integration setup** sign-in mode and **Audit history**. Repeat with the second administrator. Confirm denied access for an unassigned identity, an unmapped member and an inactive account.
- Confirm the tenant enforces MFA and denies a user who fails the challenge. Capture only the result. Never record callback fragments, tokens or cookies.
- **Sign out** ends the OpsHub session. The Microsoft browser session may remain active. OpsHub sessions expire after one hour. Directory changes alone do not immediately revoke a session. For offboarding, deactivate the user in **People**, remove the mapping and revoke directory access.
- For recovery, restrict ingress before restoring a known-good mapping. Switching back to local login can re-enable existing passwords and unexpired local sessions. Review access, close registration and invalidate prior sessions through a coordinated session signing key rotation before reopening access.

Local tests use synthetic identities and signed fixtures. Live tenant acceptance is outstanding.
