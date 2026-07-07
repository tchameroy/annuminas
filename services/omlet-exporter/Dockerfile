FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY src/ ./src/

ENV PYTHONPATH=/app/src
ENV EXPORTER_PORT=8000
ENV POLL_INTERVAL_SECONDS=60

EXPOSE 8000

CMD ["python", "-m", "omlet_exporter.main"]