# Runbook: High Memory Usage

## Alert Name
`HighMemoryUsage`

## Severity
Warning (>75%) / Critical (>90%)

## Description
Memory utilization on the host or container exceeds threshold. May lead to OOM kills, swap thrashing, and service unavailability.

## Possible Causes
1. Memory leak in application code (objects not released)
2. Cache growing unbounded (no eviction policy configured)
3. Large dataset loaded into memory (ETL job, bulk import)
4. Connection pool leak (database/Redis connections not released)
5. Memory fragmentation in long-running processes
6. Insufficient container memory limits for the actual workload

## Diagnostic Steps
1. Check memory breakdown: `free -h` and `cat /proc/meminfo`.
2. Identify top memory consumers: `ps aux --sort=-%mem | head -20`.
3. For Java services, check heap usage: `jmap -heap <pid>` or JMX metrics.
4. Check for OOM events in kernel log: `dmesg | grep -i oom`.
5. Review application metrics: heap used, GC frequency, cache size.
6. Check Redis/DB connection counts if connection pool leak is suspected.
7. Monitor memory growth rate: if linear, likely a leak; if sudden, likely a load spike.

## Resolution Steps
1. **Immediate leak**: Restart the affected service to reclaim memory.
2. **Cache eviction**: Configure `maxmemory-policy` in Redis or set cache TTL.
3. **OOM risk**: Lower the number of worker threads or reduce batch sizes.
4. **Connection leak**: Apply hotfix to ensure connections are properly closed; restart service.
5. **Limit mismatch**: Adjust container memory limits in Kubernetes manifest and redeploy.

## Escalation
If memory continues to grow after restart or if OOM kill occurs, escalate to the owning team. Collect heap dump before restart: `jmap -dump:format=b,file=heap.hprof <pid>`.

## Related Alerts
- `OOMKillDetected`
- `HighCPUUsage`
- `PodRestartingFrequently`

## SLO Impact
OOM kill causes service downtime, directly impacting availability SLO (99.9% uptime target).
