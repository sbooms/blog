from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import get_current_user
from app.collection import service
from app.collection.schemas import (
    CollectedDataDetailResponse,
    CollectedDataResponse,
    CollectURLRequest,
    ScenarioRequest,
    SNSCollectionResponse,
    TrendCollectionRequest,
    TrendCollectionResponse,
)
from app.common.schemas import PaginatedResponse
from app.database import get_db
from app.models.models import User

router = APIRouter(prefix="/api/collection", tags=["collection"], dependencies=[Depends(get_current_user)])


@router.get("", response_model=PaginatedResponse[CollectedDataResponse])
async def list_collection(
    status: str | None = Query(default=None),
    source_type: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    from app.collection.schemas import CollectionFilters

    filters = CollectionFilters(status=status, source_type=source_type, page=page, page_size=page_size)
    result = await service.list_collected(db, filters)
    return PaginatedResponse[CollectedDataResponse](
        items=[CollectedDataResponse.model_validate(i) for i in result["items"]],
        total=result["total"],
        page=result["page"],
        page_size=result["page_size"],
        total_pages=result["total_pages"],
    )


@router.get("/{item_id}", response_model=CollectedDataDetailResponse)
async def get_collection_detail(item_id: int, db: AsyncSession = Depends(get_db)):
    item = await service.get_collected(db, item_id)
    return CollectedDataDetailResponse.model_validate(item)


@router.delete("/{item_id}", status_code=204)
async def delete_collection(item_id: int, db: AsyncSession = Depends(get_db)):
    await service.delete_collected(db, item_id)
    return Response(status_code=204)


@router.post("/url", response_model=CollectedDataResponse, status_code=201)
async def collect_url(body: CollectURLRequest, db: AsyncSession = Depends(get_db)):
    item = await service.collect_from_url(db, body.url)
    return CollectedDataResponse.model_validate(item)


@router.post("/{item_id}/summarize", response_model=CollectedDataDetailResponse)
async def summarize_item(item_id: int, db: AsyncSession = Depends(get_db)):
    item = await service.generate_summary(db, item_id)
    return CollectedDataDetailResponse.model_validate(item)


@router.post("/trends", response_model=TrendCollectionResponse)
async def collect_trends(body: TrendCollectionRequest, db: AsyncSession = Depends(get_db)):
    result = await service.collect_trends(db, body.source)
    return TrendCollectionResponse(
        collected_count=result["collected_count"],
        skipped_count=result["skipped_count"],
        items=[CollectedDataResponse.model_validate(i) for i in result["items"]],
    )


@router.post("/sns", response_model=SNSCollectionResponse)
async def collect_sns(db: AsyncSession = Depends(get_db)):
    return await service.collect_sns(db)


@router.post("/scenario", response_model=CollectedDataResponse, status_code=201)
async def generate_scenario(body: ScenarioRequest, db: AsyncSession = Depends(get_db)):
    item = await service.generate_scenario(db, body.keyword, body.context)
    return CollectedDataResponse.model_validate(item)


@router.post("/{item_id}/confirm", response_model=CollectedDataResponse)
async def confirm_scenario(item_id: int, db: AsyncSession = Depends(get_db)):
    item = await service.confirm_scenario(db, item_id)
    return CollectedDataResponse.model_validate(item)
