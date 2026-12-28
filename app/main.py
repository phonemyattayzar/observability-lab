import logging
import os
import random
import time

from fastapi import FastAPI, HTTPException
from opentelemetry import trace
from opentelemetry._logs import set_logger_provider
from opentelemetry.exporter.otlp.proto.grpc._log_exporter import OTLPLogExporter
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk._logs import LoggerProvider, LoggingHandler
from opentelemetry.sdk._logs.export import BatchLogRecordProcessor
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.trace import Status, StatusCode
from prometheus_client import Counter, Histogram, make_asgi_app
import psycopg

SERVICE = os.getenv("OTEL_SERVICE_NAME", "observability-lab-app")
OTLP_ENDPOINT = os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT", "http://localhost:4317")
resource = Resource.create({"service.name": SERVICE})

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger_provider = LoggerProvider(resource=resource)
logger_provider.add_log_record_processor(
    BatchLogRecordProcessor(OTLPLogExporter(endpoint=OTLP_ENDPOINT, insecure=True))
)
set_logger_provider(logger_provider)
logging.getLogger().addHandler(LoggingHandler(level=logging.INFO, logger_provider=logger_provider))
log = logging.getLogger("lab")

provider = TracerProvider(resource=resource)
provider.add_span_processor(
    BatchSpanProcessor(OTLPSpanExporter(endpoint=OTLP_ENDPOINT, insecure=True))
)
trace.set_tracer_provider(provider)
tracer = trace.get_tracer(__name__)

app = FastAPI(title=f"Observability Lab API ({SERVICE})")
requests = Counter("lab_requests_total", "Requests handled", ["service", "route", "status"])
work = Histogram("lab_work_seconds", "Simulated work duration", ["service"])
app.mount("/metrics", make_asgi_app())
DB = os.getenv("DATABASE_URL", "postgresql://lab:lab@localhost:5432/lab")


@app.on_event("startup")
def init_db():
    with psycopg.connect(DB) as conn:
        conn.execute(
            "CREATE TABLE IF NOT EXISTS visits (id bigserial primary key, name text, service text, created_at timestamptz default now())"
        )
        conn.execute(
            """
            DO $$
            BEGIN
              ALTER TABLE visits ADD COLUMN service text;
            EXCEPTION
              WHEN duplicate_column THEN NULL;
            END $$;
            """
        )
    log.info("service started name=%s", SERVICE)


@app.get("/health")
def health():
    requests.labels(SERVICE, "health", "200").inc()
    return {"status": "ok", "service": SERVICE}


@app.get("/hello/{name}")
def hello(name: str):
    with tracer.start_as_current_span("hello") as span, work.labels(SERVICE).time():
        span.set_attribute("visitor.name", name)
        span.set_attribute("service.name", SERVICE)
        with psycopg.connect(DB) as conn:
            conn.execute("INSERT INTO visits (name, service) VALUES (%s, %s)", (name, SERVICE))
        time.sleep(random.uniform(0.01, 0.15))
    requests.labels(SERVICE, "hello", "200").inc()
    log.info("greeting service=%s name=%s", SERVICE, name)
    return {"service": SERVICE, "message": f"Hello, {name}!"}


@app.get("/simulate-error")
def simulate_error():
    with tracer.start_as_current_span("simulate-error") as span:
        span.set_attribute("service.name", SERVICE)
        requests.labels(SERVICE, "simulate-error", "500").inc()
        log.error("simulated application error service=%s", SERVICE)
        error = HTTPException(status_code=500, detail="simulated error")
        span.record_exception(error)
        span.set_status(Status(StatusCode.ERROR, "simulated error"))
        raise error


@app.get("/db-activity")
def db_activity():
    with tracer.start_as_current_span("db-activity") as span:
        span.set_attribute("service.name", SERVICE)
        with psycopg.connect(DB) as conn:
            count = conn.execute("SELECT count(*) FROM visits").fetchone()[0]
    requests.labels(SERVICE, "db-activity", "200").inc()
    log.info("db activity service=%s visits=%s", SERVICE, count)
    return {"service": SERVICE, "visits": count}
