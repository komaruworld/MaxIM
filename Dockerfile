FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

RUN addgroup --system maxim \
    && adduser --system --ingroup maxim --home /app maxim

COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt

COPY --chown=maxim:maxim . .
RUN mkdir -p /app/data \
    && chown -R maxim:maxim /app \
    && python -m compileall run.py maxlib userbot

USER maxim

ENV MAXIM_SESSION_FILE=/run/secrets/maxim_session
ENV MAXIM_DATABASE_FILE=/app/data/database.json

CMD ["python", "run.py"]
