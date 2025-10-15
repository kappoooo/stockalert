# Use Python 3.11 slim image as base
FROM public.ecr.aws/lambda/python:3.11

# Set working directory
WORKDIR /app

# Install system dependencies for psycopg2
RUN yum update -y && yum install -y \
    gcc \
    libpq-devel \
    && rm -rf /var/cache/yum

# Copy requirements file
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Expose port 5001
EXPOSE 5001

# Set environment variables
ENV FLASK_APP=test_db.py
ENV FLASK_ENV=development

# Run the application
CMD ["python", "test_db.py"] 