# Use official Python runtime as base image
FROM python:3.11-slim

# Set working directory in container
WORKDIR /app

RUN adduser --disabled-password --gecos "" sagebot

# Copy requirements first for better caching
COPY requirements.txt .

# Install dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY bot.py config.py search.py synthesize.py ./

RUN chown -R sagebot:sagebot /app
USER sagebot

# Run the bot
CMD ["python", "bot.py"]
