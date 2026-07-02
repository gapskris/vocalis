FROM pytorch/pytorch:2.2.1-cuda12.1-cudnn8-runtime

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    ffmpeg \
    build-essential \
    pkg-config \
    libavcodec-dev \
    libavformat-dev \
    libavutil-dev \
    libswscale-dev \
    libavdevice-dev \
    libavfilter-dev \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install Rust (Required for building 'tokenizers' on ARM, often skip on x86)
RUN ARCH=$(uname -m) && \
    if [ "$ARCH" != "x86_64" ]; then \
    echo "Installing Rust for $ARCH..." && \
    curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh -s -- -y; \
    else \
    echo "Skipping Rust for $ARCH (wheels available)..."; \
    fi
ENV PATH="/root/.cargo/bin:${PATH}"

COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip setuptools wheel && \
    pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

CMD ["python", "main.py"]
