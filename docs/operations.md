# Local operations and optional integrations

Run one API process against a database. Playback, experiment scheduling, and webhook delivery are coordinated in process. Token authentication and persistent events do not make multiple API workers safe.

## Access tokens

By default the app remains a local simulation with authentication disabled. To require authentication, set `CAMPUS_API_TOKENS` in the API process environment to a JSON object mapping distinct random tokens to `viewer` or `operator`. Generate tokens with a cryptographically secure generator, use at least 32 characters, and keep the configuration out of Git. Invalid or empty configured token maps stop startup.

Viewers can read sessions, assets, histories, events, and experiment results. Operators can also create/activate sessions, control playback, inject scenarios, manage alerts, and run/cancel/resume experiments. All roles share the same workspace; there is no per-user or tenant isolation. Rotate or revoke tokens by changing the environment and restarting the API.

HTTP clients send `Authorization: Bearer <token>`. `/healthz` and `/api/v1/access` are public; the latter reports authentication mode and the role of a supplied valid token, never token values. WebSocket clients send `{"token":"<token>"}` as their first message within five seconds when authentication is enabled. Tokens are not sent in URLs.

The dashboard's Workspace access form stores a token in the current tab's session storage. Sign out removes it. API authorization remains authoritative even when a viewer sees a mutation button. A browser tab with an existing WebSocket reconnects within a few seconds after signing in. For any deployment beyond loopback, TLS termination, secret management, token lifecycle policies, and a security review are still required; this is not a full identity system.

## Monitoring event replay

`GET /api/v1/event-log?after=0&limit=100` returns events ordered by monotonically increasing ID and a `next_after` cursor. IDs may have gaps. Consumers persist the cursor only after processing a page and deduplicate by ID after retries. Empty pages return the existing cursor.

Events cover session creation, simulation mutations, session activation, and alert lifecycle changes. They commit atomically with the corresponding state. Experiment progress and each individual reading are not event-log entries. Event history starts with migration 0002; older observations and alerts are not backfilled. WebSockets remain lightweight snapshot invalidations; clients requiring replay use this HTTP log. No event retention/deletion policy is currently implemented.

## Alert webhooks

Set `CAMPUS_ALERT_WEBHOOK_URL` to an operator-controlled HTTPS endpoint to enable the outbox. Optionally set `CAMPUS_ALERT_WEBHOOK_TOKEN` for a bearer credential. URLs with embedded credentials, fragments, or non-HTTPS schemes are rejected, and redirects are not followed. Without a URL, delivery is disabled and nothing is transmitted.

The receiver gets an `alert.created` event with event ID, session ID, UTC creation time, and alert payload. Only alert creation is delivered externally. Each request includes an `Idempotency-Key` derived from the session and event ID. Delivery is **at least once**: a crash after receiver acceptance but before recording success can cause a duplicate. The receiver must deduplicate.

Failures retry with exponential backoff capped at one hour; attempt counts and retry times persist in the database. Requests time out after five seconds. Pending alerts created since migration 0002, including alerts created while delivery was disabled, are eligible when a URL is configured. Changing destinations does not replay already-delivered alerts. No external provider was configured during verification; tests use a fake sender to exercise success, failure, retry, and disabled mode.

## Experiment recovery and archives

Use Resume job in Research analytics or `POST /api/v1/experiments/{id}/resume` for interrupted, cancelled, or failed jobs. Completed seed/case units are reused; an interrupted unit restarts from the beginning. Only one experiment runs at a time. Engine source hashes, dependency versions, and algorithm parameters must match; old results without provenance require a new job.

For the scenario CLI, repeat the original ordered seeds and output path with `--resume`. A different seed list, malformed checkpoint, or incompatible provenance is rejected. Use only one scenario writer per output file. Checkpoints replace the output atomically after each complete unit; existing files are not overwritten without explicit resume.

```sh
uv run python -m scripts.run_scenarios --seeds 31 --output output/scenarios-example.json
uv run python -m scripts.run_scenarios --seeds 31 --output output/scenarios-example.json --resume
uv run python scripts/archive_results.py output/scenarios-example.json --output output/scenarios-example.zip
```

Archives contain input JSON and a SHA-256 manifest with the environment and Git state at archive time. Embedded result provenance describes the computation environment. Archive creation refuses to overwrite an existing ZIP. Preserve archives separately when sharing results because `output/` and `tmp/` are ignored by Git.
