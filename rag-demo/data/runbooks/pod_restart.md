# Runbook: Pod Restarting Frequently (CrashLoopBackOff)

## Alert Name
`PodRestartingFrequently` / `CrashLoopBackOff`

## Severity
Warning (>3 restarts/hour) / Critical (CrashLoopBackOff state)

## Description
A Kubernetes pod is restarting repeatedly, indicating the container crashes shortly after starting. Kubernetes backs off restart attempts exponentially until the pod enters CrashLoopBackOff.

## Possible Causes
1. Application startup failure (missing config, failed dependency connection)
2. OOM kill — container exceeds memory limit
3. Liveness probe failure (probe timeout too strict, slow startup)
4. Application crashes immediately due to unhandled exception
5. Missing or invalid environment variables / secrets
6. Readiness probe failing causing repeated pod replacements
7. Incompatible container image (wrong architecture, corrupted layer)

## Diagnostic Steps
1. Check pod status: `kubectl get pods -n <namespace>` and `kubectl describe pod <pod-name> -n <namespace>`.
2. View logs from the crashing container: `kubectl logs <pod-name> -n <namespace> --previous`.
3. Check OOM events: `kubectl describe pod <pod-name>` — look for "OOMKilled" in Last State.
4. Review events: `kubectl get events -n <namespace> --sort-by='.lastTimestamp'`.
5. Verify all required environment variables and secrets are mounted correctly.
6. Check liveness/readiness probe configuration in the deployment manifest.
7. Test the image locally: `docker run --env-file .env <image>`.

## Resolution Steps
1. **OOM Kill**: Increase memory limit in the deployment spec (`resources.limits.memory`).
2. **Config/secret missing**: Add the missing secret/configmap and redeploy.
3. **Probe too strict**: Add `initialDelaySeconds` to liveness probe or increase `timeoutSeconds`.
4. **Application crash**: Check logs for the exception, roll back or apply hotfix.
5. **Corrupted image**: Pull a fresh image from the registry, redeploy.
6. **Dependency failure on startup**: Fix the dependency (DB, config service) before starting the pod.

## Escalation
If CrashLoopBackOff cannot be resolved within 20 minutes, escalate to the owning team and consider routing traffic to a healthy replica or fallback service.

## Related Alerts
- `HighMemoryUsage`
- `ServiceDown`
- `DatabaseConnectionFailed`

## SLO Impact
CrashLoopBackOff reduces available replicas, degrading service reliability and potentially impacting availability SLO.
