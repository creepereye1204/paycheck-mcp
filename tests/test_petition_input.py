"""draft_petition accepts calc results an agent copied by hand."""
import asyncio
import copy
import json

from paycheck.calc import calc_wage
from paycheck.server import mcp
from test_calc import scenario

EMPLOYER = {"business_name": "가상 상점"}
WORKER = {"job_description": "상품 판매"}


def call(arguments):
    async def run():
        return await mcp.call_tool("draft_petition", arguments)
    return asyncio.run(run())


def calculation():
    return calc_wage(**scenario())


def assert_petition(result):
    assert "petition" in result, result
    body = {s["heading"]: s["body"] for s in result["petition"]["sections"]}
    assert "합계 1,073,280원" in body["체불 내역"]


def test_calc_result_as_is():
    assert_petition(call({"calc_result": calculation(), "employer": EMPLOYER, "worker": WORKER}))


def test_calc_result_as_json_string():
    wrapped = json.dumps(calculation(), ensure_ascii=False)
    assert_petition(call({"calc_result": wrapped, "employer": EMPLOYER, "worker": WORKER}))


def test_calc_result_with_dropped_fields():
    trimmed = calculation()
    for key in ("assumptions", "missing_fields", "warnings", "deadline", "status", "total_due"):
        trimmed.pop(key)
    trimmed["period"].pop("years")
    for item in trimmed["items"]:
        for key in ("rule_ids", "law_ids", "formula", "name"):
            item.pop(key)
    result = call({"calc_result": trimmed, "employer": EMPLOYER, "worker": WORKER})
    assert_petition(result)


def test_calc_result_with_float_amounts_and_extra_keys():
    loose = calculation()
    for item in loose["items"]:
        for key in ("due", "paid", "diff"):
            item[key] = float(item[key])
        item["note"] = "에이전트가 덧붙인 필드"
    loose["total_diff"] = float(loose["total_diff"])
    loose["summary"] = "추가 필드"
    assert_petition(call({"calc_result": loose, "employer": EMPLOYER, "worker": WORKER}))


def test_total_mismatch_uses_item_sum():
    wrong = calculation()
    wrong["total_diff"] = 999
    assert_petition(call({"calc_result": wrong, "employer": EMPLOYER, "worker": WORKER}))


def test_employer_and_worker_missing_fields():
    result = call({"calc_result": calculation(), "employer": {}, "worker": {"name": None}})
    assert_petition(result)
    body = {s["heading"]: s["body"] for s in result["petition"]["sections"]}
    assert "사업장명: 직접 기재" in body["피진정인(사업장)"]


def test_error_names_field_and_reason_without_values():
    broken = calculation()
    broken["items"][1]["diff"] = "많이"
    secret = "110-123-456789"
    broken["items"][1]["code"] = "WEEKLY_HOLIDAY"
    result = call({"calc_result": broken, "employer": {"business_name": secret, "bad": secret}, "worker": WORKER})
    assert result["status"] == "error"
    assert "calc_result.items.1.diff" in result["message"]
    assert {"loc": ["calc_result", "items", "1", "diff"], "type": "int_parsing"} in result["errors"]
    assert "많이" not in json.dumps(result, ensure_ascii=False)
    assert secret not in json.dumps(result, ensure_ascii=False)


def test_bad_json_string():
    result = call({"calc_result": "{not json", "employer": EMPLOYER, "worker": WORKER})
    assert result["status"] == "error" and "calc_result" in result["message"]


def test_non_finite_amount_is_a_field_error():
    for bad in ("NaN", "inf", float("inf")):
        broken = calculation()
        broken["items"][1]["diff"] = bad
        result = call({"calc_result": broken, "employer": EMPLOYER, "worker": WORKER})
        assert result["status"] == "error" and "calc_result.items.1.diff" in result["message"]
