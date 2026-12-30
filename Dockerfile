FROM python:3.13-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# Copied on its own first, so Docker reuses this layer until requirements change
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app.py .
COPY templates/ templates/

# Do not run the app as root
RUN useradd --create-home appuser
USER appuser

EXPOSE 5000

# gunicorn is a production server; "python app.py" would run Flask's debug server
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "2", "app:app"]
