from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.logging import LoggingInstrumentor
from opentelemetry.instrumentation.sqlalchemy import SQLAlchemyInstrumentor
from opentelemetry.instrumentation.httpx import HTTPXClientInstrumentor
import opentelemetry.trace as trace
from opentelemetry.sdk.resources import SERVICE_NAME, Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.exporter.prometheus import PrometheusMetricReader
from prometheus_client import start_http_server
from core.config import settings
from utils.logger import logger

def setup_otel_prom(app, sqlalchemy_engine=None):
    if not settings.ENABLE_OTEL:
        logger.info("[OTel] OpenTelemetry is disabled via ENABLE_OTEL environment variable.")
        return

    logger.info("[OTel] Initializing OpenTelemetry for BFF Service...")
    
    # Create resource
    resource = Resource.create({SERVICE_NAME: "bff-api"})
    
    # Configure Tracing
    provider = TracerProvider(resource=resource)
    processor = BatchSpanProcessor(OTLPSpanExporter(endpoint=settings.OTEL_EXPORTER_OTLP_ENDPOINT))
    provider.add_span_processor(processor)
    trace.set_tracer_provider(provider)
    
    # Instrument App, Logs, and DB
    FastAPIInstrumentor.instrument_app(app)
    LoggingInstrumentor().instrument(set_logging_format=True)
    if sqlalchemy_engine:
        SQLAlchemyInstrumentor().instrument(engine=sqlalchemy_engine)
    
    # HTTPX Client Tracing (Trace-ID Propagation)
    HTTPXClientInstrumentor().instrument()
    
    # Configure Metrics (Prometheus)
    try:
        reader = PrometheusMetricReader()
        meter_provider = MeterProvider(resource=resource, metric_readers=[reader])
        from opentelemetry import metrics
        metrics.set_meter_provider(meter_provider)
        
        start_http_server(settings.PROM_PORT)
        logger.info(f"[Prometheus] Metrics server started on port {settings.PROM_PORT}")
    except Exception as e:
        logger.error(f"[Prometheus] Failed to start metrics server: {e}")
