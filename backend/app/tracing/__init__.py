"""
RAG Test Harness — OpenTelemetry Tracing Setup
"""

import structlog
from app.config import get_settings

logger = structlog.get_logger()
settings = get_settings()


def setup_tracing(app=None):
    """Configure OpenTelemetry tracing with OTLP exporter."""
    try:
        from opentelemetry import trace
        from opentelemetry.sdk.trace import TracerProvider
        from opentelemetry.sdk.trace.export import BatchSpanProcessor
        from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
        from opentelemetry.sdk.resources import Resource

        resource = Resource.create({
            "service.name": settings.otel_service_name,
            "service.version": "1.0.0",
            "deployment.environment": settings.app_env,
        })

        provider = TracerProvider(resource=resource)
        exporter = OTLPSpanExporter(endpoint=settings.otel_exporter_otlp_endpoint)
        provider.add_span_processor(BatchSpanProcessor(exporter))
        trace.set_tracer_provider(provider)

        if app:
            from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
            FastAPIInstrumentor.instrument_app(app)

        logger.info("OpenTelemetry tracing configured", service=settings.otel_service_name)
    except Exception as e:
        logger.warning("Failed to configure tracing", error=str(e))
