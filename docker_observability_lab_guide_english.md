# Docker Observability Lab Guide

## Grafana Alloy + Prometheus + ClickHouse + Grafana

## 1. Lab Goal

Build a small, Docker-based observability environment to understand how
application and database telemetry can be collected, stored, and
visualized.

The lab uses:

-   **Grafana Alloy** to collect and process telemetry.
-   **Prometheus** to store and query metrics.
-   **OpenTelemetry Collector Contrib** to receive and route telemetry
    to ClickHouse.
-   **ClickHouse** to store log and trace data for analytics.
-   **Grafana** to visualize data from Prometheus and ClickHouse.
-   **An application container** to generate application telemetry.
-   **PostgreSQL** to act as the database being monitored.

> This is a learning architecture. Exact Alloy components and ClickHouse
> exporter support depend on the versions you choose. In this design,
> the OpenTelemetry Collector Contrib handles the ClickHouse export
> path.

## 2. High-Level Architecture

``` text
                   Application Container
                           |
                    App telemetry
                           |
                       Alloy
                      /     \
             Metrics       OTLP logs/traces
                |                 |
                v                 v
           Prometheus       OTEL Collector
                                  |
                                  v
                              ClickHouse

                    PostgreSQL Container
                           |
                    DB telemetry/logs
                           |
                       Alloy
                      /     \
             Metrics       OTLP logs/traces
                |                 |
                v                 v
           Prometheus       OTEL Collector
                                  |
                                  v
                              ClickHouse

                  Grafana Dashboard
                    /           \
                   v             v
              Prometheus     ClickHouse
```

The intended data paths are:

1.  Alloy collects metrics from the application and database
    environment.
2.  Alloy forwards metrics to Prometheus, typically through a scrape
    endpoint or a remote-write path, depending on the configuration.
3.  Alloy forwards logs and traces using OTLP to the OpenTelemetry
    Collector Contrib.
4.  The Collector exports supported telemetry to ClickHouse.
5.  Grafana queries Prometheus and ClickHouse as configured data
    sources.

## 3. Container Responsibilities

  -----------------------------------------------------------------------
  Container                           Responsibility
  ----------------------------------- -----------------------------------
  `app`                               Runs a sample application and
                                      generates telemetry

  `postgres`                          Provides a database workload for
                                      monitoring

  `alloy-app`                         Collects telemetry related to the
                                      application

  `alloy-db`                          Collects database-host or
                                      database-related telemetry

  `prometheus`                        Stores and queries metrics

  `otel-collector`                    Receives OTLP telemetry and exports
                                      it to ClickHouse

  `clickhouse`                        Stores telemetry for analytical
                                      queries

  `grafana`                           Provides dashboards and
                                      visualization
  -----------------------------------------------------------------------

This design uses **8 containers**.

## 4. Suggested Project Structure

``` text
observability-lab/
├── docker-compose.yml
├── prometheus/
│   └── prometheus.yml
├── alloy/
│   ├── app.alloy
│   └── db.alloy
├── otel-collector/
│   └── config.yaml
├── clickhouse/
│   └── config/
└── app/
    └── ...
```

### What each file is for

-   `docker-compose.yml`: defines the services, networks, volumes,
    ports, and dependencies.
-   `prometheus/prometheus.yml`: configures Prometheus scrape targets.
-   `alloy/app.alloy`: configures telemetry collection for the
    application.
-   `alloy/db.alloy`: configures telemetry collection for the database
    environment.
-   `otel-collector/config.yaml`: configures OTLP receivers, processors,
    and ClickHouse exporters.
-   `clickhouse/config/`: optional ClickHouse initialization or server
    configuration.
-   `app/`: sample application source and its Dockerfile.

## 5. Implementation Plan

Build the lab in stages rather than starting all services at once.

### Stage 1 --- Start the core services

Start these first:

-   Prometheus
-   ClickHouse
-   Grafana

Check that each container is healthy and that the Grafana UI is
accessible.

### Stage 2 --- Add the sample application and PostgreSQL

Add:

-   A simple application that exposes metrics or emits logs.
-   A PostgreSQL container.
-   A Docker network that allows the services to communicate by service
    name.

Confirm that the application can connect to PostgreSQL before adding
observability components.

### Stage 3 --- Add Grafana Alloy

Run an Alloy instance for the application environment and another for
the database environment.

Configure Alloy to collect the telemetry you need. For example:

-   Application metrics from an HTTP metrics endpoint.
-   Host or container metrics where the required access and exporters
    are configured.
-   Application logs from an accessible log source.
-   OTLP telemetry emitted by an instrumented application.

Do not assume Alloy automatically discovers every application or
database metric. Collection must be configured, and some metrics require
exporters.

### Stage 4 --- Add the OpenTelemetry Collector

Configure the Collector to:

1.  Receive OTLP data from Alloy.
2.  Apply processors such as batching.
3.  Export supported telemetry to ClickHouse.

Use a Collector Contrib distribution that includes the ClickHouse
exporter. Verify component availability and configuration against the
documentation for the exact version you deploy.

### Stage 5 --- Connect Grafana data sources

Add these data sources in Grafana:

-   Prometheus
-   ClickHouse

Create a basic dashboard with panels for:

-   Application request rate.
-   Application error rate.
-   CPU and memory usage.
-   PostgreSQL activity or connection metrics.
-   Log and trace data available in ClickHouse.

## 6. Example Monitoring Scenarios

Use these tests to confirm that telemetry is flowing through the
architecture.

### Test 1 --- Generate application load

Send repeated requests to the sample application.

Expected result:

-   Request metrics change in Prometheus.
-   Application logs or traces appear in ClickHouse if that telemetry is
    configured.

### Test 2 --- Generate application errors

Trigger a known application error.

Expected result:

-   The error rate increases if the application exposes an error metric.
-   Relevant log records or traces become searchable in ClickHouse.

### Test 3 --- Increase PostgreSQL activity

Create several database connections or run repeated queries.

Expected result:

-   Database-related metrics change if the required exporter or
    integration is configured.
-   Database logs appear only if log collection has been configured.

### Test 4 --- Stop PostgreSQL

Stop the PostgreSQL container temporarily.

Expected result:

-   The application may report database connection errors.
-   Database availability or scrape health should indicate that the
    database is unavailable.
-   Relevant application errors should be visible in the configured
    telemetry backends.

## 7. Important Technical Notes

### Alloy is not the same thing as an OTLP receiver

Grafana Alloy is an observability collector and processing agent. It can
contain OTLP receiver components, but it can also collect metrics, read
logs, process telemetry, and forward data to supported destinations.

### Prometheus is primarily for metrics

Prometheus stores time-series metrics and supports PromQL queries. It is
a natural destination for infrastructure and application metrics.

### ClickHouse is an analytical database

ClickHouse is a column-oriented database suited to analytical workloads.
In this lab, it is used for logs and traces. The exact telemetry schema
and exporter configuration depend on the Collector and ClickHouse
versions.

### Database metrics may need an exporter

Alloy does not automatically expose every internal PostgreSQL metric. A
common approach is to run `postgres_exporter` and configure Alloy or
Prometheus to collect its metrics.

### Host metrics and container metrics are different

Monitoring the Docker host is not the same as monitoring an individual
container. Decide whether you want:

-   Host-level CPU, memory, disk, and network metrics.
-   Per-container resource metrics.
-   Application-level metrics.
-   Database-internal metrics.

Each may require a different integration or access configuration.

### Be careful with the Docker socket

Mounting `/var/run/docker.sock` into a monitoring container can provide
Docker metadata, but it also grants significant control over the Docker
daemon. Avoid exposing it unless necessary, and use the least-privileged
approach available.

### Persist important data

Use Docker volumes for Prometheus, ClickHouse, and Grafana data so that
restarting or recreating containers does not erase the lab's stored
data.

### Do not use lab credentials in production

For a production deployment, use secrets management, TLS where
appropriate, authentication, network restrictions, retention policies,
backups, and resource limits.

## 8. Suggested Laptop Resources

  Resource                           Suggested amount
  ----------------- ---------------------------------
  CPU                                 4 cores or more
  RAM                 8 GB minimum; 16 GB recommended
  Free disk space                   15--20 GB or more

Actual resource use depends on retention, ingestion volume, and
container limits.

## 9. Recommended Learning Order

1.  Understand Docker Compose services, networks, volumes, and health
    checks.
2.  Start Prometheus and learn basic PromQL.
3.  Add Grafana and connect Prometheus as a data source.
4.  Add Alloy and collect application or system metrics.
5.  Add PostgreSQL and configure database monitoring.
6.  Add the OpenTelemetry Collector and OTLP pipeline.
7.  Add ClickHouse as the telemetry storage destination.
8.  Connect ClickHouse to Grafana and build dashboards.
9.  Test failures and investigate telemetry end to end.

## 10. Official Documentation

-   Grafana Alloy: https://grafana.com/docs/alloy/latest/
-   Prometheus: https://prometheus.io/docs/
-   OpenTelemetry Collector: https://opentelemetry.io/docs/collector/
-   ClickHouse: https://clickhouse.com/docs
-   Grafana: https://grafana.com/docs/grafana/latest/
-   Docker Compose: https://docs.docker.com/compose/

------------------------------------------------------------------------

**Lab objective:** By completing this project, you should understand how
telemetry moves from applications and infrastructure through collectors
into storage backends, and how Grafana queries those backends to provide
a centralized observability view.
