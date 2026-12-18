# Online Bookstore on Kubernetes

Divyam Singh · 202401100300104 · AI316B · SSED Set A

[PR #120](https://github.com/atindeRR/SSED-ESE-Set-A/pull/120) · [Successful run #2](https://github.com/Divyam-singh123/SSED-ESE-Set-A/actions/runs/50236040181) · [Report](SSED-SetA-Divyam-Singh-202401100300104.pdf) · [Screenshots and raw results](evidence/run-2/)

## Verified results

Commit `2f2eacf56cb1e9f13e24979aeff706c530e77ded` ran on GitHub Actions using a temporary Kind cluster. All five pods reported 1/1 Ready with no restarts. The 1 GiB PostgreSQL claim was Bound. The catalogue returned two books and the browser received HTTP 201 for order ORD-1797573527104. Both the backend and cAdvisor scrape targets were UP. The controlled HTTP 503 test moved the Grafana rule from Pending at 05:59:30 UTC to Firing at 06:01:30 UTC on 18 December 2026.

## Reproduce the tested deployment

1. In [the fork](https://github.com/Divyam-singh123/SSED-ESE-Set-A/actions/workflows/bookstore.yml), a maintainer can select **Run workflow** on main. The workflow needs read access to contents and write access to packages. It is scoped to this fork. The runner installs Kind, builds both images, pushes them to GHCR and loads the same builds into Kind.
2. The workflow runs verification/prepare.py before building. This sets relative API URLs for Nginx and adds a loopback-only HTTP 503 test route. verification/deploy.sh applies the bookstore namespace, generated Secret, database, application and monitoring resources. The backend reads DATABASE_URL from the environment. Its health probes use /health. The frontend uses NodePort and local port forwarding. The generated credentials are excluded from this submission.
3. verification/capture.py exercises the catalogue and demo order, queries Prometheus, provisions Grafana through the API and collects live results. Download Bookstore-Evidence under the run summary. The temporary cluster is removed when the job ends. The PDF and filtered evidence from run 2 are committed here for review.
4. For a separate local Minikube run on Windows, follow [the local procedure](SETUP.md) with your Docker Hub ID. For local alert verification, use the 30-second evaluation interval in monitoring/alerts.yaml. The GitHub run used GHCR and Kind.

## Runner URLs during the test

| Service | Forwarded URL |
| --- | --- |
| Catalogue | http://localhost:8080 |
| Backend | http://localhost:3001/health and http://localhost:3001/metrics |
| Prometheus | http://localhost:9090/targets |
| Grafana | http://localhost:3000/d/bookstore/online-bookstore-monitoring |

These URLs are available only while the corresponding ports are forwarded. The run assigned frontend NodePort 30791.

## Published images

Both images use the full tested commit as tag. The [push log](evidence/run-2/registry.txt) records both content digests. Package access depends on registry visibility.

- [ghcr.io/divyam-singh123/bookstore-api](https://github.com/users/Divyam-singh123/packages/container/package/bookstore-api)
- [ghcr.io/divyam-singh123/bookstore-web](https://github.com/users/Divyam-singh123/packages/container/package/bookstore-web)

## Monitoring

[Prometheus configuration](evidence/run-2/prometheus.yml) · [PromQL](evidence/run-2/queries.txt) · [Grafana dashboard export](evidence/run-2/dashboard-export.json) · [Active rule group](evidence/run-2/active-group.json)

The five-minute rate query returned 0.017916 requests/s. The cumulative status query returned 26 HTTP 200 responses and one HTTP 201 response before the test. The CPU query measured 0.01551 cores across the namespace. The dashboard filters CPU to the backend and uses scrape availability as a proxy for backend availability. The alert evaluates every 30 seconds and requires over 5% HTTP 5xx responses for two minutes. A minimum rate of 0.1 requests/s suppresses low-traffic alerts.
