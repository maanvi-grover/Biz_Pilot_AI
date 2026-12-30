FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    HF_HOME=/app/.cache/huggingface \
    PORT=7860

WORKDIR /app

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Copy runtime backend, processed data, playbooks, and trained ML models
COPY api/ ./api/
COPY src/ ./src/
COPY data/processed/ ./data/processed/
COPY data/playbooks/ ./data/playbooks/
COPY models/ ./models/

# Pre-build ChromaDB RAG index and cache all-MiniLM-L6-v2 inside the image
RUN python -m src.rag_build

EXPOSE 7860

CMD ["sh", "-c", "uvicorn api.main:app --host 0.0.0.0 --port ${PORT:-7860}"]
