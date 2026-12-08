ARG BASE_IMAGE=python:3.13-slim-bookworm
FROM ${BASE_IMAGE}
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY stats_cli.py /app/stats_cli.py
USER 10001:10001
ENTRYPOINT ["python", "/app/stats_cli.py"]
