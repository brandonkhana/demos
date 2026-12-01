FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    STREAMLIT_SERVER_PORT=8501 \
    STREAMLIT_SERVER_ADDRESS=0.0.0.0 \
    STREAMLIT_SERVER_HEADLESS=true \
    STREAMLIT_BROWSER_GATHER_USAGE_STATS=false

WORKDIR /app

# Install curl untuk healthcheck Coolify
RUN apt-get update && apt-get install -y --no-install-recommends curl \
    && rm -rf /var/lib/apt/lists/*

# Install dependencies dari requirements.txt
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy seluruh source code bi-dashboard
COPY . .

# Buat folder .streamlit untuk menampung secrets.toml dari Environment Variable Coolify
RUN mkdir -p /app/.streamlit

EXPOSE 8501

HEALTHCHECK --interval=30s --timeout=10s --start-period=15s --retries=3 \
    CMD curl --fail http://localhost:8501/_stcore/health || exit 1

# Jika env var STREAMLIT_SECRETS_TOML diisi di Coolify, tulis otomatis ke .streamlit/secrets.toml
CMD ["sh", "-c", "if [ -n \"$STREAMLIT_SECRETS_TOML\" ]; then printf '%s\n' \"$STREAMLIT_SECRETS_TOML\" > /app/.streamlit/secrets.toml; fi && streamlit run streamlit_app.py --server.port=8501 --server.address=0.0.0.0"]
