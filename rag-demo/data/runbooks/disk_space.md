# Runbook: Disk Space Critical

## Alert Name
`DiskSpaceCritical`

## Severity
Warning (>80%) / Critical (>95%)

## Description
Available disk space on the host has fallen below the critical threshold. At 100% disk usage, services will fail to write logs, create temp files, or store data.

## Possible Causes
1. Log files accumulating without rotation (logrotate misconfigured or not running)
2. Application generating large temporary files not cleaned up
3. Database data growth exceeding available capacity
4. Core dump files filling the disk
5. Container image layer cache growing on Docker hosts
6. Backup files stored locally without cleanup policy

## Diagnostic Steps
1. Check overall disk usage: `df -h`.
2. Find the largest directories: `du -sh /* 2>/dev/null | sort -rh | head -20`.
3. Find large files: `find / -type f -size +500M 2>/dev/null`.
4. Check log directory size: `du -sh /var/log/*`.
5. List core dump files: `ls -lh /var/crash /tmp/*.core 2>/dev/null`.
6. Check Docker disk usage: `docker system df`.

## Resolution Steps
1. **Log accumulation**: Run `logrotate -f /etc/logrotate.conf`; remove old compressed logs older than 30 days.
2. **Large temp files**: Identify and remove with `find /tmp -mtime +1 -delete`.
3. **Core dumps**: Remove stale core files after extracting stack traces for analysis.
4. **Database growth**: Archive or purge old data; expand volume if capacity is genuinely needed.
5. **Docker cache**: Run `docker system prune -af` on non-production nodes.
6. **Emergency space**: Remove the largest non-essential file immediately to restore service.

## Escalation
If disk reaches 100% and service is impacted, treat as P1. Contact the infrastructure team if additional volume is needed.

## Related Alerts
- `ServiceDown`
- `LoggingPipelineFailed`

## SLO Impact
Disk full directly causes service failures. Prevention is critical — this alert should never reach the critical threshold in a well-maintained system.
