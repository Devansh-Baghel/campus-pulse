# Demonstration and recovery guide

## Before the demonstration

Follow the root [README](../README.md) to start PostgreSQL or SQLite, the API and dashboard. Use one API worker. Set aside a disposable demo database: creating a simulation makes it the active session. The previous sessions remain stored and can be reopened from Configuration; reopening pauses playback. Open the dashboard at http://127.0.0.1:3000 and the API docs at http://127.0.0.1:8000/docs.

## Script

1. Create a new session with seed **1** and **20 assets**. The first 24 simulated hours are calibration; no readings are transmitted during that period. Assets initially have no injected fault.
2. Advance 60 minutes. Open PC 001 and show the latest reading, five sensor trends, health contributions and sampling interval. Sampling is adaptive, so points are not necessarily evenly spaced.
3. Pause playback if running. Inject a **severe** fault into PC 001, then advance another 60 minutes. Open Maintenance alerts: an alert should appear after the detector sees three consecutive flagged observations. Acknowledge it, then resolve it. The detector condition and maintenance status are independent.
4. Stop and restart the API with the same database URL. Refresh the dashboard: the session, history and alert status should remain; playback starts paused.
5. In Research analytics, start one seeded main study and export the completed JSON. The result is a computed simulation, not the paper's result. Full suites take longer; use a previously completed export if presentation time is limited.

A new session is required to inject a different scenario into the same asset. If playback stops unexpectedly, inspect the displayed error and API log. If the dashboard cannot connect, verify both services and ports 3000 and 8000. Browser WebSockets connect directly to port 8000 by default; `NEXT_PUBLIC_WS_URL` can override the URL at frontend build time.

## PostgreSQL backup and restore

Use PostgreSQL client tools compatible with the server. Supply connection credentials through your normal PostgreSQL environment or password prompt; avoid storing passwords in commands or committed files. Stop the API before restoring, and restore into a **new, empty** database; inspect it before switching the application to it.

```powershell
pg_dump --host 127.0.0.1 --port 5432 --username campus --format custom --file campus-backup.dump campus
createdb --host 127.0.0.1 --port 5432 --username campus campus_restore
pg_restore --host 127.0.0.1 --port 5432 --username campus --dbname campus_restore --no-owner campus-backup.dump
```

Point `DATABASE_URL` at `campus_restore`, start one API worker, and verify the active session, histories and alert status. Keep backups outside the project and test restores periodically. These commands have not been validated against a remote or production installation.

## Recovery and resume checks

Create another session, then use Configuration → Saved monitoring sessions → Reopen session to recover the first campus. In Research analytics, an interrupted, cancelled, or failed compatible job has a Resume job button. Completed seed/case units are retained. Older exports without engine provenance require a fresh run.
