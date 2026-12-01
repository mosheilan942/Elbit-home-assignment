FROM python:3.14.10-slim-trixie

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY common.py producer.py consumer.py gunicorn.conf.py ./

RUN useradd --system --uid 10001 --no-create-home appuser
USER 10001

# One image, two roles: consumer by default; the producer Deployment sets its own command.
# Exec form, so Python is process 1 and receives SIGTERM.
CMD ["python", "consumer.py"]
