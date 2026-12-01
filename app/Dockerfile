FROM python:3.14.10-slim-trixie

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1

WORKDIR /app

# Dependencies first, so a code change does not reinstall them.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app.py .

# No Docker socket group here: its ID differs between machines, so it is
# passed at run time with --group-add.
RUN useradd --system --uid 10001 --no-create-home appuser
USER 10001

EXPOSE 5000

# 0.0.0.0, so that another container (Nginx) can reach the app.
# The control socket is unused, and its default path is in a home folder this user does not have.
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "2", "--no-control-socket", "app:app"]
