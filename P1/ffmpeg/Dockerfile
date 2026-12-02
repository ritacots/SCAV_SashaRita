FROM python:3.12-slim-bookworm

WORKDIR /code

RUN apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir fastapi uvicorn python-multipart

COPY server.py battle.py ./

CMD ["uvicorn", "server:app", "--host", "0.0.0.0", "--port", "8001"]