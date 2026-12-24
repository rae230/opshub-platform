# API contract
See /openapi.json for schemas. Send X-OpsHub with value 1 on mutations. Use same-origin cookies under /api/v1. Register creates an inactive viewer. Use app.bootstrap once before enrollment, then PATCH /users/{uid} as admin to activate accounts and choose a role. Login returns the public profile. Refresh once per client at a time. Logout ends the session.

Active viewers can read all incidents and timelines. Operators can create and PUT complete incident edits. Severity and priority range from 1 (highest) through 4. Status moves from open to investigating to resolved, then open or archived. Archived tickets are immutable. Admins also manage other accounts and read /audit. The model assumes a single trusted team.

Use /live for process checks, /ready for schema connectivity and /metrics for internal scraping. Keep docs and metrics internal. Application logs include request IDs and route templates. Disable Uvicorn access logging if query text is sensitive.

## V2 incident desk
GET /api/v1/incidents/summary groups all incidents by status. Missing status keys indicate zero. Use assignment=mine or assignment=unassigned on the list endpoint with optional severity 1 through 4, status and q. The authenticated actor determines the mine filter.

POST /api/v1/incidents/{id}/comments accepts a JSON text field of 1–2000 characters after trimming. Operators and admins can add comments unless archived. Each comment is an append-only timeline event with the authenticated actor, also visible in the admin audit feed. Treat comments as visible to all active team members. Never include credentials. The existing events table needs no migration.

## Resolution SLA
GET /api/v1/incidents/analytics returns counts by SLA state, target hours, measured completion count, percentage met and mean seconds to resolution. All active users can read these team aggregates. GET /api/v1/incidents accepts service_level with on_track, at_risk, overdue, met, missed or unknown. List and detail records include sla and due_at. Times use the database clock.

The provisional SEV 1–4 targets are 1, 4, 24 and 72 continuous hours. Configure SLA_HOURS as a JSON array of four positive integers in backend/.env, or set slaHours in Helm and roll the API pods. Current severity and policy apply retroactively. The warning begins at 80% elapsed. Exactly at deadline is within target. Reopening keeps the creation time and starts counting again from that original timestamp. Resolved and archived incidents use the latest investigating-to-resolved system event. Comments cannot supply that timestamp. Missing completion history is unknown and excluded from both averages. Changing the event format requires updating app/sla.py and testing historical events.

These values support local triage. Contractual reporting would require immutable policy snapshots, structured transitions and explicit business hours.
