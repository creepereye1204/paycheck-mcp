# TASKS — 순서대로, 끝날 때마다 체크 + 커밋

## T0. 준비
- [x] GitHub `creepereye1204/paycheck-mcp` public 저장소 생성
- [x] `docs/DECISIONS.md` 생성 (날짜 | 결정 | 이유), 라이선스 MIT

## T1. 법령 원문·기준값 확보 (가장 먼저)
- [x] RULES.md의 law_id 12개 조문을 law.go.kr에서 원문 확인 → `data/laws.json` (law_id, law_name, article, title, text, source_url, checked_at)
- [x] `data/rates.json` (연도별 최저임금 + 출처)
- [x] 원문과 RULES.md 규칙이 다르면 원문 기준으로 RULES.md 수정 + DECISIONS 기록

## T2. 계산 엔진 (순수 함수, MCP 없이)
- [x] `paycheck/calc.py` — RULES.md 규칙 구현, Decimal, 결정적
- [x] `tests/test_calc.py` — DEMO S1~S5. 기대값은 손계산으로 검산 후 DEMO.md 갱신
- [x] 경계: 주 15시간 미만, 결근 주, 5인 미만/unknown, 연도 경계, 1년 미만 퇴직금

## T3. MCP 서버
- [x] FastMCP, Streamable HTTP, 0.0.0.0:8000, 경로 /mcp
- [x] 도구 3개 SPEC.md 그대로 (이름·한국어 설명·입력 스키마)
- [x] 민감정보: 입력 스키마에 해당 필드 없음 + 문자열에서 주민번호/계좌/카드 패턴 마스킹
- [x] draft_petition 템플릿 기반 문장 생성
- [ ] `tests/test_mcp.py` — 클라이언트로 도구 목록·호출

## T4. 컨테이너
- [x] Dockerfile (python:3.12-slim, 비루트 유저, EXPOSE 8000)
- [ ] `docker build && docker run -p 8000:8000` → MCP Inspector로 확인
- [ ] main에 push

## T5. 문서
- [x] README (소개, 도구, 규칙 출처, 한계, 라이선스, 실행법)
- [x] DECISIONS.md에 사용 라이브러리·라이선스 표 (공모전 '기타 증빙 자료'용)
- [x] 사용자에게 보고: 저장소 URL, 테스트 결과, DEMO 기대값 확정본

## 범위가 밀리면
1. 반드시: calc_wage (MIN_WAGE, WEEKLY_HOLIDAY) + cite_law + 배포
2. 다음: draft_petition
3. 마지막: SEVERANCE, 가산수당 3종
