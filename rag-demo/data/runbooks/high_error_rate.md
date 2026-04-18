# Runbook: High Error Rate (5xx)

## Alert Name
`HighErrorRate5xx`

## Severity
Warning (>1%) / Critical (>5%)

## Description
The percentage of HTTP 5xx responses returned by the service exceeds the defined threshold over the evaluation window (5 minutes).

## Possible Causes
1. Upstream dependency (database, cache, third-party API) returning errors
2. Application bug introduced by recent deployment
3. Resource exhaustion (thread pool saturated, connection pool exhausted)
4. Timeout errors caused by slow dependencies
5. Invalid request data reaching internal processing (incomplete input validation)
6. Partial deployment with incompatible code versions running simultaneously

## Diagnostic Steps
1. Check error rate breakdown by endpoint in the monitoring dashboard.
2. Inspect application logs for exception stack traces: `grep -i "error\|exception\|500" app.log | tail -100`.
3. Check upstream dependency status (database, Redis, external APIs).
4. Review recent deployments in the last 1 hour.
5. Check thread pool saturation metrics (active threads vs pool size).
6. Look for specific error codes to identify the failure type (timeout, connection refused, NullPointer, etc.).
7. Verify DB connection pool: `SHOW STATUS LIKE 'Threads_connected'` (MySQL) or equivalent.

## Resolution Steps
1. **Dependency failure**: Enable fallback/default response, fix or wait for dependency recovery.
2. **Recent deployment**: Roll back to the previous version if error rate spiked after release.
3. **Thread pool exhaustion**: Increase pool size (short-term), reduce response times (long-term).
4. **Timeout cascade**: Implement or lower timeout values, add circuit breaker.
5. **DB connection exhaustion**: Restart connection pool, tune `max_connections`, review slow queries.

## Escalation
If error rate exceeds 10% for more than 5 minutes, escalate to P1 and notify the product team.

## Related Alerts
- `HighLatency`
- `DatabaseSlowQueries`
- `UpstreamServiceDegraded`

## SLO Impact
Error rate SLO target: < 0.1% of requests should result in 5xx. Sustained 1% error rate burns the error budget within hours.
