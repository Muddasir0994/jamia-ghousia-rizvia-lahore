FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd --no-create-home --uid 10001 jamia
COPY app.py .
COPY public public
USER jamia
ENV PORT=10000 JAMIA_PRODUCTION=1
CMD ["sh", "-c", "exec gunicorn --workers 1 --threads 4 --timeout 60 --bind 0.0.0.0:${PORT} app:application"]
