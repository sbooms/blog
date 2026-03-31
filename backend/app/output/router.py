from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.responses import PlainTextResponse

from app.auth.dependencies import get_current_user
from app.common.schemas import PaginatedResponse
from app.database import get_db
from app.output import service
from app.output.schemas import (
    FinalOutputDetailResponse,
    FinalOutputResponse,
    GenerateOutputRequest,
    OutputFilters,
    ProcessedDataSummaryResponse,
)

router = APIRouter(prefix="/api/output", tags=["output"], dependencies=[Depends(get_current_user)])


def _to_response(item) -> FinalOutputResponse:
    return FinalOutputResponse(
        id=item.id,
        processed_data_id=item.processed_data_id,
        platform=item.platform,
        format=item.format,
        content_preview=item.final_content[:200] if item.final_content else "",
        status=item.status,
        created_at=item.created_at,
    )


@router.get("", response_model=PaginatedResponse[FinalOutputResponse])
async def list_outputs(
    status: str | None = Query(default=None),
    platform: str | None = Query(default=None),
    processed_id: int | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    filters = OutputFilters(status=status, platform=platform, processed_id=processed_id, page=page, page_size=page_size)
    result = await service.list_outputs(db, filters)
    return PaginatedResponse[FinalOutputResponse](
        items=[_to_response(i) for i in result["items"]],
        total=result["total"],
        page=result["page"],
        page_size=result["page_size"],
        total_pages=result["total_pages"],
    )


@router.get("/{item_id}", response_model=FinalOutputDetailResponse)
async def get_output_detail(item_id: int, db: AsyncSession = Depends(get_db)):
    item = await service.get_output(db, item_id)
    source = None
    if item.processed_item:
        pd = item.processed_item
        source = ProcessedDataSummaryResponse(
            id=pd.id,
            draft_content_preview=pd.draft_content[:200] if pd.draft_content else "",
            processing_mode=pd.processing_mode,
            status=pd.status,
            collected_data_id=pd.collected_data_id,
        )
    return FinalOutputDetailResponse(
        id=item.id,
        processed_data_id=item.processed_data_id,
        platform=item.platform,
        format=item.format,
        final_content=item.final_content,
        status=item.status,
        created_at=item.created_at,
        source=source,
    )


@router.get("/{item_id}/clipboard")
async def get_clipboard(item_id: int, db: AsyncSession = Depends(get_db)):
    content, content_type = await service.get_clipboard_content(db, item_id)
    return PlainTextResponse(content=content, media_type=content_type)


@router.delete("/{item_id}", status_code=204)
async def delete_output(item_id: int, db: AsyncSession = Depends(get_db)):
    await service.delete_output(db, item_id)
    return Response(status_code=204)


@router.post("/generate", response_model=FinalOutputDetailResponse, status_code=201)
async def generate_output(body: GenerateOutputRequest, db: AsyncSession = Depends(get_db)):
    item = await service.generate_output(db, body.processed_id, body.platform)
    return FinalOutputDetailResponse(
        id=item.id,
        processed_data_id=item.processed_data_id,
        platform=item.platform,
        format=item.format,
        final_content=item.final_content,
        status=item.status,
        created_at=item.created_at,
        source=None,
    )
