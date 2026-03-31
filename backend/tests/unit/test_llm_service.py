import re

import pytest

from app.llm.service import render_prompt


class FakeTemplate:
    def __init__(self, text):
        self.template_text = text


def test_placeholder_extraction():
    text = "Hello {name}, your age is {age}"
    placeholders = re.findall(r"\{(\w+)\}", text)
    assert placeholders == ["name", "age"]


def test_template_format():
    template_text = "요약: {content}\n\n결과를 작성해주세요."
    result = template_text.format(content="테스트 콘텐츠")
    assert "테스트 콘텐츠" in result


def test_validation_summarize():
    validator = lambda t: len(t.strip()) >= 10
    assert validator("이것은 충분히 긴 요약입니다")
    assert not validator("짧은")
    assert not validator("")


def test_validation_draft():
    validator = lambda t: len(t.strip()) >= 200 and "\n\n" in t
    short = "a" * 100
    long_no_break = "a" * 300
    long_with_break = "a" * 150 + "\n\n" + "b" * 150
    assert not validator(short)
    assert not validator(long_no_break)
    assert validator(long_with_break)


def test_validation_tistory():
    validator = lambda t: len(t.strip()) >= 100 and ("#" in t or "**" in t)
    md_text = "# 제목\n\n" + "본문 " * 30
    plain_text = "본문 " * 30
    assert validator(md_text)
    assert not validator(plain_text)
