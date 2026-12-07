# SPEC — MCP 도구 계약

서버 이름: `paycheck` · 도구 3개. 입력은 JSON Schema로 엄격하게(필수/선택 구분, enum). 출력은 JSON.

---

## 1. `calc_wage` — 받아야 할 임금 계산과 차액

**도구 제목:** `임금 계산` · **도구 설명(한국어, 서버에 그대로):**
> 근무 기간, 재직 여부, 시급 또는 월급, 주별 근무일과 근로시간, 사업장 규모, 실제 받은 금액을 받아 최저임금, 주휴수당, 연장·야간·휴일 가산수당, 퇴직금 기준 금액과 실제 지급액의 차액을 항목별 계산식, 근거 조문 ID, 청구 기한과 함께 돌려준다. 필수 정보가 빠지면 계산하지 않고 빠진 항목 목록을 돌려준다.

**입력**
| 필드 | 타입 | 필수 | 설명 |
| --- | --- | --- | --- |
| start_date | string(YYYY-MM-DD) | O | 근무 시작일 |
| end_date | string(YYYY-MM-DD) | O | 근무 종료일(재직 중이면 계산 기준일) |
| still_employed | boolean | O | 재직 중 여부 |
| hourly_wage | integer(원) | O | 약정 시급. 월급제면 null 허용하고 monthly_wage 사용 |
| monthly_wage | integer(원) | - | 월급제일 때 기본급 |
| workplace_size | enum: `under5` / `5plus` / `unknown` | O | 상시근로자 수(5인 미만 여부) |
| weekly_schedule | array | O | 주 단위 근무 기록. 각 원소: `{week_start, days_scheduled, days_worked, hours_regular, hours_overtime, hours_night, hours_holiday}` (시간은 소수 허용) |
| probation_months | integer | - | 수습 기간(개월). 없으면 0 |
| paid_total | integer(원) | O | 실제 받은 총액(전체 기간) |
| paid_breakdown | object | - | 항목별로 알면 `{base, weekly_holiday, overtime, severance}` |

**출력**
```json
{
  "status": "ok | need_more_info",
  "missing_fields": ["..."],
  "period": {"start": "...", "end": "...", "years": 1.02},
  "items": [
    {"code": "MIN_WAGE", "name": "최저임금 미달분", "due": 0, "paid": 0, "diff": 0,
     "formula": "사람이 읽을 계산식", "rule_ids": ["R-MW-2026"], "law_ids": ["MWA-6"]}
  ],
  "total_due": 0, "total_paid": 0, "total_diff": 0,
  "warnings": ["5인 미만 사업장은 연장근로 가산수당 적용 제외", "..."],
  "deadline": {"claim_expires_on": "YYYY-MM-DD", "basis": "임금채권 소멸시효 3년"},
  "assumptions": ["..."]
}
```
- 항목 코드: `MIN_WAGE`, `WEEKLY_HOLIDAY`, `OVERTIME`, `NIGHT`, `HOLIDAY`, `SEVERANCE`
- 각 항목에 사람이 읽을 `formula` 문자열 필수 (예: `"10,320원 × 8시간 × 52주 = 4,293,120원"`)
- 기간이 해를 넘으면 해당 연도 최저임금을 연도별로 적용 (`data/rates.json`)

---

## 2. `cite_law` — 근거 조문 원문 조회

**도구 설명:**
> 법령 조문 ID 목록(최대 10개)을 받아 저장된 조문 원문의 법령명, 조문 번호, 제목, 본문, 국가법령정보센터 출처 URL, 확인일을 돌려준다. 저장되지 않은 ID는 found 값을 false로 돌려준다.

**입력:** `{ "law_ids": ["LSA-55", "MWA-6"] }` (최대 10개)

**출력:** `{ "laws": [{"law_id","law_name","article","title","text","source_url","checked_at","found":true}] }` — 없는 ID는 `{"law_id": "...", "found": false}`

**수록 대상(최소):** `docs/RULES.md` 표의 law_id 전부.

---

## 3. `draft_petition` — 임금체불 진정서 초안과 증빙 목록

**도구 설명:**
> 임금 계산 결과 객체, 사업장 정보, 업무 내용, 보유 증빙 목록을 받아 고용노동부 제출용 임금체불 진정서 초안의 항목별 문단, 증빙 체크리스트, 제출 방법 안내를 템플릿으로 만들어 돌려준다. 차액이 0원이면 진정서를 만들지 않고 오류 상태를 돌려준다. 개인 식별번호 칸은 '직접 기재'로 비워 둔다.

**입력**
| 필드 | 필수 | 설명 |
| --- | --- | --- |
| calc_result | O | `calc_wage` 출력 전체 |
| employer | O | `{business_name, owner_name?, address?, phone?}` 모르면 빈 문자열 |
| worker | O | `{name?, job_description}` 이름은 선택 |
| evidence_available | - | 갖고 있는 자료 enum 배열: `contract`, `payslip`, `bank_record`, `attendance_record`, `messenger_chat`, `schedule_photo` |

**출력**
```json
{
  "petition": {
    "title": "임금체불 진정서",
    "sections": [
      {"heading": "진정인", "body": "..."},
      {"heading": "피진정인(사업장)", "body": "..."},
      {"heading": "근로 내용", "body": "근무기간, 업무, 시급, 근무시간"},
      {"heading": "체불 내역", "body": "항목별 금액과 계산식"},
      {"heading": "진정 취지", "body": "..."}
    ],
    "blank_fields": ["진정인 주민등록번호(직접 기재)", "..."]
  },
  "evidence_checklist": [{"item": "근로계약서", "have": true, "why": "약정 시급·근무시간 입증"}],
  "how_to_submit": ["고용노동부 민원마당 온라인 진정 또는 관할 지방고용노동관서 방문", "..."],
  "disclaimer": "이 문서는 참고용 초안이며 법률 자문이 아닙니다."
}
```
- 진정서 본문 문장은 **템플릿 기반**(코드)으로 생성. LLM 생성 아님 → 재현성.

---

## 공통
- 도구 설명·필드 설명은 입력과 출력만 서술한다. 에이전트를 향한 지시(호출 강제, 다른 도구 언급, 무시 지시)와 숨김 문자를 넣지 않는다(빌더 Tool Poisoning 검수, `tests/test_tool_hygiene.py`).
- 모든 도구에 한국어 title과 annotations(readOnlyHint=true, destructiveHint=false, idempotentHint=true, openWorldHint=false)를 붙인다.
- 모든 금액은 원 단위 정수, 계산 중간은 Decimal, 최종 원 미만 버림(규칙은 RULES.md).
- 오류는 MCP 표준 에러 대신 `{"status":"error","message":"..."}`로 사람이 읽게.
- 로깅에 개인 이름·사업장명 남기지 않음.
