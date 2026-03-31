from datetime import datetime

from pydantic import BaseModel, Field


class ManualProcessRequest(BaseModel):
    collected_ids: list[int] = Field(min_length=1, max_length=20)
    mode: str = Field(pattern="^(merge|individual)$")


class UpdateProcessedRequest(BaseModel):
    draft_content: str = Field(min_length=1)


class ProcessingFilters(BaseModel):
    status: str | None = None
    processing_mode: str | None = None
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)


class ProcessedDataResponse(BaseModel):
    id: int
    collected_data_id: int
    draft_content_preview: str
    processing_mode: str
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}


class CollectedDataSummaryResponse(BaseModel):
    id: int
    source_type: str
    source_url: str | None
    summary: str | None
    status: str

    model_config = {"from_attributes": True}


class ProcessedDataDetailResponse(BaseModel):
    id: int
    collected_data_id: int
    draft_content: str
    processing_mode: str
    status: str
    created_at: datetime
    source: CollectedDataSummaryResponse | None = None

    model_config = {"from_attributes": True}


class ManualProcessResponse(BaseModel):
    processed: list[ProcessedDataResponse]
    processed_count: int
    failed_count: int
    errors: list[str]
