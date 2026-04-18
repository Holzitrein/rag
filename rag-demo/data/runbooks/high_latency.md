# Runbook: High Response Latency

## Alert Name
`HighLatency` / `ServiceResponseTimeDegraded`

## Severity
Warning (p95 > 500ms) / Critical (p99 > 2s)

## Description
Service response times exceed the defined percentile thresholds. Users experience slow responses, increasing the risk of timeouts and cascading failures.

## Possible Causes
1. Slow database queries (missing index, table lock, full scan)
2. N+1 query problem in ORM layer
3. External API call in the critical path is slow
4. High CPU causing request processing to slow down
5. Serialization/deserialization bottleneck for large payloads
6. Garbage collection pauses (JVM "stop the world" events)
7. Network latency between service components increased
8. Contention on shared resource (mutex, lock, queue)

## Diagnostic Steps
1. Identify affected endpoints using tracing (Jaeger/Zipkin) or APM tool.
2. Check database slow query log: `SELECT * FROM pg_stat_statements ORDER BY total_time DESC LIMIT 20`.
3. Measure external API response time separately to isolate the bottleneck.
4. Review CPU and GC metrics for correlation with latency spikes.
5. Check for lock contention: `SELECT * FROM pg_locks JOIN pg_stat_activity USING (pid)`.
6. Profile the application if latency is not traceable to external calls.
7. Review recent code changes (new serialization logic, additional API calls added).

## Resolution Steps
1. **Slow query**: Add missing index, rewrite query, or add query cache.
2. **N+1 queries**: Use eager loading / JOIN instead of per-row fetches.
3. **External API slow**: Implement async call, increase timeout, use cached response.
4. **GC pauses**: Tune GC settings, upgrade JVM, reduce heap object churn.
5. **CPU bottleneck**: Scale horizontally or address CPU root cause (see HighCPU runbook).
6. **Lock contention**: Review and optimize locking strategy, reduce transaction scope.

## Escalation
If p99 latency exceeds 5 seconds for more than 10 minutes, escalate to P1.

## Related Alerts
- `HighCPUUsage`
- `DatabaseSlowQueries`
- `HighErrorRate5xx`

## SLO Impact
Latency SLO: p99 < 500ms. Sustained high latency degrades user experience and may trigger client-side timeouts.
