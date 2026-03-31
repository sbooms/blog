from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import get_current_user
from app.collection.schemas import CollectedDataResponse
from app.common.schemas import PaginatedResponse
from app.database import get_db
from app.processing import service
from app.processing.schemas import (
    ManualProcessRequest,
    ManualProcessResponse,
    ProcessedDataDetailResponse,
    ProcessedDataResponse,
    CollectedDataSummaryResponse,
    ProcessingFilters,
    UpdateProcessedRequest,
)

router = APIRouter(prefix="/api/processing", tags=["processing"], dependencies=[Depends(get_current_user)])


def _to_response(item) -> ProcessedDataResponse:
    return ProcessedDataResponse(
        id=item.id,
        collected_data_id=item.collected_data_id,
        draft_content_preview=item.draft_content[:200] if item.draft_content else "",
        processing_mode=item.processing_mode,
        status=item.status,
        created_at=item.created_at,
    )


@router.get("", response_model=PaginatedResponse[ProcessedDataResponse])
async def list_processing(
    status: str | None = Query(default=None),
    processing_mode: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    filters = ProcessingFilters(status=status, processing_mode=processing_mode, page=page, page_size=page_size)
    result = await service.list_processed(db, filters)
    return PaginatedResponse[ProcessedDataResponse](
        items=[_to_response(i) for i in result["items"]],
        total=result["total"],
        page=result["page"],
        page_size=result["page_size"],
        total_pages=result["total_pages"],
    )


@router.get("/{item_id}", response_model=ProcessedDataDetailResponse)
async def get_processing_detail(item_id: int, db: AsyncSession = Depends(get_db)):
    item = await service.get_processed(db, item_id)
    source = None
    if item.collected_item:
        source = CollectedDataSummaryResponse.model_validate(item.collected_item)
    return ProcessedDataDetailResponse(
        id=item.id,
        collected_data_id=item.collected_data_id,
        draft_content=item.draft_content,
        processing_mode=item.processing_mode,
        status=item.status,
        created_at=item.created_at,
        source=source,
    )


@router.put("/{item_id}", response_model=ProcessedDataDetailResponse)
async def update_processing(item_id: int, body: UpdateProcessedRequest, db: AsyncSession = Depends(get_db)):
    item = await service.update_draft(db, item_id, body.draft_content)
    return ProcessedDataDetailResponse(
        id=item.id,
        collected_data_id=item.collected_data_id,
        draft_content=item.draft_content,
        processing_mode=item.processing_mode,
        status=item.status,
        created_at=item.created_at,
        source=None,
    )


@router.delete("/{item_id}", status_code=204)
async def delete_processing(item_id: int, db: AsyncSession = Depends(get_db)):
    await service.delete_processed(db, item_id)
    return Response(status_code=204)


@router.post("/manual", response_model=ManualProcessResponse)
async def process_manual(body: ManualProcessRequest, db: AsyncSession = Depends(get_db)):
    result = await service.process_manual(db, body.collected_ids, body.mode)
    return ManualProcessResponse(
        processed=[_to_response(p) for p in result["processed"]],
        processed_count=result["processed_count"],
        failed_count=result["failed_count"],
        errors=result["errors"],
    )
