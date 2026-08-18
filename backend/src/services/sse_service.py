# sse_service.py
"""
Clean, robust Server-Sent Events (SSE) manager.

Features:
- Per-connection bounded asyncio.Queue to buffer events (prevents unbounded memory growth).
- Non-blocking enqueue (put_nowait) with graceful drop policy and logging.
- Hashable SSEConnection so connections may be stored in sets.
- Safe create_sse_response that starts a ping task and cleans up on disconnect.
- emit_* helper functions for common event types.
- close_all() to gracefully remove all connections on shutdown.
- Lightweight internal metrics hooks (optional) via `metrics` attribute on SSEManager.
"""
import asyncio
import json
import logging
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, Any, Optional, Set

from fastapi.responses import StreamingResponse

logger = logging.getLogger(__name__)

# Tunables (adjust via environment or import-time patching if desired)
DEFAULT_QUEUE_MAXSIZE = 100    # max events queued per connection
DEFAULT_PING_INTERVAL = 25.0   # seconds
DEFAULT_WAIT_TIMEOUT = 30.0    # seconds - how long to wait for events before sending a ping

# -------------------------
# Connection representation
# -------------------------
@dataclass
class SSEConnection:
    user_id: str
    connection_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    queue_maxsize: int = DEFAULT_QUEUE_MAXSIZE

    def __post_init__(self):
        # bounded queue to avoid unbounded memory usage if client is slow
        self.queue: asyncio.Queue = asyncio.Queue(maxsize=self.queue_maxsize)
        self.connected_at: datetime = datetime.utcnow()
        self.last_active: datetime = datetime.utcnow()

    def __repr__(self) -> str:
        return f"<SSEConnection user_id={self.user_id} connection_id={self.connection_id}>"

    # Make instances hashable so they can be placed into sets
    def __hash__(self) -> int:
        return hash(self.connection_id)

    def __eq__(self, other: object) -> bool:
        return isinstance(other, SSEConnection) and self.connection_id == other.connection_id

    def is_alive(self) -> bool:
        return True  # placeholder for future liveness checks

    def update_activity(self):
        self.last_active = datetime.utcnow()

    def try_enqueue(self, event: Dict[str, Any]) -> bool:
        """
        Try to enqueue an event without blocking.
        Returns True if enqueued, False if queue was full.
        """
        try:
            self.queue.put_nowait(event)
            self.update_activity()
            if event.get('type') != 'ping':
                logger.info("📥 Event enqueued to connection %s (user=%s): type=%s",
                           self.connection_id, self.user_id, event.get('type'))
            return True
        except asyncio.QueueFull:
            logger.warning("SSE queue full for connection %s (user=%s). Dropping event.", self.connection_id, self.user_id)
            return False
        except Exception as e:
            logger.exception("Unexpected error while enqueueing to SSE queue %s: %s", self.connection_id, e)
            return False

# -------------------------
# SSE Manager
# -------------------------
class SSEManager:
    """
    Manages SSE connections and broadcasting.
    - connections: user_id -> set(SSEConnection)
    - connection_lookup: connection_id -> SSEConnection
    """

    def __init__(self):
        self.connections: Dict[str, Set[SSEConnection]] = {}
        self.connection_lookup: Dict[str, SSEConnection] = {}
        # lightweight metrics counters (demo-friendly; can be replaced by real metrics collector)
        self.metrics = {
            "connections_total": 0,
            "connections_removed": 0,
            "events_enqueued": 0,
            "events_dropped": 0,
            "events_sent": 0
        }

    # -------- connection lifecycle --------
    def add_connection(self, user_id: str, queue_maxsize: Optional[int] = None) -> SSEConnection:
        """Create and register a new connection for a user."""
        conn = SSEConnection(user_id=user_id, queue_maxsize=(queue_maxsize or DEFAULT_QUEUE_MAXSIZE))
        self.connections.setdefault(user_id, set()).add(conn)
        self.connection_lookup[conn.connection_id] = conn
        self.metrics["connections_total"] += 1
        logger.info("SSE connection added: %s for user=%s", conn.connection_id, user_id)
        return conn

    def remove_connection(self, connection_id: str) -> None:
        """Unregister and cleanup a connection by id."""
        conn = self.connection_lookup.get(connection_id)
        if not conn:
            return
        user_id = conn.user_id
        # remove from user's set
        user_set = self.connections.get(user_id)
        if user_set:
            user_set.discard(conn)
            if not user_set:
                del self.connections[user_id]
        # remove from lookup
        del self.connection_lookup[connection_id]
        self.metrics["connections_removed"] += 1
        logger.info("SSE connection removed: %s for user=%s", connection_id, user_id)

    def get_connection(self, connection_id: str) -> Optional[SSEConnection]:
        return self.connection_lookup.get(connection_id)

    def get_user_connections(self, user_id: str) -> Set[SSEConnection]:
        return set(self.connections.get(user_id, set()))

    def get_connection_count(self) -> int:
        return len(self.connection_lookup)

    def get_user_connection_count(self, user_id: str) -> int:
        return len(self.connections.get(user_id, set()))

    # -------- broadcasting --------
    async def broadcast_to_user(self, user_id: str, event: Dict[str, Any]) -> int:
        """
        Broadcast an event to all connections for a specific user.
        Returns number of connections that accepted the event.
        """
        conns = list(self.get_user_connections(user_id))
        logger.info("📡 Broadcasting event type=%s to user=%s, found %d connections",
                   event.get('type'), user_id, len(conns))

        if not conns:
            logger.warning("⚠️ No SSE connections found for user=%s. Event will be lost: %s",
                         user_id, event.get('type'))
            return 0

        sent = 0
        dropped = 0
        for conn in conns:
            logger.debug("  → Attempting to enqueue to connection %s", conn.connection_id)
            ok = conn.try_enqueue(event)
            if ok:
                sent += 1
                self.metrics["events_enqueued"] += 1
            else:
                dropped += 1
                self.metrics["events_dropped"] += 1

        logger.info("✅ Broadcast complete: sent=%d, dropped=%d for user=%s", sent, dropped, user_id)
        return sent

    async def broadcast_to_all(self, event: Dict[str, Any]) -> int:
        """Broadcast an event to every connected user (fan-out)."""
        total = 0
        for user_id in list(self.connections.keys()):
            total += await self.broadcast_to_user(user_id, event)
        return total

    # -------- shutdown helpers --------
    async def close_all(self):
        """Gracefully remove all connections (useful on shutdown)."""
        ids = list(self.connection_lookup.keys())
        for cid in ids:
            try:
                self.remove_connection(cid)
            except Exception:
                logger.exception("Error removing SSE connection %s during shutdown", cid)
        logger.info("SSEManager.close_all completed. removed=%d", len(ids))

# Global singleton
sse_manager = SSEManager()

# -------------------------
# SSE HTTP response factory
# -------------------------
def format_sse_event(event: Dict[str, Any]) -> str:
    """Format an event dict to an SSE text block."""
    event_type = event.get("type", "message")
    event_id = event.get("id")
    data = event.get("data", {})

    payload = json.dumps(data, default=str, ensure_ascii=False)
    lines = []
    if event_id:
        lines.append(f"id: {event_id}")
    lines.append(f"event: {event_type}")
    # Break long JSON into multiple data: lines safely
    for chunk in payload.splitlines():
        lines.append(f"data: {chunk}")
    lines.append("")  # terminator
    return "\n".join(lines) + "\n"

async def _send_ping_loop(connection: SSEConnection, interval: float = DEFAULT_PING_INTERVAL):
    """Periodically enqueue lightweight ping events to keep client connection alive."""
    try:
        while True:
            await asyncio.sleep(interval)
            ping_event = {
                "type": "ping",
                "data": {"timestamp": datetime.utcnow().isoformat()},
                "id": str(uuid.uuid4())
            }
            # We don't await try_enqueue; it is synchronous and non-blocking
            if not connection.try_enqueue(ping_event):
                # If we can't enqueue, log and continue. Do not drop connection here.
                logger.debug("Ping dropped for connection %s (queue full)", connection.connection_id)
    except asyncio.CancelledError:
        # Task cancellation on connection close - expected
        logger.debug("Ping loop cancelled for connection %s", connection.connection_id)
    except Exception:
        logger.exception("Unexpected error in ping loop for %s", connection.connection_id)

async def create_sse_response(connection: SSEConnection, wait_timeout: float = DEFAULT_WAIT_TIMEOUT) -> StreamingResponse:
    """
    Return a FastAPI StreamingResponse for the provided connection.
    This function yields SSE-formatted bytes from the connection queue.
    Caller is responsible for registering the connection with sse_manager beforehand.
    """

    async def event_generator():
        # send initial handshake event
        try:
            # Send a comment first to flush any buffering
            yield ": SSE connection starting\n\n".encode("utf-8")

            init_event = {
                "type": "connection_established",
                "data": {"connection_id": connection.connection_id, "connected_at": connection.connected_at.isoformat()},
                "id": str(uuid.uuid4())
            }
            yield format_sse_event(init_event).encode("utf-8")

            # start ping background loop
            ping_task = asyncio.create_task(_send_ping_loop(connection))

            try:
                while True:
                    try:
                        event = await asyncio.wait_for(connection.queue.get(), timeout=wait_timeout)
                        is_ping = event.get('type') == 'ping'
                        if is_ping:
                            logger.debug("📤 Dequeued ping for connection %s", connection.connection_id)
                        else:
                            logger.info("📤 Dequeued event from connection %s: type=%s",
                                       connection.connection_id, event.get('type'))
                        try:
                            text = format_sse_event(event)
                            if not is_ping:
                                logger.info("📡 Sending SSE event to client: type=%s, formatted_length=%d",
                                           event.get('type'), len(text))
                            yield text.encode("utf-8")
                            sse_manager.metrics["events_sent"] += 1
                            if not is_ping:
                                logger.info("✅ Event sent successfully: type=%s", event.get('type'))
                        except Exception:
                            logger.exception("Failed to format/send SSE event for connection %s", connection.connection_id)
                    except asyncio.TimeoutError:
                        # Yield a light ping (if nothing happened)
                        ping_event = {
                            "type": "ping",
                            "data": {"timestamp": datetime.utcnow().isoformat()},
                            "id": str(uuid.uuid4())
                        }
                        yield format_sse_event(ping_event).encode("utf-8")
            except asyncio.CancelledError:
                logger.debug("SSE event generator cancelled for connection %s", connection.connection_id)
            finally:
                # ensure ping task stops
                if not ping_task.done():
                    ping_task.cancel()
                    try:
                        await ping_task
                    except Exception:
                        pass

        except Exception:
            logger.exception("Unhandled exception in SSE event generator for connection %s", connection.connection_id)
        finally:
            # always clean up the connection on generator exit
            sse_manager.remove_connection(connection.connection_id)

    # StreamingResponse config: disable buffering where possible
    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",  # helpful for nginx proxies
        },
    )

# -------------------------
# Event helpers (common event types)
# -------------------------
async def emit_document_processed(user_id: str, document_data: Dict[str, Any]) -> int:
    """
    Broadcast a document_processed event to a user's connections.
    Returns number of connections that accepted the event.
    """
    event = {
        "type": "document_processed",
        "data": {
            "document_id": document_data.get("id"),
            "title": document_data.get("title"),
            "category": document_data.get("category"),
            "status": document_data.get("status"),
            "priority": document_data.get("priority"),
            # truncate overly large summaries (defensive)
            "summary": (document_data.get("summary") or "")[:4096],
            "confidence": document_data.get("confidence"),
            "processed_at": datetime.utcnow().isoformat()
        },
        "id": str(uuid.uuid4())
    }
    sent = await sse_manager.broadcast_to_user(user_id, event)
    logger.info("Emitted document_processed to user=%s sent=%d title=%s", user_id, sent, document_data.get("title"))
    return sent

async def emit_processing_progress(user_id: str, progress_data: Dict[str, Any]) -> int:
    """
    Broadcast fine-grained processing progress updates.
    progress_data expected keys: document_id, stage, progress (0-100), message
    """
    event = {
        "type": "processing_progress",
        "data": {
            "document_id": progress_data.get("document_id"),
            "stage": progress_data.get("stage"),
            "progress": progress_data.get("progress", 0),
            "message": progress_data.get("message"),
            "updated_at": datetime.utcnow().isoformat()
        },
        "id": str(uuid.uuid4())
    }
    sent = await sse_manager.broadcast_to_user(user_id, event)
    logger.debug("Emitted processing_progress to user=%s stage=%s sent=%d", user_id, progress_data.get("stage"), sent)
    return sent

async def emit_notification(user_id: str, notification_data: Dict[str, Any]) -> int:
    """
    Broadcast an in-app notification event.
    """
    event = {
        "type": "notification",
        "data": {
            "id": notification_data.get("id", str(uuid.uuid4())),
            "title": notification_data.get("title"),
            "message": notification_data.get("message"),
            "level": notification_data.get("level", "info"),  # info, success, warning, error
            "action_url": notification_data.get("action_url"),
            "created_at": datetime.utcnow().isoformat()
        },
        "id": str(uuid.uuid4())
    }
    sent = await sse_manager.broadcast_to_user(user_id, event)
    logger.info("Emitted notification to user=%s title=%s sent=%d", user_id, notification_data.get("title"), sent)
    return sent
