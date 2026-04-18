# Runbook: Service Unavailable / Service Down

## Alert Name
`ServiceDown` / `HealthCheckFailed`

## Severity
Critical

## Description
The service health check endpoint returns non-2xx status or does not respond within the timeout period. The service is considered unavailable.

## Possible Causes
1. Application crash (unhandled exception, panic, segfault)
2. Port conflict (another process bound to the same port)
3. Failed dependency (database, external API) causing startup failure
4. Misconfiguration after deployment (wrong env variable, missing secret)
5. Disk full — application cannot write logs or temp files
6. Network partition (service unreachable from load balancer)
7. Container OOM killed and not restarted (crash loop)

## Diagnostic Steps
1. Check service status: `systemctl status <service>` or `kubectl get pods -n <namespace>`.
2. Inspect recent logs: `journalctl -u <service> -n 100 --no-pager` or `kubectl logs <pod> --previous`.
3. Verify the process is running: `pgrep -a <service-name>`.
4. Test the health endpoint manually: `curl -v http://localhost:<port>/health`.
5. Check disk space: `df -h` — verify no filesystem is at 100%.
6. Review environment variables and secrets: ensure all required configs are present.
7. Check dependency connectivity: `nc -zv <db-host> <db-port>`.

## Resolution Steps
1. **Application crash**: Restart service, examine stack trace in logs, roll back if caused by recent deploy.
2. **Port conflict**: Identify the conflicting process (`ss -tlnp | grep <port>`), stop it, restart service.
3. **Dependency failure**: If database is down, follow the DB runbook. If external API, enable circuit breaker.
4. **Disk full**: Free space by removing old logs or rotating (`logrotate`), then restart.
5. **Crash loop**: Increase resource limits or fix the underlying crash before re-enabling.
6. **Config issue**: Restore last known-good configuration, redeploy.

## Escalation
If service cannot be restored within 15 minutes, declare a P0 incident and notify the on-call manager.

## Related Alerts
- `HighErrorRate`
- `DatabaseConnectionFailed`
- `DiskSpaceCritical`

## SLO Impact
Any period of service unavailability counts against the availability budget (target: 99.9% per month = max 43.8 min downtime).
