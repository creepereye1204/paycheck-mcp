import asyncio
from contextlib import asynccontextmanager
import json

import httpx
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

from paycheck.server import mcp
from test_calc import scenario


@asynccontextmanager
async def connected():
    app = mcp.streamable_http_app()
    async with app.router.lifespan_context(app):
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app)) as http:
            async with streamable_http_client("http://127.0.0.1:8000/mcp", http_client=http) as (
                read, write, _,
            ):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    yield session


async def result(session, name, payload):
    response = await session.call_tool(name, payload)
    assert not response.isError
    assert response.structuredContent is not None
    return response.structuredContent


def test_streamable_http_tools():
    async def check():
        async with connected() as session:
            tools = {tool.name: tool for tool in (await session.list_tools()).tools}
            assert set(tools) == {"calc_wage", "cite_law", "draft_petition"}
            calc_schema = tools["calc_wage"].inputSchema
            assert "hourly_wage" in calc_schema["required"]
            assert {"type": "null"} in calc_schema["properties"]["hourly_wage"]["anyOf"]
            assert tools["cite_law"].inputSchema["properties"]["law_ids"]["maxItems"] == 10
            assert all(tool.inputSchema["additionalProperties"] is False for tool in tools.values())

            calculation = await result(session, "calc_wage", scenario())
            assert calculation["total_diff"] == 1073280
            missing = await result(session, "calc_wage", {"hourly_wage": 10000})
            assert missing["status"] == "need_more_info"
            assert {"start_date", "end_date", "weekly_schedule", "paid_total", "workplace_size"} <= set(
                missing["missing_fields"]
            )
            law_result = await result(session, "cite_law", {"law_ids": ["LSA-55", "MISSING"]})
            assert law_result["laws"][0]["found"] is True
            assert law_result["laws"][0]["source_url"].startswith("https://www.law.go.kr/")
            assert law_result["laws"][1] == {"law_id": "MISSING", "found": False}

            sensitive = ("123-456-789012", "990101-1234567", "1234 5678 9012 3456", "12345678901234")
            payload = {
                "calc_result": calculation,
                "employer": {"business_name": f"가상 상점({sensitive[0]})",
                             "address": f"기록.{sensitive[1]}"},
                "worker": {"name": f"가상 인물 {sensitive[2]}", "job_description": f"판매 {sensitive[3]}"},
                "evidence_available": ["contract"],
            }
            petition = await result(session, "draft_petition", payload)
            assert petition["petition"]["title"] == "임금체불 진정서"
            assert petition["evidence_checklist"][0]["have"] is True
            encoded = json.dumps(petition, ensure_ascii=False)
            assert all(value not in encoded for value in sensitive)
            assert encoded.count("[민감정보 삭제]") == 4

            payload["calc_result"] = await result(session, "calc_wage", scenario(paid=6439680))
            assert payload["calc_result"]["total_diff"] == 0
            no_claim = await result(session, "draft_petition", payload)
            assert no_claim["status"] == "error"
            assert all(value not in json.dumps(no_claim, ensure_ascii=False) for value in sensitive)

            invalid = await result(session, "cite_law", {"law_ids": ["LSA-55"] * 11})
            assert invalid["status"] == "error"
            invalid = await result(session, "calc_wage", scenario() | {"other": sensitive[0]})
            assert invalid["status"] == "error"
            assert sensitive[0] not in str(invalid)

    asyncio.run(check())
