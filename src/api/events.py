from __future__ import annotations

from typing import Literal, Optional

from fastapi import APIRouter, Query

from src.core.monitoring.events import EventCategory, activity_events
from src.core.middleware.auth import APIKeyDep

router = APIRouter(prefix="/events", tags=["events"])


@router.get("/recent")
async def get_recent_events(
    limit: int = Query(50, ge=1, le=200),
    category: Optional[EventCategory] = Query(None),
    api_key: APIKeyDep = None,
):
    """Return recent activity events for the dashboard.

    Results are ordered from newest to oldest.
    """

    return {"events": activity_events.recent(limit=limit, category=category)}
