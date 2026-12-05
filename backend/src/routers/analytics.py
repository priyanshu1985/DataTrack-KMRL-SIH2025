"""
Analytics router for DataTrack dashboard and analytics pages.
Provides aggregated metrics with:
- Read-through TTL caching (Cache-Aside) + invalidation hook
- Single-round-trip PostgreSQL RPC when deployed
- Parallelized asyncio.gather + head-only count queries fallback (no full-table scan)
"""
import asyncio
import functools
import logging
import threading
import time
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import JSONResponse

from ..routers.auth import get_current_user
from ..schemas.requests import DocumentCategory
from ..services.document_service import get_document_service, DocumentService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/analytics", tags=["Analytics"])


class _AnalyticsTTLCache:
    """Thread-safe short-TTL read-through cache for analytics responses."""

    def __init__(self):
        self._store: Dict[str, tuple[float, Dict[str, Any]]] = {}
        self._lock = threading.Lock()

    def get(self, key: str) -> Optional[Dict[str, Any]]:
        now = time.time()
        with self._lock:
            entry = self._store.get(key)
            if not entry:
                return None
            expires_at, data = entry
            if now >= expires_at:
                del self._store[key]
                return None
            return data

    def set(self, key: str, data: Dict[str, Any], ttl_seconds: int) -> None:
        with self._lock:
            self._store[key] = (time.time() + ttl_seconds, data)

    def clear(self) -> None:
        with self._lock:
            self._store.clear()


_analytics_cache = _AnalyticsTTLCache()


def invalidate_analytics_cache() -> None:
    """Invalidate cached dashboard and analytics payloads on document mutations."""
    _analytics_cache.clear()


# Async helper for blocking Supabase calls
async def run_sync(f, *args, **kwargs):
    """Run a synchronous function in a thread to avoid blocking the event loop."""
    return await asyncio.to_thread(functools.partial(f, *args, **kwargs))


async def _fetch_dashboard_via_rpc(client) -> Optional[Dict[str, Any]]:
    """Attempt single-round-trip SQL aggregation via Supabase RPC."""
    try:
        res = await run_sync(lambda: client.rpc("get_dashboard_stats").execute())
        if isinstance(res.data, dict):
            return res.data
    except Exception as e:
        logger.debug(f"get_dashboard_stats RPC unavailable, using parallel query fallback: {e}")
    return None


async def _fetch_dashboard_parallel(client) -> Dict[str, Any]:
    """Fallback: run all dashboard counts and lists concurrently without scanning the full table."""
    today_start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0).isoformat()
    known_categories = [c.value for c in DocumentCategory]

    total_task = run_sync(lambda: client.table("documents").select("id", count="exact", head=True).execute())
    processing_task = run_sync(
        lambda: client.table("documents").select("id", count="exact", head=True).eq("status", "PROCESSING").execute()
    )
    completed_today_task = run_sync(
        lambda: client.table("documents")
        .select("id", count="exact", head=True)
        .eq("status", "COMPLETED")
        .gte("created_at", today_start)
        .execute()
    )
    failed_task = run_sync(
        lambda: client.table("documents").select("id", count="exact", head=True).eq("status", "FAILED").execute()
    )
    recent_task = run_sync(
        lambda: client.table("documents")
        .select("id, title, filename, category, status, created_at, priority")
        .order("created_at", desc=True)
        .limit(10)
        .execute()
    )
    alerts_task = run_sync(
        lambda: client.table("documents")
        .select("id, title, filename, priority, category, status")
        .gte("priority", 7)
        .order("priority", desc=True)
        .limit(10)
        .execute()
    )
    category_tasks = [
        run_sync(
            lambda cat=cat: client.table("documents")
            .select("id", count="exact", head=True)
            .eq("category", cat)
            .execute()
        )
        for cat in known_categories
    ]

    results = await asyncio.gather(
        total_task,
        processing_task,
        completed_today_task,
        failed_task,
        recent_task,
        alerts_task,
        *category_tasks,
    )

    total_res, proc_res, comp_res, fail_res, recent_res, alerts_res = results[:6]
    cat_results = results[6:]

    total_documents = total_res.count or 0
    categorized_sum = 0
    category_counts: Dict[str, int] = {}
    for cat, res in zip(known_categories, cat_results):
        cnt = res.count or 0
        if cnt > 0:
            category_counts[cat] = cnt
            categorized_sum += cnt

    uncategorized = max(0, total_documents - categorized_sum)
    if uncategorized > 0:
        category_counts["GENERAL"] = category_counts.get("GENERAL", 0) + uncategorized

    category_distribution = [
        {"name": k, "value": v}
        for k, v in sorted(category_counts.items(), key=lambda x: x[1], reverse=True)
    ]

    return {
        "total_documents": total_documents,
        "processing_count": proc_res.count or 0,
        "completed_today": comp_res.count or 0,
        "failed_count": fail_res.count or 0,
        "recent_documents": recent_res.data or [],
        "category_distribution": category_distribution,
        "priority_alerts": alerts_res.data or [],
    }


@router.get("/dashboard")
async def get_dashboard_stats(
    request: Request,
    doc_service: DocumentService = Depends(get_document_service),
    current_user: Dict = Depends(get_current_user)
):
    """
    Get dashboard overview stats (read-through cached, single RPC or parallel queries).
    """
    try:
        cache_key = "dashboard:global"
        cached = _analytics_cache.get(cache_key)
        if cached is not None:
            return JSONResponse(
                status_code=200,
                content={
                    "success": True,
                    "data": cached,
                    "message": "Dashboard stats retrieved (cached)"
                },
                headers={"X-Cache": "HIT"}
            )

        client = doc_service.supabase
        if not client:
            raise Exception("Supabase client not available")

        payload = await _fetch_dashboard_via_rpc(client)
        if payload is None:
            payload = await _fetch_dashboard_parallel(client)

        _analytics_cache.set(cache_key, payload, ttl_seconds=30)

        return JSONResponse(
            status_code=200,
            content={
                "success": True,
                "data": payload,
                "message": "Dashboard stats retrieved"
            },
            headers={"X-Cache": "MISS"}
        )

    except Exception as e:
        logger.exception(f"Get dashboard stats failed: {e}")
        return JSONResponse(
            status_code=500,
            content={
                "success": False,
                "error": str(e),
                "data": None
            }
        )


@router.get("/stats")
async def get_analytics_stats(
    request: Request,
    days: int = Query(30, ge=1, le=365, description="Number of days to analyze"),
    doc_service: DocumentService = Depends(get_document_service),
    current_user: Dict = Depends(get_current_user)
):
    """
    Get analytics page stats for last N days.

    Returns:
    - processing_volume: Daily document counts
    - category_distribution: Group by category
    - priority_distribution: Group by priority buckets
    - top_entities: Most common entities by type
    - language_distribution: Group by language
    - success_rate: Percentage completed vs total
    - avg_processing_time_seconds: Average processing time
    """
    try:
        cache_key = f"stats:{days}"
        cached = _analytics_cache.get(cache_key)
        if cached is not None:
            return JSONResponse(
                status_code=200,
                content={
                    "success": True,
                    "data": cached,
                    "message": f"Analytics stats for last {days} days retrieved (cached)"
                },
                headers={"X-Cache": "HIT"}
            )

        client = doc_service.supabase
        if not client:
            raise Exception("Supabase client not available")

        # Date range
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days)

        # Run document range query and entities query concurrently
        docs_in_range_result, entities_result = await asyncio.gather(
            run_sync(
                lambda: client.table("documents")
                    .select("created_at, updated_at, status, category, priority, language")
                    .gte("created_at", start_date.isoformat())
                    .execute()
            ),
            run_sync(
                lambda: client.table("entities")
                    .select("entity_type")
                    .limit(1000)
                    .execute()
            ),
        )
        docs_in_range = docs_in_range_result.data or []

        # Processing volume by date
        volume_by_date: Dict[str, int] = {}
        for doc in docs_in_range:
            date_str = doc["created_at"][:10]  # YYYY-MM-DD
            volume_by_date[date_str] = volume_by_date.get(date_str, 0) + 1

        processing_volume = [
            {"date": date, "count": count}
            for date, count in sorted(volume_by_date.items())
        ]

        # Category distribution
        category_counts: Dict[str, int] = {}
        for doc in docs_in_range:
            cat = doc.get("category") or "GENERAL"
            category_counts[cat] = category_counts.get(cat, 0) + 1

        category_distribution = [
            {"name": k, "value": v}
            for k, v in sorted(category_counts.items(), key=lambda x: x[1], reverse=True)
        ]

        # Priority distribution (buckets)
        priority_buckets = {
            "Low (1-3)": 0,
            "Medium (4-6)": 0,
            "High (7-8)": 0,
            "Critical (9-10)": 0
        }
        for doc in docs_in_range:
            p = doc.get("priority")
            if p is None:
                continue
            if p <= 3:
                priority_buckets["Low (1-3)"] += 1
            elif p <= 6:
                priority_buckets["Medium (4-6)"] += 1
            elif p <= 8:
                priority_buckets["High (7-8)"] += 1
            else:
                priority_buckets["Critical (9-10)"] += 1

        priority_distribution = [
            {"name": k, "value": v}
            for k, v in priority_buckets.items()
        ]

        entity_type_counts: Dict[str, int] = {}
        for ent in (entities_result.data or []):
            etype = ent.get("entity_type") or "UNKNOWN"
            entity_type_counts[etype] = entity_type_counts.get(etype, 0) + 1

        top_entities = sorted(
            [{"type": k, "count": v} for k, v in entity_type_counts.items()],
            key=lambda x: x["count"],
            reverse=True
        )[:10]

        # Language distribution
        lang_counts: Dict[str, int] = {}
        for doc in docs_in_range:
            lang = doc.get("language") or "en"
            lang_counts[lang] = lang_counts.get(lang, 0) + 1

        language_distribution = [
            {"name": k, "value": v}
            for k, v in sorted(lang_counts.items(), key=lambda x: x[1], reverse=True)
        ]

        # Success rate
        total = len(docs_in_range)
        completed = sum(1 for d in docs_in_range if d.get("status") == "COMPLETED")
        success_rate = round((completed / total * 100), 1) if total > 0 else 0

        # Average processing time (calculate from created_at to updated_at for COMPLETED docs)
        processing_times = []
        for d in docs_in_range:
            if d.get("status") == "COMPLETED" and d.get("created_at") and d.get("updated_at"):
                try:
                    created = datetime.fromisoformat(d["created_at"].replace('Z', '+00:00'))
                    updated = datetime.fromisoformat(d["updated_at"].replace('Z', '+00:00'))
                    time_diff_seconds = (updated - created).total_seconds()
                    if time_diff_seconds > 0:
                        processing_times.append(time_diff_seconds)
                except (ValueError, TypeError):
                    continue

        avg_processing_time = (
            round(sum(processing_times) / len(processing_times), 1)
            if processing_times else 0
        )

        stats_payload = {
            "processing_volume": processing_volume,
            "category_distribution": category_distribution,
            "priority_distribution": priority_distribution,
            "top_entities": top_entities,
            "language_distribution": language_distribution,
            "success_rate": success_rate,
            "avg_processing_time": avg_processing_time,
            "total_entities": sum(int(e.get("count", 0)) for e in top_entities),
            "total_documents": total
        }
        _analytics_cache.set(cache_key, stats_payload, ttl_seconds=60)

        return JSONResponse(
            status_code=200,
            content={
                "success": True,
                "data": stats_payload,
                "message": f"Analytics stats for last {days} days retrieved"
            },
            headers={"X-Cache": "MISS"}
        )

    except Exception as e:
        logger.exception(f"Get analytics stats failed: {e}")
        return JSONResponse(
            status_code=500,
            content={
                "success": False,
                "error": str(e),
                "data": None
            }
        )
