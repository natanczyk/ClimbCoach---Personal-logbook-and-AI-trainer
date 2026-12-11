FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY src ./src

ENV PYTHONPATH=/app/src

CMD ["sh", "-c", "python -c 'from climbcoach.db import Base, engine; Base.metadata.create_all(engine)' && uvicorn climbcoach.api:app --host 0.0.0.0 --port 8000"]