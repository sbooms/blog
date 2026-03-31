import structlog
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.exceptions import ExternalServiceError, NotFoundError, ValidationError
from app.llm import service as llm_service
from app.models.models import FinalOutput, ProcessedData
from app.output.schemas import OutputFilters

logger = structlog.get_logger(__name__)

PLATFORM_FORMAT = {"naver": "text", "tistory": "markdown"}


async def generate_output(db: AsyncSession, processed_id: int, platform: str) -> FinalOutput:
    result = await db.execute(select(ProcessedData).where(ProcessedData.id == processed_id))
    pd = result.scalar_one_or_none()
    if not pd:
        raise NotFoundError(f"Processed data not found: {processed_id}")

    if pd.status not in ("pending", "completed"):
        raise ValidationError(f"Cannot generate output: processed_data status is '{pd.status}'")

    if pd.status == "pending":
        pd.status = "processing"
        await db.flush()

    try:
        if platform == "naver":
            content = await llm_service.format_for_naver(db, pd.draft_content)
        else:
            content = await llm_service.format_for_tistory(db, pd.draft_content)

        output = FinalOutput(
            processed_data_id=processed_id,
            platform=platform,
            final_content=content,
            format=PLATFORM_FORMAT[platform],
            status="completed",
        )
        db.add(output)
        pd.status = "completed"
        await db.flush()
        await db.refresh(output)

        await logger.ainfo("output_generated", id=output.id, platform=platform, processed_id=processed_id)
        return output

    except Exception as e:
        pd.status = "failed"
        await db.flush()
        raise ExternalServiceError(f"Output generation failed: {e}")


async def list_outputs(db: AsyncSession, filters: OutputFilters) -> dict:
    query = select(FinalOutput)
    count_query = select(func.count(FinalOutput.id))

    if filters.status:
        query = query.where(FinalOutput.status == filters.status)
        count_query = count_query.where(FinalOutput.status == filters.status)
    if filters.platform:
        query = query.where(FinalOutput.platform == filters.platform)
        count_query = count_query.where(FinalOutput.platform == filters.platform)
    if filters.processed_id:
        query = query.where(FinalOutput.processed_data_id == filters.processed_id)
        count_query = count_query.where(FinalOutput.processed_data_id == filters.processed_id)

    total = (await db.execute(count_query)).scalar_one()
    query = query.order_by(FinalOutput.created_at.desc())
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


async def get_output(db: AsyncSession, item_id: int) -> FinalOutput:
    result = await db.execute(select(FinalOutput).where(FinalOutput.id == item_id))
    item = result.scalar_one_or_none()
    if not item:
        raise NotFoundError(f"Output not found: {item_id}")
    return item


async def get_clipboard_content(db: AsyncSession, item_id: int) -> tuple[str, str]:
    item = await get_output(db, item_id)
    content_type = "text/plain" if item.format == "text" else "text/markdown"
    return item.final_content, content_type


async def delete_output(db: AsyncSession, item_id: int) -> None:
    item = await get_output(db, item_id)
    await db.delete(item)
    await db.flush()
