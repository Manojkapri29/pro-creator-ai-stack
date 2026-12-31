FROM python:3.12-slim

WORKDIR /app
COPY ai-engineer-os/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

COPY ai-engineer-os/ ./ai-engineer-os/
COPY ai-engineer-kit/open_apis/ ./ai-engineer-kit/open_apis/

WORKDIR /app/ai-engineer-os
ENV AI_OS_BRAIN_DB=/data/ai_os_brain.db
VOLUME ["/data"]
EXPOSE 8080

CMD ["uvicorn", "api.server:app", "--host", "0.0.0.0", "--port", "8080"]
