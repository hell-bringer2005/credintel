# Build the React frontend first, then ship it with the FastAPI service.
FROM node:20-alpine AS web-build
WORKDIR /src
COPY apps/web/package*.json ./apps/web/
RUN cd apps/web && npm ci
COPY apps/web ./apps/web
ENV VITE_API_URL=/api/v1
RUN cd apps/web && npm run build

FROM python:3.11-slim
WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc g++ libffi-dev \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
COPY --from=web-build /src/apps/web/dist ./apps/web/dist

ENV PYTHONPATH=/app/apps/api
ENV PORT=10000
EXPOSE 10000

WORKDIR /app/apps/api
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-10000}"]
