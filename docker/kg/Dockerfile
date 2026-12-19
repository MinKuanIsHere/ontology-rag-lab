# Pipeline C: the original authors' code (tiagocrz/KGs_for_Vertical_AI) at a pinned commit.
# Their files are not modified; adapters/ swaps in the gateway's LLM and embedding at run time.
FROM python:3.12-slim

RUN apt-get update \
    && apt-get install -y --no-install-recommends git build-essential \
    && rm -rf /var/lib/apt/lists/*

ARG KG_COMMIT=a1d324d51e2bdb33fad50ce2e8af5f724c27fcda
RUN git clone https://github.com/tiagocrz/KGs_for_Vertical_AI.git /opt/kgs \
    && git -C /opt/kgs checkout "${KG_COMMIT}" \
    && rm -rf /opt/kgs/.git

# The authors' pinned dependencies.
RUN pip install --no-cache-dir -r /opt/kgs/requirements.txt

# Imported by src/g_retriever.py but missing from their requirements.txt (CPU builds).
RUN pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu torch==2.7.1 \
    && pip install --no-cache-dir torch_geometric==2.6.1 pcst_fast==1.0.10 sentence-transformers==4.1.0 \
    && python -c "import tiktoken; tiktoken.get_encoding('cl100k_base')"

# pcst_fast 1.0.10 (latest) is built for numpy 1.x and silently returns wrong results with numpy 2.x.
# scipy / scikit-learn are pinned to the last releases that support numpy 1.26.
RUN pip install --no-cache-dir "numpy==1.26.4" "scipy==1.13.1" "scikit-learn==1.5.2"
COPY check_pcst.py /opt/check_pcst.py
RUN python /opt/check_pcst.py

ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 \
    KGS_HOME=/opt/kgs \
    AZURE_OPENAI_API_KEY=unused-dummy-value-not-a-secret
WORKDIR /app
