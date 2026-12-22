FROM python:3.12-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1
WORKDIR /code

RUN apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir --no-compile fastapi uvicorn python-multipart

COPY server.py battle.py video.py jobs.py ./

# /data is the mount point of the "media" volume. Docker copies the
# owner of this folder into a new, empty volume the first time a
# container mounts it, so user 10001 can write there without root.
# Both images create it, so it works whichever container starts first.
RUN mkdir /data && chown 10001:10001 /data

USER 10001:10001
CMD ["uvicorn", "server:app", "--host", "0.0.0.0", "--port", "8001"]
