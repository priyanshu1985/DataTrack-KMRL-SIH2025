"""
Monitoring and Metrics Collection.
Tracks API performance, errors, and resource usage with Prometheus and Sentry integration.
"""

import time
import logging
import os
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from collections import defaultdict
from dataclasses import dataclass, field
import asyncio

# Prometheus metrics
from prometheus_client import Counter, Histogram, Gauge, Info, generate_latest, CollectorRegistry, CONTENT_TYPE_LATEST

# Sentry for error tracking
import sentry_sdk
from sentry_sdk import capture_exception, set_tag, set_context, set_user

logger = logging.getLogger(__name__)

# Initialize Sentry if DSN is provided
SENTRY_DSN = os.getenv("SENTRY_DSN")
SENTRY_ENVIRONMENT = os.getenv("SENTRY_ENVIRONMENT", "development")
SENTRY_SAMPLE_RATE = float(os.getenv("SENTRY_SAMPLE_RATE", "1.0"))

if SENTRY_DSN:
    sentry_sdk.init(
        dsn=SENTRY_DSN,
        environment=SENTRY_ENVIRONMENT,
        sample_rate=SENTRY_SAMPLE_RATE,
        traces_sample_rate=0.1,  # Performance monitoring
        profiles_sample_rate=0.1,  # Profiling
        integrations=[
            sentry_sdk.integrations.fastapi.FastApiIntegration(auto_enable=True),
            sentry_sdk.integrations.sqlalchemy.SqlalchemyIntegration(),
            sentry_sdk.integrations.asyncio.AsyncioIntegration(),
        ],
        before_send=lambda event, hint: event if event.get("level") in ["error", "fatal"] else None,
        attach_stacktrace=True,
        send_default_pii=False,  # Don't send personal info for KMRL compliance
    )
    logger.info(f"Sentry initialized for environment: {SENTRY_ENVIRONMENT}")
else:
    logger.warning("Sentry DSN not configured - error tracking disabled")

# Create custom Prometheus registry for AI Service metrics
ai_service_registry = CollectorRegistry()

# Prometheus Metrics
REQUEST_COUNT = Counter(
    'ai_service_requests_total',
    'Total number of requests',
    ['method', 'endpoint', 'status'],
    registry=ai_service_registry
)

REQUEST_DURATION = Histogram(
    'ai_service_request_duration_seconds',
    'Request duration in seconds',
    ['method', 'endpoint'],
    buckets=[0.1, 0.5, 1.0, 2.0, 5.0, 10.0, 30.0],
    registry=ai_service_registry
)

AI_MODEL_REQUESTS = Counter(
    'ai_service_model_requests_total',
    'AI model requests',
    ['model', 'operation', 'status'],
    registry=ai_service_registry
)

AI_MODEL_LATENCY = Histogram(
    'ai_service_model_latency_seconds',
    'AI model response time',
    ['model', 'operation'],
    buckets=[0.5, 1.0, 2.0, 5.0, 10.0, 20.0, 60.0],
    registry=ai_service_registry
)

ERROR_COUNT = Counter(
    'ai_service_errors_total',
    'Total number of errors',
    ['error_type', 'endpoint'],
    registry=ai_service_registry
)

ACTIVE_CONNECTIONS = Gauge(
    'ai_service_active_connections',
    'Number of active connections',
    registry=ai_service_registry
)

CACHE_OPERATIONS = Counter(
    'ai_service_cache_operations_total',
    'Cache operations',
    ['operation', 'result'],
    registry=ai_service_registry
)

DOCUMENT_PROCESSING = Counter(
    'ai_service_document_processing_total',
    'Document processing operations',
    ['step', 'status'],
    registry=ai_service_registry
)

SERVICE_INFO = Info(
    'ai_service_info',
    'Service information',
    registry=ai_service_registry
)

SERVICE_HEALTH = Gauge(
    'ai_service_health_status',
    'Service health status (1=healthy, 0=unhealthy)',
    ['service'],
    registry=ai_service_registry
)

UPTIME_SECONDS = Gauge(
    'ai_service_uptime_seconds',
    'Service uptime in seconds',
    registry=ai_service_registry
)


@dataclass
class RequestMetric:
    """Single request metric."""
    endpoint: str
    method: str
    status_code: int
    duration_ms: float
    timestamp: datetime
    error: Optional[str] = None


@dataclass
class ServiceHealth:
    """Service health status."""
    name: str
    status: str  # healthy, degraded, unhealthy
    last_check: datetime
    latency_ms: Optional[float] = None
    error_rate: float = 0.0


class MetricsCollector:
    """
    Enhanced metrics collector with Prometheus and Sentry integration.

    Tracks:
    - Request counts and latencies (Prometheus)
    - Error rates and exception tracking (Sentry)
    - Service health monitoring
    - AI model performance metrics
    - Cache and database operations
    """

    def __init__(self, retention_minutes: int = 60, service_name: str = "datatrack-ai"):
        self._metrics: List[RequestMetric] = []
        self._retention = timedelta(minutes=retention_minutes)
        self._counters: Dict[str, int] = defaultdict(int)
        self._service_health: Dict[str, ServiceHealth] = {}
        self._lock = asyncio.Lock()
        self._start_time = time.time()
        self._service_name = service_name

        # Initialize Prometheus service info
        SERVICE_INFO.info({
            'version': os.getenv('APP_VERSION', '1.0.0'),
            'environment': os.getenv('ENVIRONMENT', 'development'),
            'service': service_name
        })

        logger.info(f"MetricsCollector initialized for service: {service_name}")

    async def record_request(
        self,
        endpoint: str,
        method: str,
        status_code: int,
        duration_ms: float,
        error: Optional[str] = None,
        user_id: Optional[str] = None,
        request_id: Optional[str] = None
    ):
        """Record a request metric with Prometheus and Sentry integration."""
        async with self._lock:
            # Record in internal metrics
            metric = RequestMetric(
                endpoint=endpoint,
                method=method,
                status_code=status_code,
                duration_ms=duration_ms,
                timestamp=datetime.utcnow(),
                error=error
            )
            self._metrics.append(metric)

            # Update internal counters
            self._counters["total_requests"] += 1
            self._counters[f"requests_{status_code // 100}xx"] += 1

            if error:
                self._counters["errors"] += 1

            # Update Prometheus metrics
            status_label = str(status_code)
            REQUEST_COUNT.labels(method=method, endpoint=endpoint, status=status_label).inc()
            REQUEST_DURATION.labels(method=method, endpoint=endpoint).observe(duration_ms / 1000.0)

            # Record errors in Prometheus and Sentry
            if error:
                error_type = "http_error" if 400 <= status_code < 600 else "internal_error"
                ERROR_COUNT.labels(error_type=error_type, endpoint=endpoint).inc()

                # Send to Sentry for 5xx errors
                if status_code >= 500 and SENTRY_DSN:
                    with sentry_sdk.push_scope() as scope:
                        scope.set_tag("endpoint", endpoint)
                        scope.set_tag("method", method)
                        scope.set_tag("status_code", status_code)
                        if user_id:
                            scope.set_user({"id": user_id})
                        if request_id:
                            scope.set_tag("request_id", request_id)

                        scope.set_context("request", {
                            "endpoint": endpoint,
                            "method": method,
                            "status_code": status_code,
                            "duration_ms": duration_ms,
                            "timestamp": metric.timestamp.isoformat()
                        })

                        capture_exception(Exception(f"HTTP {status_code}: {error}"))

            # Cleanup old metrics
            self._cleanup_old_metrics()

    def _cleanup_old_metrics(self):
        """Remove metrics older than retention period."""
        cutoff = datetime.utcnow() - self._retention
        self._metrics = [m for m in self._metrics if m.timestamp > cutoff]

    async def record_ai_model_request(
        self,
        model_name: str,
        operation: str,
        duration_ms: float,
        success: bool = True,
        error: Optional[str] = None
    ):
        """Record AI model usage metrics."""
        status = "success" if success else "error"
        AI_MODEL_REQUESTS.labels(model=model_name, operation=operation, status=status).inc()
        AI_MODEL_LATENCY.labels(model=model_name, operation=operation).observe(duration_ms / 1000.0)

        if not success and error and SENTRY_DSN:
            with sentry_sdk.push_scope() as scope:
                scope.set_tag("model", model_name)
                scope.set_tag("operation", operation)
                scope.set_context("ai_model", {
                    "model": model_name,
                    "operation": operation,
                    "duration_ms": duration_ms,
                    "error": error
                })
                capture_exception(Exception(f"AI Model Error ({model_name}): {error}"))

    async def record_cache_operation(self, operation: str, hit: bool = True):
        """Record cache operation metrics."""
        result = "hit" if hit else "miss"
        CACHE_OPERATIONS.labels(operation=operation, result=result).inc()

    async def record_document_processing_step(self, step: str, success: bool = True):
        """Record document processing step metrics."""
        status = "success" if success else "error"
        DOCUMENT_PROCESSING.labels(step=step, status=status).inc()

    async def update_active_connections(self, count: int):
        """Update active connections gauge."""
        ACTIVE_CONNECTIONS.set(count)

    async def update_service_health(
        self,
        service_name: str,
        status: str,
        latency_ms: Optional[float] = None,
        error_rate: float = 0.0
    ):
        """Update service health status with Prometheus integration."""
        async with self._lock:
            self._service_health[service_name] = ServiceHealth(
                name=service_name,
                status=status,
                last_check=datetime.utcnow(),
                latency_ms=latency_ms,
                error_rate=error_rate
            )

            # Update Prometheus health gauge
            health_value = 1.0 if status == "healthy" else 0.0
            SERVICE_HEALTH.labels(service=service_name).set(health_value)

    def get_summary(self) -> Dict[str, Any]:
        """Get metrics summary."""
        if not self._metrics:
            return {
                "total_requests": 0,
                "error_rate": 0.0,
                "avg_latency_ms": 0.0,
                "uptime_seconds": time.time() - self._start_time
            }

        # Calculate stats
        total = len(self._metrics)
        errors = sum(1 for m in self._metrics if m.error)
        avg_latency = sum(m.duration_ms for m in self._metrics) / total

        # P95 latency
        sorted_latencies = sorted(m.duration_ms for m in self._metrics)
        p95_index = int(len(sorted_latencies) * 0.95)
        p95_latency = sorted_latencies[p95_index] if sorted_latencies else 0

        # Requests per endpoint
        endpoint_counts = defaultdict(int)
        for m in self._metrics:
            endpoint_counts[m.endpoint] += 1

        return {
            "total_requests": self._counters["total_requests"],
            "recent_requests": total,
            "error_count": errors,
            "error_rate": errors / max(1, total),
            "avg_latency_ms": round(avg_latency, 2),
            "p95_latency_ms": round(p95_latency, 2),
            "requests_by_status": {
                "2xx": self._counters["requests_2xx"],
                "4xx": self._counters["requests_4xx"],
                "5xx": self._counters["requests_5xx"]
            },
            "requests_by_endpoint": dict(endpoint_counts),
            "uptime_seconds": round(time.time() - self._start_time, 2),
            "service_health": {
                name: {
                    "status": health.status,
                    "latency_ms": health.latency_ms,
                    "error_rate": health.error_rate,
                    "last_check": health.last_check.isoformat()
                }
                for name, health in self._service_health.items()
            }
        }

    def get_prometheus_metrics(self) -> bytes:
        """Export all metrics in Prometheus format."""
        # Update uptime before generating metrics
        UPTIME_SECONDS.set(time.time() - self._start_time)

        # Generate Prometheus metrics using the custom registry
        return generate_latest(ai_service_registry)

    def get_prometheus_content_type(self) -> str:
        """Get Prometheus content type for HTTP responses."""
        return CONTENT_TYPE_LATEST


def timer():
    """Context manager for timing operations."""
    class Timer:
        def __init__(self):
            self.start = None
            self.end = None
            self.duration_ms = 0

        def __enter__(self):
            self.start = time.time()
            return self

        def __exit__(self, *args):
            self.end = time.time()
            self.duration_ms = (self.end - self.start) * 1000

    return Timer()


# Decorator for timing async functions
def track_latency(endpoint_name: str, metrics_collector: Optional[MetricsCollector] = None):
    """Decorator to track function latency with Prometheus integration."""
    def decorator(func):
        async def wrapper(*args, **kwargs):
            start = time.time()
            error = None
            success = True

            try:
                result = await func(*args, **kwargs)
                return result
            except Exception as e:
                error = str(e)
                success = False

                # Send to Sentry if configured
                if SENTRY_DSN:
                    with sentry_sdk.push_scope() as scope:
                        scope.set_tag("function", endpoint_name)
                        scope.set_context("function_call", {
                            "function": endpoint_name,
                            "args": str(args)[:500],  # Limit size
                            "kwargs": str(kwargs)[:500]
                        })
                        capture_exception(e)

                raise
            finally:
                duration_ms = (time.time() - start) * 1000
                logger.debug(f"{endpoint_name}: {duration_ms:.2f}ms")

                # Record in metrics collector if provided
                if metrics_collector:
                    await metrics_collector.record_ai_model_request(
                        model_name="internal",
                        operation=endpoint_name,
                        duration_ms=duration_ms,
                        success=success,
                        error=error
                    )

        return wrapper
    return decorator


# Global metrics instance
_global_metrics: Optional[MetricsCollector] = None


def get_metrics_collector() -> MetricsCollector:
    """Get or create global metrics collector instance."""
    global _global_metrics
    if _global_metrics is None:
        _global_metrics = MetricsCollector()
    return _global_metrics


def setup_sentry_context(user_id: Optional[str] = None, request_id: Optional[str] = None):
    """Setup Sentry context for the current request."""
    if not SENTRY_DSN:
        return

    if user_id:
        set_user({"id": user_id})

    if request_id:
        set_tag("request_id", request_id)


def capture_business_error(error: str, context: Optional[Dict[str, Any]] = None):
    """Capture business logic errors that should be tracked but not crash the service."""
    if not SENTRY_DSN:
        logger.warning(f"Business error: {error}")
        return

    with sentry_sdk.push_scope() as scope:
        scope.set_level("warning")
        scope.set_tag("error_type", "business_logic")

        if context:
            scope.set_context("business_context", context)

        capture_exception(Exception(f"Business Logic Error: {error}"))
