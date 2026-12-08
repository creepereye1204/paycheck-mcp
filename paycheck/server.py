"""PayCheck Streamable HTTP server."""
import json
import logging

from mcp.server.fastmcp import FastMCP
from mcp.types import Tool, ToolAnnotations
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
    "calc_wage": (WageInput, "임금 계산",
        "근무 기간, 재직 여부, 시급 또는 월급, 주별 근무일과 근로시간, 사업장 규모, 실제 받은 금액을 받아 "
        "최저임금, 주휴수당, 연장·야간·휴일 가산수당, 퇴직금 기준 금액과 실제 지급액의 차액을 "
        "항목별 계산식, 근거 조문 ID, 청구 기한과 함께 돌려준다. "
        "필수 정보가 빠지면 계산하지 않고 빠진 항목 목록을 돌려준다."),
    "cite_law": (LawInput, "법령 조문 조회",
        "법령 조문 ID 목록(최대 10개)을 받아 저장된 조문 원문의 법령명, 조문 번호, 제목, 본문, "
        "국가법령정보센터 출처 URL, 확인일을 돌려준다. 저장되지 않은 ID는 found 값을 false로 돌려준다."),
    "draft_petition": (PetitionInput, "임금체불 진정서 초안 작성",
        "임금 계산 결과 객체, 사업장 정보, 업무 내용, 보유 증빙 목록을 받아 고용노동부 제출용 "
        "임금체불 진정서 초안의 항목별 문단, 증빙 체크리스트, 제출 방법 안내를 템플릿으로 만들어 돌려준다. "
        "차액이 0원이면 진정서를 만들지 않고 오류 상태를 돌려준다. "
        "개인 식별번호 칸은 '직접 기재'로 비워 둔다."),
}

ANNOTATIONS = dict(readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=False)

class PayCheckMCP(FastMCP):
    """Return application errors and missing fields as structured tool data."""

    async def list_tools(self):
        return [
            Tool(
                name=name, title=title, description=description,
                inputSchema=model.model_json_schema(),
                annotations=ToolAnnotations(title=title, **ANNOTATIONS),
            )
            for name, (model, title, description) in TOOLS.items()
        ]

    async def call_tool(self, name, arguments):
        if name not in TOOLS:
            return {"status": "error", "message": "등록된 도구가 아닙니다."}
        model, _, _ = TOOLS[name]
        arguments = dict(arguments or {})
        if name == "draft_petition":
            # Agents sometimes wrap objects in JSON strings. Parse before masking so
            # digits inside the JSON (amounts, dates) are not redacted.
            for key in ("calc_result", "employer", "worker", "evidence_available"):
                raw = arguments.get(key)
                if isinstance(raw, str) and raw.strip()[:1] in ("{", "["):
                    try:
                        arguments[key] = json.loads(arguments[key])
                    except ValueError:
                        return {"status": "error", "message": f"{key}: JSON 객체 형식이 아닙니다."}
        try:
            value = model.model_validate(mask_input(arguments))
        except ValidationError as exc:
            details = exc.errors(include_input=False, include_context=False, include_url=False)
            if name == "calc_wage" and all(
                error["type"] == "missing" and len(error["loc"]) == 1 for error in details
            ):
                return {"status": "need_more_info", "missing_fields": [e["loc"][0] for e in details]}
            problems = "; ".join(
                f'{".".join(mask_text(str(part)) for part in error["loc"]) or "(입력 전체)"}: {error["type"]}'
                for error in details[:10]
            )
            return {"status": "error", "message": f"입력 필드와 데이터 형식을 확인하세요. {problems}",
                    "errors": [{"loc": [mask_text(str(part)) for part in error["loc"]], "type": error["type"]}
                               for error in details[:10]]}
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
