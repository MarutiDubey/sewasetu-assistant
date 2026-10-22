FROM python:3.11-slim

RUN apt-get update && apt-get install -y --no-install-recommends cron \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY sewasetu-ai-handout/app/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY sewasetu-ai-handout/app/ .

RUN mkdir -p /var/sewasetu/uploads /var/log/sewasetu \
    && crontab /app/deploy/crontab

EXPOSE 8000
CMD ["uvicorn", "main_asgi:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "4"]
