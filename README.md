# Docker Observability Lab

Five sample applications send metrics, logs, and traces to one Grafana Alloy agent. Alloy remote-writes metrics to Prometheus and forwards OTLP logs and traces to the OpenTelemetry Collector, which stores them in ClickHouse. cAdvisor container metrics and PostgreSQL exporter metrics take the same Alloy path into Prometheus. Grafana reads Prometheus and ClickHouse.

```text
 app-a   app-b   app-c   app-d   app-e
    \       \      |      /       /
     \       \     |     /       /
      +------------+------------+
                   |
                   v
              Alloy Agent  <---- cAdvisor
                   |        <---- postgres-exporter
          +--------+--------+
          |                 |
          v                 v
     Prometheus      OTel Collector
          |                 |
          |                 v
          |            ClickHouse
          v
       Grafana
```

| Signal | Path |
| --- | --- |
| Custom metrics | App `/metrics` → Alloy scrape → Prometheus remote write |
| Container metrics | cAdvisor → Alloy scrape → Prometheus remote write |
| Database metrics | postgres-exporter → Alloy scrape → Prometheus remote write |
| Logs | App OTLP → Alloy → OTel Collector → ClickHouse `otel_logs` |
| Traces | App OTLP → Alloy → OTel Collector → ClickHouse `otel_traces` |

## Start

Requires Docker Desktop with Compose. About 8 GB RAM is a practical minimum for this stack.

```sh
docker compose up --build -d
docker compose ps
```

## Endpoints

| Service | URL |
| --- | --- |
| app-a … app-e | http://localhost:8001 through http://localhost:8005 |
| Prometheus | http://localhost:9090 |
| Grafana | http://localhost:3000 (`admin` / `admin`) |
| ClickHouse HTTP | http://localhost:8123 (user `lab`, password `lab`) |
| Alloy UI | http://localhost:12345 |
| cAdvisor | http://localhost:8080 |

## Generate telemetry

```sh
curl http://localhost:8001/hello/Ada
curl http://localhost:8002/hello/Grace
curl http://localhost:8003/simulate-error
curl http://localhost:8004/db-activity
curl http://localhost:8005/health
```

Each app exposes the same routes: `/health`, `/hello/{name}`, `/simulate-error`, `/db-activity`, and `/metrics`.

In Prometheus, query `lab_requests_total`, `rate(lab_requests_total[1m])`, `pg_up`, and `container_memory_usage_bytes`. In Grafana Explore, select ClickHouse and query `otel_logs` and `otel_traces`. Filter traces and logs by `service.name` (`app-a` through `app-e`).

## Stop and reset

`docker compose down` stops services and keeps named volumes. `docker compose down -v` removes lab data. Credentials are for local learning only. cAdvisor mounts the Docker socket so Alloy can collect container metrics.
