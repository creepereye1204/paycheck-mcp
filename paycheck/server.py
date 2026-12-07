"""PayCheck Streamable HTTP server."""
import json
import logging

from mcp.server.fastmcp import FastMCP
from mcp.types import Tool
from pydantic import ValidationError
import uvicorn

from paycheck.calc import DATA, calc_wage
from paycheck.petition import draft_petition
from paycheck.privacy import mask_input, mask_text
from paycheck.schemas import LawInput, PetitionInput, WageInput

LAWS = {
    law["law_id"]: law
    for law in json.loads((DATA / "laws.json").read_text(encoding="utf-8"))
}

TOOLS = {
    "calc_wage": (WageInput,
        "근로 조건(시급, 근무 기간, 주별 근무시간, 사업장 규모 등)과 실제 받은 금액을 받아, "
        "최저임금·주휴수당·연장/야간/휴일 가산수당·퇴직금 기준으로 받아야 할 금액을 항목별로 계산하고 "
        "실제 지급액과의 차액을 돌려준다. 금액 판단이 필요한 모든 요청에서 반드시 이 도구를 사용한다. "
        "정보가 부족하면 계산하지 않고 missing_fields를 돌려준다."),
    "cite_law": (LawInput,
        "법령 조문 ID 목록을 받아 저장된 조문 원문(법령명, 조, 항, 본문, 출처 URL)을 돌려준다. "
        "법조항을 언급할 때는 반드시 이 도구로 원문을 가져와 인용하고, 이 도구가 돌려주지 않은 조문은 인용하지 않는다."),
    "draft_petition": (PetitionInput,
        "calc_wage 결과와 사업장 정보를 받아 고용노동부에 낼 임금체불 진정서 초안(항목별 텍스트), "
        "첨부할 증빙 목록, 제출 방법 안내를 만든다. 차액이 있을 때만 사용한다. "
        "주민등록번호·계좌번호는 받지 않으며 해당 칸은 '직접 기재'로 비워 둔다."),
}

class PayCheckMCP(FastMCP):
    """Return application errors and missing fields as structured tool data."""

    async def list_tools(self):
        return [
            Tool(name=name, description=description, inputSchema=model.model_json_schema())
            for name, (model, description) in TOOLS.items()
        ]

    async def call_tool(self, name, arguments):
        if name not in TOOLS:
            return {"status": "error", "message": "등록된 도구가 아닙니다."}
        model, _ = TOOLS[name]
        try:
            value = model.model_validate(mask_input(arguments))
        except ValidationError as exc:
            details = exc.errors(include_input=False, include_context=False, include_url=False)
            if name == "calc_wage" and all(
                error["type"] == "missing" and len(error["loc"]) == 1 for error in details
            ):
                return {"status": "need_more_info", "missing_fields": [e["loc"][0] for e in details]}
            return {"status": "error", "message": "입력 필드와 데이터 형식을 확인하세요."}
        if name == "calc_wage":
            return calc_wage(**value.model_dump(exclude_unset=True))
        if name == "cite_law":
            return {"laws": [
                {**LAWS[law_id], "found": True} if law_id in LAWS
                else {"law_id": mask_text(law_id), "found": False}
                for law_id in value.law_ids
            ]}
        return draft_petition(value.calc_result, value.employer, value.worker, value.evidence_available)


mcp = PayCheckMCP(
    "paycheck", host="0.0.0.0", port=8000, streamable_http_path="/mcp",
    stateless_http=True, json_response=True, log_level="ERROR",
)


def main():
    sdk_logger = logging.getLogger("mcp")
    sdk_logger.handlers = [logging.NullHandler()]
    sdk_logger.propagate = False
    uvicorn.run(mcp.streamable_http_app(), host=mcp.settings.host, port=mcp.settings.port,
                access_log=False)


if __name__ == "__main__":
    main()
