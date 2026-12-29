# Running an IT service desk with OpsHub

A service desk lead can use one self-hosted workspace to assign incidents, review service targets and hand unresolved work to the next shift. Staff can use local accounts without repository access. See [company setup](company-setup.md) and [production acceptance](company-readiness.md).

## Shift handover

1. Open **Incidents** and expand **Service review by severity**. Start with S1 and check overdue, at-risk and unassigned counts.
2. Use the queue filters to find affected incidents. Assign an operator and record the next action in a comment. A deadline status and an ownership gap can describe the same incident. Do not add those columns together.
3. Refresh the queue and review remaining gaps with the next shift. Download the CSV for a dated service review. It contains targets and counts only. Treat operational totals as company information.

The report covers the entire current workspace, independent of queue filters and pagination. Active counts reflect the last refresh. Met and missed are cumulative. Unknown records lack a resolution timestamp. This report cannot establish monthly compliance or uptime. Separate deployments have separate reports.

## Enterprise rollout priorities

| Business question | Next acceptance test |
| --- | --- |
| Who responds when a critical ticket is ignored? | Demonstrate escalation to a designated responder, acknowledgement, retry and handoff during an outage. |
| Can departments safely share one installation? | Prove isolation for records, exports, search and approvals. Until then use [separate deployments](team-workspaces.md). |
| Can an auditor reproduce a monthly result? | Record reporting periods and target history and reconcile exports against incident events. |
| Can the service survive a site failure? | Restore off-host data on independent infrastructure and measure data loss and recovery time against agreed objectives. |

These are rollout goals. Record observed outcomes for each deployment before making service commitments.
