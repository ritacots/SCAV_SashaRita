FROM python:3.12-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1
WORKDIR /code

RUN apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir --no-compile fastapi uvicorn python-multipart

COPY server.py battle.py video.py ./

USER 10001:10001
CMD ["uvicorn", "server:app", "--host", "0.0.0.0", "--port", "8001"]
