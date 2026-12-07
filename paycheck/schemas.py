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
    week_start: ISODate
    days_scheduled: Days
    days_worked: Days
    hours_regular: Hours
    hours_overtime: Hours
    hours_night: Hours
    hours_holiday: Hours


class PaidBreakdown(Input):
    base: Won = 0
    weekly_holiday: Won = 0
    overtime: Won = 0
    severance: Won = 0


class WageInput(Input):
    start_date: ISODate = Field(description="근무 시작일")
    end_date: ISODate = Field(description="근무 종료일(재직 중이면 계산 기준일)")
    still_employed: bool = Field(description="재직 중 여부")
    hourly_wage: Won | None = Field(description="약정 시급. 월급제면 null")
    monthly_wage: Won = Field(default=0, description="월급제 기본급")
    workplace_size: WorkplaceSize = Field(description="상시근로자 규모")
    weekly_schedule: list[Week] = Field(description="주별 근무일 및 근로시간")
    probation_months: Won = 0
    paid_total: Won = Field(description="전체 기간의 실제 지급 총액")
    paid_breakdown: PaidBreakdown = Field(default_factory=PaidBreakdown)


class LawInput(Input):
    law_ids: Annotated[list[str], Field(max_length=10)]


class Employer(Input):
    business_name: str
    owner_name: str = ""
    address: str = ""
    phone: str = ""


class Worker(Input):
    name: str = ""
    job_description: str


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
    calc_result: WageResult
    employer: Employer
    worker: Worker
    evidence_available: list[Evidence] = Field(default_factory=list)
