import asyncio
import time

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import func, select
from starlette.concurrency import run_in_threadpool

from app.core.ratelimit import limiter
from app.db.session import SessionLocal
from app.models import Scholarship
from app.services.email import send_contact_message

router = APIRouter(prefix="/api/public", tags=["public"])

_STATS_TTL_SECONDS = 120
_stats_cache: dict[str, object] = {"expires": 0.0, "value": None}
_featured_cache: dict[str, object] = {"expires": 0.0, "value": None}
_stats_lock = asyncio.Lock()
_featured_lock = asyncio.Lock()
_stats_refreshing = False
_featured_refreshing = False

def _featured_card(item: Scholarship) -> dict:
    source = item.source_data or {}
    return {
        "scholarship_id": item.scholarship_id,
        "title": item.title,
        "university_name": item.university_name,
        "host_country": item.host_country,
        "application_url": item.application_url,
        "level": item.level,
        "scholarship_type": item.scholarship_type,
        "ielts_tier": item.ielts_tier,
        "deadline_date": item.deadline_date.isoformat() if item.deadline_date else None,
        "deadline_kind": item.deadline_kind,
        "selection_ratio_percent": item.selection_ratio_percent,
        "grant_amount_formatted": source.get("grant_amount_formatted"),
        "tuition_covered": source.get("tuition_covered"),
    }


def _compute_stats() -> dict:
    db = SessionLocal()
    try:
        active = Scholarship.is_active.is_(True)
        scholarship_count = db.scalar(select(func.count()).select_from(Scholarship).where(active)) or 0
        universities = (
            db.scalar(
                select(func.count(func.distinct(Scholarship.university_name))).where(
                    active,
                    Scholarship.university_name.is_not(None),
                    Scholarship.university_name != "",
                )
            )
            or 0
        )
        countries = (
            db.scalar(
                select(func.count(func.distinct(Scholarship.host_country))).where(
                    active,
                    Scholarship.host_country.is_not(None),
                    Scholarship.host_country != "",
                    Scholarship.host_country != "Unknown",
                )
            )
            or 0
        )
        return {
            "scholarships": scholarship_count,
            "universities": universities,
            "countries": countries,
            "data_label": "Curated scholarship catalogue",
        }
    finally:
        db.close()


async def _refresh_stats() -> None:
    global _stats_refreshing
    async with _stats_lock:
        if _stats_refreshing:
            return
        _stats_refreshing = True
    try:
        value = await run_in_threadpool(_compute_stats)
        _stats_cache["value"] = value
        _stats_cache["expires"] = time.monotonic() + _STATS_TTL_SECONDS
    finally:
        _stats_refreshing = False


@router.get("/stats")
async def public_stats() -> dict:
    now = time.monotonic()
    cached = _stats_cache.get("value")
    if cached is not None and now < float(_stats_cache["expires"]):
        return cached  # type: ignore[return-value]
    if cached is not None:
        asyncio.create_task(_refresh_stats())
        return cached  # type: ignore[return-value]
    async with _stats_lock:
        cached = _stats_cache.get("value")
        if cached is not None:
            return cached  # type: ignore[return-value]
        value = await run_in_threadpool(_compute_stats)
        _stats_cache["value"] = value
        _stats_cache["expires"] = time.monotonic() + _STATS_TTL_SECONDS
        return value


def _compute_featured() -> dict:
    db = SessionLocal()
    try:
        rows = db.scalars(
            select(Scholarship)
            .where(Scholarship.is_active.is_(True))
            .order_by(Scholarship.selection_ratio_percent.desc().nullslast(), Scholarship.title)
            .limit(3)
        ).all()
        return {"items": [_featured_card(item) for item in rows]}
    finally:
        db.close()


async def _refresh_featured() -> None:
    global _featured_refreshing
    async with _featured_lock:
        if _featured_refreshing:
            return
        _featured_refreshing = True
    try:
        value = await run_in_threadpool(_compute_featured)
        _featured_cache["value"] = value
        _featured_cache["expires"] = time.monotonic() + _STATS_TTL_SECONDS
    finally:
        _featured_refreshing = False


@router.get("/featured")
async def public_featured() -> dict:
    now = time.monotonic()
    cached = _featured_cache.get("value")
    if cached is not None and now < float(_featured_cache["expires"]):
        return cached  # type: ignore[return-value]
    if cached is not None:
        asyncio.create_task(_refresh_featured())
        return cached  # type: ignore[return-value]
    async with _featured_lock:
        cached = _featured_cache.get("value")
        if cached is not None:
            return cached  # type: ignore[return-value]
        value = await run_in_threadpool(_compute_featured)
        _featured_cache["value"] = value
        _featured_cache["expires"] = time.monotonic() + _STATS_TTL_SECONDS
        return value


class ContactRequest(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    email: EmailStr
    topic: str = Field(min_length=1, max_length=80)
    message: str = Field(min_length=10, max_length=4000)


@router.post("/contact", status_code=202)
@limiter.limit("5/hour")
def public_contact(request: Request, payload: ContactRequest) -> dict:
    name = payload.name.strip()
    message = payload.message.strip()
    if not name or len(message) < 10:
        raise HTTPException(
            status_code=422,
            detail="Please include your name and a little more detail.",
        )
    send_contact_message(
        name=name,
        email=str(payload.email),
        topic=payload.topic.strip(),
        message=message,
    )
    return {"ok": True}
