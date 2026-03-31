from datetime import UTC, datetime

import structlog
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from sqlalchemy import select

from app.database import async_session
from app.models.models import ScheduleConfig

logger = structlog.get_logger(__name__)

scheduler = AsyncIOScheduler()

TASK_MAP = {
    "auto_collection_sns": "_job_collect_sns",
    "auto_collection_trend": "_job_collect_trends",
    "auto_processing": "_job_process_auto",
}


async def _job_collect_sns():
    try:
        async with async_session() as db:
            from app.collection.service import collect_sns
            result = await collect_sns(db)
            await db.commit()

            config_result = await db.execute(
                select(ScheduleConfig).where(ScheduleConfig.task_type == "auto_collection_sns")
            )
            config = config_result.scalar_one_or_none()
            if config:
                config.last_run = datetime.now(UTC)
                await db.commit()

            await logger.ainfo("scheduler_job_complete", task="auto_collection_sns", result=result)
    except Exception as e:
        await logger.aerror("scheduler_job_error", task="auto_collection_sns", error=str(e))


async def _job_collect_trends():
    try:
        async with async_session() as db:
            from app.collection.service import collect_trends
            result_google = await collect_trends(db, "google")
            result_naver = await collect_trends(db, "naver")
            await db.commit()

            config_result = await db.execute(
                select(ScheduleConfig).where(ScheduleConfig.task_type == "auto_collection_trend")
            )
            config = config_result.scalar_one_or_none()
            if config:
                config.last_run = datetime.now(UTC)
                await db.commit()

            await logger.ainfo("scheduler_job_complete", task="auto_collection_trend",
                             google=result_google.get("collected_count", 0), naver=result_naver.get("collected_count", 0))
    except Exception as e:
        await logger.aerror("scheduler_job_error", task="auto_collection_trend", error=str(e))


async def _job_process_auto():
    try:
        async with async_session() as db:
            from app.processing.service import process_auto
            result = await process_auto(db)
            await db.commit()

            config_result = await db.execute(
                select(ScheduleConfig).where(ScheduleConfig.task_type == "auto_processing")
            )
            config = config_result.scalar_one_or_none()
            if config:
                config.last_run = datetime.now(UTC)
                await db.commit()

            await logger.ainfo("scheduler_job_complete", task="auto_processing", result=result)
    except Exception as e:
        await logger.aerror("scheduler_job_error", task="auto_processing", error=str(e))


JOB_FUNCTIONS = {
    "auto_collection_sns": _job_collect_sns,
    "auto_collection_trend": _job_collect_trends,
    "auto_processing": _job_process_auto,
}


def _parse_cron(expression: str) -> CronTrigger:
    parts = expression.strip().split()
    return CronTrigger(
        minute=parts[0],
        hour=parts[1],
        day=parts[2],
        month=parts[3],
        day_of_week=parts[4],
    )


async def init_scheduler():
    async with async_session() as db:
        result = await db.execute(select(ScheduleConfig).where(ScheduleConfig.enabled == True))  # noqa: E712
        configs = result.scalars().all()

        for config in configs:
            if config.task_type in JOB_FUNCTIONS:
                try:
                    trigger = _parse_cron(config.cron_expression)
                    scheduler.add_job(
                        JOB_FUNCTIONS[config.task_type],
                        trigger=trigger,
                        id=config.task_type,
                        replace_existing=True,
                    )
                except Exception as e:
                    await logger.aerror("scheduler_add_job_error", task=config.task_type, error=str(e))

    scheduler.start()
    await logger.ainfo("scheduler_started", job_count=len(scheduler.get_jobs()))


async def shutdown_scheduler():
    scheduler.shutdown(wait=True)
    await logger.ainfo("scheduler_stopped")


def sync_job(task_type: str, cron_expression: str, enabled: bool):
    if not enabled:
        try:
            scheduler.remove_job(task_type)
        except Exception:
            pass
        return

    if task_type in JOB_FUNCTIONS:
        trigger = _parse_cron(cron_expression)
        scheduler.add_job(
            JOB_FUNCTIONS[task_type],
            trigger=trigger,
            id=task_type,
            replace_existing=True,
        )
