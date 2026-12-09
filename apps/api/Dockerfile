FROM python:3.12-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app
COPY requirements/ requirements/

FROM base AS dev
RUN pip install -r requirements/development.txt
COPY . .
EXPOSE 8000

FROM base AS prod
ENV DJANGO_SETTINGS_MODULE=config.settings.production
RUN pip install -r requirements/production.txt && useradd --create-home app
COPY . .
# collectstatic needs a key to import the settings; it is not kept.
RUN SECRET_KEY=build-only python manage.py collectstatic --noinput \
    && mkdir -p media private && chown -R app media private staticfiles
USER app
EXPOSE 8000
CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "3"]
