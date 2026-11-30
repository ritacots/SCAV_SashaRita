# Container whose only job is running FFmpeg
FROM debian:bookworm-slim

# Install FFmpeg from the Debian repos and clean the apt cache to keep the image small
RUN apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/*

# Folder where input/output files will be mounted
WORKDIR /data

# Every "docker run <image> <args>" becomes "ffmpeg <args>"
ENTRYPOINT ["ffmpeg"]