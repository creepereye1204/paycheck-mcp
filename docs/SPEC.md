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

**도구 제목:** `법령 조문 조회` · **도구 설명:**
> 법령 조문 ID 목록(최대 10개)을 받아 저장된 조문 원문의 법령명, 조문 번호, 제목, 본문, 국가법령정보센터 출처 URL, 확인일을 돌려준다. 저장되지 않은 ID는 found 값을 false로 돌려준다.

**입력:** `{ "law_ids": ["LSA-55", "MWA-6"] }` (최대 10개)

**출력:** `{ "laws": [{"law_id","law_name","article","title","text","source_url","checked_at","found":true}] }` — 없는 ID는 `{"law_id": "...", "found": false}`

**수록 대상(최소):** `docs/RULES.md` 표의 law_id 전부.

---

## 3. `draft_petition` — 임금체불 진정서 초안과 증빙 목록

**도구 제목:** `임금체불 진정서 초안 작성` · **도구 설명:**
> 임금 계산 결과 객체, 사업장 정보, 업무 내용, 보유 증빙 목록을 받아 고용노동부 제출용 임금체불 진정서 초안의 항목별 문단, 증빙 체크리스트, 제출 방법 안내를 템플릿으로 만들어 돌려준다. 차액이 0원이면 진정서를 만들지 않고 오류 상태를 돌려준다. 개인 식별번호 칸은 '직접 기재'로 비워 둔다.

**입력**
| 필드 | 필수 | 설명 |
| --- | --- | --- |
| calc_result | O | 임금 계산 결과 객체(`calc_wage` 출력). 객체 또는 그 JSON 문자열. 필요한 것은 `period{start,end}`와 `items[{code, diff}]`뿐이며 나머지는 생략 가능(아래 표) |
| employer | O | `{business_name?, owner_name?, address?, phone?}` 모든 필드 선택, 빠지거나 null이면 빈 문자열 → 진정서에 '직접 기재' |
| worker | O | `{name?, job_description?}` 모든 필드 선택, 빠지거나 null이면 빈 문자열 |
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

**calc_result 관대 검증** (에이전트가 계산 결과를 옮겨 적으며 생기는 누락·형식 차이 허용)
- `calc_result`·`employer`·`worker`가 `{`나 `[`로 시작하는 문자열이면 JSON으로 파싱한 뒤 검증한다(민감정보 마스킹보다 먼저). 파싱 실패 시 `"<필드>: JSON 객체 형식이 아닙니다."` 오류.
- calc_result 내부 객체와 employer·worker는 모르는 필드를 무시하고 타입을 변환한다. 최상위 입력은 모르는 필드를 거절한다.
- 금액(`due`, `paid`, `diff`, `total_*`)은 `5366400`, `5366400.0`, `"5,366,400"`, `"5366400원"`을 정수로 받는다. 소수 금액·NaN·무한대는 필드 오류.

| 필드 | 필수 | 생략 시 기본값 |
| --- | --- | --- |
| status | - | `"ok"` (다른 값이면 오류) |
| missing_fields, warnings, assumptions | - | `[]` |
| period.start, period.end | O | — |
| period.years | - | `0` |
| items[].code | O | — |
| items[].diff | O | — |
| items[].due, items[].paid | - | `0` |
| items[].name | - | `code` 값 |
| items[].formula | - | `""` |
| items[].rule_ids, items[].law_ids | - | `[]` |
| total_due, total_paid, total_diff | - | `0` |
| deadline | - | `{claim_expires_on: null, basis: ""}` |

- 진정서 합계는 청구 대상 항목 `diff`의 합으로 다시 계산한다. `total_diff`와 달라도 오류로 보지 않는다. 합계가 0 이하이면 `{"status":"error"}`.
- 경고에 "예상액"(재직 중 퇴직금)이나 "가산수당 3종은 제외됨"(5인 미만 여부 모름)이 있으면 해당 항목은 청구에서 뺀다.

---

## 공통
- 도구 설명·필드 설명은 입력과 출력만 서술한다. 에이전트를 향한 지시(호출 강제, 다른 도구 언급, 무시 지시)와 숨김 문자를 넣지 않는다(빌더 Tool Poisoning 검수, `tests/test_tool_hygiene.py`).
- 모든 도구에 한국어 title과 annotations(readOnlyHint=true, destructiveHint=false, idempotentHint=true, openWorldHint=false)를 붙인다.
- 모든 금액은 원 단위 정수, 계산 중간은 Decimal, 최종 원 미만 버림(규칙은 RULES.md).
- 오류는 MCP 표준 에러 대신 `{"status":"error","message":"..."}`로 사람이 읽게.
- 입력 검증 오류는 어느 필드가 왜 틀렸는지 돌려준다: `message`에 `"입력 필드와 데이터 형식을 확인하세요. calc_result.items.1.diff: int_parsing"` 형식, `errors`에 `[{"loc": ["calc_result","items","1","diff"], "type": "int_parsing"}]`(최대 10개). 입력값은 포함하지 않는다.
- 로깅에 개인 이름·사업장명 남기지 않음.
