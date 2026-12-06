FROM python:3.13-slim AS dependencies

ENV PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /build
COPY requirements-prod.txt .
RUN python -m pip install --prefix=/install -r requirements-prod.txt

FROM python:3.13-slim AS runtime

ENV DJANGO_DEBUG=False \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    SQLITE_NAME=/tmp/db.sqlite3

RUN addgroup --system app \
    && adduser --system --ingroup app app

WORKDIR /app
COPY --from=dependencies /install /usr/local
COPY --chown=app:app . .

RUN python manage.py collectstatic --noinput

USER app
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=3s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health/', timeout=2).close()" || exit 1

CMD ["gunicorn", "ve_platform.wsgi:application", "--bind=0.0.0.0:8000", "--workers=2", "--access-logfile=-", "--error-logfile=-"]
