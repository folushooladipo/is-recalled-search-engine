from opentelemetry import trace
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.httpx import HTTPXClientInstrumentor
from opentelemetry.instrumentation.asyncpg import AsyncPGInstrumentor

from src.util.get_env_var import get_env_var


# NOTE: Yes this function was initially generated with AI but read these docs for guidance:
# https://opentelemetry-python.readthedocs.io/en/latest/exporter/otlp/otlp.html
def setup_otel_instrumentation(app=None):
    """
    Initialize OpenTelemetry instrumentation for the application.

    Args:
        app: Optional FastAPI application to instrument
    """
    # Get OpenTelemetry configuration from environment
    service_name = get_env_var("OTEL_SERVICE_NAME")
    # NOTE: Exporter, headers, protocol, and endpoint are read by the OTLP exporter
    # via standard OTEL_* environment variables.
    # We intentionally do not fetch headers/protocol here to let the SDK handle them.
    resource_attributes = get_env_var("OTEL_RESOURCE_ATTRIBUTES")

    # Create resource attributes
    attributes = {"service.name": service_name}

    # Parse resource attributes if provided
    # if resource_attributes:
    #     for attr in resource_attributes.split(","):
    #         if "=" in attr:
    #             key, value = attr.split("=", 1)
    #             attributes[key.strip()] = value.strip()

    # Create resource
    resource = Resource.create(attributes)

    # Create tracer provider
    provider = TracerProvider(resource=resource, shutdown_on_exit=True)
    trace.set_tracer_provider(provider)

    # Set up OTLP exporter (reads OTEL_* env vars: endpoint, protocol, headers, etc.)
    otlp_exporter = OTLPSpanExporter()
    span_processor = BatchSpanProcessor(otlp_exporter)
    trace.get_tracer_provider().add_span_processor(span_processor)

    # Instrument libraries
    HTTPXClientInstrumentor().instrument()
    AsyncPGInstrumentor().instrument()

    # Instrument FastAPI app if provided
    if app:
        FastAPIInstrumentor.instrument_app(app)

    print(f"OpenTelemetry instrumentation initialized for service: {service_name}")

    return provider


def get_tracer(name: str = None):
    """
    Get a tracer for the given name.

    Args:
        name: Name for the tracer (defaults to current module)

    Returns:
        Tracer instance
    """
    return trace.get_tracer(name or __name__)
