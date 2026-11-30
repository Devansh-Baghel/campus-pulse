# Web dashboard

Run `npm ci` and `npm run dev` here after starting the API as described in the [root README](../../README.md). The Next.js server proxies `/api/v1` to `API_URL` (default `http://127.0.0.1:8000`). The browser connects directly to the API WebSocket; set `NEXT_PUBLIC_WS_URL` before building if the default is unsuitable. The UI also polls as a fallback.

The dashboard displays simulated data, actual API histories, maintenance alerts and computed experiment results. Health and anomaly calculations remain in Python. See the [demo guide](../../docs/demo.md) and [research specification](../../docs/research-spec.md).
