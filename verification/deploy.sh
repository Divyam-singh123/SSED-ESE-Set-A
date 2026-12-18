set -euo pipefail
kind load docker-image bookstore-api:v1 bookstore-web:v1 --name bookstore
kubectl apply -f deploy/namespace.yaml
k() { kubectl -n bookstore "$@"; }
db=$(openssl rand -hex 16)
gp=$(openssl rand -hex 16)
echo "::add-mask::$db"
echo "::add-mask::$gp"
k create secret generic book-auth --from-literal=POSTGRES_USER=reader --from-literal=POSTGRES_PASSWORD="$db" --from-literal=GRAFANA_PASSWORD="$gp"
kubectl apply -f deploy/database.yaml
for pair in prom-config:prometheus.yml sources:sources.yaml providers:providers.yaml dashboard:dashboard.json alerts:alerts.yaml; do
  k create configmap "${pair%:*}" --from-file="monitoring/${pair#*:}"
done
# Provision Grafana through its HTTP API after the app and Prometheus tests.
kubectl apply -f verification/runner-monitor.yaml
k rollout status deployment/postgres --timeout=240s
sed -E 's#image: .*/bookstore-(api|web):v1#image: bookstore-\1:v1#g' deploy/app.yaml > evidence/application.yaml
kubectl apply -f evidence/application.yaml
for name in backend frontend prometheus; do
  k rollout status deployment/"$name" --timeout=200s
done
k get pods,svc,pvc | tee evidence/resources.txt
cp monitoring/{queries.txt,prometheus.yml,alerts.yaml} evidence/
