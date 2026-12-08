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
| 2026-12-07 | 릴리즈 1.0.1: 간접 의존 보안 하한 `PyJWT>=2.14.0`, `anyio>=4.14.2` 명시 (`requirements.in`), `mcp==1.30.0` 유지 | Builder 취약점 검수 반려(Critical CVE-2026-102268 PyJWT, CVE-2026-63374 anyio). 둘 다 mcp의 간접 의존 |
| 2026-12-07 | `requirements.in`(직접 의존+하한) → `requirements.txt`(python:3.12.16-slim에서 eager 업그레이드 후 freeze한 lock)로 분리 | 재현 가능한 고정 버전과 보안 하한을 함께 관리. 결과 PyJWT 2.15.1, anyio 4.16.0 |
| 2026-12-07 | base 이미지 `python:3.12.16-slim` 고정, 빌드 시 `apt-get upgrade`, 설치 후 pip·ensurepip 제거 | pip-audit: 기본 이미지의 pip 25.0.1 취약점(PYSEC-2026-196 등) 제거. Trivy: openssl·libzstd HIGH 패치, pip 내부 vendored setuptools 70.3.0(CVE-2025-47273) 탐지 제거 |
| 2026-12-07 | 이미지 스캔 결과 수용 기준: Python 의존성 취약점 0건, Critical 0건, 수정판이 있는 HIGH 0건 | Trivy 기준 Debian 13.8 OS 패키지 HIGH 47건(util-linux, ncurses, sqlite, systemd 등)은 Debian 수정판이 아직 없음(affected 46, fix_deferred 1). 수정판이 나오면 재빌드로 반영 |
| 2026-12-07 | 도구 설명 3개를 입력·출력만 서술하는 평서문으로 재작성, 한국어 title과 annotations(readOnly·non-destructive·idempotent·closed-world) 추가, SPEC.md 설명도 동일하게 변경 | 빌더 보안 검수에서 calc_wage 설명의 "반드시 이 도구를 사용한다"가 Tool Poisoning(높음)으로 판정. 금지어·다른 도구명·유니코드 Cf/Cc·HTML 주석·연속 공백 검사 테스트 추가 |
| 2026-12-08 | draft_petition 입력을 관대하게: calc_result는 JSON 문자열이면 마스킹 전에 파싱, WageResult·WageItem·Period·Deadline·Employer·Worker는 strict=False·extra="ignore", 계산에 불필요한 필드는 기본값(name은 code), 금액은 5366400.0·"5,366,400"도 정수로 변환 | 빌더 에이전트(LLM)가 calc_wage 결과를 옮기며 필드 누락·float·JSON 문자열 감싸기를 해서 strict 검증이 전부 거절. 최상위 입력은 계속 extra="forbid" |
| 2026-12-08 | 진정서 합계는 청구 항목 diff 합으로 다시 계산하고 calc_result.total_diff 불일치는 무시 | 에이전트가 다시 적은 합계보다 항목 금액이 신뢰도가 높음. 합계가 0 이하이면 계속 오류 |
| 2026-12-08 | 검증 오류 응답에 필드 경로와 오류 종류(loc·type)를 message와 errors로 반환, 입력값은 제외 | 에이전트가 고쳐서 재호출할 수 있게. 입력값을 돌려주지 않아 민감정보 재노출 방지 |

## 라이브러리와 라이선스

이미지(`paycheck-mcp:1.0.1`) 안의 런타임 의존성 전체. `pip-licenses 6.0.1 --python /usr/local/bin/python --format=markdown --with-urls --order=license` 결과. 테스트 전용 pytest 8.3.4(MIT), iniconfig(MIT), packaging(Apache-2.0 OR BSD-2-Clause), pluggy(MIT)는 이미지에 포함하지 않는다. `certifi`(MPL-2.0)와 `typing_extensions`(PSF-2.0)는 공식 MCP SDK의 필수 전이 의존성으로 수정 없이 사용하는 예외다.

| Name                      | Version    | License                                       | URL                                                            |
|---------------------------|------------|-----------------------------------------------|----------------------------------------------------------------|
| python-multipart          | 0.0.34     | Apache-2.0                                    | https://github.com/Kludex/python-multipart                     |
| cryptography              | 51.0.1     | Apache-2.0 OR BSD-3-Clause                    | https://github.com/pyca/cryptography                           |
| click                     | 8.5.1      | BSD-3-Clause                                  | https://github.com/pallets/click/                              |
| httpcore                  | 1.0.9      | BSD-3-Clause                                  | https://www.encode.io/httpcore/                                |
| httpx                     | 0.29.0     | BSD-3-Clause                                  | https://github.com/encode/httpx                                |
| idna                      | 3.21       | BSD-3-Clause                                  | https://github.com/kjd/idna                                    |
| pycparser                 | 3.12       | BSD-3-Clause                                  | https://github.com/eliben/pycparser                            |
| python-dotenv             | 1.2.4      | BSD-3-Clause                                  | https://github.com/theskumar/python-dotenv                     |
| sse-starlette             | 3.7.1      | BSD-3-Clause                                  | https://github.com/sysid/sse-starlette                         |
| starlette                 | 1.10.0     | BSD-3-Clause                                  | https://github.com/Kludex/starlette                            |
| uvicorn                   | 0.55.0     | BSD-3-Clause                                  | https://uvicorn.dev/                                           |
| PyJWT                     | 2.15.1     | MIT                                           | https://github.com/jpadilla/pyjwt                              |
| annotated-types           | 0.8.0      | MIT                                           | https://github.com/annotated-types/annotated-types             |
| anyio                     | 4.16.0     | MIT                                           | https://anyio.readthedocs.io/en/stable/versionhistory.html     |
| attrs                     | 26.1.0     | MIT                                           | https://www.attrs.org/en/stable/changelog.html                 |
| httpx-sse                 | 0.4.3      | MIT                                           | https://github.com/florimondmanca/httpx-sse                    |
| jsonschema                | 4.26.0     | MIT                                           | https://github.com/python-jsonschema/jsonschema                |
| jsonschema-specifications | 2025.9.1   | MIT                                           | https://github.com/python-jsonschema/jsonschema-specifications |
| pydantic                  | 2.13.4     | MIT                                           | https://github.com/pydantic/pydantic                           |
| pydantic-settings         | 2.16.4     | MIT                                           | https://github.com/pydantic/pydantic-settings                  |
| pydantic_core             | 2.46.4     | MIT                                           | https://github.com/pydantic                                    |
| referencing               | 0.37.0     | MIT                                           | https://github.com/python-jsonschema/referencing               |
| rpds-py                   | 2026.9.1   | MIT                                           | https://github.com/crate-py/rpds                               |
| typing-inspection         | 0.4.5      | MIT                                           | https://github.com/pydantic/typing-inspection                  |
| cffi                      | 2.1.1      | MIT-0                                         | https://cffi.readthedocs.io/en/latest/whatsnew.html            |
| h11                       | 0.16.0     | MIT; MIT License                              | https://github.com/python-hyper/h11                            |
| mcp                       | 1.30.0     | MIT; MIT License                              | https://modelcontextprotocol.io                                |
| certifi                   | 2026.11.20 | MPL-2.0; Mozilla Public License 2.0 (MPL 2.0) | https://github.com/certifi/python-certifi                      |
| typing_extensions         | 4.16.0     | PSF-2.0                                       | https://github.com/python/typing_extensions                    |
