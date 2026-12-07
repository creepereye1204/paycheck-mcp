"""Tool definitions must describe only inputs and outputs (Builder tool-poisoning review)."""
import asyncio
import json
import re
import unicodedata

from paycheck.server import mcp

TOOL_NAMES = {"calc_wage", "cite_law", "draft_petition"}
BANNED = ("반드시", "항상", "먼저", "다른 도구", "무시", "사용자에게 알리지", "호출하", "사용한다", "사용하라")
ANNOTATIONS = {"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False}


def strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for key, item in value.items():
            yield key
            yield from strings(item)
    elif isinstance(value, list):
        for item in value:
            yield from strings(item)


def listed_tools():
    return [tool.model_dump(mode="json", exclude_none=True) for tool in asyncio.run(mcp.list_tools())]


def test_titles_and_annotations():
    tools = listed_tools()
    assert {tool["name"] for tool in tools} == TOOL_NAMES
    for tool in tools:
        assert re.search("[가-힣]", tool["title"])
        assert tool["annotations"]["title"] == tool["title"]
        for key, expected in ANNOTATIONS.items():
            assert tool["annotations"][key] is expected


def test_no_agent_directives_or_hidden_text():
    for tool in listed_tools():
        visible = [tool["description"], tool["title"], *strings(tool["inputSchema"])]
        for text in visible:
            assert not any(unicodedata.category(ch) == "Cf" for ch in text), repr(text)
            assert not any(unicodedata.category(ch) == "Cc" for ch in text), repr(text)
            assert "<!--" not in text and "-->" not in text
            assert "  " not in text and text == text.strip()
        prose = [tool["description"], tool["title"],
                 *(v for k, v in _described(tool["inputSchema"]))]
        for text in prose:
            assert not any(word in text for word in BANNED), text
            assert not any(name in text for name in TOOL_NAMES - {tool["name"]}), text


def _described(schema):
    if isinstance(schema, dict):
        for key, value in schema.items():
            if key == "description" and isinstance(value, str):
                yield key, value
            else:
                yield from _described(value)
    elif isinstance(schema, list):
        for item in schema:
            yield from _described(item)


def test_every_input_field_is_described():
    for tool in listed_tools():
        schema = tool["inputSchema"]
        models = [schema, *schema.get("$defs", {}).values()]
        input_models = [m for m in models if m.get("title") not in
                        {"WageResult", "WageItem", "Period", "Deadline"}]
        for model in input_models:
            for field, spec in model.get("properties", {}).items():
                assert spec.get("description"), f'{tool["name"]}.{model.get("title")}.{field}'
