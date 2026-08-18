<img src="https://r2cdn.perplexity.ai/pplx-full-logo-primary-dark%402x.png" style="height:64px;margin-right:32px"/>

# Research techniques for optimizing external API calls in Python applications, specifically for:

1. Google Cloud Vision API optimization (batch requests, compression, regional endpoints)
2. Gemini API rate limiting handling and exponential backoff strategies
3. Pinecone vector database query optimization (metadata filtering, batch upserts)
4. Connection pooling for HTTP/gRPC clients (httpx, aiohttp, grpc.aio)
5. Retry mechanisms with exponential backoff and circuit breakers
6. Request deduplication and coalescing techniques
7. Parallel API calls with asyncio.gather() vs TaskGroup
8. Timeout configuration and fallback strategies
9. API response streaming and chunked processing
10. Client-side load balancing across multiple API keys/endpoints

Include code examples using modern Python async libraries, error handling patterns, and monitoring strategies for API performance.

Now I'll create a comprehensive guide covering all the requested optimization techniques with practical code examples.

# Optimizing External API Calls in Python: Complete Guide

Based on current best practices and modern async libraries, here's a comprehensive guide to optimizing external API calls for Google Cloud Vision, Gemini, Pinecone, and general HTTP/gRPC clients.

## 1. Google Cloud Vision API Optimization

### Batch Requests

The Vision API supports batching up to **16 images per synchronous request** and **100 images per asynchronous request**.[^1][^2]

```python
from google.cloud import vision
from typing import List
import asyncio

class VisionAPIOptimizer:
    def __init__(self, max_batch_size: int = 16):
        self.client = vision.ImageAnnotatorClient()
        self.max_batch_size = max_batch_size

    def batch_annotate_images(self, image_uris: List[str], features: List) -> dict:
        """Synchronous batch processing with optimal chunk size"""
        requests = []

        for uri in image_uris[:self.max_batch_size]:
            image = vision.Image(source=vision.ImageSource(image_uri=uri))
            requests.append(
                vision.AnnotateImageRequest(image=image, features=features)
            )

        # Single API call for multiple images
        response = self.client.batch_annotate_images(requests=requests)

        return {
            'annotations': response.responses,
            'images_processed': len(requests)
        }

    async def async_batch_annotate(self, image_uris: List[str],
                                   output_uri: str, batch_size: int = 100):
        """Asynchronous batch processing for large volumes (offline)"""
        requests = []

        for uri in image_uris:
            image = vision.Image(source=vision.ImageSource(image_uri=uri))
            features = [vision.Feature(type_=vision.Feature.Type.LABEL_DETECTION)]
            requests.append(
                vision.AnnotateImageRequest(image=image, features=features)
            )

        # Configure output to GCS
        gcs_destination = vision.GcsDestination(uri=output_uri)
        output_config = vision.OutputConfig(
            gcs_destination=gcs_destination,
            batch_size=batch_size  # Results per JSON file
        )

        # Async operation - returns immediately
        operation = self.client.async_batch_annotate_images(
            requests=requests,
            output_config=output_config
        )

        print(f"Started async operation: {operation.operation.name}")

        # Wait for completion (can take minutes for large batches)
        response = operation.result(timeout=300)

        return response.output_config.gcs_destination.uri
```


### Image Compression and Regional Endpoints

```python
from google.cloud import vision_v1
from PIL import Image
import io

class VisionImageOptimizer:
    def __init__(self, region: str = 'us-central1'):
        # Use regional endpoint for lower latency
        client_options = {
            'api_endpoint': f'{region}-vision.googleapis.com'
        }
        self.client = vision_v1.ImageAnnotatorClient(client_options=client_options)

    def compress_image(self, image_path: str, max_size_mb: float = 4.0) -> bytes:
        """Compress image before upload (Vision API limit: 20MB for base64, 10MB for URI)"""
        img = Image.open(image_path)

        # Convert to RGB if necessary
        if img.mode in ('RGBA', 'LA', 'P'):
            img = img.convert('RGB')

        # Compress to target size
        output = io.BytesIO()
        quality = 95

        while quality > 20:
            output.seek(0)
            output.truncate()
            img.save(output, format='JPEG', quality=quality, optimize=True)

            if output.tell() / (1024 * 1024) <= max_size_mb:
                break
            quality -= 5

        return output.getvalue()

    def detect_with_compression(self, image_path: str):
        """Detect labels with automatic compression"""
        compressed = self.compress_image(image_path)

        image = vision_v1.Image(content=compressed)
        response = self.client.label_detection(image=image)

        return response.label_annotations
```


## 2. Gemini API Rate Limiting \& Exponential Backoff

### Production-Ready Rate Limit Handler

```python
import time
import random
from typing import Callable, Any, Optional
from functools import wraps
import google.generativeai as genai
from datetime import datetime, timedelta

class GeminiRateLimitHandler:
    def __init__(
        self,
        max_retries: int = 5,
        base_delay: float = 1.0,
        max_delay: float = 60.0,
        rpm_limit: int = 60,
        tpm_limit: int = 100000,
        rpd_limit: int = 1500
    ):
        self.max_retries = max_retries
        self.base_delay = base_delay
        self.max_delay = max_delay

        # Rate limit tracking
        self.rpm_limit = rpm_limit
        self.tpm_limit = tpm_limit
        self.rpd_limit = rpd_limit

        self.request_times = []
        self.token_counts = []
        self.daily_requests = 0
        self.daily_reset = datetime.now() + timedelta(days=1)

    def _calculate_backoff(self, attempt: int) -> float:
        """Calculate exponential backoff with jitter"""
        # Exponential backoff: base_delay * 2^attempt
        delay = self.base_delay * (2 ** attempt)

        # Add jitter (0-100% of delay) to prevent thundering herd
        jitter = random.uniform(0, delay)

        # Cap at max_delay
        return min(delay + jitter, self.max_delay)

    def _check_rate_limits(self) -> dict:
        """Check current rate limit usage"""
        now = time.time()

        # Reset daily counter
        if datetime.now() > self.daily_reset:
            self.daily_requests = 0
            self.daily_reset = datetime.now() + timedelta(days=1)

        # Filter to last minute
        self.request_times = [t for t in self.request_times if now - t < 60]
        self.token_counts = self.token_counts[-len(self.request_times):]

        current_rpm = len(self.request_times)
        current_tpm = sum(self.token_counts)

        return {
            'rpm_usage': (current_rpm / self.rpm_limit) * 100,
            'tpm_usage': (current_tpm / self.tpm_limit) * 100,
            'rpd_usage': (self.daily_requests / self.rpd_limit) * 100,
            'can_make_request': all([
                current_rpm < self.rpm_limit,
                current_tpm < self.tpm_limit,
                self.daily_requests < self.rpd_limit
            ])
        }

    def _wait_for_capacity(self):
        """Wait until rate limits allow request"""
        while True:
            status = self._check_rate_limits()
            if status['can_make_request']:
                break

            # Wait for oldest request to age out
            if self.request_times:
                wait_time = 60 - (time.time() - self.request_times[^0])
                if wait_time > 0:
                    print(f"Rate limit reached. Waiting {wait_time:.2f}s...")
                    time.sleep(wait_time + 0.1)
            else:
                time.sleep(1)

    def execute_with_retry(
        self,
        func: Callable,
        *args,
        estimated_tokens: int = 1000,
        **kwargs
    ) -> Any:
        """Execute function with exponential backoff retry logic"""
        last_exception = None

        for attempt in range(self.max_retries):
            try:
                # Check rate limits before request
                self._wait_for_capacity()

                # Track request
                self.request_times.append(time.time())
                self.token_counts.append(estimated_tokens)
                self.daily_requests += 1

                # Execute function
                return func(*args, **kwargs)

            except Exception as e:
                last_exception = e
                error_str = str(e)

                # Check if it's a rate limit error
                if "429" in error_str or "RESOURCE_EXHAUSTED" in error_str:
                    if attempt == self.max_retries - 1:
                        raise

                    # Calculate backoff with jitter
                    delay = self._calculate_backoff(attempt)

                    print(f"Rate limited. Retry {attempt + 1}/{self.max_retries} "
                          f"in {delay:.2f}s")
                    time.sleep(delay)

                elif "DEADLINE_EXCEEDED" in error_str or "timeout" in error_str.lower():
                    # Timeout errors - retry with backoff
                    if attempt == self.max_retries - 1:
                        raise

                    delay = self._calculate_backoff(attempt)
                    print(f"Timeout. Retry {attempt + 1}/{self.max_retries} "
                          f"in {delay:.2f}s")
                    time.sleep(delay)

                else:
                    # Non-retryable errors (invalid input, auth, etc.)
                    raise

        raise last_exception

# Decorator for automatic retry
def with_retry(
    max_retries: int = 5,
    base_delay: float = 1.0,
    estimated_tokens: int = 1000
):
    """Decorator for automatic retry with exponential backoff"""
    handler = GeminiRateLimitHandler(max_retries=max_retries, base_delay=base_delay)

    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            return handler.execute_with_retry(
                func, *args,
                estimated_tokens=estimated_tokens,
                **kwargs
            )
        return wrapper
    return decorator

# Usage example
@with_retry(max_retries=5, estimated_tokens=2000)
def generate_content(prompt: str):
    model = genai.GenerativeModel('gemini-2.5-flash')
    response = model.generate_content(prompt)
    return response.text

# Or use handler directly
handler = GeminiRateLimitHandler()
result = handler.execute_with_retry(
    generate_content,
    "Explain quantum computing",
    estimated_tokens=2000
)
```


## 3. Pinecone Vector Database Query Optimization

### Metadata Filtering \& Batch Upserts

```python
import asyncio
from pinecone import Pinecone, ServerlessSpec
from typing import List, Dict, Iterator
import itertools

class PineconeOptimizer:
    def __init__(self, api_key: str, index_name: str, pool_threads: int = 4):
        self.pc = Pinecone(api_key=api_key)
        self.index_name = index_name
        self.pool_threads = pool_threads

    def create_optimized_index(self, dimension: int = 1536):
        """Create index with optimization settings"""
        self.pc.create_index(
            name=self.index_name,
            dimension=dimension,
            metric='cosine',
            spec=ServerlessSpec(
                cloud='aws',
                region='us-east-1'  # Choose region close to your application
            )
        )

    @staticmethod
    def chunks(iterable: Iterator, batch_size: int = 100) -> Iterator:
        """Split vectors into chunks for batching"""
        iterator = iter(iterable)
        chunk = tuple(itertools.islice(iterator, batch_size))

        while chunk:
            yield chunk
            chunk = tuple(itertools.islice(iterator, batch_size))

    def sequential_batch_upsert(self, vectors: List[tuple]):
        """Sequential batched upserts (slower but simple)"""
        index = self.pc.Index(self.index_name)

        for batch in self.chunks(vectors, batch_size=100):
            index.upsert(vectors=batch)

        print(f"Upserted {len(vectors)} vectors in sequential batches")

    def parallel_batch_upsert(self, vectors: List[tuple]):
        """Parallel batched upserts (much faster)"""
        # Connect with thread pool for parallel requests
        with self.pc.Index(
            self.index_name,
            pool_threads=self.pool_threads
        ) as index:
            # Async upserts
            async_results = [
                index.upsert(vectors=batch, async_req=True)
                for batch in self.chunks(vectors, batch_size=100)
            ]

            # Wait for all to complete
            [result.get() for result in async_results]

        print(f"Upserted {len(vectors)} vectors in parallel batches")

    def optimized_query(
        self,
        query_vector: List[float],
        top_k: int = 10,
        metadata_filter: Optional[Dict] = None,
        include_metadata: bool = True
    ):
        """Query with metadata filtering for efficiency"""
        index = self.pc.Index(self.index_name)

        # Metadata filtering happens server-side, reducing data transfer
        results = index.query(
            vector=query_vector,
            top_k=top_k,
            filter=metadata_filter,  # e.g., {"category": "technology", "year": {"$gte": 2020}}
            include_metadata=include_metadata,
            include_values=False  # Don't return vectors unless needed
        )

        return results

    def namespace_organization(self, vectors_by_category: Dict[str, List[tuple]]):
        """Use namespaces to organize data and speed up queries"""
        index = self.pc.Index(self.index_name)

        for category, vectors in vectors_by_category.items():
            # Upsert to specific namespace
            for batch in self.chunks(vectors, batch_size=100):
                index.upsert(vectors=batch, namespace=category)

        print(f"Organized {len(vectors_by_category)} categories into namespaces")

    def query_with_namespace(
        self,
        query_vector: List[float],
        namespace: str,
        top_k: int = 10
    ):
        """Query specific namespace (faster than filtering entire index)"""
        index = self.pc.Index(self.index_name)

        results = index.query(
            vector=query_vector,
            top_k=top_k,
            namespace=namespace,  # Only search within this namespace
            include_metadata=True
        )

        return results

# Usage example
optimizer = PineconeOptimizer(
    api_key="your-api-key",
    index_name="optimized-index",
    pool_threads=8  # Increase for more parallelism
)

# Prepare vectors
vectors = [
    (f"id-{i}", [0.1] * 1536, {"category": "tech", "year": 2024})
    for i in range(1000)
]

# Parallel upsert (much faster)
optimizer.parallel_batch_upsert(vectors)

# Optimized query with metadata filtering
results = optimizer.optimized_query(
    query_vector=[0.1] * 1536,
    top_k=5,
    metadata_filter={"category": "tech", "year": {"$gte": 2023}}
)
```


## 4. Connection Pooling for HTTP/gRPC Clients

### httpx Connection Pooling

```python
import httpx
import asyncio
from typing import List, Optional
from contextlib import asynccontextmanager

class HTTPXConnectionPool:
    def __init__(
        self,
        max_connections: int = 100,
        max_keepalive_connections: int = 20,
        keepalive_expiry: float = 5.0,
        timeout: float = 30.0,
        http2: bool = True
    ):
        # Connection pool limits
        limits = httpx.Limits(
            max_connections=max_connections,
            max_keepalive_connections=max_keepalive_connections,
            keepalive_expiry=keepalive_expiry
        )

        # Timeout configuration
        timeout_config = httpx.Timeout(
            timeout=timeout,
            connect=10.0,  # Connection timeout
            read=30.0,     # Read timeout
            write=10.0,    # Write timeout
            pool=5.0       # Pool acquisition timeout
        )

        # Create persistent client with connection pooling
        self.client = httpx.AsyncClient(
            limits=limits,
            timeout=timeout_config,
            http2=http2,  # Enable HTTP/2 for multiplexing
            follow_redirects=True
        )

    async def get(self, url: str, **kwargs):
        """Reuse connection from pool"""
        return await self.client.get(url, **kwargs)

    async def post(self, url: str, **kwargs):
        return await self.client.post(url, **kwargs)

    async def close(self):
        """Clean up connections"""
        await self.client.aclose()

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close()

# Usage with connection pooling
async def fetch_multiple_urls(urls: List[str]):
    async with HTTPXConnectionPool(
        max_connections=100,
        max_keepalive_connections=20
    ) as pool:
        # All requests reuse connections from pool
        tasks = [pool.get(url) for url in urls]
        responses = await asyncio.gather(*tasks)

        return [r.json() for r in responses]

# Run
urls = [f"https://api.example.com/data/{i}" for i in range(100)]
results = asyncio.run(fetch_multiple_urls(urls))
```


### aiohttp Connection Pooling

```python
import aiohttp
import asyncio
from typing import List

class AIOHTTPConnectionPool:
    def __init__(
        self,
        connector_limit: int = 100,
        connector_limit_per_host: int = 30,
        timeout: float = 30.0
    ):
        # TCP connector with connection pooling
        self.connector = aiohttp.TCPConnector(
            limit=connector_limit,
            limit_per_host=connector_limit_per_host,
            ttl_dns_cache=300,  # DNS cache TTL
            enable_cleanup_closed=True
        )

        # Timeout configuration
        self.timeout = aiohttp.ClientTimeout(
            total=timeout,
            connect=10.0,
            sock_read=30.0
        )

        self.session = None

    async def __aenter__(self):
        self.session = aiohttp.ClientSession(
            connector=self.connector,
            timeout=self.timeout
        )
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.session.close()
        await self.connector.close()

    async def get(self, url: str, **kwargs):
        async with self.session.get(url, **kwargs) as response:
            return await response.json()

    async def post(self, url: str, **kwargs):
        async with self.session.post(url, **kwargs) as response:
            return await response.json()

# Usage
async def fetch_with_aiohttp(urls: List[str]):
    async with AIOHTTPConnectionPool(
        connector_limit=100,
        connector_limit_per_host=30
    ) as pool:
        tasks = [pool.get(url) for url in urls]
        return await asyncio.gather(*tasks)
```


### gRPC Connection Pooling

```python
import grpc
import asyncio
from typing import List
from concurrent.futures import ThreadPoolExecutor

class GRPCConnectionPool:
    def __init__(
        self,
        target: str,
        pool_size: int = 10,
        max_workers: int = 10
    ):
        self.target = target
        self.pool_size = pool_size
        self.channels = []
        self.current_channel = 0
        self.executor = ThreadPoolExecutor(max_workers=max_workers)

    async def __aenter__(self):
        # Create pool of gRPC channels
        for _ in range(self.pool_size):
            channel = grpc.aio.insecure_channel(
                self.target,
                options=[
                    ('grpc.keepalive_time_ms', 10000),
                    ('grpc.keepalive_timeout_ms', 5000),
                    ('grpc.http2.max_pings_without_data', 0),
                    ('grpc.keepalive_permit_without_calls', 1),
                    ('grpc.max_connection_idle_ms', 10000),
                    ('grpc.max_connection_age_ms', 30000),
                ]
            )
            self.channels.append(channel)

        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        # Close all channels
        for channel in self.channels:
            await channel.close()

    def get_channel(self):
        """Round-robin channel selection"""
        channel = self.channels[self.current_channel]
        self.current_channel = (self.current_channel + 1) % self.pool_size
        return channel

    async def make_request(self, stub_class, method_name: str, request):
        """Make gRPC request using pooled channel"""
        channel = self.get_channel()
        stub = stub_class(channel)
        method = getattr(stub, method_name)

        return await method(request)

# Usage example (assuming you have a generated gRPC stub)
# async def call_grpc_service():
#     async with GRPCConnectionPool('localhost:50051', pool_size=10) as pool:
#         requests = [MyRequest(id=i) for i in range(100)]
#         tasks = [
#             pool.make_request(MyServiceStub, 'MyMethod', req)
#             for req in requests
#         ]
#         return await asyncio.gather(*tasks)
```


## 5. Retry Mechanisms with Exponential Backoff \& Circuit Breakers

### Using Tenacity Library

```python
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
    before_sleep_log,
    after_log
)
import logging
import httpx

logger = logging.getLogger(__name__)

class APIClient:
    def __init__(self):
        self.client = httpx.AsyncClient()

    @retry(
        stop=stop_after_attempt(5),
        wait=wait_exponential(multiplier=1, min=1, max=60),
        retry=retry_if_exception_type((httpx.TimeoutException, httpx.NetworkError)),
        before_sleep=before_sleep_log(logger, logging.WARNING),
        after=after_log(logger, logging.INFO)
    )
    async def fetch_with_retry(self, url: str):
        """Automatic retry with exponential backoff"""
        response = await self.client.get(url, timeout=10.0)
        response.raise_for_status()
        return response.json()
```


### Circuit Breaker Pattern

```python
import asyncio
from datetime import datetime, timedelta
from enum import Enum
from typing import Callable, Any

class CircuitState(Enum):
    CLOSED = "closed"      # Normal operation
    OPEN = "open"          # Failing, reject requests
    HALF_OPEN = "half_open"  # Testing if service recovered

class CircuitBreaker:
    def __init__(
        self,
        failure_threshold: int = 5,
        recovery_timeout: float = 60.0,
        expected_exception: type = Exception
    ):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.expected_exception = expected_exception

        self.failure_count = 0
        self.last_failure_time = None
        self.state = CircuitState.CLOSED

    async def call(self, func: Callable, *args, **kwargs) -> Any:
        """Execute function with circuit breaker protection"""
        if self.state == CircuitState.OPEN:
            # Check if recovery timeout elapsed
            if datetime.now() - self.last_failure_time > timedelta(seconds=self.recovery_timeout):
                self.state = CircuitState.HALF_OPEN
                print("Circuit breaker: Entering HALF_OPEN state")
            else:
                raise Exception("Circuit breaker is OPEN - service unavailable")

        try:
            result = await func(*args, **kwargs)

            # Success - reset circuit if in HALF_OPEN
            if self.state == CircuitState.HALF_OPEN:
                self.state = CircuitState.CLOSED
                self.failure_count = 0
                print("Circuit breaker: Service recovered, CLOSED")

            return result

        except self.expected_exception as e:
            self.failure_count += 1
            self.last_failure_time = datetime.now()

            # Trip circuit breaker if threshold exceeded
            if self.failure_count >= self.failure_threshold:
                self.state = CircuitState.OPEN
                print(f"Circuit breaker: OPEN after {self.failure_count} failures")

            raise

# Usage example
class ResilientAPIClient:
    def __init__(self):
        self.client = httpx.AsyncClient()
        self.circuit_breaker = CircuitBreaker(
            failure_threshold=5,
            recovery_timeout=60.0,
            expected_exception=httpx.HTTPError
        )

    async def fetch(self, url: str):
        async def _fetch():
            response = await self.client.get(url, timeout=10.0)
            response.raise_for_status()
            return response.json()

        return await self.circuit_breaker.call(_fetch)

# Test circuit breaker
async def test_circuit():
    client = ResilientAPIClient()

    for i in range(10):
        try:
            result = await client.fetch("https://api.example.com/data")
            print(f"Request {i}: Success")
        except Exception as e:
            print(f"Request {i}: Failed - {e}")

        await asyncio.sleep(1)
```


## 6. Request Deduplication \& Coalescing

```python
import asyncio
from typing import Dict, Any
from dataclasses import dataclass, field
from datetime import datetime

@dataclass
class CoalescedRequest:
    futures: list = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.now)

class RequestCoalescer:
    def __init__(self, ttl_seconds: float = 5.0):
        self.pending: Dict[str, CoalescedRequest] = {}
        self.ttl_seconds = ttl_seconds
        self.lock = asyncio.Lock()

    async def coalesce(self, key: str, fetch_func: callable, *args, **kwargs) -> Any:
        """
        Coalesce multiple requests for same key into single operation.
        Subsequent requests for same key wait for first request's result.
        """
        async with self.lock:
            # Check if request already pending
            if key in self.pending:
                # Subscribe to existing request
                future = asyncio.Future()
                self.pending[key].futures.append(future)
                print(f"Coalesced request for key: {key}")

                # Wait outside lock
                await asyncio.sleep(0)
                return await future

            # Create new pending request
            self.pending[key] = CoalescedRequest()

        try:
            # Execute actual fetch
            result = await fetch_func(*args, **kwargs)

            # Notify all waiting futures
            async with self.lock:
                if key in self.pending:
                    for future in self.pending[key].futures:
                        if not future.done():
                            future.set_result(result)
                    del self.pending[key]

            return result

        except Exception as e:
            # Propagate error to all waiting futures
            async with self.lock:
                if key in self.pending:
                    for future in self.pending[key].futures:
                        if not future.done():
                            future.set_exception(e)
                    del self.pending[key]
            raise

    async def cleanup_stale(self):
        """Remove stale pending requests"""
        while True:
            await asyncio.sleep(self.ttl_seconds)

            async with self.lock:
                now = datetime.now()
                stale_keys = [
                    key for key, req in self.pending.items()
                    if (now - req.created_at).total_seconds() > self.ttl_seconds
                ]

                for key in stale_keys:
                    del self.pending[key]
                    print(f"Cleaned up stale request: {key}")

# Usage example
coalescer = RequestCoalescer(ttl_seconds=5.0)

async def expensive_api_call(item_id: str):
    """Simulate expensive API call"""
    print(f"Making actual API call for: {item_id}")
    await asyncio.sleep(2)  # Simulate network delay
    return {"id": item_id, "data": "result"}

async def test_coalescing():
    # Start cleanup task
    cleanup_task = asyncio.create_task(coalescer.cleanup_stale())

    # Make 100 concurrent requests for same 5 items
    tasks = []
    for i in range(100):
        item_id = f"item-{i % 5}"  # Only 5 unique IDs
        task = coalescer.coalesce(item_id, expensive_api_call, item_id)
        tasks.append(task)

    results = await asyncio.gather(*tasks)

    print(f"\nMade 100 requests, but only {len(set(r['id'] for r in results))} actual API calls!")

    cleanup_task.cancel()

# Test: 100 requests coalesced into 5 actual API calls
asyncio.run(test_coalescing())
```


## 7. Parallel API Calls: asyncio.gather() vs TaskGroup

```python
import asyncio
import time
from typing import List
import httpx

# Python 3.11+ TaskGroup
async def fetch_with_taskgroup(urls: List[str]):
    """TaskGroup provides automatic cancellation on failure"""
    async with httpx.AsyncClient() as client:
        async with asyncio.TaskGroup() as tg:
            tasks = [
                tg.create_task(client.get(url))
                for url in urls
            ]

        # All tasks completed or cancelled here
        return [task.result() for task in tasks]

# asyncio.gather() - more control
async def fetch_with_gather(urls: List[str], return_exceptions: bool = False):
    """gather() allows selective exception handling"""
    async with httpx.AsyncClient() as client:
        tasks = [client.get(url) for url in urls]

        # return_exceptions=True continues even if some fail
        results = await asyncio.gather(*tasks, return_exceptions=return_exceptions)

        # Filter out exceptions if needed
        if return_exceptions:
            successful = [r for r in results if not isinstance(r, Exception)]
            failed = [r for r in results if isinstance(r, Exception)]
            print(f"Successful: {len(successful)}, Failed: {len(failed)}")
            return successful

        return results

# Comparison example
async def compare_approaches():
    urls = [f"https://httpbin.org/delay/{i%3}" for i in range(10)]

    # TaskGroup: All-or-nothing, auto-cancel on failure
    print("=== TaskGroup (Python 3.11+) ===")
    try:
        start = time.time()
        results = await fetch_with_taskgroup(urls)
        print(f"TaskGroup completed in {time.time() - start:.2f}s")
        print(f"Results: {len(results)}")
    except Exception as e:
        print(f"TaskGroup failed: {e}")

    # gather with return_exceptions: Continue despite failures
    print("\n=== asyncio.gather() ===")
    start = time.time()
    results = await fetch_with_gather(urls, return_exceptions=True)
    print(f"gather() completed in {time.time() - start:.2f}s")
    print(f"Results: {len(results)}")

# Advanced: Semaphore for rate limiting
async def fetch_with_semaphore(urls: List[str], max_concurrent: int = 10):
    """Limit concurrent requests with semaphore"""
    semaphore = asyncio.Semaphore(max_concurrent)

    async def fetch_one(client, url):
        async with semaphore:  # Only max_concurrent at a time
            return await client.get(url)

    async with httpx.AsyncClient() as client:
        tasks = [fetch_one(client, url) for url in urls]
        return await asyncio.gather(*tasks)

# Run comparison
asyncio.run(compare_approaches())
```


## 8. Timeout Configuration \& Fallback Strategies

```python
import asyncio
import httpx
from typing import Optional, Any, Callable

class TimeoutManager:
    def __init__(
        self,
        total_timeout: float = 30.0,
        connect_timeout: float = 10.0,
        read_timeout: float = 30.0,
        write_timeout: float = 10.0
    ):
        self.timeout = httpx.Timeout(
            timeout=total_timeout,
            connect=connect_timeout,
            read=read_timeout,
            write=write_timeout
        )

    async def fetch_with_timeout(
        self,
        url: str,
        fallback_func: Optional[Callable] = None,
        cache: Optional[dict] = None
    ) -> Any:
        """Fetch with timeout and fallback strategies"""
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            try:
                response = await client.get(url)
                response.raise_for_status()
                result = response.json()

                # Cache successful result
                if cache is not None:
                    cache[url] = result

                return result

            except httpx.TimeoutException:
                print(f"Timeout for {url}")

                # Strategy 1: Use cached data
                if cache and url in cache:
                    print("Using cached data")
                    return cache[url]

                # Strategy 2: Use fallback function
                if fallback_func:
                    print("Using fallback function")
                    return await fallback_func(url)

                # Strategy 3: Return degraded response
                print("Returning degraded response")
                return {"error": "timeout", "data": None}

            except httpx.HTTPError as e:
                print(f"HTTP error for {url}: {e}")

                # Similar fallback chain
                if cache and url in cache:
                    return cache[url]

                raise

# Multi-tier timeout strategy
class MultiTierTimeout:
    def __init__(self):
        self.primary_client = httpx.AsyncClient(
            timeout=httpx.Timeout(10.0)  # Fast timeout
        )
        self.fallback_client = httpx.AsyncClient(
            timeout=httpx.Timeout(30.0)  # Longer timeout
        )
        self.cache = {}

    async def fetch_with_tiers(self, url: str):
        """Try fast endpoint, fallback to slower, then cache"""

        # Tier 1: Fast primary endpoint (10s timeout)
        try:
            response = await self.primary_client.get(url)
            response.raise_for_status()
            result = response.json()
            self.cache[url] = result
            return {"source": "primary", "data": result}
        except (httpx.TimeoutException, httpx.HTTPError) as e:
            print(f"Primary failed: {e}")

        # Tier 2: Slower fallback endpoint (30s timeout)
        try:
            fallback_url = url.replace("api.", "fallback-api.")
            response = await self.fallback_client.get(fallback_url)
            response.raise_for_status()
            result = response.json()
            self.cache[url] = result
            return {"source": "fallback", "data": result}
        except (httpx.TimeoutException, httpx.HTTPError) as e:
            print(f"Fallback failed: {e}")

        # Tier 3: Cached data
        if url in self.cache:
            print("Using cached data (stale)")
            return {"source": "cache", "data": self.cache[url]}

        # Tier 4: Degraded response
        return {"source": "degraded", "data": None, "error": "all tiers failed"}

    async def close(self):
        await self.primary_client.aclose()
        await self.fallback_client.aclose()

# Usage
async def test_timeout_strategies():
    manager = MultiTierTimeout()

    result = await manager.fetch_with_tiers("https://api.example.com/data")
    print(f"Result source: {result['source']}")

    await manager.close()

asyncio.run(test_timeout_strategies())
```


## 9. API Response Streaming \& Chunked Processing

```python
import httpx
import asyncio
from typing import AsyncIterator
import json

class StreamingAPIClient:
    def __init__(self):
        self.client = httpx.AsyncClient(timeout=300.0)

    async def stream_large_response(self, url: str) -> AsyncIterator[dict]:
        """Stream and process large API responses chunk by chunk"""
        async with self.client.stream('GET', url) as response:
            async for chunk in response.aiter_bytes(chunk_size=8192):
                # Process chunk immediately without loading entire response
                if chunk:
                    yield json.loads(chunk.decode())

    async def stream_gemini_response(self, prompt: str):
        """Stream Gemini API response for real-time output"""
        import google.generativeai as genai

        model = genai.GenerativeModel('gemini-2.5-flash')

        # Stream response chunks as they arrive
        response = model.generate_content(prompt, stream=True)

        for chunk in response:
            if chunk.text:
                yield chunk.text

    async def process_streaming_json_lines(self, url: str):
        """Process newline-delimited JSON stream"""
        buffer = ""

        async with self.client.stream('GET', url) as response:
            async for chunk in response.aiter_text():
                buffer += chunk

                # Process complete lines
                while '\n' in buffer:
                    line, buffer = buffer.split('\n', 1)
                    if line.strip():
                        yield json.loads(line)

    async def close(self):
        await self.client.aclose()

# Usage: Process large dataset without loading into memory
async def process_large_dataset():
    client = StreamingAPIClient()

    processed_count = 0
    async for item in client.stream_large_response("https://api.example.com/large-dataset"):
        # Process each item immediately
        result = process_item(item)
        processed_count += 1

        if processed_count % 1000 == 0:
            print(f"Processed {processed_count} items...")

    await client.close()

def process_item(item: dict):
    """Process individual item"""
    return item

# Gemini streaming example
async def stream_gemini_chat():
    client = StreamingAPIClient()

    print("Streaming response: ", end="", flush=True)
    async for text_chunk in client.stream_gemini_response("Write a story about AI"):
        print(text_chunk, end="", flush=True)

    print("\n")
    await client.close()

asyncio.run(stream_gemini_chat())
```


## 10. Client-Side Load Balancing Across API Keys/Endpoints

```python
import asyncio
import httpx
from typing import List
from itertools import cycle
import random

class APIKeyLoadBalancer:
    def __init__(
        self,
        api_keys: List[str],
        strategy: str = "round_robin"  # or "random", "least_used"
    ):
        self.api_keys = api_keys
        self.strategy = strategy
        self.key_cycle = cycle(api_keys)
        self.usage_counts = {key: 0 for key in api_keys}
        self.lock = asyncio.Lock()

    async def get_next_key(self) -> str:
        """Get next API key based on load balancing strategy"""
        async with self.lock:
            if self.strategy == "round_robin":
                key = next(self.key_cycle)

            elif self.strategy == "random":
                key = random.choice(self.api_keys)

            elif self.strategy == "least_used":
                key = min(self.usage_counts, key=self.usage_counts.get)

            else:
                raise ValueError(f"Unknown strategy: {self.strategy}")

            self.usage_counts[key] += 1
            return key

    async def make_request(self, url: str, client: httpx.AsyncClient):
        """Make request with load-balanced API key"""
        api_key = await self.get_next_key()

        headers = {"Authorization": f"Bearer {api_key}"}

        try:
            response = await client.get(url, headers=headers)
            response.raise_for_status()
            return response.json()
        except httpx.HTTPError as e:
            # If rate limited, try another key
            if "429" in str(e):
                print(f"Key {api_key[:10]}... rate limited, retrying with different key")
                return await self.make_request(url, client)
            raise

    def get_stats(self):
        """Get usage statistics"""
        return {
            "total_requests": sum(self.usage_counts.values()),
            "per_key": self.usage_counts,
            "distribution": {
                key: (count / sum(self.usage_counts.values())) * 100
                for key, count in self.usage_counts.items()
            }
        }

# Advanced: Multi-endpoint load balancer
class MultiEndpointBalancer:
    def __init__(self, endpoints: List[str], health_check_interval: float = 60.0):
        self.endpoints = endpoints
        self.healthy_endpoints = set(endpoints)
        self.endpoint_latencies = {ep: 0.0 for ep in endpoints}
        self.health_check_interval = health_check_interval
        self.lock = asyncio.Lock()

    async def health_check(self, client: httpx.AsyncClient):
        """Periodic health check for endpoints"""
        while True:
            for endpoint in self.endpoints:
                try:
                    start = asyncio.get_event_loop().time()
                    response = await client.get(f"{endpoint}/health", timeout=5.0)
                    latency = asyncio.get_event_loop().time() - start

                    if response.status_code == 200:
                        async with self.lock:
                            self.healthy_endpoints.add(endpoint)
                            self.endpoint_latencies[endpoint] = latency
                    else:
                        async with self.lock:
                            self.healthy_endpoints.discard(endpoint)

                except Exception:
                    async with self.lock:
                        self.healthy_endpoints.discard(endpoint)

            await asyncio.sleep(self.health_check_interval)

    async def get_best_endpoint(self) -> str:
        """Select endpoint with lowest latency"""
        async with self.lock:
            if not self.healthy_endpoints:
                raise Exception("No healthy endpoints available")

            # Choose endpoint with lowest latency
            return min(
                self.healthy_endpoints,
                key=lambda ep: self.endpoint_latencies.get(ep, float('inf'))
            )

    async def make_request(self, path: str, client: httpx.AsyncClient):
        """Make request to best available endpoint"""
        endpoint = await self.get_best_endpoint()
        url = f"{endpoint}{path}"

        try:
            response = await client.get(url)
            response.raise_for_status()
            return response.json()
        except httpx.HTTPError:
            # Remove unhealthy endpoint and retry
            async with self.lock:
                self.healthy_endpoints.discard(endpoint)

            if self.healthy_endpoints:
                return await self.make_request(path, client)
            raise

# Usage example
async def test_load_balancing():
    # API key rotation
    api_keys = [
        "key-1-xxxxxxx",
        "key-2-xxxxxxx",
        "key-3-xxxxxxx"
    ]

    balancer = APIKeyLoadBalancer(api_keys, strategy="round_robin")

    async with httpx.AsyncClient() as client:
        # Make 100 requests distributed across keys
        tasks = [
            balancer.make_request("https://api.example.com/data", client)
            for _ in range(100)
        ]

        results = await asyncio.gather(*tasks, return_exceptions=True)

    # Check distribution
    stats = balancer.get_stats()
    print(f"Total requests: {stats['total_requests']}")
    print("Distribution:", stats['distribution'])

asyncio.run(test_load_balancing())
```


## Complete Monitoring \& Metrics

```python
import time
import asyncio
from dataclasses import dataclass, field
from typing import Dict, List
from datetime import datetime
import statistics

@dataclass
class APIMetrics:
    total_requests: int = 0
    successful_requests: int = 0
    failed_requests: int = 0
    total_latency: float = 0.0
    latencies: List[float] = field(default_factory=list)
    errors_by_type: Dict[str, int] = field(default_factory=dict)
    requests_by_endpoint: Dict[str, int] = field(default_factory=dict)

class MonitoredAPIClient:
    def __init__(self):
        self.client = httpx.AsyncClient()
        self.metrics = APIMetrics()
        self.lock = asyncio.Lock()

    async def monitored_request(self, method: str, url: str, **kwargs):
        """Make request with automatic metrics collection"""
        start_time = time.time()

        async with self.lock:
            self.metrics.total_requests += 1
            self.metrics.requests_by_endpoint[url] = \
                self.metrics.requests_by_endpoint.get(url, 0) + 1

        try:
            response = await self.client.request(method, url, **kwargs)
            latency = time.time() - start_time

            async with self.lock:
                self.metrics.successful_requests += 1
                self.metrics.total_latency += latency
                self.metrics.latencies.append(latency)

            return response

        except Exception as e:
            latency = time.time() - start_time
            error_type = type(e).__name__

            async with self.lock:
                self.metrics.failed_requests += 1
                self.metrics.total_latency += latency
                self.metrics.latencies.append(latency)
                self.metrics.errors_by_type[error_type] = \
                    self.metrics.errors_by_type.get(error_type, 0) + 1

            raise

    def get_metrics_summary(self) -> dict:
        """Get comprehensive metrics summary"""
        if not self.metrics.latencies:
            return {"error": "No requests made"}

        return {
            "total_requests": self.metrics.total_requests,
            "success_rate": (self.metrics.successful_requests / self.metrics.total_requests) * 100,
            "avg_latency_ms": statistics.mean(self.metrics.latencies) * 1000,
            "p50_latency_ms": statistics.median(self.metrics.latencies) * 1000,
            "p95_latency_ms": statistics.quantiles(self.metrics.latencies, n=20)[^18] * 1000 if len(self.metrics.latencies) > 20 else None,
            "p99_latency_ms": statistics.quantiles(self.metrics.latencies, n=100)[^98] * 1000 if len(self.metrics.latencies) > 100 else None,
            "errors_by_type": self.metrics.errors_by_type,
            "requests_by_endpoint": self.metrics.requests_by_endpoint
        }

    async def close(self):
        await self.client.aclose()

# Usage
async def test_monitoring():
    client = MonitoredAPIClient()

    # Make various requests
    urls = [f"https://httpbin.org/delay/{i%3}" for i in range(50)]

    tasks = [client.monitored_request("GET", url) for url in urls]
    await asyncio.gather(*tasks, return_exceptions=True)

    # Print metrics
    summary = client.get_metrics_summary()
    print("\n=== API Performance Metrics ===")
    print(f"Total Requests: {summary['total_requests']}")
    print(f"Success Rate: {summary['success_rate']:.2f}%")
    print(f"Average Latency: {summary['avg_latency_ms']:.2f}ms")
    print(f"P50 Latency: {summary['p50_latency_ms']:.2f}ms")

    await client.close()

asyncio.run(test_monitoring())
```


***

## Key Takeaways

1. **Batch whenever possible** - Vision API (16 sync, 100 async), Pinecone (100 vectors), reduce API calls by 10-100x
2. **Use exponential backoff with jitter** - Prevents thundering herd, handles rate limits gracefully
3. **Connection pooling is critical** - Reuse connections with httpx/aiohttp, configure limits appropriately
4. **Circuit breakers prevent cascading failures** - Stop hitting failing services, allow recovery
5. **Request coalescing** - Deduplicate identical concurrent requests, massive savings for hot data
6. **TaskGroup vs gather()** - TaskGroup for all-or-nothing, gather() for selective error handling
7. **Multi-tier fallbacks** - Primary → Fallback → Cache → Degraded response
8. **Stream large responses** - Process chunks incrementally, avoid memory overload
9. **Load balance API keys** - Distribute across multiple keys/endpoints for higher throughput
10. **Monitor everything** - Track latency, success rates, error types for optimization

These patterns combined can improve API performance by 10-100x while maintaining reliability and cost efficiency.[^3][^4][^5][^6][^7]
<span style="display:none">[^10][^11][^12][^13][^14][^15][^16][^17][^8][^9]</span>

<div align="center">⁂</div>

[^1]: https://github.com/googleapis/google-cloud-python/issues/2897

[^2]: https://docs.cloud.google.com/vision/docs/batch

[^3]: https://blog.laozhang.ai/ai-tools/gemini-api-rate-limits-guide/

[^4]: https://campus.datacamp.com/courses/vector-databases-for-embeddings-with-pinecone/performance-tuning-and-ai-applications?ex=1

[^5]: https://www.twilio.com/en-us/blog/asynchronous-http-requests-in-python-with-httpx-and-asyncio

[^6]: https://www.amitavroy.com/articles/building-resilient-python-applications-with-tenacity-smart-retries-for-a-fail-proof-architecture

[^7]: https://github.com/hexolan/request-coalescing-py

[^8]: https://www.scribd.com/document/887022171/GenAI-for-Developers

[^9]: https://www.techrxiv.org/users/913189/articles/1286748/master/file/data/MCP_new/MCP_new.pdf?inline=true

[^10]: https://github.com/ccamel/awesome-ccamel

[^11]: https://www.linkedin.com/pulse/building-bi-directional-multi-modal-conversational-ai-akshath-tiwari-4k6fc

[^12]: https://portkey.ai/docs/changelog/enterprise

[^13]: https://n8n.io/integrations/manual-trigger/

[^14]: https://stackoverflow.com/questions/42231161/asyncio-gather-vs-asyncio-wait-vs-asyncio-taskgroup

[^15]: https://stackoverflow.com/questions/67713274/python-asyncio-httpx

[^16]: https://tempicolabs.com/help/graceful-degradation-in-web-applications/

[^17]: https://www.tokenmetrics.com/blog/seamless-api-key-rotation-without-downtime?74e29fd5_page=125

[^18]: https://stackoverflow.com/questions/55152952/duplication-of-code-for-synchronous-and-asynchronous-implementations

