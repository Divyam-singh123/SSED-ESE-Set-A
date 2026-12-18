param([Parameter(Mandatory=$true)][ValidatePattern('^[a-z0-9][a-z0-9_-]+$')][string]$Hub)
$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
function Run-Step {
    $exe=$args[0]
    $rest=$args[1..($args.Length-1)]
    & $exe @rest
    if ($LASTEXITCODE -ne 0) { throw "Failed at $exe $($rest[0]). Correct the error and rerun setup." }
}
function Save-Text($file,$value) {
    [IO.File]::WriteAllText((Join-Path $PSScriptRoot $file),$value,[Text.UTF8Encoding]::new($false))
}
$front=Get-Content frontend/src/main.jsx -Raw
$front=$front.Replace('http://localhost:3000','')
Save-Text 'frontend/src/main.jsx' $front
$back=Get-Content backend/src/server.js -Raw
if (!$back.Contains('/demo-503')) {
    $test=@'
app.get('/demo-503', (req,res) => {
  if (req.socket.remoteAddress !== '127.0.0.1') return res.sendStatus(404);
  res.status(503).send('Controlled local alert test');
});

'@
    if (!$back.Contains('async function initDb()')) {throw 'Check starter version'}
    Save-Text 'backend/src/server.js' ($back.Replace('async function initDb()',($test+'async function initDb()')))
}
$manifest=(Get-Content deploy/app.yaml -Raw) -replace '[A-Za-z0-9_-]+/bookstore-',"$Hub/bookstore-"
Save-Text 'deploy/app.yaml' $manifest
Run-Step kubectl get nodes
Run-Step kubectl apply -f deploy/namespace.yaml
$existing=kubectl -n bookstore get secret book-auth --ignore-not-found -o name
if ($LASTEXITCODE -ne 0) {throw 'Cannot check Secret'}
if (!$existing) {
    $db=[guid]::NewGuid().ToString('N')
    $gp=[guid]::NewGuid().ToString('N')
    Run-Step kubectl -n bookstore create secret generic book-auth --from-literal=POSTGRES_USER=reader "--from-literal=POSTGRES_PASSWORD=$db" "--from-literal=GRAFANA_PASSWORD=$gp"
}
Run-Step kubectl apply -f deploy/database.yaml
foreach ($entry in @('prom-config:prometheus.yml','sources:sources.yaml','providers:providers.yaml','dashboard:dashboard.json','alerts:alerts.yaml')) {
    $key,$file=$entry.Split(':')
    kubectl -n bookstore create configmap $key "--from-file=monitoring/$file" --dry-run=client -o yaml | kubectl apply -f -
    if ($LASTEXITCODE -ne 0) {throw "ConfigMap failed $key"}
}
Run-Step kubectl apply -f deploy/monitor.yaml
foreach ($entry in @('api:backend','web:frontend')) {
    $tag,$folder=$entry.Split(':')
    $image="$Hub/bookstore-${tag}:v1"
    Run-Step docker build -t $image $folder
    Run-Step docker push $image
}
Run-Step kubectl -n bookstore rollout status deployment/postgres --timeout=180s
Run-Step kubectl apply -f deploy/app.yaml
foreach ($name in @('backend','frontend','prometheus','grafana')) {
    Run-Step kubectl -n bookstore rollout status "deployment/$name" --timeout=180s
}
New-Item -ItemType Directory -Force evidence | Out-Null
kubectl -n bookstore get pods,svc,pvc | Tee-Object evidence/resources.txt
Write-Host "Record these links in README.md"
Write-Host "https://hub.docker.com/r/$Hub/bookstore-api"
Write-Host "https://hub.docker.com/r/$Hub/bookstore-web"
