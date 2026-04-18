# Runbook: High CPU Usage

## Alert Name
`HighCPUUsage`

## Severity
Warning (>80%) / Critical (>95%)

## Description
CPU utilization on the host exceeds the defined threshold. This can indicate runaway processes, resource exhaustion, or insufficient capacity.

## Possible Causes
1. Runaway or stuck process consuming 100% of a single core
2. Memory pressure causing excessive swapping (CPU spent in kernel)
3. Sudden traffic spike overwhelming the service
4. Background jobs (backups, cron tasks) competing with production workload
5. Misconfigured thread pool (too many concurrent workers)
6. Garbage collection storm in JVM-based services
7. Infinite loop or deadlock in application code

## Diagnostic Steps
1. Run `top` or `htop` to identify the top CPU-consuming process (PID, command).
2. Check `ps aux --sort=-%cpu | head -20` for the process list sorted by CPU.
3. Review application logs for exceptions, timeouts, or retry loops.
4. Check recent deployments: `git log --oneline -10` or deployment history.
5. Inspect thread dumps for JVM applications: `jstack <pid>`.
6. Examine `/proc/<pid>/status` for context switches and thread count.
7. Check I/O wait: `iostat -x 1 5` — high iowait indicates disk bottleneck.

## Resolution Steps
1. **Immediate**: If a runaway process is identified, restart it: `systemctl restart <service>`.
2. **Traffic spike**: Enable rate limiting or scale horizontally (add instances).
3. **GC storm**: Increase heap size or tune GC settings in JVM flags.
4. **Background job conflict**: Reschedule cron jobs to off-peak hours.
5. **Code bug**: Roll back the last deployment if CPU spiked after a release.

## Escalation
If CPU does not decrease within 10 minutes after initial remediation, escalate to the on-call engineer and open a P1 incident.

## Related Alerts
- `HighMemoryUsage`
- `ServiceResponseTimeDegraded`
- `NodeNotReady`

## SLO Impact
Sustained CPU above 90% for more than 5 minutes may violate the latency SLO (p99 < 500ms).
