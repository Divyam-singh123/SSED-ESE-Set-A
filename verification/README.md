# Bookstore live test

The fork runs .github/workflows/bookstore.yml on main when the verification files change. To repeat, open Actions, choose Bookstore live test and use Run workflow on main. This workflow only runs on Divyam-singh123/SSED-ESE-Set-A. The runner and Kind cluster are temporary. The local forwarding URLs are only available inside the runner during the job.

The workflow builds the supplied React and Express applications with a relative API URL and a loopback-only HTTP 503 test route. The GitHub Container Registry tags are ghcr.io/divyam-singh123/bookstore-api and ghcr.io/divyam-singh123/bookstore-web with the full commit hash as tag. Verify publication in registry.txt and run.txt. Package visibility depends on the GitHub package settings. Kind loads the same builds from the runner and can test them even if a push fails.

The Bookstore-Evidence artifact contains the run URL and available live outputs. Review the PDF, dashboard export and collected status before using them as evidence. Screenshots of command output and API responses display the actual captured text in a browser. The catalogue, targets, dashboard and alert list are browser captures. A partial run may contain only a subset of these files. The full verification requires functioning scrapes and an observed firing alert. The local Minikube procedure is separate.

## Deployment and monitoring checks

The GitHub runner uses runner-monitor.yaml and configures the Grafana data source, dashboard and rule through the local HTTP API after testing the catalogue, demo order and Prometheus. Local PowerShell deployment uses deploy/monitor.yaml with file provisioning. Inspect active-group.json for the effective evaluation interval. The test route is restricted to backend loopback. The rule requires an HTTP 5xx share above 5% for two minutes with at least 0.1 requests per second. Check rule-firing.json and the dashboard export in the artifact.

[First test run](https://github.com/Divyam-singh123/SSED-ESE-Set-A/actions/runs/50235034001) pushed both images and confirmed the frontend, backend, database and Prometheus pods were ready, with pgdata bound. Grafana subsequently restarted. The first run did not verify the application endpoints or monitoring queries.
