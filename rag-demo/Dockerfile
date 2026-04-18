FROM python:3.11-slim

WORKDIR /app

# Install system deps needed by faiss and sentence-transformers
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Pre-download the embedding model so it's baked into the image
# (avoids a ~90MB download on every container start)
RUN python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2')"

# Copy source code and evaluation files
COPY src/ ./src/
COPY eval/ ./eval/
COPY data/ ./data/

# Results directory (will be overridden by the volume mount)
RUN mkdir -p /app/results

ENV PYTHONPATH=/app/src
ENV PYTHONUNBUFFERED=1

ENTRYPOINT ["python", "eval/evaluate.py"]
