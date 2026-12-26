FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    libheif-dev \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY src/ ./src/

# Create photos directory for volume mount
RUN mkdir -p /photos

# Expose port
EXPOSE 8218

# Set environment variables
ENV PYTHONPATH=/app
ENV FLASK_APP=src/app.py
ENV PYTHONUNBUFFERED=1

# Run the application
CMD ["python", "src/app.py"]