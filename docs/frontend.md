# Browser workspace
From root activate Linux Node with . scripts/node.sh then npm ci --prefix frontend. Run the migrated backend from backend with COOKIE_SECURE=false .venv/bin/uvicorn app.main:app --port 8011 --no-access-log for loopback HTTP only. Run npm run dev --prefix frontend and open http://localhost:5173. Use the initial administrator created by python -m app.bootstrap, or request access and have an administrator enable it under People.

The Vite proxy forwards /api to the local server. JavaScript only keeps profile and incident data in React state. The browser sends HttpOnly cookies. A 401 triggers one shared refresh request per tab and one retry. Counts reflect the displayed page. Do not expose the development server publicly.

For browser testing install Playwright Chromium with npx playwright install chromium --only-shell from frontend. Supply Linux runtime libraries including NSS, NSPR and ALSA. From root run bash scripts/browser.sh with free ports 5173 and 8011. The test harness creates temporary credentials and isolated PostgreSQL. It intentionally exercises an administrator and a second approved operator.

The incident desk uses hash navigation. #incidents/1 opens a record after authentication. #people is restricted to administrators and #new to operators and administrators. The server checks permissions independently. Pagination requests one extra record to decide whether Next should be available.
