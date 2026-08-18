"""
Monitoring Middleware for automatic request tracking.
Integrates with Prometheus metrics and Sentry error tracking.
"""

import time
import uuid
import logging
from typing import Callable
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response
import sentry_sdk
from sentry_sdk import set_tag, set_context

from ..utils.monitoring import get_metrics_collector, setup_sentry_context

logger = logging.getLogger(__name__)


class MetricsMiddleware(BaseHTTPMiddleware):
    """
    Middleware that automatically tracks all HTTP requests with:
    - Request/response metrics (Prometheus)
    - Error tracking (Sentry)
    - Performance monitoring
    - Request correlation IDs
    """

    def __init__(self, app, service_name: str = "datatrack-ai"):
        super().__init__(app)
        self.metrics = get_metrics_collector()
        self.service_name = service_name

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # Generate request ID for tracking
        request_id = str(uuid.uuid4())

        # Extract user info if available (from headers, JWT, etc.)
        user_id = request.headers.get("X-User-ID")

        # Setup Sentry context
        setup_sentry_context(user_id=user_id, request_id=request_id)

        # Set additional Sentry tags
        if sentry_sdk.Hub.current:
            set_tag("service", self.service_name)
            set_tag("endpoint", request.url.path)
            set_tag("method", request.method)

            # Set request context
            set_context("request", {
                "id": request_id,
                "method": request.method,
                "url": str(request.url),
                "headers": dict(request.headers),
                "user_agent": request.headers.get("user-agent", "unknown")
            })

        # Record start time
        start_time = time.time()

        # Process request
        response = None
        error = None
        status_code = 500  # Default error status

        try:
            response = await call_next(request)
            status_code = response.status_code

            # Check for application errors in successful HTTP responses
            if 400 <= status_code < 500:
                error = f"Client error: {status_code}"
            elif status_code >= 500:
                error = f"Server error: {status_code}"

        except Exception as e:
            error = str(e)
            logger.error(f"Request {request_id} failed: {e}", exc_info=True)

            # Create error response
            from starlette.responses import JSONResponse
            response = JSONResponse(
                status_code=500,
                content={
                    "detail": "Internal server error",
                    "request_id": request_id,
                    "success": False
                }
            )
            status_code = 500

            # The exception will automatically be sent to Sentry by their integration

        finally:
            # Calculate duration
            duration_ms = (time.time() - start_time) * 1000

            # Normalize endpoint for metrics (remove IDs, query params)
            endpoint = self._normalize_endpoint(request.url.path)

            # Record metrics
            await self.metrics.record_request(
                endpoint=endpoint,
                method=request.method,
                status_code=status_code,
                duration_ms=duration_ms,
                error=error,
                user_id=user_id,
                request_id=request_id
            )

            # Add response headers
            if response:
                response.headers["X-Request-ID"] = request_id
                response.headers["X-Response-Time"] = f"{duration_ms:.2f}ms"

            # Log request completion
            log_level = logging.WARNING if status_code >= 400 else logging.INFO
            logger.log(
                log_level,
                f"{request.method} {request.url.path} - {status_code} - {duration_ms:.2f}ms"
            )

        return response

    def _normalize_endpoint(self, path: str) -> str:
        """
        Normalize endpoint paths for consistent metrics.
        Replace dynamic segments with placeholders.
        """
        # Remove query parameters
        if "?" in path:
            path = path.split("?")[0]

        # Common patterns for KMRL DataTrack API
        patterns = [
            ("/api/documents/", "/api/documents/{id}"),
            ("/api/similar/", "/api/similar/{id}"),
            ("/api/jobs/", "/api/jobs/{id}"),
        ]

        for pattern_prefix, normalized in patterns:
            if path.startswith(pattern_prefix) and len(path) > len(pattern_prefix):
                # Check if what follows looks like an ID
                remainder = path[len(pattern_prefix):]
                if "/" in remainder:
                    # More complex path, normalize the ID part
                    parts = remainder.split("/")
                    if len(parts[0]) > 10:  # Likely an ID
                        path = pattern_prefix.rstrip("/") + "/{id}/" + "/".join(parts[1:])
                elif len(remainder) > 10:  # Likely an ID
                    path = normalized

        return path


class HealthCheckMiddleware(BaseHTTPMiddleware):
    """
    Middleware to track active connections for health monitoring.
    """

    def __init__(self, app):
        super().__init__(app)
        self.metrics = get_metrics_collector()
        self._active_requests = 0

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # Increment active connections
        self._active_requests += 1
        await self.metrics.update_active_connections(self._active_requests)

        try:
            response = await call_next(request)
            return response
        finally:
            # Decrement active connections
            self._active_requests -= 1
            await self.metrics.update_active_connections(self._active_requests)


class ErrorCaptureMiddleware(BaseHTTPMiddleware):
    """
    Additional error capture middleware for specific business logic errors.
    Complements Sentry's automatic error capture.
    """

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        try:
            return await call_next(request)
        except Exception as e:
            # Log detailed error information
            logger.error(
                f"Unhandled error in {request.method} {request.url.path}",
                exc_info=True,
                extra={
                    "request_method": request.method,
                    "request_path": request.url.path,
                    "request_query": str(request.query_params),
                    "error_type": type(e).__name__,
                    "error_message": str(e)
                }
            )

            # Re-raise to let Sentry handle it
            raise
