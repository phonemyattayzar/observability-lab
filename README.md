# Docker Observability Lab

Five sample applications expose Prometheus metrics and send traces to Grafana Alloy. Alloy remote-writes metrics to Prometheus and forwards traces to the OpenTelemetry Collector. The same Alloy agent discovers and collects stdout/stderr from the eight labeled application containers across both Compose projects, converts those logs to OTLP, and forwards them to the Collector. ClickHouse and Grafana remain the storage and query path.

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
| Logs | Docker stdout/stderr → Alloy Docker discovery → OTel Collector → ClickHouse `otel_logs` |
| Traces | App OTLP → Alloy → OTel Collector → ClickHouse `otel_traces` |

Application log collection selects only Compose services `observability-lab/app-a` through `app-e` and `rbmq-lab/producer`, `consumer`, and `ui`. Docker networks stay separate. RabbitMQ, PostgreSQL, Grafana, Prometheus, ClickHouse, Collector, cAdvisor, and postgres-exporter logs are excluded.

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
