import json
from datetime import UTC, datetime

import structlog
from sqlalchemy import case, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.collection import crawler_client
from app.collection.schemas import CollectionFilters
from app.common.exceptions import ExternalServiceError, NotFoundError, ValidationError
from app.llm import service as llm_service
from app.models.models import CollectedData, SystemSetting

logger = structlog.get_logger(__name__)

STATUS_PRIORITY = case(
    (CollectedData.status == "pending", 1),
    (CollectedData.status == "confirmed", 2),
    (CollectedData.status == "processing", 3),
    (CollectedData.status == "processed", 4),
    (CollectedData.status == "failed", 5),
    else_=6,
)


async def collect_from_url(db: AsyncSession, url: str) -> CollectedData:
    result = await crawler_client.crawl_url(url)
    if "error" in result:
        raise ExternalServiceError(f"Crawler error: {result['error'].get('message', 'Unknown')}")

    item = CollectedData(
        source_type="manual_url",
        source_url=url,
        raw_content=result["content"],
        status="pending",
    )
    db.add(item)
    await db.flush()
    await db.refresh(item)
    await logger.ainfo("collection_url", id=item.id, url=url, content_length=len(result["content"]))
    return item


async def generate_summary(db: AsyncSession, item_id: int) -> CollectedData:
    item = await _get_item(db, item_id)
    if not item.raw_content:
        raise ValidationError("No raw content to summarize")

    summary = await llm_service.summarize_content(db, item.raw_content)
    item.summary = summary
    await db.flush()
    await db.refresh(item)
    return item


async def collect_trends(db: AsyncSession, source: str) -> dict:
    result = await crawler_client.crawl_trends(source)
    if "error" in result:
        raise ExternalServiceError(f"Trend crawl error: {result['error'].get('message', 'Unknown')}")

    today = datetime.now(UTC).date()
    items = []
    skipped = 0

    for trend in result.get("items", []):
        keyword = trend["keyword"]
        existing = await db.execute(
            select(func.count(CollectedData.id)).where(
                CollectedData.source_type == "auto_trend",
                CollectedData.raw_content.contains(keyword),
                func.date(CollectedData.created_at) == today,
            )
        )
        if existing.scalar_one() > 0:
            skipped += 1
            continue

        raw = f"{source} 트렌드 #{trend['rank']}: {keyword}"
        if trend.get("traffic_volume"):
            raw += f" (검색량: {trend['traffic_volume']})"
        if trend.get("category"):
            raw += f" (카테고리: {trend['category']})"

        item = CollectedData(source_type="auto_trend", raw_content=raw, status="pending")
        db.add(item)
        await db.flush()
        await db.refresh(item)
        items.append(item)

    await logger.ainfo("collection_trends", source=source, collected=len(items), skipped=skipped)
    return {"collected_count": len(items), "skipped_count": skipped, "items": items}


async def collect_sns(db: AsyncSession) -> dict:
    setting = await db.execute(select(SystemSetting).where(SystemSetting.key == "sns_sources"))
    setting_row = setting.scalar_one_or_none()
    if not setting_row:
        raise ValidationError("SNS sources not configured")

    try:
        sources = json.loads(setting_row.value)
    except json.JSONDecodeError:
        raise ValidationError("Invalid SNS sources configuration")

    enabled_sources = [s for s in sources if s.get("enabled", False)]
    if not enabled_sources:
        raise ValidationError("No enabled SNS sources")

    collected_count = 0
    errors = []

    for source in enabled_sources:
        try:
            result = await crawler_client.crawl_sns(
                source["platform"], source["account_url"], source.get("max_posts", 10)
            )
            if "error" in result:
                errors.append(f"{source['account_url']}: {result['error'].get('message')}")
                continue

            for post in result.get("posts", []):
                item = CollectedData(
                    source_type="auto_sns",
                    source_url=post.get("post_url", ""),
                    raw_content=post["text"],
                    status="pending",
                )
                db.add(item)
                collected_count += 1

        except Exception as e:
            errors.append(f"{source['account_url']}: {e}")
            await logger.awarning("collection_sns_source_error", account=source["account_url"], error=str(e))

    await db.flush()
    await logger.ainfo("collection_sns", collected=collected_count, sources=len(enabled_sources), errors=len(errors))
    return {"collected_count": collected_count, "sources_processed": len(enabled_sources), "errors": errors}


async def generate_scenario(db: AsyncSession, keyword: str, context: str = "") -> CollectedData:
    scenario_text = await llm_service.generate_scenario(db, keyword, context)
    item = CollectedData(
        source_type="scenario",
        raw_content=scenario_text,
        status="pending",
    )
    db.add(item)
    await db.flush()
    await db.refresh(item)
    await logger.ainfo("collection_scenario", id=item.id, keyword=keyword)
    return item


async def confirm_scenario(db: AsyncSession, item_id: int) -> CollectedData:
    item = await _get_item(db, item_id)
    if item.source_type != "scenario":
        raise ValidationError("Only scenarios can be confirmed")
    if item.status != "pending":
        raise ValidationError("Already confirmed or processed")
    item.status = "confirmed"
    await db.flush()
    await db.refresh(item)
    return item


async def list_collected(db: AsyncSession, filters: CollectionFilters) -> dict:
    query = select(CollectedData)
    count_query = select(func.count(CollectedData.id))

    if filters.status:
        query = query.where(CollectedData.status == filters.status)
        count_query = count_query.where(CollectedData.status == filters.status)
    if filters.source_type:
        query = query.where(CollectedData.source_type == filters.source_type)
        count_query = count_query.where(CollectedData.source_type == filters.source_type)

    total = (await db.execute(count_query)).scalar_one()

    query = query.order_by(STATUS_PRIORITY, CollectedData.created_at.desc())
    offset = (filters.page - 1) * filters.page_size
    query = query.offset(offset).limit(filters.page_size)

    result = await db.execute(query)
    items = list(result.scalars().all())
    total_pages = (total + filters.page_size - 1) // filters.page_size

    return {
        "items": items,
        "total": total,
        "page": filters.page,
        "page_size": filters.page_size,
        "total_pages": total_pages,
    }


async def get_collected(db: AsyncSession, item_id: int) -> CollectedData:
    return await _get_item(db, item_id)


async def delete_collected(db: AsyncSession, item_id: int) -> None:
    item = await _get_item(db, item_id)
    await db.delete(item)
    await db.flush()


async def _get_item(db: AsyncSession, item_id: int) -> CollectedData:
    result = await db.execute(select(CollectedData).where(CollectedData.id == item_id))
    item = result.scalar_one_or_none()
    if not item:
        raise NotFoundError(f"Collected data not found: {item_id}")
    return item
