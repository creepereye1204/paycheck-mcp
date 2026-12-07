"""List PayCheck tools and exercise one successful call to each."""
import argparse
import asyncio
import json

from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client


async def call(session, name, arguments):
    reply = await session.call_tool(name, arguments)
    if reply.isError or reply.structuredContent is None:
        raise RuntimeError(f"{name} failed")
    return reply.structuredContent


def show(name, value):
    print(name, json.dumps(value, ensure_ascii=False, separators=(",", ":")), flush=True)


async def smoke(url):
    async with asyncio.timeout(20):
        async with streamable_http_client(url) as (read, write, _):
            async with ClientSession(read, write) as session:
                await session.initialize()
                names = sorted(tool.name for tool in (await session.list_tools()).tools)
                if names != ["calc_wage", "cite_law", "draft_petition"]:
                    raise RuntimeError(f"Unexpected tool list: {names}")
                show("tools", names)

                wages = await call(session, "calc_wage", {
                    "start_date": "2026-03-02", "end_date": "2026-03-08",
                    "still_employed": True, "hourly_wage": 10320,
                    "workplace_size": "under5", "paid_total": 206400,
                    "weekly_schedule": [{
                        "week_start": "2026-03-02", "days_scheduled": 4, "days_worked": 4,
                        "hours_regular": 20, "hours_overtime": 0, "hours_night": 0,
                        "hours_holiday": 0,
                    }],
                })
                show("calc_wage", {key: wages[key] for key in ("status", "total_due", "total_paid", "total_diff")})
                if wages["total_diff"] != 41280:
                    raise RuntimeError("Unexpected wage difference")

                cited = (await call(session, "cite_law", {"law_ids": ["LSA-55"]}))["laws"][0]
                show("cite_law", {key: cited.get(key) for key in ("law_id", "found", "source_url")})
                if not cited["found"] or not cited.get("text"):
                    raise RuntimeError("Verified law text missing")

                draft = await call(session, "draft_petition", {
                    "calc_result": wages, "employer": {"business_name": "가상 상점"},
                    "worker": {"job_description": "상품 판매"}, "evidence_available": ["contract"],
                })
                document = draft["petition"]
                show("draft_petition", {
                    "title": document["title"], "sections": [item["heading"] for item in document["sections"]],
                    "evidence_count": len(draft["evidence_checklist"]),
                })
                if document["title"] != "임금체불 진정서":
                    raise RuntimeError("Unexpected petition title")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url", nargs="?", default="http://127.0.0.1:8000/mcp")
    asyncio.run(smoke(parser.parse_args().url))
