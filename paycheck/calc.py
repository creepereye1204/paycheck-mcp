"""Deterministic wage calculations without MCP or third-party dependencies."""
from calendar import monthrange
from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal, ROUND_FLOOR, localcontext
import json
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"
RATES = json.loads((DATA / "rates.json").read_text(encoding="utf-8"))
D = Decimal
ZERO = D(0)
ONE_DAY = timedelta(days=1)
WEEK = timedelta(days=7)
PREMIUMS = ("OVERTIME", "NIGHT", "HOLIDAY")
ITEMS = {
    "MIN_WAGE": ("최저임금 미달분", ["MWA-5", "MWA-6"]),
    "WEEKLY_HOLIDAY": ("주휴수당", ["LSA-55", "LSA-ENF-30"]),
    "OVERTIME": ("연장근로 가산수당", ["LSA-56", "LSA-11"]),
    "NIGHT": ("야간근로 가산수당", ["LSA-56", "LSA-11"]),
    "HOLIDAY": ("휴일근로 가산수당", ["LSA-56", "LSA-11"]),
    "SEVERANCE": ("퇴직금", ["RPBA-4", "RPBA-8", "LSA-2"]),
}
REQUIRED = (
    "start_date", "end_date", "still_employed", "hourly_wage",
    "workplace_size", "weekly_schedule", "paid_total",
)


def shift_month(day, months):
    year, month = divmod(day.year * 12 + day.month - 1 + months, 12)
    month += 1
    return date(year, month, min(day.day, monthrange(year, month)[1]))


def floor_won(value):
    return int(value.to_integral_value(rounding=ROUND_FLOOR))


def split_hours(hours, offset, days):
    """Allocate hundredths of an hour without rounding away any weekly hours."""
    units = hours * 100
    return D(floor_won(units * (offset + 1) / days) - floor_won(units * offset / days)) / 100


def daily_records(weeks, start, end, hourly):
    """Place work on the earliest reported days and holiday pay on week end."""
    records = []
    scheduled_history = []
    for week in weeks:
        anchor = date.fromisoformat(week["week_start"])
        first, last = max(start, anchor), min(end, anchor + WEEK - ONE_DAY)
        if first > last:
            raise ValueError("근무 기간과 겹치지 않는 주가 있습니다.")
        days = (last - first).days + 1
        scheduled, worked = week["days_scheduled"], week["days_worked"]
        regular, overtime, night, holiday = (
            D(str(week[key])) for key in
            ("hours_regular", "hours_overtime", "hours_night", "hours_holiday")
        )
        if (worked > days or scheduled > days or (not worked and any((regular, overtime, night, holiday)))
                or night > regular + overtime + holiday):
            raise ValueError("주별 근로일 또는 근로시간을 확인하세요.")
        scheduled_history.append(regular * scheduled / worked if worked else regular)
        recent = scheduled_history[-4:]
        holiday_hours = ZERO
        if scheduled and worked >= scheduled and sum(recent) >= 15 * len(recent):
            if anchor + WEEK - ONE_DAY <= end:
                holiday_hours = min(D(8), regular / 5)

        # The schema cannot identify individual holiday shifts. Treat the
        # week's holiday work as one shift for the eight-hour threshold.
        for offset in range(days):
            day = first + timedelta(days=offset)
            rate = D(RATES[str(day.year)]["hourly_wage"])
            effective = max(hourly, rate)
            divisor = worked or 1
            worked_today = offset < worked
            ot = split_hours(overtime, offset, divisor) if worked_today else ZERO
            nt = split_hours(night, offset, divisor) if worked_today else ZERO
            regular_today = split_hours(regular, offset, divisor) if worked_today else ZERO
            holiday_today = split_hours(holiday, offset, divisor) if worked_today else ZERO
            hours = regular_today + ot + holiday_today
            wh = holiday_hours if day == anchor + WEEK - ONE_DAY else ZERO
            first_eight = split_hours(min(holiday, D(8)), offset, divisor) if worked_today else ZERO
            ht = first_eight / 2 + split_hours(max(holiday - 8, ZERO), offset, divisor) if worked_today else ZERO
            records.append((day, rate, effective, hours, wh, ot, nt, ht))
    return records, scheduled_history


def calc_wage(**payload):
    missing = [key for key in REQUIRED if key not in payload or
               (payload[key] is None and key != "hourly_wage")]
    if "hourly_wage" in payload and payload["hourly_wage"] is None and payload.get("monthly_wage") is None:
        missing.append("monthly_wage")
    if "weekly_schedule" not in missing and not payload["weekly_schedule"]:
        missing.append("weekly_schedule")
    if missing:
        return {"status": "need_more_info", "missing_fields": missing}
    try:
        with localcontext() as context:
            context.prec = 80
            return calculate(payload)
    except (ValueError, KeyError, OverflowError, ArithmeticError):
        return {"status": "error", "message": "근무 기간, 근무시간 또는 지급액을 확인하세요."}


def calculate(payload):
    start, end = (date.fromisoformat(payload[key]) for key in ("start_date", "end_date"))
    if start > end:
        raise ValueError("invalid period")
    if any(str(year) not in RATES for year in range(start.year, end.year + 1)):
        return {"status": "error", "message": "해당 기간의 최저임금 기준이 없습니다."}

    weeks = sorted(payload["weekly_schedule"], key=lambda week: week["week_start"])
    anchors = [date.fromisoformat(week["week_start"]) for week in weeks]
    size = payload["workplace_size"]
    assumptions = [
        "주별 근로시간은 기간과 겹치는 주의 앞쪽 근로일에 균등 배분하고, 주휴일은 주의 마지막 날로 가정합니다.",
        "주휴·가산의 기준 시급은 약정 시급과 해당 연도 최저임금 중 큰 값입니다.",
    ]
    if any(right - left < WEEK for left, right in zip(anchors, anchors[1:])):
        raise ValueError("overlapping weeks")
    if anchors[0] > start or anchors[-1] + WEEK <= end or any(
        right - left != WEEK for left, right in zip(anchors, anchors[1:])
    ):
        return {"status": "need_more_info", "missing_fields": ["weekly_schedule"]}
    hourly = payload["hourly_wage"]
    if hourly is None:
        hourly = D(payload["monthly_wage"]) / 209
        assumptions.append("월 기본급을 월 209시간으로 나누어 약정 시급을 추정했습니다.")
    hourly = D(hourly)
    if payload.get("probation_months"):
        assumptions.append("계약 기간 및 단순노무 직종 여부를 확인할 수 없어 수습 감액을 적용하지 않았습니다.")
    records, weekly_hours = daily_records(weeks, start, end, hourly)
    due = defaultdict(lambda: ZERO)
    by_year = defaultdict(lambda: defaultdict(lambda: ZERO))
    estimated_base = ZERO
    recent_wages = ZERO
    end_exclusive = end + ONE_DAY
    average_start = shift_month(end_exclusive, -3)
    for day, rate, effective, hours, wh, ot, nt, ht in records:
        if hours:
            by_year[day.year][rate] += hours
        estimated_base += hourly * hours
        premiums = (effective * ot / 2, effective * nt / 2, effective * ht)
        due["MIN_WAGE"] += rate * hours
        due["WEEKLY_HOLIDAY"] += effective * wh
        if size != "under5":
            for code, value in zip(PREMIUMS, premiums):
                due[code] += value
        if day >= average_start:
            recent_wages += effective * (hours + wh)
            if size == "5plus":
                recent_wages += sum(premiums)
    days = (end_exclusive - start).days
    warnings = []
    if size == "under5":
        warnings.append("5인 미만 사업장은 연장·야간·휴일 가산수당 적용 제외")
    if size == "unknown":
        warnings.append("5인 미만이면 가산수당 3종은 제외됨")
    if not payload["still_employed"]:
        warnings.append("퇴직 시 금품청산은 지급 사유 발생 후 14일 이내이며, 합의에 따라 연장될 수 있습니다.")

    base_terms = [
        f"{year}년 {rate:,.4f}원 × {hours:.4f}시간"
        for year, rates in sorted(by_year.items()) for rate, hours in rates.items()
    ]
    formulas = {
        "MIN_WAGE": " + ".join(base_terms) or "실근로 0시간",
        "WEEKLY_HOLIDAY": "개근·주 평균 15시간 요건 충족 주의 min(소정시간 ÷ 40 × 8, 8) × 보정 시급 합계",
        "OVERTIME": "연장근로시간 × 보정 시급 × 0.5 합계",
        "NIGHT": "야간근로시간 × 보정 시급 × 0.5 합계",
        "HOLIDAY": "휴일근로 8시간까지 × 보정 시급 × 0.5 + 초과시간 × 보정 시급",
        "SEVERANCE": "계속근로 1년 및 4주 평균 주 15시간 요건 적용",
    }
    if any(week["hours_holiday"] for week in weeks):
        assumptions.append("휴일근로의 일별 배분이 없어 주별 휴일근로를 한 휴일로 가정했습니다.")
    if end_exclusive >= shift_month(start, 12) and sum(weekly_hours[-4:]) >= 60:
        reference_week = next(
            (week for week, anchor in reversed(list(zip(weeks, anchors)))
             if anchor >= start and anchor + WEEK <= end_exclusive and week["days_worked"]),
            None,
        )
        normal_hours = min(D(8), D(str(reference_week["hours_regular"])) / reference_week["days_worked"]) if reference_week else ZERO
        normal_daily = records[-1][2] * normal_hours
        average_days = (end_exclusive - average_start).days
        daily_average = recent_wages / average_days
        due["SEVERANCE"] = max(daily_average, normal_daily) * 30 * days / 365
        formulas["SEVERANCE"] = (
            f"max({recent_wages:,.2f}원 ÷ {average_days}일, 통상임금 {normal_daily:,.2f}원)"
            f" × 30 × ({days}일 ÷ 365)"
        )
        assumptions.append("퇴직 전 3개월에 배분된 근로임금·주휴수당·확정 가산수당을 역일수로 나누고 1일 통상임금과 비교했습니다.")
        if payload["still_employed"]:
            warnings.append("퇴직금은 퇴직 시 발생합니다. 표시 금액은 예상액입니다.")

    due = {code: floor_won(due[code]) for code in ITEMS}
    breakdown = payload.get("paid_breakdown", {})
    paid = {code: breakdown[key] for key, code in {
        "base": "MIN_WAGE", "weekly_holiday": "WEEKLY_HOLIDAY",
        "overtime": "OVERTIME", "severance": "SEVERANCE",
    }.items() if key in breakdown}
    remaining = payload["paid_total"] - sum(paid.values())
    if remaining < 0:
        return {"status": "error", "message": "항목별 지급액의 합이 실제 지급 총액을 초과합니다."}
    if len(paid) < len(ITEMS):
        assumptions.append("명세가 없는 지급액은 약정 기본급, 주휴, 가산, 퇴직금 순서로 추정 배분했습니다.")
    for code in ITEMS:
        if code in paid:
            continue
        target = floor_won(estimated_base) if code == "MIN_WAGE" else due[code]
        if (size == "unknown" and code in PREMIUMS) or (payload["still_employed"] and code == "SEVERANCE"):
            target = 0
        paid[code] = min(remaining, target)
        remaining -= paid[code]
    if remaining:
        # Keep the declared amounts and totals consistent. Unallocated
        # payments cannot be safely treated as settling another claim.
        assumptions.append(f"항목을 확인할 수 없는 지급액 {remaining:,}원은 산정 합계에서 제외했습니다.")

    rate_ids = [RATES[str(year)]["rule_id"] for year in sorted(by_year)]
    items = [
        {"code": code, "name": name, "due": due[code], "paid": paid[code],
         "diff": max(0, due[code] - paid[code]),
         "formula": f"{formulas[code]} = {due[code]:,}원",
         "rule_ids": rate_ids if code != "SEVERANCE" else [], "law_ids": laws}
        for code, (name, laws) in ITEMS.items()
        if size != "under5" or code not in PREMIUMS
    ]
    included = [
        item for item in items if not (
            (size == "unknown" and item["code"] in PREMIUMS)
            or (payload["still_employed"] and item["code"] == "SEVERANCE")
        )
    ]
    totals = {f"total_{key}": sum(item[key] for item in included) for key in ("due", "paid", "diff")}
    if size == "unknown":
        optional = [item for item in items if item["code"] in PREMIUMS]
        assumptions.append("가산수당 제외/포함 " + ", ".join(
            f"{label} {totals[f'total_{key}']:,}원 / {totals[f'total_{key}'] + sum(item[key] for item in optional):,}원"
            for key, label in (("due", "지급기준"), ("paid", "지급액"), ("diff", "차액"))
        ))
    deadline = {"claim_expires_on": None, "basis": "임금채권 소멸시효 3년"}
    if totals["total_diff"]:
        claims = {item["code"] for item in included if item["diff"]}
        claim_days = [
            day for day, _, _, hours, wh, ot, nt, ht in records
            if any(value and code in claims for code, value in zip(
                ("MIN_WAGE", "WEEKLY_HOLIDAY", *PREMIUMS), (hours, wh, ot, nt, ht)
            ))
        ]
        payday = min(claim_days or [end])
        payday = payday.replace(day=monthrange(payday.year, payday.month)[1]) if claim_days else end_exclusive
        deadline["claim_expires_on"] = shift_month(payday, 36).isoformat()
        assumptions.append("시효는 미지급 가능성이 있는 첫 달의 말일을 정기지급일로 가정했습니다. 퇴직금만 남은 경우 퇴직일을 기준으로 했습니다.")
    return {"status": "ok", "missing_fields": [],
            "period": {"start": start.isoformat(), "end": end.isoformat(),
                       "years": float(round(D(days) / 365, 2))},
            "items": items, **totals, "warnings": warnings,
            "deadline": deadline, "assumptions": assumptions}
