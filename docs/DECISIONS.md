# DECISIONS — 결정 기록

| 날짜 | 결정 | 이유 |
| --- | --- | --- |
| 2026-12-07 | 저장소 라이선스 MIT | CLAUDE.md 의존성·라이선스 규칙(MIT/Apache-2.0/BSD) 준수, 공모전 공개 저장소 |
| 2026-12-07 | 하네스 zip(`paycheck-harness.zip`)을 풀어 `paycheck/`를 저장소 루트로 사용 | 작업 폴더에 문서만 zip으로 제공됨 |
| 2026-12-07 | 국가법령정보센터 조문 페이지와 법령 PDF에서 12개 원문 확보 | 셸 curl의 DNS 조회가 실패하여 웹 도구로 동일 기관의 공개 원문 확인 |
| 2026-12-07 | 주휴의 15시간 기준은 직전 4주 평균으로 계산 | 근로기준법 제18조제3항은 4주 미만 근무 시 그 근무 기간의 평균을 사용 |
| 2026-12-07 | 수습 감액 자동 적용 생략 | 최저임금법 제5조제2항의 계약기간과 직종을 현재 입력으로 확인할 수 없음 |
| 2026-12-07 | 최저임금 비교는 기본급 중심으로 모델링 | 최저임금법 제6조의 임금 산입 범위를 판정할 상여금·복리후생 등 개별 명세가 입력에 없음 |
| 2026-12-07 | 주휴·가산 기준은 약정 시급과 해당 연도 최저임금 중 큰 값 | 최저임금법 제6조제3항 및 S2와 일치 |
| 2026-12-07 | 월 기본급을 209시간으로 나누어 시급 환산 | 월급제 표준 환산시간을 사용하며 실제 소정시간과 다를 수 있음 |
| 2026-12-07 | 근로일·주휴일을 주 기록에서 추정 | 첫 근로일부터 시간을 균등 배분하고 주휴는 주 마지막 날에 귀속. 휴일근로의 일별 내역이 없어 한 휴일로 가정 |
| 2026-12-07 | 최근 3개월 역일 기준 임금과 1일 통상임금 비교 | 지급일별 명세 없이 계산한 근로임금·주휴·확정 가산으로 추정. 기준일은 마지막 근무일의 다음 날 |
| 2026-12-07 | 지급 총액의 항목별 배분 및 시효 추정 | 명시 분류를 우선하고 남은 지급액은 약정 기본급부터 배분. 정기지급일은 첫 미지급 가능 월의 말일로 추정 |
| 2026-12-07 | 가산 적용 미확정분과 재직 중 예상 퇴직금은 합계 제외 | 가산은 사업장 규모에 따라 별도 합계 표시. 퇴직급여는 퇴직 시 발생 |
| 2026-12-07 | FastMCP 1.x 고정 및 도구 호출 핸들러 재정의 | 공식 SDK 2.x는 FastMCP를 MCPServer로 교체했다. 1.x의 도구 핸들러를 재정의해 엄격한 스키마와 구조화된 오류·누락 응답을 함께 지원 |
| 2026-12-07 | 자유 텍스트에서 8자리 이상 숫자열 마스킹 | 여러 계좌번호 형식에 대응한다. 정형 날짜와 정수 금액은 필드별 스키마를 적용 |
| 2026-12-07 | pytest는 python:3.12-slim 컨테이너에서 실행 | 호스트 python3은 3.8이고 SDK는 3.10 이상 필요. `docker run --rm -v $PWD:/app -w /app python:3.12-slim sh -c "pip install -r requirements-dev.txt && pytest -q"` → 14 passed |
| 2026-12-07 | Docker 스모크 검증은 호스트 18000 → 컨테이너 8000 매핑으로 수행 | 검증 호스트의 8000번을 다른 프로세스가 사용 중. 컨테이너 포트는 Builder 요건대로 8000이며, 컨테이너 내부(127.0.0.1:8000/mcp)와 호스트(18000) 양쪽에서 `scripts/smoke_client.py` 통과 |
| 2026-12-07 | laws.json 12개 조문을 law.go.kr 원문과 기계 대조 | 근로기준법·근로자퇴직급여 보장법은 법령 PDF 본문에 전문 일치, 최저임금법·근로기준법 시행령은 조문 링크 페이지에 문장 단위 전부 일치. 제외 조문 없음 |
| 2026-12-07 | 공식 FastMCP 의존성의 라이선스 차이 기록 | HTTPX·HTTPCore는 Certifi(MPL-2.0)를 요구하고 SDK 및 Pydantic은 typing-extensions(PSF-2.0)를 요구한다. 해당 전이 의존성까지 포함하면 MIT/Apache-2.0/BSD 전용 조건에 예외가 필요하다. 공식 MCP SDK 사용이 필수(CLAUDE.md)이므로 두 패키지는 수정 없이 사용하는 전이 의존성 예외로 둔다. 둘 다 OSI 승인 라이선스이며 본 저장소 코드의 MIT 배포에 제약을 주지 않는다 |

## 라이브러리와 라이선스

Linux / CPython 3.12 의존성. 버전은 `requirements.txt`와 `requirements-dev.txt`에 고정한다.

| 라이브러리 | 라이선스 | 범위 |
| --- | --- | --- |
| mcp 1.30.0 | MIT | 공식 FastMCP SDK |
| Pydantic 2.13.4 | MIT | 입력 스키마 및 검증 |
| Uvicorn 0.55.0 | BSD-3-Clause | HTTP 서버 |
| annotated-types | MIT | 전이 |
| anyio | MIT | 전이 |
| attrs | MIT | 전이 |
| certifi | MPL-2.0 | HTTPX·HTTPCore 필수 전이, 허용 목록과 차이 |
| cffi | MIT | 전이 |
| click | BSD-3-Clause | 전이 |
| cryptography | Apache-2.0 또는 BSD-3-Clause | 전이 |
| h11 | MIT | 전이 |
| httpcore | BSD-3-Clause | 전이 |
| httpx | BSD-3-Clause | 전이 및 테스트 HTTP 전송 |
| httpx-sse | MIT | 전이 |
| idna | BSD-3-Clause | 전이 |
| jsonschema | MIT | 전이 |
| jsonschema-specifications | MIT | 전이 |
| pycparser | BSD-3-Clause | 전이 |
| pydantic-core | MIT | 전이 |
| pydantic-settings | MIT | 전이 |
| PyJWT | MIT | 전이 |
| python-dotenv | BSD-3-Clause | 전이 |
| python-multipart | Apache-2.0 | 전이 |
| referencing | MIT | 전이 |
| rpds-py | MIT | 전이 |
| sse-starlette | BSD-3-Clause | 전이 |
| starlette | BSD-3-Clause | 전이 |
| typing-extensions | PSF-2.0 | SDK·Pydantic 필수 전이, 허용 목록과 차이 |
| typing-inspection | MIT | 전이 |
| pytest 8.3.4 | MIT | 테스트 |
| iniconfig | MIT | 테스트 전이 |
| packaging | Apache-2.0 또는 BSD-2-Clause | 테스트 전이 |
| pluggy | MIT | 테스트 전이 |
