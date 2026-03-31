import re
from datetime import UTC, datetime, timedelta

import structlog
from sqlalchemy import func, select, union_all, literal
from sqlalchemy.ext.asyncio import AsyncSession

from app.admin.schemas import (
    ActivityItem,
    DailyCount,
    DashboardStats,
    ScheduleStatus,
    StageCounts,
    TodayCounts,
)
from app.common.exceptions import NotFoundError, ValidationError
from app.llm.schemas import PromptCreateRequest, PromptUpdateRequest
from app.models.models import (
    CollectedData,
    FinalOutput,
    ProcessedData,
    PromptTemplate,
    ScheduleConfig,
    SystemSetting,
)

logger = structlog.get_logger(__name__)

SENSITIVE_KEYS = {"key", "secret", "password", "token"}
SEED_TEMPLATES = {"summarize_url", "generate_scenario", "generate_draft", "select_top_content", "format_naver", "format_tistory"}


def _mask_value(key: str, value: str) -> str:
    if any(s in key.lower() for s in SENSITIVE_KEYS):
        if len(value) > 4:
            return "****" + value[-4:]
        return "****"
    return value


async def get_dashboard_stats(db: AsyncSession) -> DashboardStats:
    today = datetime.now(UTC).date()

    # Stage counts
    col_counts = {}
    result = await db.execute(
        select(CollectedData.status, func.count(CollectedData.id)).group_by(CollectedData.status)
    )
    for status, count in result.all():
        col_counts[status] = count

    proc_counts = {}
    result = await db.execute(
        select(ProcessedData.status, func.count(ProcessedData.id)).group_by(ProcessedData.status)
    )
    for status, count in result.all():
        proc_counts[status] = count

    out_counts = {}
    result = await db.execute(
        select(FinalOutput.status, func.count(FinalOutput.id)).group_by(FinalOutput.status)
    )
    for status, count in result.all():
        out_counts[status] = count

    # Today counts
    col_today = (await db.execute(
        select(func.count(CollectedData.id)).where(func.date(CollectedData.created_at) == today)
    )).scalar_one()
    proc_today = (await db.execute(
        select(func.count(ProcessedData.id)).where(func.date(ProcessedData.created_at) == today)
    )).scalar_one()
    out_today = (await db.execute(
        select(func.count(FinalOutput.id)).where(func.date(FinalOutput.created_at) == today)
    )).scalar_one()

    # Weekly trend
    weekly = []
    for i in range(6, -1, -1):
        d = today - timedelta(days=i)
        c = (await db.execute(select(func.count(CollectedData.id)).where(func.date(CollectedData.created_at) == d))).scalar_one()
        p = (await db.execute(select(func.count(ProcessedData.id)).where(func.date(ProcessedData.created_at) == d))).scalar_one()
        o = (await db.execute(select(func.count(FinalOutput.id)).where(func.date(FinalOutput.created_at) == d))).scalar_one()
        weekly.append(DailyCount(date=str(d), collected=c, processed=p, output=o))

    # Recent activity
    activities = []

    col_recent = await db.execute(
        select(CollectedData.source_type, CollectedData.status, CollectedData.created_at)
        .order_by(CollectedData.created_at.desc()).limit(10)
    )
    for row in col_recent.all():
        activities.append(ActivityItem(
            type="collection", description=f"{row[0]} 수집", status=row[1], created_at=row[2]
        ))

    proc_recent = await db.execute(
        select(ProcessedData.processing_mode, ProcessedData.status, ProcessedData.created_at)
        .order_by(ProcessedData.created_at.desc()).limit(10)
    )
    for row in proc_recent.all():
        activities.append(ActivityItem(
            type="processing", description=f"{row[0]} 가공", status=row[1], created_at=row[2]
        ))

    out_recent = await db.execute(
        select(FinalOutput.platform, FinalOutput.status, FinalOutput.created_at)
        .order_by(FinalOutput.created_at.desc()).limit(10)
    )
    for row in out_recent.all():
        activities.append(ActivityItem(
            type="output", description=f"{row[0]} 산출물 생성", status=row[1], created_at=row[2]
        ))

    activities.sort(key=lambda a: a.created_at, reverse=True)
    activities = activities[:10]

    # Schedules
    sched_result = await db.execute(select(ScheduleConfig).order_by(ScheduleConfig.task_type))
    schedules = [ScheduleStatus.model_validate(s) for s in sched_result.scalars().all()]

    return DashboardStats(
        stage_counts=StageCounts(collection=col_counts, processing=proc_counts, output=out_counts),
        today_counts=TodayCounts(collected=col_today, processed=proc_today, output=out_today),
        weekly_trend=weekly,
        recent_activity=activities,
        schedules=schedules,
    )


# Settings
async def get_settings(db: AsyncSession) -> list[dict]:
    result = await db.execute(select(SystemSetting).order_by(SystemSetting.key))
    settings = result.scalars().all()
    return [{"key": s.key, "value": _mask_value(s.key, s.value), "updated_at": s.updated_at} for s in settings]


async def update_setting(db: AsyncSession, key: str, value: str) -> SystemSetting:
    result = await db.execute(select(SystemSetting).where(SystemSetting.key == key))
    setting = result.scalar_one_or_none()
    if setting:
        setting.value = value
    else:
        setting = SystemSetting(key=key, value=value)
        db.add(setting)
    await db.flush()
    await db.refresh(setting)
    return setting


# Prompts
async def list_prompts(db: AsyncSession) -> list[PromptTemplate]:
    result = await db.execute(select(PromptTemplate).order_by(PromptTemplate.category, PromptTemplate.name))
    return list(result.scalars().all())


async def create_prompt(db: AsyncSession, data: PromptCreateRequest) -> PromptTemplate:
    existing = await db.execute(select(PromptTemplate).where(PromptTemplate.name == data.name))
    if existing.scalar_one_or_none():
        raise ValidationError(f"Prompt template name already exists: {data.name}")

    template = PromptTemplate(name=data.name, template_text=data.template_text, category=data.category)
    db.add(template)
    await db.flush()
    await db.refresh(template)
    return template


async def update_prompt(db: AsyncSession, prompt_id: int, data: PromptUpdateRequest) -> PromptTemplate:
    result = await db.execute(select(PromptTemplate).where(PromptTemplate.id == prompt_id))
    template = result.scalar_one_or_none()
    if not template:
        raise NotFoundError(f"Prompt template not found: {prompt_id}")

    if data.name and data.name != template.name:
        existing = await db.execute(select(PromptTemplate).where(PromptTemplate.name == data.name))
        if existing.scalar_one_or_none():
            raise ValidationError(f"Prompt template name already exists: {data.name}")
        template.name = data.name

    if data.template_text is not None:
        template.template_text = data.template_text
    if data.category is not None:
        template.category = data.category

    await db.flush()
    await db.refresh(template)
    return template


async def delete_prompt(db: AsyncSession, prompt_id: int) -> None:
    result = await db.execute(select(PromptTemplate).where(PromptTemplate.id == prompt_id))
    template = result.scalar_one_or_none()
    if not template:
        raise NotFoundError(f"Prompt template not found: {prompt_id}")
    if template.name in SEED_TEMPLATES:
        raise ValidationError("Cannot delete default templates")
    await db.delete(template)
    await db.flush()


# Schedules
async def list_schedules(db: AsyncSession) -> list[ScheduleConfig]:
    result = await db.execute(select(ScheduleConfig).order_by(ScheduleConfig.task_type))
    return list(result.scalars().all())


def _validate_cron(expression: str) -> bool:
    parts = expression.strip().split()
    if len(parts) != 5:
        return False
    return True


async def update_schedule(db: AsyncSession, schedule_id: int, cron_expression: str | None, enabled: bool | None) -> ScheduleConfig:
    result = await db.execute(select(ScheduleConfig).where(ScheduleConfig.id == schedule_id))
    config = result.scalar_one_or_none()
    if not config:
        raise NotFoundError(f"Schedule config not found: {schedule_id}")

    if cron_expression is not None:
        if not _validate_cron(cron_expression):
            raise ValidationError(f"Invalid cron expression: {cron_expression}. Expected 5 fields: minute hour day month weekday")
        config.cron_expression = cron_expression

    if enabled is not None:
        config.enabled = enabled

    await db.flush()
    await db.refresh(config)
    return config


async def trigger_schedule(db: AsyncSession, schedule_id: int) -> ScheduleConfig:
    result = await db.execute(select(ScheduleConfig).where(ScheduleConfig.id == schedule_id))
    config = result.scalar_one_or_none()
    if not config:
        raise NotFoundError(f"Schedule config not found: {schedule_id}")

    config.last_run = datetime.now(UTC)
    await db.flush()
    await db.refresh(config)
    return config
