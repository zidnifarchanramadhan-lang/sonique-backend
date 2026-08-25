# Menggunakan lightweight Python 3.11 image
FROM python:3.11-slim

# Install ffmpeg dan dependencies yang dibutuhkan oleh yt-dlp
RUN apt-get update && \
    apt-get install -y --no-install-recommends ffmpeg curl git && \
    apt-get clean && \
    rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copy requirements dan install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy source code backend
COPY . .

# Expose port yang digunakan (PORT environment variable dari cloud provider)
ENV PORT=8080
EXPOSE 8080

# Jalankan server menggunakan Gunicorn + Uvicorn workers untuk concurrency tinggi
CMD ["sh", "-c", "uvicorn server:app --host 0.0.0.0 --port ${PORT:-8080} --workers 2"]
