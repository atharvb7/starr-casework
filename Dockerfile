FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /srv/casework
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd -u 10001 -m casework && mkdir -p data/jobs && chown -R casework data
COPY *.py .
COPY models models
COPY public public
USER casework
EXPOSE 8000
CMD ["python","-m","uvicorn","service:app","--host","0.0.0.0","--no-access-log"]
