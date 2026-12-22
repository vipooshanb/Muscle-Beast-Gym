FROM python:3.12-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
COPY requirements.lock .
RUN pip install --no-cache-dir -r requirements.lock
COPY app app
COPY alembic alembic
COPY alembic.ini .
RUN useradd --no-create-home app
USER app
# Only the web server can reach this port, so its visitor addresses can be trusted.
CMD ["sh", "-c", "python -m app.cli migrate && python -m app.cli clean-up && exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 2 --proxy-headers --forwarded-allow-ips '*'"]
