from datetime import UTC, datetime

from fastapi import APIRouter, Depends, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.admin import service
from app.admin.schemas import (
    DashboardStats,
    ScheduleConfigResponse,
    SettingResponse,
    TriggerResponse,
    UpdateScheduleRequest,
    UpdateSettingRequest,
)
from app.auth.dependencies import get_current_user
from app.database import get_db
from app.llm.schemas import PromptCreateRequest, PromptTemplateResponse, PromptUpdateRequest
from app.scheduler.service import sync_job

router = APIRouter(prefix="/api/admin", tags=["admin"], dependencies=[Depends(get_current_user)])


@router.get("/dashboard", response_model=DashboardStats)
async def dashboard(db: AsyncSession = Depends(get_db)):
    return await service.get_dashboard_stats(db)


# Settings
@router.get("/settings", response_model=list[SettingResponse])
async def list_settings(db: AsyncSession = Depends(get_db)):
    return await service.get_settings(db)


@router.put("/settings/{key}", response_model=SettingResponse)
async def update_setting(key: str, body: UpdateSettingRequest, db: AsyncSession = Depends(get_db)):
    setting = await service.update_setting(db, key, body.value)
    return SettingResponse(
        key=setting.key,
        value=service._mask_value(setting.key, setting.value),
        updated_at=setting.updated_at,
    )


# Prompts
@router.get("/prompts", response_model=list[PromptTemplateResponse])
async def list_prompts(db: AsyncSession = Depends(get_db)):
    templates = await service.list_prompts(db)
    return [PromptTemplateResponse.model_validate(t) for t in templates]


@router.post("/prompts", response_model=PromptTemplateResponse, status_code=201)
async def create_prompt(body: PromptCreateRequest, db: AsyncSession = Depends(get_db)):
    template = await service.create_prompt(db, body)
    return PromptTemplateResponse.model_validate(template)


@router.put("/prompts/{prompt_id}", response_model=PromptTemplateResponse)
async def update_prompt(prompt_id: int, body: PromptUpdateRequest, db: AsyncSession = Depends(get_db)):
    template = await service.update_prompt(db, prompt_id, body)
    return PromptTemplateResponse.model_validate(template)


@router.delete("/prompts/{prompt_id}", status_code=204)
async def delete_prompt(prompt_id: int, db: AsyncSession = Depends(get_db)):
    await service.delete_prompt(db, prompt_id)
    return Response(status_code=204)


# Schedules
@router.get("/schedules", response_model=list[ScheduleConfigResponse])
async def list_schedules(db: AsyncSession = Depends(get_db)):
    configs = await service.list_schedules(db)
    return [ScheduleConfigResponse.model_validate(c) for c in configs]


@router.put("/schedules/{schedule_id}", response_model=ScheduleConfigResponse)
async def update_schedule(schedule_id: int, body: UpdateScheduleRequest, db: AsyncSession = Depends(get_db)):
    config = await service.update_schedule(db, schedule_id, body.cron_expression, body.enabled)
    sync_job(config.task_type, config.cron_expression, config.enabled)
    return ScheduleConfigResponse.model_validate(config)


@router.post("/schedules/{schedule_id}/trigger", response_model=TriggerResponse)
async def trigger_schedule(schedule_id: int, db: AsyncSession = Depends(get_db)):
    config = await service.trigger_schedule(db, schedule_id)

    # Execute the task
    from app.scheduler.service import JOB_FUNCTIONS
    job_fn = JOB_FUNCTIONS.get(config.task_type)
    if job_fn:
        await job_fn()

    return TriggerResponse(task_type=config.task_type, triggered_at=datetime.now(UTC))
