# Web dashboard

Run `npm ci` and `npm run dev` here after starting the API as described in the [root README](../../README.md). The Next.js server proxies `/api/v1` to `API_URL` (default `http://127.0.0.1:8000`). The browser connects directly to the API WebSocket; set `NEXT_PUBLIC_WS_URL` before building if the default is unsuitable. The UI also polls as a fallback.

The dashboard displays simulated data, actual API histories, maintenance alerts and computed experiment results. Health and anomaly calculations remain in Python. See the [demo guide](../../docs/demo.md) and [research specification](../../docs/research-spec.md).

The workspace is organized around six tasks:

- **Overview:** inspect current device risk, outstanding maintenance, device mix, and health trends.
- **Devices:** search PCs and touchscreen boards, filter by type/location/risk, switch between lists and cards, and inspect sensor histories and health contributions.
- **Maintenance:** review active work or resolved records, add notes, acknowledge work, and resolve records independently of detector state.
- **Simulation lab:** choose a scenario, advance virtual time, then inspect the response. Scenario guidance explains what each change does.
- **Research:** run a quick seeded check or full evaluation, inspect saved jobs and computed metrics, resume unfinished work, and export results.
- **Sessions & settings:** reopen saved campuses or create a new session, with advanced research settings tucked into expandable sections.

The responsive navigation supports keyboard dismissal and focus containment. Forms retain visible labels, statuses include text, and loading/error/empty states explain the next step. Viewer access disables operator actions. Synthetic readings and hardware-validation limitations remain explicit throughout the workspace.

The default dev and build scripts explicitly use Webpack for environments where Turbopack cannot start its compiler subprocesses. `npm run build` and `npm run typecheck` remain the standard checks. The production server binds to loopback. When API tokens are configured, use the Workspace access form; the token is held in tab session storage and sent to the API.
