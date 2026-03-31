from datetime import datetime

from pydantic import BaseModel, Field


class CollectedDataSummary(BaseModel):
    id: int
    source_type: str
    summary: str | None = None
    raw_content: str


class LLMCallResult(BaseModel):
    prompt_name: str
    response_text: str
    input_tokens: int = 0
    output_tokens: int = 0
    total_tokens: int = 0
    estimated_cost_usd: float = 0.0
    duration_ms: int = 0
    success: bool = True
    retry_count: int = 0
    validation_passed: bool = True


class PromptTemplateResponse(BaseModel):
    id: int
    name: str
    template_text: str
    category: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class PromptCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    template_text: str = Field(min_length=1)
    category: str = Field(pattern="^(collection|processing|output)$")


class PromptUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    template_text: str | None = Field(default=None, min_length=1)
    category: str | None = Field(default=None, pattern="^(collection|processing|output)$")
