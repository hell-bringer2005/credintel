# Match CI runtime versions; run as a non-root single-process service.
FROM node:22-alpine AS web-build
WORKDIR /src
COPY apps/web/package*.json ./apps/web/
RUN cd apps/web && npm ci
COPY apps/web ./apps/web
ENV VITE_API_URL=/api/v1
RUN cd apps/web && npm run build

FROM python:3.13-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/app/apps/api PORT=10000
RUN groupadd --gid 10001 credintel && useradd --uid 10001 --gid 10001 --no-create-home credintel
COPY requirements.txt requirements.lock.txt ./
RUN pip install --no-cache-dir -c requirements.lock.txt -r requirements.txt && pip check
COPY . .
COPY --from=web-build /src/apps/web/dist ./apps/web/dist
RUN mkdir -p /var/lib/credintel/rag /app/data/rag && chown -R 10001:10001 /var/lib/credintel /app/data/rag
ENV DATABASE_URL=sqlite:////var/lib/credintel/credit_cards.db RAG_DATA_DIR=/var/lib/credintel/rag
USER 10001:10001
EXPOSE 10000
HEALTHCHECK --interval=30s --timeout=5s --start-period=60s --retries=3 CMD python -c "import os, urllib.request; urllib.request.urlopen('http://127.0.0.1:'+os.environ.get('PORT','10000')+'/api/v1/health',timeout=4).close()"
CMD ["sh", "-c", "exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-10000} --workers 1 --no-proxy-headers --no-access-log"]
