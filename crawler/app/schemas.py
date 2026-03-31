from datetime import datetime

from pydantic import BaseModel, Field


class CrawlURLRequest(BaseModel):
    url: str


class CrawlURLResponse(BaseModel):
    content: str
    url: str
    content_length: int


class TrendRequest(BaseModel):
    source: str = Field(pattern="^(google|naver)$")


class TrendItem(BaseModel):
    keyword: str
    rank: int
    traffic_volume: str | None = None
    category: str | None = None


class TrendResponse(BaseModel):
    source: str
    items: list[TrendItem]
    crawled_at: datetime


class SNSRequest(BaseModel):
    platform: str = Field(default="twitter", pattern="^twitter$")
    account_url: str
    max_posts: int = Field(default=10, ge=1, le=50)


class SNSPost(BaseModel):
    text: str
    posted_at: str
    engagement: str | None = None
    post_url: str


class SNSResponse(BaseModel):
    platform: str
    account: str
    posts: list[SNSPost]
    crawled_at: datetime


class CrawlerHealthResponse(BaseModel):
    status: str
    browser: str


class CrawlerErrorDetail(BaseModel):
    code: str
    message: str
    url: str | None = None


class CrawlerErrorResponse(BaseModel):
    error: CrawlerErrorDetail
