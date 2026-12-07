# 페이체크 MCP 서버

페이체크는 근로 조건과 실제 지급액을 비교해 임금 차액을 계산하고, 검증한 법령 원문과 임금체불 진정서 초안을 제공하는 한국어 MCP 서버입니다. FastMCP의 Streamable HTTP 전송을 사용하며, 도구 호출은 저장소의 데이터와 코드만 사용합니다.

## 도구

| 도구 | 기능 |
| --- | --- |
| `calc_wage` | 최저임금, 주휴수당, 연장·야간·휴일 가산수당, 퇴직금의 지급 기준액과 지급액을 비교합니다. 계산식과 가정이 함께 반환됩니다. |
| `cite_law` | 조문 ID 최대 10개에 대한 국가법령정보센터 원문, 원문 URL, 확인일을 반환합니다. 수록되지 않은 조문은 `found: false`를 반환합니다. |
| `draft_petition` | 양의 차액이 있는 계산 결과를 받아 진정서 초안, 증빙 체크리스트, 제출 방법을 만듭니다. |

[도구 계약](docs/SPEC.md)에서 입력 필드를, [시연 시나리오](docs/DEMO.md)에서 계산 예시와 기대값을 볼 수 있습니다.

## 실행

```sh
docker build -t paycheck-mcp .
docker run -d -p 8000:8000 --name paycheck-test paycheck-mcp
docker run --rm --network host paycheck-mcp python scripts/smoke_client.py
docker rm -f paycheck-test
```

Streamable HTTP 주소는 `http://127.0.0.1:8000/mcp`입니다. 위 스모크 명령은 Linux의 Docker 호스트 네트워크를 사용합니다. Python 3.12 환경에서는 `python -m pip install -r requirements.txt` 후 `python -m paycheck.server`로 서버를 시작하고 다른 터미널에서 `python scripts/smoke_client.py`를 실행할 수 있습니다.

```sh
docker run --rm -v "$PWD:/app:ro" -w /app python:3.12-slim \
  sh -c 'pip install -r requirements-dev.txt && PYTHONDONTWRITEBYTECODE=1 python -m pytest -q -p no:cacheprovider'
```

## 규칙과 출처

[계산 규칙](docs/RULES.md)은 근로기준법, 같은 법 시행령, 최저임금법 및 근로자퇴직급여 보장법을 기준으로 합니다. [법령 원문 데이터](data/laws.json)와 [연도별 최저임금 데이터](data/rates.json)에 조문별 원문 및 고용노동부 고시 출처가 있습니다. 금액은 Decimal로 산정하고 항목별 원 미만을 버립니다.

## 한계

- 포괄임금, 감시·단속적 근로, 4대보험·세금 공제, 각종 수당 약정은 계산 범위 밖입니다.
- 근로자성, 사업장 규모, 주별 근로 내역은 입력값을 사용합니다. 월급의 시급 환산, 주 단위 기록의 날짜별 배분, 지급 명세가 없는 경우의 분류, 정기지급일 및 평균임금은 응답에 명시된 가정을 따릅니다.
- 조문은 2026-12-07 기준으로 확인한 스냅샷입니다. 계산과 진정서 초안은 참고용이고 최종 판단은 고용노동부 또는 노무사에게 확인할 수 있습니다.

## 라이선스

프로젝트는 [MIT](LICENSE) 라이선스로 배포됩니다. 의존성 라이선스와 공식 SDK의 필수 전이 의존성에 따른 제한은 [결정 기록](docs/DECISIONS.md)에 있습니다.
