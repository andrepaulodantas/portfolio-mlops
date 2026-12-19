FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PULSEML_DATABASE_URL=sqlite:////data/pulseml.db
ENV PULSEML_CORS_ORIGINS=http://localhost:3000,http://127.0.0.1:3000,http://frontend:3000

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app

RUN mkdir -p /data

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
