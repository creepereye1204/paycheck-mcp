FROM python:3.12.16-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app

# OS security patches (openssl, libzstd 등 Debian 수정판 반영)
RUN apt-get update \
    && apt-get -y upgrade \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
# 의존성 설치 후 런타임에 필요 없는 pip·ensurepip 번들을 제거해 취약점 스캔 대상을 줄인다.
RUN pip install --no-cache-dir --upgrade pip==26.3 \
    && pip install --no-cache-dir -r requirements.txt \
    && pip check \
    && python -m pip uninstall -y pip \
    && rm -rf /usr/local/lib/python3.12/ensurepip /usr/local/bin/pip* \
    && groupadd --system paycheck \
    && useradd --system --gid paycheck --no-create-home paycheck

COPY paycheck/ paycheck/
COPY data/ data/
COPY scripts/smoke_client.py scripts/smoke_client.py

USER paycheck
EXPOSE 8000

CMD ["python", "-m", "paycheck.server"]
