from datetime import datetime

from pydantic import BaseModel, Field


class StageCounts(BaseModel):
    collection: dict[str, int]
    processing: dict[str, int]
    output: dict[str, int]


class TodayCounts(BaseModel):
    collected: int
    processed: int
    output: int


class DailyCount(BaseModel):
    date: str
    collected: int
    processed: int
    output: int


class ActivityItem(BaseModel):
    type: str
    description: str
    status: str
    created_at: datetime


class ScheduleStatus(BaseModel):
    id: int
    task_type: str
    cron_expression: str
    enabled: bool
    last_run: datetime | None

    model_config = {"from_attributes": True}


class DashboardStats(BaseModel):
    stage_counts: StageCounts
    today_counts: TodayCounts
    weekly_trend: list[DailyCount]
    recent_activity: list[ActivityItem]
    schedules: list[ScheduleStatus]


class SettingResponse(BaseModel):
    key: str
    value: str
    updated_at: datetime

    model_config = {"from_attributes": True}


class UpdateSettingRequest(BaseModel):
    value: str = Field(max_length=10000)


class ScheduleConfigResponse(BaseModel):
    id: int
    task_type: str
    cron_expression: str
    enabled: bool
    last_run: datetime | None
    created_at: datetime

    model_config = {"from_attributes": True}


class UpdateScheduleRequest(BaseModel):
    cron_expression: str | None = None
    enabled: bool | None = None


class TriggerResponse(BaseModel):
    status: str = "triggered"
    task_type: str
    triggered_at: datetime
