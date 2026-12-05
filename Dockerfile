# syntax=docker/dockerfile:1

# --- Stage 1: build the React dashboard ---
FROM node:20-alpine AS frontend-builder
WORKDIR /app/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# --- Stage 2: Python backend + embedded ChromaDB + built dashboard ---
FROM python:3.12-slim

RUN useradd -m -u 1000 user
WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    HOME=/home/user \
    FASTEMBED_CACHE_PATH=/home/user/.cache/fastembed \
    HOST=0.0.0.0 \
    PORT=7860 \
    LLM_PROVIDER=groq \
    EMBEDDING_PROVIDER=fastembed \
    WEB_SEARCH_PROVIDER=tavily

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY --chown=user:user backend/ ./backend/
COPY --chown=user:user scripts/ ./scripts/
COPY --chown=user:user data/documents/ ./data/documents/
COPY --chown=user:user --from=frontend-builder /app/frontend/dist ./frontend/dist

RUN mkdir -p /app/data/chroma /home/user/.cache/fastembed && \
    chown -R user:user /app /home/user

USER user

# Pre-warm FastEmbed model and build the local ChromaDB index as UID 1000
RUN python -m scripts.ingest --reset

EXPOSE 7860

CMD ["python", "-m", "backend.main"]
