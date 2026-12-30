FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=7860

WORKDIR /app

# System libs needed by onnxruntime & HTTPS downloads on Debian slim
RUN apt-get update && \
    apt-get install -y --no-install-recommends libgomp1 ca-certificates && \
    rm -rf /var/lib/apt/lists/*

# Install lean Python dependencies (no PyTorch — fits comfortably in Render 512 MiB)
COPY requirements.deploy.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.deploy.txt

# Copy runtime backend, processed data, playbooks, and trained ML models
COPY api/ ./api/
COPY src/ ./src/
COPY data/processed/ ./data/processed/
COPY data/playbooks/ ./data/playbooks/
COPY models/ ./models/

# Pre-build ChromaDB RAG index from rag_documents.jsonl & cache ONNX MiniLM
RUN python -m src.rag_build --from-jsonl

EXPOSE 7860

CMD ["sh", "-c", "uvicorn api.main:app --host 0.0.0.0 --port ${PORT:-7860}"]
