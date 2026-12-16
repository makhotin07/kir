FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    && groupadd --system brut \
    && useradd --system --gid brut brut \
    && install -d -o brut -g brut /data /app/staticfiles

COPY . .
USER brut
EXPOSE 8000
ENTRYPOINT ["sh", "/app/entrypoint.sh"]
