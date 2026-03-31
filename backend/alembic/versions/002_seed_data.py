"""Seed data - admin user, prompt templates, schedule configs

Revision ID: 002_seed_data
Revises: 001_initial
Create Date: 2026-03-22
"""

import os

from alembic import op
import sqlalchemy as sa
from passlib.context import CryptContext

revision = "002_seed_data"
down_revision = "001_initial"
branch_labels = None
depends_on = None

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def upgrade() -> None:
    admin_password = os.getenv("ADMIN_PASSWORD", "admin")
    password_hash = pwd_context.hash(admin_password)

    op.execute(
        sa.text(
            "INSERT INTO users (username, password_hash) VALUES (:username, :password_hash) "
            "ON CONFLICT (username) DO NOTHING"
        ).bindparams(username=os.getenv("ADMIN_USERNAME", "admin"), password_hash=password_hash)
    )

    prompt_templates = [
        {
            "name": "summarize_url",
            "category": "collection",
            "template_text": (
                "다음 웹페이지 콘텐츠를 한국어로 3-5문장으로 요약해주세요.\n\n"
                "콘텐츠:\n{content}\n\n"
                "요약:"
            ),
        },
        {
            "name": "generate_scenario",
            "category": "collection",
            "template_text": (
                "다음 키워드를 기반으로 블로그 포스팅에 적합한 시나리오를 생성해주세요.\n\n"
                "키워드: {keyword}\n\n"
                "시나리오 (3-5개 항목, 각 항목은 제목과 간단한 설명 포함):"
            ),
        },
        {
            "name": "generate_draft",
            "category": "processing",
            "template_text": (
                "다음 수집된 데이터를 기반으로 블로그 포스팅 초안을 작성해주세요.\n\n"
                "수집 데이터:\n{collected_content}\n\n"
                "요구사항:\n- 자연스러운 한국어 블로그 글\n- 서론, 본론, 결론 구조\n- 1000-2000자 분량\n\n"
                "초안:"
            ),
        },
        {
            "name": "select_top_content",
            "category": "processing",
            "template_text": (
                "다음 수집된 콘텐츠 목록에서 블로그 포스팅에 가장 적합한 항목들을 선별하고 "
                "주제별로 그룹핑해주세요.\n\n"
                "콘텐츠 목록:\n{content_list}\n\n"
                "결과를 다음 JSON 형식으로 반환해주세요:\n"
                '[{{"topic": "주제명", "item_ids": [1, 2, 3]}}]'
            ),
        },
        {
            "name": "format_naver",
            "category": "output",
            "template_text": (
                "다음 블로그 초안을 네이버 블로그에 최적화된 형식으로 변환해주세요.\n\n"
                "초안:\n{draft_content}\n\n"
                "요구사항:\n- 일반 텍스트 형식 (HTML/Markdown 태그 없음)\n"
                "- 적절한 줄바꿈과 단락 구분\n- 네이버 블로그 SEO 최적화\n\n"
                "최종 콘텐츠:"
            ),
        },
        {
            "name": "format_tistory",
            "category": "output",
            "template_text": (
                "다음 블로그 초안을 티스토리 블로그에 최적화된 Markdown 형식으로 변환해주세요.\n\n"
                "초안:\n{draft_content}\n\n"
                "요구사항:\n- Markdown 형식\n- 제목(#), 소제목(##), 목록(-), 강조(**) 활용\n"
                "- 티스토리 블로그 SEO 최적화\n\n"
                "최종 콘텐츠:"
            ),
        },
    ]

    for tmpl in prompt_templates:
        op.execute(
            sa.text(
                "INSERT INTO prompt_templates (name, template_text, category) "
                "VALUES (:name, :template_text, :category) "
                "ON CONFLICT (name) DO NOTHING"
            ).bindparams(**tmpl)
        )

    schedule_configs = [
        {"task_type": "auto_collection_sns", "cron_expression": "0 9 * * *"},
        {"task_type": "auto_collection_trend", "cron_expression": "0 8 * * *"},
        {"task_type": "auto_processing", "cron_expression": "0 18 * * *"},
    ]

    for sched in schedule_configs:
        op.execute(
            sa.text(
                "INSERT INTO schedule_config (task_type, cron_expression, enabled) "
                "VALUES (:task_type, :cron_expression, false) "
                "ON CONFLICT (task_type) DO NOTHING"
            ).bindparams(**sched)
        )


def downgrade() -> None:
    op.execute(sa.text("DELETE FROM schedule_config WHERE task_type IN ('auto_collection_sns', 'auto_collection_trend', 'auto_processing')"))
    op.execute(sa.text("DELETE FROM prompt_templates WHERE name IN ('summarize_url', 'generate_scenario', 'generate_draft', 'select_top_content', 'format_naver', 'format_tistory')"))
    op.execute(sa.text("DELETE FROM users WHERE username = 'admin'"))
