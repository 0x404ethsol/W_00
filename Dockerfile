FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY pyproject.toml README.md ./
COPY src ./src
COPY web ./web

RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir .

EXPOSE 8080

ENV RTS_PMF_HOST=0.0.0.0 \
    RTS_PMF_PORT=8080 \
    RTS_PMF_WEB_ROOT=/app/web

CMD ["python", "-m", "rts_pmf.api"]
