# Runbook: Database Connection Failed / Pool Exhausted

## Alert Name
`DatabaseConnectionFailed` / `DBConnectionPoolExhausted`

## Severity
Critical

## Description
The application cannot establish a connection to the database, or the connection pool is fully saturated and new requests are queued/rejected.

## Possible Causes
1. Database server is down or unreachable
2. Maximum connection limit reached on the database side (`max_connections`)
3. Connection leak in the application (connections not returned to pool)
4. Network issue between application and database host
5. Authentication failure (expired password, revoked credentials)
6. Database is under heavy load and accepting connections slowly
7. Firewall rule change blocking the application port

## Diagnostic Steps
1. Test connectivity: `pg_isready -h <db-host> -p 5432` (PostgreSQL) or `mysqladmin ping -h <db-host>`.
2. Check active connections: `SELECT count(*) FROM pg_stat_activity` or `SHOW STATUS LIKE 'Threads_connected'`.
3. Check `max_connections`: `SHOW max_connections` and compare to current count.
4. Review idle connections that are not in transaction: look for long-idle sessions.
5. Check application logs for the specific error message (authentication failure vs timeout vs refused).
6. Test network path: `telnet <db-host> <port>` or `nc -zv <db-host> <port>`.
7. Check DB server logs for errors: `/var/log/postgresql/postgresql.log`.

## Resolution Steps
1. **DB server down**: Follow DB restart runbook; check disk space and memory on DB host.
2. **Connection limit reached**: Kill idle connections (`pg_terminate_backend`), increase `max_connections` (requires restart).
3. **Connection leak**: Restart the application to reclaim leaked connections; apply fix to ensure proper connection closing.
4. **Auth failure**: Rotate credentials, update application secrets, redeploy.
5. **Network issue**: Verify security group / firewall rules, check routing tables.
6. **Pool exhaustion under load**: Temporarily reduce thread pool size to decrease connection demand.

## Escalation
If the database cannot be reached for more than 5 minutes, escalate to the DBA team immediately.

## Related Alerts
- `ServiceDown`
- `HighErrorRate5xx`
- `HighLatency`

## SLO Impact
Database unavailability directly causes service unavailability. Every minute of DB downtime counts against the availability SLO.
