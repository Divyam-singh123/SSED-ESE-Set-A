# Online Bookstore deployment

Name and university roll number: fill in before submission.
Docker Hub links: paste the two links printed by setup.ps1.
Evidence: see evidence/ after verification.

## Reproduce on a local lab cluster

Use a fresh fork of Set A with the supplied source, Git, Windows PowerShell, Docker Desktop in Linux container mode, kubectl and Minikube. Create public Docker Hub repositories bookstore-api and bookstore-web. From the repository root run:

~~~powershell
minikube start --driver=docker
kubectl config current-context
docker login
powershell -NoProfile -ExecutionPolicy Bypass -File .\setup.ps1 -Hub YOUR_DOCKER_ID
powershell -NoProfile -ExecutionPolicy Bypass -File .\ports.ps1
~~~

Check the context is minikube before deploying. The script applies individual manifests under deploy/, generates the book-auth Secret once, provisions monitoring from monitoring/, builds and pushes both v1 images, waits for PostgreSQL and starts the application. Never apply secret.example.yaml or commit real credentials. Keep all four forwarding windows open. If rebuilding changed images, choose a fresh tag in setup.ps1 and deploy/app.yaml to avoid a cached v1.

React uses relative URLs through Nginx to backend:3000. Express reads DATABASE_URL assembled from Secret and ConfigMap values and connects to postgres:5432. PostgreSQL stores its catalogue on pgdata. Demo orders return HTTP 201 and are not persisted. The frontend is a NodePort Service. These local URLs work with the forwards running on the cluster host.

## Verification

- Run kubectl -n bookstore get pods,svc,pvc and check five Ready pods and a Bound claim.
- http://localhost:8080 shows the catalogue. Click Place demo order and capture the confirmation.
- http://localhost:3001/health should report ok. Check http://localhost:3001/metrics for http_requests_total and process_cpu_seconds_total.
- http://localhost:9090/targets should show backend and cadvisor UP. The node scrape uses nodes/metrics access and skips kubelet certificate validation for this isolated lab only.
- At http://localhost:9090/query run the first three expressions in monitoring/queries.txt separately after at least two scrapes. Capture each result. They measure average requests per second over five minutes, cumulative counts by HTTP status since process start, and total CPU cores used by bookstore containers over five minutes. Probe and scrape requests also count.
- For http://localhost:3000/d/bookstore use admin. Retrieve the generated password privately in PowerShell:

~~~powershell
[Text.Encoding]::UTF8.GetString([Convert]::FromBase64String((kubectl -n bookstore get secret book-auth -o jsonpath='{.data.GRAFANA_PASSWORD}')))
~~~

The dashboard filters CPU to the backend container. Availability uses the backend scrape result as a proxy because kube-state-metrics is not installed by this setup. Export the live dashboard JSON into evidence/ and capture all four panels.

## Controlled alert test

Open Grafana Alerting > Alert rules. Run:

~~~powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\test-alert.ps1
~~~

The script calls a loopback-only test route inside the backend twice per second for 210 seconds. HTTP 503 is expected. Capture Pending and Firing. Every 15 seconds the rule checks the last minute of traffic. The 5xx percentage must remain above 5% for two minutes. Traffic below 0.1 requests per second produces zero and a missing error series defaults to zero. After the test stops, wait for the one-minute window to clear and verify recovery. The fourth expression in monitoring/queries.txt shows the percentage. No external notification channel is required.

## Troubleshooting

Run kubectl -n bookstore get events --sort-by=.lastTimestamp and kubectl -n bookstore logs deployment/backend. For an empty CPU panel, inspect the cadvisor target error first. For a forwarding error close only the affected forward and run kubectl -n bookstore port-forward svc/frontend 8080:80 or substitute the service and ports from ports.ps1. Monitoring history is temporary. Capture evidence before stopping Minikube.
