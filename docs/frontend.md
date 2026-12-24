# Browser workspace
From root activate Linux Node with . scripts/node.sh then npm ci --prefix frontend. Run the migrated backend from backend with COOKIE_SECURE=false .venv/bin/uvicorn app.main:app --port 8011 --no-access-log for loopback HTTP only. Run npm run dev --prefix frontend and open http://localhost:5173. Use the initial administrator created by python -m app.bootstrap, or request access and have an administrator enable it under People.

The Vite proxy forwards /api to the local server. JavaScript only keeps profile and incident data in React state. The browser sends HttpOnly cookies. A 401 triggers one shared refresh request per tab and one retry. Status cards show team totals across all pages. Search, status, assignment and severity narrow the queue only. Do not expose the development server publicly.

For browser testing install Playwright Chromium with npx playwright install chromium --only-shell from frontend. Supply Linux runtime libraries including NSS, NSPR and ALSA. From root run bash scripts/browser.sh with free ports 15173 and 18011. The test harness creates temporary credentials and isolated PostgreSQL. It intentionally exercises an administrator and a second approved operator.

The incident desk uses hash navigation. #incidents/1 opens a record after authentication. #people is restricted to administrators and #new to operators and administrators. The server checks permissions independently. Pagination requests one extra record to decide whether Next should be available.

## Portfolio demo
Complete the browser prerequisites above, then run from the repository root with ports 18011 and 15173 free.

```bash
OPSHUB_DEMO=1 bash scripts/browser.sh
```

The optional Playwright step uses the approved test operator to create four additional synthetic incidents through the API. It checks the five-row dashboard, verifies a resolved incident's timeline and checks horizontal overflow at 375 pixels. It replaces docs/images/desk.png and docs/images/timeline.png. Timestamps reflect the run. The harness uses temporary PostgreSQL and ignores STACK_URL in demo mode. Normal test runs do not generate screenshots.

## Resolution analytics
The dark summary strip covers the entire team across all pages. Compliance counts only measured completed incidents. The dashboard displays No results when there are none. Use Refresh to recalculate against the server clock. Select a resolution state and press Filter to narrow the queue. Incident details show the deadline in browser local time. The deadline reflects saved severity.
