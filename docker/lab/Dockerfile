# Our harness: chunking, pipeline A, scoring, generation, judge, report.
FROM python:3.12-slim

RUN pip install --no-cache-dir \
        numpy==2.2.6 \
        tiktoken==0.9.0 \
        rdflib==7.1.4 \
        qdrant-client==1.20.1 \
    && python -c "import tiktoken; tiktoken.get_encoding('cl100k_base')"

ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app
