FROM python:3.11-slim-bookworm
RUN python -m pip install --no-cache-dir pip==26.3 setuptools==84.1.0

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY services/api/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY services/api/vigilon_api ./vigilon_api
COPY services/api/alembic.ini .
COPY services/api/alembic ./alembic
COPY --chmod=755 services/api/docker/serve.sh /app/serve.sh
RUN useradd --no-create-home --uid 10001 vigilon
USER vigilon
EXPOSE 8000
CMD ["/app/serve.sh"]
