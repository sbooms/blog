from datetime import datetime

from pydantic import BaseModel, Field


class CollectURLRequest(BaseModel):
    url: str = Field(min_length=1)


class TrendCollectionRequest(BaseModel):
    source: str = Field(pattern="^(google|naver)$")


class ScenarioRequest(BaseModel):
    keyword: str = Field(min_length=1, max_length=100)
    context: str = Field(default="", max_length=500)


class CollectionFilters(BaseModel):
    status: str | None = None
    source_type: str | None = None
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)


class CollectedDataResponse(BaseModel):
    id: int
    source_type: str
    source_url: str | None
    summary: str | None
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}


class CollectedDataDetailResponse(BaseModel):
    id: int
    source_type: str
    source_url: str | None
    raw_content: str
    summary: str | None
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}


class TrendCollectionResponse(BaseModel):
    collected_count: int
    skipped_count: int
    items: list[CollectedDataResponse]


class SNSCollectionResponse(BaseModel):
    collected_count: int
    sources_processed: int
    errors: list[str]
