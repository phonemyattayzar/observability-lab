import logging, os, random, time
from fastapi import FastAPI, HTTPException
from prometheus_client import Counter, Histogram, make_asgi_app
import psycopg
from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("lab")
provider = TracerProvider(resource=Resource.create({"service.name": "observability-lab-app"}))
provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter(endpoint=os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT", "http://localhost:4317"), insecure=True)))
trace.set_tracer_provider(provider)
tracer = trace.get_tracer(__name__)
app = FastAPI(title="Observability Lab API")
requests = Counter("lab_requests_total", "Requests handled", ["route", "status"])
work = Histogram("lab_work_seconds", "Simulated work duration")
app.mount("/metrics", make_asgi_app())
DB = os.getenv("DATABASE_URL", "postgresql://lab:lab@localhost:5432/lab")

@app.on_event("startup")
def init_db():
    with psycopg.connect(DB) as conn:
        conn.execute("CREATE TABLE IF NOT EXISTS visits (id bigserial primary key, name text, created_at timestamptz default now())")

@app.get("/health")
def health():
    requests.labels("health", "200").inc()
    return {"status": "ok"}

@app.get("/hello/{name}")
def hello(name: str):
    with tracer.start_as_current_span("hello") as span, work.time():
        span.set_attribute("visitor.name", name)
        with psycopg.connect(DB) as conn:
            conn.execute("INSERT INTO visits (name) VALUES (%s)", (name,))
        time.sleep(random.uniform(0.01, 0.15))
    requests.labels("hello", "200").inc()
    log.info("greeting name=%s", name)
    return {"message": f"Hello, {name}!"}

@app.get("/simulate-error")
def simulate_error():
    requests.labels("simulate-error", "500").inc()
    log.error("simulated application error")
    raise HTTPException(status_code=500, detail="simulated error")

@app.get("/db-activity")
def db_activity():
    with psycopg.connect(DB) as conn:
        count = conn.execute("SELECT count(*) FROM visits").fetchone()[0]
    return {"visits": count}
