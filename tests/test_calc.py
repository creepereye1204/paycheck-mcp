from datetime import date, timedelta
from decimal import Decimal

import pytest

from paycheck.calc import calc_wage
from paycheck.privacy import mask_input


def week(day, scheduled=4, worked=4, hours=20, overtime=0, night=0, holiday=0):
    return {
        "week_start": str(day), "days_scheduled": scheduled, "days_worked": worked,
        "hours_regular": hours, "hours_overtime": overtime,
        "hours_night": night, "hours_holiday": holiday,
    }


def scenario(start="2026-03-02", count=26, hourly=10320, days=4, paid=5366400):
    beginning = date.fromisoformat(start)
    return {
        "start_date": start, "end_date": str(beginning + timedelta(days=count * 7 - 1)),
        "still_employed": False, "hourly_wage": hourly, "workplace_size": "under5",
        "weekly_schedule": [week(beginning + timedelta(weeks=i), days, days) for i in range(count)],
        "paid_total": paid,
    }


def assert_amounts(result, expected, totals):
    assert result["status"] == "ok"
    assert {item["code"]: (item["due"], item["paid"], item["diff"])
            for item in result["items"]} == expected
    assert tuple(result[f"total_{key}"] for key in ("due", "paid", "diff")) == totals
    assert all(item["formula"] and item["law_ids"] for item in result["items"])


def test_s1():
    result = calc_wage(**scenario())
    assert_amounts(result, {
        "MIN_WAGE": (5366400, 5366400, 0),
        "WEEKLY_HOLIDAY": (1073280, 0, 1073280),
        "SEVERANCE": (0, 0, 0),
    }, (6439680, 5366400, 1073280))
    assert "5인 미만" in result["warnings"][0]
    assert result["deadline"]["claim_expires_on"] == "2029-03-31"


def test_s2():
    result = calc_wage(**scenario("2026-01-05", 16, 9500, 5, 3040000))
    assert_amounts(result, {
        "MIN_WAGE": (3302400, 3040000, 262400),
        "WEEKLY_HOLIDAY": (660480, 0, 660480),
        "SEVERANCE": (0, 0, 0),
    }, (3962880, 3040000, 922880))


def test_s3():
    anchor = date(2025, 6, 30)
    schedule = [week(anchor, 4, 4, 32)]
    schedule += [week(anchor + timedelta(weeks=i), 5, 5, 40) for i in range(1, 61)]
    schedule.append(week("2026-08-31", 1, 1, 8))
    result = calc_wage(
        start_date="2025-07-01", end_date="2026-08-31", still_employed=False,
        hourly_wage=10030, workplace_size="5plus", weekly_schedule=schedule,
        paid_total=29834352,
        paid_breakdown={"base": 24874560, "weekly_holiday": 4959792, "severance": 0},
    )
    assert_amounts(result, {
        "MIN_WAGE": (24874560, 24874560, 0),
        "WEEKLY_HOLIDAY": (4959792, 4959792, 0),
        "OVERTIME": (0, 0, 0),
        "NIGHT": (0, 0, 0),
        "HOLIDAY": (0, 0, 0),
        "SEVERANCE": (2897516, 0, 2897516),
    }, (32731868, 29834352, 2897516))
    assert "6,522,240.00원 ÷ 92일, 통상임금 82,560.00원" in result["items"][-1]["formula"]
    assert result["items"][0]["rule_ids"] == ["R-MW-2025", "R-MW-2026"]


def test_s4():
    assert calc_wage(hourly_wage=10000) == {
        "status": "need_more_info",
        "missing_fields": ["start_date", "end_date", "still_employed", "workplace_size",
                           "weekly_schedule", "paid_total"],
    }


def test_s5():
    account = "123-456-789012"
    payload = mask_input(scenario(paid=6439680) | {"note": f"입금 기록: {account}"})
    result = calc_wage(**payload)
    assert account not in str(payload)
    assert account not in str(result)
    assert_amounts(result, {
        "MIN_WAGE": (5366400, 5366400, 0),
        "WEEKLY_HOLIDAY": (1073280, 1073280, 0),
        "SEVERANCE": (0, 0, 0),
    }, (6439680, 6439680, 0))


@pytest.mark.parametrize("record", [
    week("2026-03-02", hours=Decimal("14.99")),
    week("2026-03-02", worked=3, hours=15),
    week("2026-03-02", worked=0, hours=0),
])
def test_ineligible_weeks(record):
    result = calc_wage(**(scenario(count=1, paid=0) | {"weekly_schedule": [record]}))
    assert result["items"][1]["due"] == 0
    assert result["items"][-1]["due"] == 0


@pytest.mark.parametrize("size, total_due, premiums", [
    ("under5", 237360, {}),
    ("unknown", 237360, {"OVERTIME": 5160, "NIGHT": 10320, "HOLIDAY": 61920}),
    ("5plus", 314760, {"OVERTIME": 5160, "NIGHT": 10320, "HOLIDAY": 61920}),
])
def test_workplace_size(size, total_due, premiums):
    result = calc_wage(**(scenario(count=1, paid=0) | {
        "workplace_size": size,
        "weekly_schedule": [week("2026-03-02", hours=12, overtime=1, night=2, holiday=10)],
    }))
    assert result["total_due"] == total_due
    assert {i["code"]: i["due"] for i in result["items"]
            if i["code"] in ("OVERTIME", "NIGHT", "HOLIDAY")} == premiums
    if size == "unknown":
        assert "237,360원 / 314,760원" in result["assumptions"][-2]


def test_year_boundary_week():
    result = calc_wage(**(scenario("2025-12-29", 1, 10030, 5, 401200) | {
        "weekly_schedule": [week("2025-12-29", 5, 5, 40)],
    }))
    assert result["items"][0]["due"] == 405840
    assert result["items"][1]["due"] == 82560


def test_monthly_rate():
    result = calc_wage(**(scenario(count=1, paid=206400) | {
        "hourly_wage": None, "monthly_wage": 2156880,
    }))
    assert result["total_diff"] == 41280
    assert any("209" in assumption for assumption in result["assumptions"])
