FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y \
    gcc g++ libffi-dev \
    && rm -rf /var/lib/apt/lists/*

# Copy entire project to preserve directory structure
COPY . .

RUN pip install --no-cache-dir -r requirements.txt

EXPOSE 10000

WORKDIR /app/apps/api

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "10000"]
