# Bookstore live test

The fork runs .github/workflows/bookstore.yml on main when the verification files change. To repeat, open Actions, choose Bookstore live test and use Run workflow on main. This workflow only runs on Divyam-singh123/SSED-ESE-Set-A. The runner and Kind cluster are temporary. The local forwarding URLs are only available inside the runner during the job.

The workflow builds the supplied React and Express applications with a relative API URL and a loopback-only HTTP 503 test route. The GitHub Container Registry tags are ghcr.io/divyam-singh123/bookstore-api and ghcr.io/divyam-singh123/bookstore-web with the full commit hash as tag. Verify publication in registry.txt and run.txt. Package visibility depends on the GitHub package settings. Kind loads the same builds from the runner and can test them even if a push fails.

The Bookstore-Evidence artifact contains the run URL and available live outputs. Review the PDF, dashboard export and collected status before using them as evidence. Screenshots of command output and API responses display the actual captured text in a browser. The catalogue, targets, dashboard and alert list are browser captures. A partial run may contain only a subset of these files. The full verification requires functioning scrapes and an observed firing alert. The local Minikube procedure is separate.
