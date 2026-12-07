# SPEC — MCP 도구 계약

서버 이름: `paycheck` · 도구 3개. 입력은 JSON Schema로 엄격하게(필수/선택 구분, enum). 출력은 JSON.

---

## 1. `calc_wage` — 받아야 할 임금 계산과 차액

**도구 설명(한국어, 서버에 그대로):**
> 근로 조건(시급, 근무 기간, 주별 근무시간, 사업장 규모 등)과 실제 받은 금액을 받아, 최저임금·주휴수당·연장/야간/휴일 가산수당·퇴직금 기준으로 받아야 할 금액을 항목별로 계산하고 실제 지급액과의 차액을 돌려준다. 금액 판단이 필요한 모든 요청에서 반드시 이 도구를 사용한다. 정보가 부족하면 계산하지 않고 missing_fields를 돌려준다.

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
> 법령 조문 ID 목록을 받아 저장된 조문 원문(법령명, 조, 항, 본문, 출처 URL)을 돌려준다. 법조항을 언급할 때는 반드시 이 도구로 원문을 가져와 인용하고, 이 도구가 돌려주지 않은 조문은 인용하지 않는다.

**입력:** `{ "law_ids": ["LSA-55", "MWA-6"] }` (최대 10개)

**출력:** `{ "laws": [{"law_id","law_name","article","title","text","source_url","checked_at","found":true}] }` — 없는 ID는 `{"law_id": "...", "found": false}`

**수록 대상(최소):** `docs/RULES.md` 표의 law_id 전부.

---

## 3. `draft_petition` — 임금체불 진정서 초안과 증빙 목록

**도구 설명:**
> calc_wage 결과와 사업장 정보를 받아 고용노동부에 낼 임금체불 진정서 초안(항목별 텍스트), 첨부할 증빙 목록, 제출 방법 안내를 만든다. 차액이 있을 때만 사용한다. 주민등록번호·계좌번호는 받지 않으며 해당 칸은 '직접 기재'로 비워 둔다.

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
- 모든 금액은 원 단위 정수, 계산 중간은 Decimal, 최종 원 미만 버림(규칙은 RULES.md).
- 오류는 MCP 표준 에러 대신 `{"status":"error","message":"..."}`로 사람이 읽게.
- 로깅에 개인 이름·사업장명 남기지 않음.
