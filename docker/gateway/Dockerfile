# LiteLLM proxy: one OpenAI-compatible gateway in front of the model provider for every container.
# Logs every call (step, tokens, latency) through gateway/trace_logger.py.
FROM python:3.12-slim

ARG LITELLM_VERSION=1.114.2
RUN pip install --no-cache-dir "litellm[proxy]==${LITELLM_VERSION}"

ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /gateway
EXPOSE 4000
CMD ["litellm", "--config", "/gateway/config.yaml", "--port", "4000", "--host", "0.0.0.0"]
