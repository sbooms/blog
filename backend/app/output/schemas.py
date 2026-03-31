from datetime import datetime

from pydantic import BaseModel, Field


class GenerateOutputRequest(BaseModel):
    processed_id: int
    platform: str = Field(pattern="^(naver|tistory)$")


class OutputFilters(BaseModel):
    status: str | None = None
    platform: str | None = None
    processed_id: int | None = None
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)


class FinalOutputResponse(BaseModel):
    id: int
    processed_data_id: int
    platform: str
    format: str
    content_preview: str
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}


class ProcessedDataSummaryResponse(BaseModel):
    id: int
    draft_content_preview: str
    processing_mode: str
    status: str
    collected_data_id: int

    model_config = {"from_attributes": True}


class FinalOutputDetailResponse(BaseModel):
    id: int
    processed_data_id: int
    platform: str
    format: str
    final_content: str
    status: str
    created_at: datetime
    source: ProcessedDataSummaryResponse | None = None

    model_config = {"from_attributes": True}
