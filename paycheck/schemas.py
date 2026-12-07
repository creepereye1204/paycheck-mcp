"""Tool input models also used to publish their JSON Schemas."""
from datetime import date
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, Field


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)


def valid_date(value):
    date.fromisoformat(value)
    return value


def two_places(value):
    hours = Decimal(str(value))
    if hours != hours.quantize(Decimal("0.01")):
        raise ValueError("시간은 소수 둘째 자리까지 입력할 수 있습니다.")
    return value


ISODate = Annotated[
    str, Field(pattern=r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$", json_schema_extra={"format": "date"}),
    AfterValidator(valid_date),
]
Won = Annotated[int, Field(ge=0)]
Days = Annotated[int, Field(ge=0, le=7)]
Hours = Annotated[int | float, Field(ge=0, le=168), AfterValidator(two_places)]
WorkplaceSize = Literal["under5", "5plus", "unknown"]
Evidence = Literal[
    "contract", "payslip", "bank_record", "attendance_record", "messenger_chat", "schedule_photo",
]


class Week(Input):
    week_start: ISODate = Field(description="그 주의 시작일(YYYY-MM-DD)")
    days_scheduled: Days = Field(description="그 주의 소정근로일 수")
    days_worked: Days = Field(description="그 주에 실제 출근한 일수")
    hours_regular: Hours = Field(description="그 주의 소정근로시간(연장 제외)")
    hours_overtime: Hours = Field(description="그 주의 연장근로시간")
    hours_night: Hours = Field(description="그 주의 야간근로시간(22시~06시)")
    hours_holiday: Hours = Field(description="그 주의 휴일근로시간")


class PaidBreakdown(Input):
    base: Won = Field(default=0, description="기본급으로 받은 금액(원)")
    weekly_holiday: Won = Field(default=0, description="주휴수당으로 받은 금액(원)")
    overtime: Won = Field(default=0, description="연장·야간·휴일 가산수당으로 받은 금액(원)")
    severance: Won = Field(default=0, description="퇴직금으로 받은 금액(원)")


class WageInput(Input):
    start_date: ISODate = Field(description="근무 시작일(YYYY-MM-DD)")
    end_date: ISODate = Field(description="근무 종료일(YYYY-MM-DD). 재직 중이면 계산 기준일")
    still_employed: bool = Field(description="재직 중 여부")
    hourly_wage: Won | None = Field(description="약정 시급(원). 월급제면 null")
    monthly_wage: Won = Field(default=0, description="월급제 기본급(원)")
    workplace_size: WorkplaceSize = Field(description="상시근로자 규모: under5(5인 미만), 5plus(5인 이상), unknown(모름)")
    weekly_schedule: list[Week] = Field(description="주 단위 근무 기록 목록")
    probation_months: Won = Field(default=0, description="수습 기간(개월). 없으면 0")
    paid_total: Won = Field(description="전체 기간에 실제 받은 총액(원)")
    paid_breakdown: PaidBreakdown = Field(default_factory=PaidBreakdown, description="항목별로 받은 금액(아는 경우)")


class LawInput(Input):
    law_ids: Annotated[list[str], Field(max_length=10, description="조회할 법령 조문 ID 목록(예: LSA-55, MWA-6)")]


class Employer(Input):
    business_name: str = Field(description="사업장 이름. 모르면 빈 문자열")
    owner_name: str = Field(default="", description="대표자 이름. 모르면 빈 문자열")
    address: str = Field(default="", description="사업장 주소. 모르면 빈 문자열")
    phone: str = Field(default="", description="사업장 연락처. 모르면 빈 문자열")


class Worker(Input):
    name: str = Field(default="", description="근로자 이름(선택)")
    job_description: str = Field(description="담당 업무 내용")


class Period(Input):
    start: ISODate
    end: ISODate
    years: float


class WageItem(Input):
    code: Literal["MIN_WAGE", "WEEKLY_HOLIDAY", "OVERTIME", "NIGHT", "HOLIDAY", "SEVERANCE"]
    name: str
    due: Won
    paid: Won
    diff: Won
    formula: str
    rule_ids: list[str]
    law_ids: list[str]


class Deadline(Input):
    claim_expires_on: ISODate | None
    basis: str


class WageResult(Input):
    status: Literal["ok"]
    missing_fields: list[str]
    period: Period
    items: list[WageItem]
    total_due: Won
    total_paid: Won
    total_diff: Won
    warnings: list[str]
    deadline: Deadline
    assumptions: list[str]


class PetitionInput(Input):
    calc_result: WageResult = Field(description="임금 계산 결과 객체")
    employer: Employer = Field(description="사업장 정보")
    worker: Worker = Field(description="근로자 정보")
    evidence_available: list[Evidence] = Field(default_factory=list, description="보유한 증빙 자료 종류 목록")
