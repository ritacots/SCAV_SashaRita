# Small official Python image
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    COVERAGE_FILE=/tmp/.coverage \
    PYTEST_ADDOPTS="-o cache_dir=/tmp/pytest_cache"
WORKDIR /code

# Install dependencies first so Docker caches this layer
COPY requirements.txt requirements-dev.txt ./
RUN pip install --no-cache-dir --no-compile -r requirements.txt -r requirements-dev.txt

# Copy the application code
COPY app ./app
COPY services ./services
COPY pytest.ini .
COPY tests ./tests

USER 10001:10001
EXPOSE 8000
# 0.0.0.0 is required so the API is reachable from outside the container
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
