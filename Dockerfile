FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY *.py *.json ./
COPY static ./static
ENV STATE_DB=/data/yotweek.db
ENV PYTHONUNBUFFERED=1
HEALTHCHECK CMD python -c "import os,urllib.request as u;u.urlopen('http://127.0.0.1:%s/healthz'%os.getenv('PORT','8080'))"
CMD ["python", "app.py"]
