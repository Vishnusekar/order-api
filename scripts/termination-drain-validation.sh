#!/usr/bin/env bash
set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${repo_root}"

for command in kubectl python3; do
  if ! command -v "${command}" >/dev/null 2>&1; then
    printf 'Required command not found: %s\n' "${command}" >&2
    exit 1
  fi
done

name="order-api-drain-$(date -u +%Y%m%d%H%M%S)-$$"
label="${name}"
deployment="${name}"
service="${name}-svc"
client_pod="${name}-client"
configmap="${name}-code"
request_id="${name}"
namespace="$(kubectl config view --minify -o jsonpath='{.contexts[0].context.namespace}' 2>/dev/null || true)"
namespace="${namespace:-default}"
image="${ORDER_API_IMAGE:-$(kubectl get deployment order-api -o jsonpath='{.spec.template.spec.containers[0].image}' 2>/dev/null || true)}"
if [[ -z "${image}" ]]; then
  printf 'Set ORDER_API_IMAGE or deploy order-api before running this test.\n' >&2
  exit 1
fi

evidence_dir="${DRAIN_EVIDENCE_DIR:-${TMPDIR:-/tmp}/${name}-evidence}"
mkdir -p "${evidence_dir}"
printf 'Evidence directory: %s\nImage: %s\nNamespace: %s\n' \
  "${evidence_dir}" "${image}" "${namespace}" | tee "${evidence_dir}/run.txt"

log_follow_pid=""
request_exec_pid=""
cleanup() {
  local status=$?
  local cleanup_failed=0
  trap - EXIT
  if [[ -n "${log_follow_pid}" ]]; then
    kill "${log_follow_pid}" 2>/dev/null || true
    wait "${log_follow_pid}" 2>/dev/null || true
  fi
  if [[ -n "${request_exec_pid}" ]]; then
    kill "${request_exec_pid}" 2>/dev/null || true
    wait "${request_exec_pid}" 2>/dev/null || true
  fi
  if ! kubectl delete deployment "${deployment}" --ignore-not-found --wait=true \
    --timeout=45s >/dev/null; then
    printf 'Cleanup failed for Deployment/%s.\n' "${deployment}" >&2
    cleanup_failed=1
  fi
  if ! kubectl delete service "${service}" --ignore-not-found --wait=true \
    --timeout=45s >/dev/null; then
    printf 'Cleanup failed for Service/%s.\n' "${service}" >&2
    cleanup_failed=1
  fi
  if ! kubectl delete pod "${client_pod}" --ignore-not-found --wait=true \
    --timeout=45s >/dev/null; then
    printf 'Cleanup failed for Pod/%s.\n' "${client_pod}" >&2
    cleanup_failed=1
  fi
  if ! kubectl delete configmap "${configmap}" --ignore-not-found >/dev/null; then
    printf 'Cleanup failed for ConfigMap/%s.\n' "${configmap}" >&2
    cleanup_failed=1
  fi
  if [[ ${cleanup_failed} -ne 0 ]]; then
    printf 'Temporary resources may remain; inspect evidence and clean up names listed above.\n' >&2
    if [[ ${status} -eq 0 ]]; then
      status=1
    fi
  fi
  if [[ ${status} -ne 0 ]]; then
    printf 'Termination demonstration failed; evidence retained at %s\n' "${evidence_dir}" >&2
  fi
  exit "${status}"
}
trap cleanup EXIT

kubectl create configmap "${configmap}" \
  --from-file=drain_test_app.py=scripts/drain_test_app.py \
  --from-file=drain_test_client.py=scripts/drain_test_client.py \
  --dry-run=client -o yaml | kubectl apply -f -

cat >"${evidence_dir}/resources.yaml" <<EOF
apiVersion: apps/v1
kind: Deployment
metadata:
  name: ${deployment}
spec:
  replicas: 2
  selector:
    matchLabels:
      app: ${label}
  template:
    metadata:
      labels:
        app: ${label}
    spec:
      terminationGracePeriodSeconds: 30
      securityContext:
        runAsNonRoot: true
        runAsUser: 10001
        runAsGroup: 10001
        seccompProfile:
          type: RuntimeDefault
      containers:
        - name: order-api
          image: '${image}'
          imagePullPolicy: IfNotPresent
          command:
            - python
            - -m
            - uvicorn
            - drain_test_app:app
            - --app-dir
            - /opt/drain-test
            - --host
            - 0.0.0.0
            - --port
            - "8000"
          env:
            - name: POD_NAME
              valueFrom:
                fieldRef:
                  fieldPath: metadata.name
          ports:
            - name: http
              containerPort: 8000
          resources:
            requests:
              cpu: 100m
              memory: 128Mi
            limits:
              cpu: 500m
              memory: 256Mi
          securityContext:
            allowPrivilegeEscalation: false
            runAsNonRoot: true
            runAsUser: 10001
            runAsGroup: 10001
            readOnlyRootFilesystem: true
            capabilities:
              drop:
                - ALL
          readinessProbe:
            httpGet:
              path: /health
              port: 8000
            initialDelaySeconds: 2
            periodSeconds: 2
            timeoutSeconds: 1
            failureThreshold: 3
          livenessProbe:
            httpGet:
              path: /health
              port: 8000
            initialDelaySeconds: 2
            periodSeconds: 5
            timeoutSeconds: 1
            failureThreshold: 3
          volumeMounts:
            - name: test-code
              mountPath: /opt/drain-test
              readOnly: true
      volumes:
        - name: test-code
          configMap:
            name: ${configmap}
            defaultMode: 0444
---
apiVersion: v1
kind: Service
metadata:
  name: ${service}
spec:
  type: ClusterIP
  selector:
    app: ${label}
  ports:
    - name: http
      port: 80
      targetPort: 8000
---
apiVersion: v1
kind: Pod
metadata:
  name: ${client_pod}
  labels:
    app: ${label}-client
spec:
  restartPolicy: Never
  securityContext:
    runAsNonRoot: true
    runAsUser: 10001
    runAsGroup: 10001
    seccompProfile:
      type: RuntimeDefault
  containers:
    - name: client
      image: '${image}'
      imagePullPolicy: IfNotPresent
      command:
        - python
        - -c
        - import time; time.sleep(3600)
      resources:
        requests:
          cpu: 50m
          memory: 64Mi
        limits:
          cpu: 250m
          memory: 128Mi
      securityContext:
        allowPrivilegeEscalation: false
        runAsNonRoot: true
        runAsUser: 10001
        runAsGroup: 10001
        readOnlyRootFilesystem: true
        capabilities:
          drop:
            - ALL
      volumeMounts:
        - name: test-code
          mountPath: /opt/drain-test
          readOnly: true
  volumes:
    - name: test-code
      configMap:
        name: ${configmap}
        defaultMode: 0444
EOF

kubectl apply -f "${evidence_dir}/resources.yaml"
kubectl rollout status "deployment/${deployment}" --timeout=120s
kubectl wait --for=condition=Ready "pod/${client_pod}" --timeout=120s

target_line="$(kubectl get pods -l "app=${label}" -o jsonpath='{.items[0].metadata.name}{" "}{.items[0].status.podIP}')"
read -r target_pod target_ip <<<"${target_line}"
service_ip="$(kubectl get service "${service}" -o jsonpath='{.spec.clusterIP}')"
if [[ -z "${target_pod}" || -z "${target_ip}" || -z "${service_ip}" ]]; then
  printf 'Could not resolve target Pod or Service addresses.\n' >&2
  exit 1
fi
printf 'Target Pod: %s\nTarget Pod IP: %s\nService IP: %s\n' \
  "${target_pod}" "${target_ip}" "${service_ip}" | tee -a "${evidence_dir}/run.txt"
kubectl get pod "${target_pod}" -o yaml >"${evidence_dir}/target-pod-before.yaml"
kubectl get service "${service}" -o yaml >"${evidence_dir}/service-before.yaml"

kubectl logs --timestamps --follow "${target_pod}" -c order-api \
  >"${evidence_dir}/application.log" 2>&1 &
log_follow_pid=$!
kubectl exec "${client_pod}" -- \
  python -u /opt/drain-test/drain_test_client.py \
  request "http://${target_ip}:8000/orders" "${request_id}" \
  >"${evidence_dir}/request.log" 2>&1 &
request_exec_pid=$!

start_deadline=$((SECONDS + 30))
until grep -Fq '"event": "request_started"' "${evidence_dir}/application.log" \
  && grep -Fq "\"request_id\": \"${request_id}\"" "${evidence_dir}/application.log"; do
  if ! kill -0 "${request_exec_pid}" 2>/dev/null; then
    wait "${request_exec_pid}" || true
    cat "${evidence_dir}/request.log" >&2
    printf 'Client exited before the application logged request start.\n' >&2
    exit 1
  fi
  if (( SECONDS >= start_deadline )); then
    printf 'Timed out waiting for application request-start evidence.\n' >&2
    exit 1
  fi
  sleep 0.1
done
printf 'Application confirmed request active at %s\n' "$(date -u +%Y-%m-%dT%H:%M:%S.%NZ)" \
  | tee -a "${evidence_dir}/run.txt"

printf 'kubectl delete issued at %s\n' "$(date -u +%Y-%m-%dT%H:%M:%S.%NZ)" \
  | tee "${evidence_dir}/termination-command.txt"
kubectl delete pod "${target_pod}" --grace-period=30 --wait=false \
  | tee -a "${evidence_dir}/termination-command.txt"

deletion_deadline=$((SECONDS + 10))
deletion_timestamp=""
while [[ -z "${deletion_timestamp}" ]] && (( SECONDS < deletion_deadline )); do
  pod_json="$(kubectl get pod "${target_pod}" -o json 2>/dev/null || true)"
  deletion_timestamp="$(python3 -c 'import json,sys; print(json.loads(sys.stdin.read()).get("metadata", {}).get("deletionTimestamp", ""))' \
    <<<"${pod_json}" 2>/dev/null || true)"
  sleep 0.1
done
if [[ -z "${deletion_timestamp}" ]]; then
  printf 'Could not capture Kubernetes Pod deletionTimestamp.\n' >&2
  exit 1
fi
printf '%s\n' "${deletion_timestamp}" >"${evidence_dir}/pod-termination-deadline.txt"
printf 'Pod deletion deadline (metadata.deletionTimestamp): %s\n' \
  "${deletion_timestamp}" | tee -a "${evidence_dir}/run.txt"

slice_deadline=$((SECONDS + 15))
slice_ready=false
while (( SECONDS < slice_deadline )); do
  slices="$(kubectl get endpointslices \
    -l "kubernetes.io/service-name=${service}" -o json)"
  if python3 -c '
import json, sys
target = sys.argv[1]
data = json.load(sys.stdin)
endpoints = [endpoint for item in data["items"] for endpoint in item.get("endpoints", [])]
target_ready = any(
    target in endpoint.get("addresses", [])
    and (endpoint.get("conditions", {}).get("ready") is True)
    for endpoint in endpoints
)
other_ready = any(
    target not in endpoint.get("addresses", [])
    and endpoint.get("conditions", {}).get("ready") is True
    for endpoint in endpoints
)
raise SystemExit(0 if not target_ready and other_ready else 1)
' "${target_ip}" <<<"${slices}"; then
    slice_ready=true
    printf '%s\n' "${slices}" >"${evidence_dir}/endpointslices-during-termination.json"
    break
  fi
  sleep 0.2
done
if [[ "${slice_ready}" != true ]]; then
  printf '%s\n' "${slices}" >"${evidence_dir}/endpointslices-during-termination.json"
  printf 'EndpointSlice did not remove the terminating Pod from ready Service endpoints.\n' >&2
  exit 1
fi
printf 'EndpointSlice excluded terminating Pod from ready endpoints at %s\n' \
  "$(date -u +%Y-%m-%dT%H:%M:%S.%NZ)" | tee -a "${evidence_dir}/run.txt"

kubectl exec "${client_pod}" -- \
  python -u /opt/drain-test/drain_test_client.py \
  service "http://${service_ip}/orders" "${target_pod}" 8 \
  >"${evidence_dir}/service-routing.log" 2>&1
printf 'Eight new Service requests succeeded without reaching %s.\n' "${target_pod}" \
  | tee -a "${evidence_dir}/run.txt"

request_deadline=$((SECONDS + 35))
while kill -0 "${request_exec_pid}" 2>/dev/null && (( SECONDS < request_deadline )); do
  sleep 0.2
done
if kill -0 "${request_exec_pid}" 2>/dev/null; then
  kill "${request_exec_pid}" 2>/dev/null || true
  printf 'Timed out waiting for held client request; inspect request.log.\n' >&2
  exit 1
fi
set +e
wait "${request_exec_pid}"
request_status=$?
set -e
request_exec_pid=""
if [[ ${request_status} -ne 0 ]]; then
  printf 'Held request failed with client exit status %s.\n' "${request_status}" >&2
  exit 1
fi

if [[ -n "${log_follow_pid}" ]]; then
  wait "${log_follow_pid}" || true
  log_follow_pid=""
fi
kubectl get events --field-selector "involvedObject.name=${target_pod}" \
  --sort-by=.lastTimestamp -o json >"${evidence_dir}/pod-events.json" || true
kubectl get pods -l "app=${label}" -o wide >"${evidence_dir}/pods-after-termination.txt"
kubectl get endpointslices -l "kubernetes.io/service-name=${service}" -o json \
  >"${evidence_dir}/endpointslices-after.json"

python3 - \
  "${evidence_dir}/application.log" \
  "${evidence_dir}/request.log" \
  "${evidence_dir}/pod-termination-deadline.txt" \
  "${evidence_dir}/pod-events.json" <<'PY'
import json
import sys
from datetime import datetime

app_log, request_log, deadline_file, events_file = sys.argv[1:]
app_text = open(app_log, encoding="utf-8").read()
request_text = open(request_log, encoding="utf-8").read()
app_events = []
sigterm_timestamp = None
for line in app_text.splitlines():
    log_timestamp, separator, content = line.partition(" ")
    if not separator:
        content = line
    if content.startswith("{") and '"event":' in content:
        app_events.append(json.loads(content))
    if "INFO:     Shutting down" in content:
        sigterm_timestamp = log_timestamp
started = next((event for event in app_events if event["event"] == "request_started"), None)
completed = next((event for event in app_events if event["event"] == "request_completed"), None)
if not started or not completed or sigterm_timestamp is None:
    raise SystemExit("Application request start/completion evidence is incomplete.")
if started.get("body_bytes", 0) <= 0:
    raise SystemExit("Application did not confirm receiving the request body before the hold.")
if not any(event["event"] == "application_shutdown" for event in app_events):
    raise SystemExit("Test application shutdown log is missing.")
if "Application shutdown complete" not in app_text:
    raise SystemExit("Application/Uvicorn shutdown completion logs are missing.")
events_document = json.load(open(events_file, encoding="utf-8"))
killing = next(
    (event for event in events_document["items"] if event.get("reason") == "Killing"),
    None,
)
if killing is None:
    raise SystemExit("Kubernetes Pod termination events do not include a Killing event.")
termination_event_timestamp = (
    killing.get("eventTime")
    or killing.get("firstTimestamp")
    or killing["metadata"]["creationTimestamp"]
)
events = [json.loads(line) for line in request_text.splitlines() if line.startswith("{")]
response = next((event for event in events if event["event"] == "request_completed"), None)
if response is None or response.get("status") != 201:
    raise SystemExit("Held request did not capture successful HTTP 201 response.")
termination_deadline = datetime.fromisoformat(
    open(deadline_file, encoding="utf-8").read().strip().replace("Z", "+00:00")
)
sigterm_received = datetime.fromisoformat(sigterm_timestamp.replace("Z", "+00:00"))
request_started = datetime.fromisoformat(started["timestamp"])
request_completed = datetime.fromisoformat(completed["timestamp"])
if not request_started < sigterm_received < request_completed:
    raise SystemExit("Evidence does not show termination while the request was active.")
if request_completed > termination_deadline:
    raise SystemExit("Request completed after the Pod's Kubernetes termination deadline.")
elapsed = (request_completed - sigterm_received).total_seconds()
if elapsed > 30:
    raise SystemExit(f"Request completed {elapsed:.3f}s after SIGTERM, beyond the 30s grace period.")
print(f"Verified: HTTP {response['status']}; accepted request was active at SIGTERM.")
print(f"Verified: Uvicorn received SIGTERM at {sigterm_timestamp}.")
print(f"Verified: Kubernetes Killing event at {termination_event_timestamp}.")
print(f"Verified: request completed {elapsed:.3f}s after SIGTERM (grace: 30s).")
print(f"Verified: request completed before Pod deadline {termination_deadline.isoformat()}.")
PY

printf 'T035 termination demonstration passed. Full evidence: %s\n' "${evidence_dir}" \
  | tee -a "${evidence_dir}/run.txt"
