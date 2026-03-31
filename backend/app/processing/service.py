import structlog
from sqlalchemy import case, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.exceptions import ExternalServiceError, NotFoundError, ValidationError
from app.llm.schemas import CollectedDataSummary
from app.llm import service as llm_service
from app.models.models import CollectedData, ProcessedData
from app.processing.schemas import ProcessingFilters

logger = structlog.get_logger(__name__)

STATUS_PRIORITY = case(
    (ProcessedData.status == "pending", 1),
    (ProcessedData.status == "processing", 2),
    (ProcessedData.status == "completed", 3),
    (ProcessedData.status == "failed", 4),
    else_=5,
)


def _is_processable(item: CollectedData) -> bool:
    if item.source_type == "scenario":
        return item.status == "confirmed"
    return item.status in ("pending", "confirmed")


def _to_llm_summary(item: CollectedData) -> CollectedDataSummary:
    return CollectedDataSummary(
        id=item.id,
        source_type=item.source_type,
        summary=item.summary,
        raw_content=item.raw_content,
    )


async def process_manual(db: AsyncSession, collected_ids: list[int], mode: str) -> dict:
    items = []
    for cid in collected_ids:
        result = await db.execute(select(CollectedData).where(CollectedData.id == cid))
        item = result.scalar_one_or_none()
        if not item:
            raise NotFoundError(f"Collected data not found: {cid}")
        if not _is_processable(item):
            raise ValidationError(f"Item {cid} is not processable (status={item.status}, type={item.source_type})")
        items.append(item)

    # Mark all as processing
    original_statuses = {item.id: item.status for item in items}
    for item in items:
        item.status = "processing"
    await db.flush()

    processed_list = []
    errors = []
    failed_count = 0

    if mode == "merge":
        try:
            data_summaries = [_to_llm_summary(item) for item in items]
            draft = await llm_service.generate_draft(db, data_summaries)
            pd = ProcessedData(
                collected_data_id=items[0].id,
                draft_content=draft,
                processing_mode="manual",
                status="pending",
            )
            db.add(pd)
            for item in items:
                item.status = "processed"
            await db.flush()
            await db.refresh(pd)
            processed_list.append(pd)
        except Exception as e:
            # Revert statuses
            for item in items:
                item.status = original_statuses[item.id]
            await db.flush()
            raise ExternalServiceError(f"LLM processing failed: {e}")

    elif mode == "individual":
        for item in items:
            try:
                data_summaries = [_to_llm_summary(item)]
                draft = await llm_service.generate_draft(db, data_summaries)
                pd = ProcessedData(
                    collected_data_id=item.id,
                    draft_content=draft,
                    processing_mode="manual",
                    status="pending",
                )
                db.add(pd)
                item.status = "processed"
                await db.flush()
                await db.refresh(pd)
                processed_list.append(pd)
            except Exception as e:
                item.status = "failed"
                await db.flush()
                failed_count += 1
                errors.append(f"Item {item.id}: {e}")
                await logger.awarning("processing_individual_error", item_id=item.id, error=str(e))

    await logger.ainfo("processing_manual", mode=mode, processed=len(processed_list), failed=failed_count)
    return {
        "processed": processed_list,
        "processed_count": len(processed_list),
        "failed_count": failed_count,
        "errors": errors,
    }


async def process_auto(db: AsyncSession) -> dict:
    from datetime import UTC, datetime

    today = datetime.now(UTC).date()
    query = select(CollectedData).where(
        (
            (CollectedData.source_type != "scenario") & (CollectedData.status.in_(["pending", "confirmed"]))
        ) | (
            (CollectedData.source_type == "scenario") & (CollectedData.status == "confirmed")
        ),
        func.date(CollectedData.created_at) == today,
    )
    result = await db.execute(query)
    all_data = list(result.scalars().all())

    if not all_data:
        await logger.ainfo("processing_auto_no_data")
        return {"total_data": 0, "selected_count": 0, "group_count": 0, "processed_count": 0, "failed_count": 0}

    # Step 1: Select top content
    data_summaries = [_to_llm_summary(item) for item in all_data]
    try:
        groups = await llm_service.select_top_content(db, data_summaries)
    except Exception as e:
        await logger.awarning("processing_auto_selection_fallback", error=str(e))
        groups = [{"topic": "전체", "item_ids": [item.id for item in all_data]}]

    # Step 2: Process per group
    data_map = {item.id: item for item in all_data}
    processed_count = 0
    failed_count = 0

    for group in groups:
        group_ids = group.get("item_ids", [])
        group_items = [data_map[gid] for gid in group_ids if gid in data_map]
        if not group_items:
            continue

        for item in group_items:
            item.status = "processing"
        await db.flush()

        try:
            group_summaries = [_to_llm_summary(item) for item in group_items]
            draft = await llm_service.generate_draft(db, group_summaries)
            pd = ProcessedData(
                collected_data_id=group_items[0].id,
                draft_content=draft,
                processing_mode="auto",
                status="pending",
            )
            db.add(pd)
            for item in group_items:
                item.status = "processed"
            await db.flush()
            processed_count += 1
        except Exception as e:
            for item in group_items:
                item.status = "failed"
            await db.flush()
            failed_count += 1
            await logger.awarning("processing_auto_group_error", topic=group.get("topic"), error=str(e))

    await logger.ainfo(
        "processing_auto_complete",
        total=len(all_data), groups=len(groups), processed=processed_count, failed=failed_count,
    )
    return {
        "total_data": len(all_data),
        "selected_count": sum(len(g.get("item_ids", [])) for g in groups),
        "group_count": len(groups),
        "processed_count": processed_count,
        "failed_count": failed_count,
    }


async def list_processed(db: AsyncSession, filters: ProcessingFilters) -> dict:
    query = select(ProcessedData)
    count_query = select(func.count(ProcessedData.id))

    if filters.status:
        query = query.where(ProcessedData.status == filters.status)
        count_query = count_query.where(ProcessedData.status == filters.status)
    if filters.processing_mode:
        query = query.where(ProcessedData.processing_mode == filters.processing_mode)
        count_query = count_query.where(ProcessedData.processing_mode == filters.processing_mode)

    total = (await db.execute(count_query)).scalar_one()
    query = query.order_by(STATUS_PRIORITY, ProcessedData.created_at.desc())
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


async def get_processed(db: AsyncSession, item_id: int) -> ProcessedData:
    result = await db.execute(select(ProcessedData).where(ProcessedData.id == item_id))
    item = result.scalar_one_or_none()
    if not item:
        raise NotFoundError(f"Processed data not found: {item_id}")
    return item


async def update_draft(db: AsyncSession, item_id: int, draft_content: str) -> ProcessedData:
    item = await get_processed(db, item_id)
    if item.status == "processing":
        raise ValidationError("Cannot edit while processing")
    item.draft_content = draft_content
    await db.flush()
    await db.refresh(item)
    return item


async def delete_processed(db: AsyncSession, item_id: int) -> None:
    item = await get_processed(db, item_id)
    await db.delete(item)
    await db.flush()
