# Dockerfile for tg-channel-forwarder
# Uses Python 3.10 slim image as base for lightweight footprint
FROM python:3.15-slim

# Install C compiler toolchain required to build TgCrypto C extensions
RUN apt-get update && apt-get install -y \
    build-essential \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Set working directory inside container
WORKDIR /app

# Copy requirements file first to leverage Docker layer caching for pip installation
COPY requirements.txt .

# Upgrade pip and install Python packages
RUN pip install --no-cache-dir -U pip && \
    pip install --no-cache-dir -U -r requirements.txt

# Copy remaining source code into container
COPY . .

# Expose web server status port (default: 8080)
EXPOSE 8080

# Run as a module so app.* package imports resolve cleanly
CMD ["python", "-m", "app.main"]
