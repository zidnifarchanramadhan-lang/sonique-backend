# Menggunakan lightweight Python 3.11 image
FROM python:3.11-slim

# Install ffmpeg dan dependencies yang dibutuhkan oleh yt-dlp
RUN apt-get update && \
    apt-get install -y --no-install-recommends ffmpeg curl git && \
    apt-get clean && \
    rm -rf /var/lib/apt/lists/*

# Non-root user untuk kompatibilitas penuh Hugging Face Spaces & Cloud
RUN useradd -m -u 1000 user
USER user
ENV HOME=/home/user \
    PATH=/home/user/.local/bin:$PATH

WORKDIR $HOME/app

# Copy requirements dan install
COPY --chown=user requirements.txt .
RUN pip install --no-cache-dir --upgrade -r requirements.txt

# Copy source code backend
COPY --chown=user . .

# Default port 7860 untuk Hugging Face Spaces / cloud
ENV PORT=7860
EXPOSE 7860

CMD ["sh", "-c", "uvicorn server:app --host 0.0.0.0 --port ${PORT:-7860} --workers 2"]
