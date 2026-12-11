# Docker Observability Lab

This project follows `docker_observability_lab_guide_english.md`: app + PostgreSQL, two Alloy agents, Prometheus, OpenTelemetry Collector Contrib, ClickHouse, and Grafana (eight core services, plus the PostgreSQL metrics exporter required for DB metrics).

## Start in guide stages

Requires Docker Desktop with Compose and about 8 GB RAM recommended.

1. Start core storage and UI: `docker compose up -d clickhouse prometheus grafana`
2. Add database and app: `docker compose up -d postgres postgres-exporter app`
3. Add collectors: `docker compose up -d otel-collector alloy-app alloy-db`
4. Check status: `docker compose ps`

Or start everything at once with `docker compose up --build -d`.

## Endpoints

- App: http://localhost:8000/health
- Prometheus: http://localhost:9090
- Grafana: http://localhost:3000 (admin / admin)
- ClickHouse HTTP: http://localhost:8123 (user `lab`, password `lab`)
- Alloy app UI: http://localhost:12345
- Alloy DB UI: http://localhost:12346

## Generate telemetry

```sh
curl http://localhost:8000/hello/Ada
curl http://localhost:8000/simulate-error
curl http://localhost:8000/db-activity
```

Query Prometheus for `lab_requests_total`, `rate(lab_requests_total[1m])`, and `pg_up`. In Grafana Explore, select ClickHouse and query the `otel_logs` and `otel_traces` tables. The app emits OTLP traces and Prometheus-format request metrics; the exporter exposes PostgreSQL metrics. ClickHouse log ingestion needs an OTLP log producer to be enabled; app stdout is currently visible through Docker logs (`docker compose logs app`).

## Stop and reset

`docker compose down` stops services while retaining named data volumes. `docker compose down -v` removes lab data. Credentials are intentionally simple for local learning only.
