foreach ($pair in @('frontend 8080:80','backend 3001:3000','prometheus 9090:9090','grafana 3000:3000')) {
    $svc,$ports=$pair.Split(' ')
    Start-Process kubectl -ArgumentList "-n bookstore port-forward svc/$svc $ports"
}
