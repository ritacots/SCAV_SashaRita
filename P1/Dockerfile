# Small official Python image
FROM python:3.12-slim

WORKDIR /code

# Install dependencies first so Docker caches this layer
COPY requirements.txt requirements-dev.txt ./
RUN pip install --no-cache-dir -r requirements.txt -r requirements-dev.txt

# Copy the application code
COPY app ./app
COPY services ./services
COPY pytest.ini .
COPY tests ./tests

EXPOSE 8000
# 0.0.0.0 is required so the API is reachable from outside the container
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
