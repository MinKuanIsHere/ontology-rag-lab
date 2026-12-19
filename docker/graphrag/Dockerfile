# Pipeline B: the official Microsoft graphrag package (requires Python >=3.11,<3.14).
FROM python:3.12-slim

ARG GRAPHRAG_VERSION=3.3.0
RUN pip install --no-cache-dir "graphrag==${GRAPHRAG_VERSION}" \
    && python -c "import tiktoken; tiktoken.get_encoding('cl100k_base')"

ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app
