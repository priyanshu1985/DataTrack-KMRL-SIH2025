"""
Analytics router for DataTrack dashboard and analytics pages.
Provides simple, aggregated metrics from documents and entities tables.
"""
import asyncio
import functools
import logging
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import JSONResponse

from ..routers.auth import get_current_user
from ..services.document_service import get_document_service, DocumentService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/analytics", tags=["Analytics"])


# Async helper for blocking Supabase calls
async def run_sync(f, *args, **kwargs):
    """Run a synchronous function in a thread to avoid blocking the event loop."""
    return await asyncio.to_thread(functools.partial(f, *args, **kwargs))


@router.get("/dashboard")
async def get_dashboard_stats(
    request: Request,
    doc_service: DocumentService = Depends(get_document_service),
    current_user: Dict = Depends(get_current_user)
):
    """
    Get dashboard overview stats.

    Returns:
    - total_documents: Total count
    - processing_count: Currently processing
    - completed_today: Completed since midnight
    - failed_count: Failed documents
    - recent_documents: Last 10 documents
    - category_distribution: Group by category
    - priority_alerts: Documents with priority >= 7
    """
    try:
        client = doc_service.supabase
        if not client:
            raise Exception("Supabase client not available")

        # Total documents count
        total_result = await run_sync(
            lambda: client.table("documents").select("id", count="exact").execute()
        )
        total_documents = total_result.count or 0

        # Processing count
        processing_result = await run_sync(
            lambda: client.table("documents")
                .select("id", count="exact")
                .eq("status", "PROCESSING")
                .execute()
        )
        processing_count = processing_result.count or 0

        # Completed today
        today_start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0).isoformat()
        completed_today_result = await run_sync(
            lambda: client.table("documents")
                .select("id", count="exact")
                .eq("status", "COMPLETED")
                .gte("created_at", today_start)
                .execute()
        )
        completed_today = completed_today_result.count or 0

        # Failed count
        failed_result = await run_sync(
            lambda: client.table("documents")
                .select("id", count="exact")
                .eq("status", "FAILED")
                .execute()
        )
        failed_count = failed_result.count or 0

        # Recent documents (last 10)
        recent_docs_result = await run_sync(
            lambda: client.table("documents")
                .select("id, title, filename, category, status, created_at, priority")
                .order("created_at", desc=True)
                .limit(10)
                .execute()
        )
        recent_documents = recent_docs_result.data or []

        # Category distribution
        all_docs_result = await run_sync(
            lambda: client.table("documents")
                .select("category")
                .execute()
        )

        category_counts: Dict[str, int] = {}
        for doc in (all_docs_result.data or []):
            cat = doc.get("category") or "GENERAL"
            category_counts[cat] = category_counts.get(cat, 0) + 1

        category_distribution = [
            {"name": k, "value": v}
            for k, v in sorted(category_counts.items(), key=lambda x: x[1], reverse=True)
        ]

        # Priority alerts (priority >= 7)
        priority_alerts_result = await run_sync(
            lambda: client.table("documents")
                .select("id, title, filename, priority, category, status")
                .gte("priority", 7)
                .order("priority", desc=True)
                .limit(10)
                .execute()
        )
        priority_alerts = priority_alerts_result.data or []

        return JSONResponse(
            status_code=200,
            content={
                "success": True,
                "data": {
                    "total_documents": total_documents,
                    "processing_count": processing_count,
                    "completed_today": completed_today,
                    "failed_count": failed_count,
                    "recent_documents": recent_documents,
                    "category_distribution": category_distribution,
                    "priority_alerts": priority_alerts
                },
                "message": "Dashboard stats retrieved"
            }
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
        client = doc_service.supabase
        if not client:
            raise Exception("Supabase client not available")

        # Date range
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days)

        # Get all documents in range
        docs_in_range_result = await run_sync(
            lambda: client.table("documents")
                .select("created_at, updated_at, status, category, priority, language")
                .gte("created_at", start_date.isoformat())
                .execute()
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

        # Top entities from entities table
        entities_result = await run_sync(
            lambda: client.table("entities")
                .select("entity_type, entity_value")
                .limit(1000)  # Limit to avoid huge queries
                .execute()
        )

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

        return JSONResponse(
            status_code=200,
            content={
                "success": True,
                "data": {
                    "processing_volume": processing_volume,
                    "category_distribution": category_distribution,
                    "priority_distribution": priority_distribution,
                    "top_entities": top_entities,
                    "language_distribution": language_distribution,
                    "success_rate": success_rate,
                    "avg_processing_time": avg_processing_time,
                    "total_entities": sum(int(e.get("count", 0)) for e in top_entities),
                    "total_documents": total
                },
                "message": f"Analytics stats for last {days} days retrieved"
            }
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
