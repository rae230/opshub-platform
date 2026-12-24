# API contract
See /openapi.json for schemas. Send X-OpsHub with value 1 on mutations. Use same-origin cookies under /api/v1. Register creates an inactive viewer. Use app.bootstrap once before enrollment, then PATCH /users/{uid} as admin to activate accounts and choose a role. Login returns the public profile. Refresh once per client at a time. Logout ends the session.

Active viewers can read all incidents and timelines. Operators can create and PUT complete incident edits. Severity and priority range from 1 (highest) through 4. Status moves from open to investigating to resolved, then open or archived. Archived tickets are immutable. Admins also manage other accounts and read /audit. The model assumes a single trusted team.

Use /live for process checks, /ready for schema connectivity and /metrics for internal scraping. Keep docs and metrics internal. Application logs include request IDs and route templates. Disable Uvicorn access logging if query text is sensitive.

## V2 incident desk
GET /api/v1/incidents/summary groups all incidents by status. Missing status keys indicate zero. Use assignment=mine or assignment=unassigned on the list endpoint with optional severity 1 through 4, status and q. The authenticated actor determines the mine filter.

POST /api/v1/incidents/{id}/comments accepts a JSON text field of 1–2000 characters after trimming. Operators and admins can add comments unless archived. Each comment is an append-only timeline event with the authenticated actor, also visible in the admin audit feed. Treat comments as visible to all active team members. Never include credentials. The existing events table needs no migration.
