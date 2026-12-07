FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    && pip check \
    && groupadd --system paycheck \
    && useradd --system --gid paycheck --no-create-home paycheck

COPY paycheck/ paycheck/
COPY data/ data/
COPY scripts/smoke_client.py scripts/smoke_client.py

USER paycheck
EXPOSE 8000

CMD ["python", "-m", "paycheck.server"]
