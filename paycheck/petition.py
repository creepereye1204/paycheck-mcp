"""Render an unpaid-wage petition from a calculation result."""
from paycheck.calc import ITEMS

EVIDENCE = {
    "contract": ("근로계약서", "약정 시급·근무시간 입증"),
    "payslip": ("임금명세서", "항목별 지급액과 공제 내역 확인"),
    "bank_record": ("입금 내역", "지급일 및 실제 수령액 확인"),
    "attendance_record": ("출퇴근 기록", "실제 근무일과 근로시간 입증"),
    "messenger_chat": ("메신저 대화", "근무지시 및 임금 관련 대화 확인"),
    "schedule_photo": ("근무표 사진", "소정근로일과 근무시간 확인"),
}


def draft_petition(calc_result, employer, worker, evidence_available=()):
    notes = calc_result.warnings
    claims = [
        item for item in calc_result.items if item.diff
        and not (item.code == "SEVERANCE" and any("예상액" in note for note in notes))
        and not (item.code in ("OVERTIME", "NIGHT", "HOLIDAY")
                 and any("가산수당 3종은 제외됨" in note for note in notes))
    ]
    total = sum(item.diff for item in claims)
    # Agents copy calc results by hand; trust item diffs over a retyped total.
    if total <= 0:
        return {"status": "error", "message": "확인된 임금 차액이 있는 계산 결과가 필요합니다."}
    period = calc_result.period
    detail = "\n".join(
        f"{ITEMS[item.code][0]}: 지급 기준 {item.due:,}원, 지급 {item.paid:,}원,"
        f" 차액 {item.diff:,}원 ({item.formula})" for item in claims
    )
    business = "\n".join(f"{label}: {value or '직접 기재'}" for label, value in (
        ("사업장명", employer.business_name), ("대표자명", employer.owner_name),
        ("주소", employer.address), ("연락처", employer.phone),
    ))
    sections = [
        ("진정인", f"성명: {worker.name or '직접 기재'}"),
        ("피진정인(사업장)", business),
        ("근로 내용", f"근무기간: {period.start} ~ {period.end}\n업무: {worker.job_description}\n"
         "약정 시급과 근무시간: 근로계약서 및 근무기록에서 확인 후 기재"),
        ("체불 내역", f"{detail}\n합계 {total:,}원"),
        ("진정 취지", "위 근로기간에 발생한 임금 차액의 지급 사실을 조사하고 체불임금 지급을 지도해 주시기 바랍니다."),
    ]
    return {
        "petition": {
            "title": "임금체불 진정서",
            "sections": [{"heading": heading, "body": body} for heading, body in sections],
            "blank_fields": ["진정인 주민등록번호(직접 기재)", "진정인 연락처(직접 기재)", "서명(직접 기재)"],
        },
        "evidence_checklist": [
            {"item": label, "have": key in evidence_available, "why": reason}
            for key, (label, reason) in EVIDENCE.items()
        ],
        "how_to_submit": [
            "고용노동부 민원마당 온라인 진정 또는 관할 지방고용노동관서 방문",
            "근로계약서·임금명세서 등 보유 증빙을 함께 제출하세요.",
        ],
        "disclaimer": "이 문서는 참고용 초안이며 법률 자문이 아닙니다.",
    }
