FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && mkdir /data && chown 10001 /data
COPY personal.py core.py index.html ./
USER 10001
ENV DATABASE=/data/alfred.db
CMD ["python","-m","uvicorn","core:app","--host","0.0.0.0"]
