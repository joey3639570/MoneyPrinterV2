FROM python:3.12-slim

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    wget \
    curl \
    gnupg \
    bzip2 \
    ffmpeg \
    imagemagick \
    fonts-liberation \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Install Firefox ESR
RUN apt-get update && apt-get install -y --no-install-recommends \
    firefox-esr \
    && rm -rf /var/lib/apt/lists/*

# Fix ImageMagick policy to allow text rendering for moviepy
# The default debian policy disables some rights which moviepy needs for text clips
RUN sed -i 's/name="pattern" value="@\*"/name="pattern" value="@*"/' /etc/ImageMagick-6/policy.xml || true
RUN if grep -q 'rights="none" pattern="@\*"' /etc/ImageMagick-6/policy.xml; then \
        sed -i 's/rights="none" pattern="@\*"/rights="read|write" pattern="@*"/' /etc/ImageMagick-6/policy.xml; \
    fi

# Set the working directory
WORKDIR /app

# Copy requirements and install them
COPY requirements.txt .

# Install dependencies
RUN pip install --no-cache-dir -U pip setuptools wheel
RUN pip install --no-cache-dir -r requirements.txt

# Copy the rest of the application code
COPY . .

# Create necessary directories for runtime
RUN mkdir -p .mp
RUN mkdir -p docs
RUN mkdir -p assets

# Expose port (if later needed for Web UI, currently unused by CLI)
EXPOSE 8000

# Run the main application
CMD ["python", "src/main.py"]
