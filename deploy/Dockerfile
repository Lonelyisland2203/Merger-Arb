FROM python:3.11-slim

WORKDIR /app
RUN apt-get update && apt-get install -y curl sqlite3 && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml README.md ./
COPY src/ src/
COPY claude/ claude/
RUN pip install --no-cache-dir -e .

RUN useradd -m monitor && chown -R monitor:monitor /app
USER monitor

EXPOSE 8000
HEALTHCHECK --interval=30s CMD curl -f http://localhost:8000/health || exit 1
CMD ["uvicorn", "deal_monitor.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
