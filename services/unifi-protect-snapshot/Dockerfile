FROM python:3.12-slim

RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY src/ ./src/

ENV PYTHONPATH=/app/src
ENV DATA_DIR=/data
ENV CONFIG_PATH=/config/cameras.yaml

RUN mkdir -p /data /config

EXPOSE 8080

CMD ["uvicorn", "unifi_protect_snapshot.main:app", "--host", "0.0.0.0", "--port", "8080"]