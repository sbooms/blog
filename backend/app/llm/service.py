import json
import re

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.exceptions import NotFoundError, ValidationError
from app.llm.client import gemini_client
from app.llm.schemas import CollectedDataSummary
from app.models.models import PromptTemplate

logger = structlog.get_logger(__name__)


async def render_prompt(db: AsyncSession, template_name: str, variables: dict) -> str:
    result = await db.execute(select(PromptTemplate).where(PromptTemplate.name == template_name))
    template = result.scalar_one_or_none()
    if not template:
        raise NotFoundError(f"Prompt template not found: {template_name}")

    placeholders = re.findall(r"\{(\w+)\}", template.template_text)
    missing = [p for p in placeholders if p not in variables]
    if missing:
        raise ValidationError(f"Missing template variables: {', '.join(missing)}")

    return template.template_text.format(**variables)


async def _generate_with_validation(
    prompt: str,
    prompt_name: str,
    validator_fn,
    clarification: str | None = None,
) -> str:
    text, _metadata = await gemini_client.generate(prompt, prompt_name)

    if validator_fn(text):
        return text

    if clarification:
        retry_prompt = prompt + f"\n\n[이전 응답이 기대한 형식과 다릅니다. {clarification}]"
        text, _ = await gemini_client.generate(retry_prompt, f"{prompt_name}_retry")
        if validator_fn(text):
            return text

    await logger.awarning("llm_validation_failed", prompt_name=prompt_name, response_length=len(text))
    return text


async def summarize_content(db: AsyncSession, content: str) -> str:
    prompt = await render_prompt(db, "summarize_url", {"content": content})
    return await _generate_with_validation(
        prompt,
        "summarize_url",
        lambda t: len(t.strip()) >= 10,
        "10자 이상의 요약을 작성해주세요.",
    )


async def generate_scenario(db: AsyncSession, keyword: str, context: str = "") -> str:
    prompt = await render_prompt(db, "generate_scenario", {"keyword": keyword, "context": context})
    return await _generate_with_validation(
        prompt,
        "generate_scenario",
        lambda t: len(t.strip()) >= 50 and t.count("\n") >= 2,
        "제목과 3개 이상의 섹션을 포함한 시나리오를 작성해주세요.",
    )


async def generate_draft(db: AsyncSession, data_list: list[CollectedDataSummary]) -> str:
    combined = "\n---\n".join(d.summary or d.raw_content for d in data_list)
    prompt = await render_prompt(db, "generate_draft", {"collected_content": combined})
    return await _generate_with_validation(
        prompt,
        "generate_draft",
        lambda t: len(t.strip()) >= 200 and "\n\n" in t,
        "200자 이상, 서론/본론/결론 구조의 블로그 초안을 작성해주세요.",
    )


async def format_for_naver(db: AsyncSession, draft: str) -> str:
    prompt = await render_prompt(db, "format_naver", {"draft_content": draft})
    return await _generate_with_validation(
        prompt,
        "format_naver",
        lambda t: len(t.strip()) >= 100,
        "100자 이상의 네이버 블로그 포맷 텍스트를 작성해주세요.",
    )


async def format_for_tistory(db: AsyncSession, draft: str) -> str:
    prompt = await render_prompt(db, "format_tistory", {"draft_content": draft})
    return await _generate_with_validation(
        prompt,
        "format_tistory",
        lambda t: len(t.strip()) >= 100 and ("#" in t or "**" in t),
        "100자 이상의 Markdown 형식 블로그 글을 작성해주세요.",
    )


async def select_top_content(db: AsyncSession, data_list: list[CollectedDataSummary]) -> list[dict]:
    summaries = [
        {"id": d.id, "source_type": d.source_type, "preview": (d.summary or d.raw_content)[:200]}
        for d in data_list
    ]
    content_list = json.dumps(summaries, ensure_ascii=False)
    prompt = await render_prompt(db, "select_top_content", {"content_list": content_list})

    valid_ids = {d.id for d in data_list}

    def _validate(text: str) -> bool:
        try:
            parsed = json.loads(text)
            return isinstance(parsed, list) and len(parsed) > 0
        except (json.JSONDecodeError, TypeError):
            return False

    text, _ = await gemini_client.generate(prompt, "select_top_content")
    if not _validate(text):
        retry_prompt = prompt + '\n\n[JSON 배열로 반환해주세요. 예: [{"topic": "주제", "item_ids": [1,2]}]]'
        text, _ = await gemini_client.generate(retry_prompt, "select_top_content_retry")

    try:
        groups = json.loads(text)
        if isinstance(groups, list):
            for group in groups:
                if "item_ids" in group:
                    group["item_ids"] = [i for i in group["item_ids"] if i in valid_ids]
            return groups
    except (json.JSONDecodeError, TypeError):
        pass

    await logger.awarning("llm_select_top_parse_failed", response_length=len(text))
    return [{"topic": "전체", "item_ids": list(valid_ids)}]
