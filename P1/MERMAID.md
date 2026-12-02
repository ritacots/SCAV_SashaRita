# P1 architecture

```mermaid
flowchart LR
    Client["Browser or curl"]

    subgraph Compose["Docker Compose network"]
        subgraph API["api container · port 8000"]
            Public["FastAPI · app/main.py"]
            Color["ColorTranslator · RGB to YUV"]
            MiniJPEG["MiniJPEG and PSNR"]
            HTTPClient["httpx · services/ffmpeg.py"]

            Public -->|"/color/rgb-to-yuv"| Color
            Public -->|"/jpeg/encode"| MiniJPEG
            Public -->|"/image/resize, /image/chroma, /battle"| HTTPClient
        end

        subgraph Worker["ffmpeg container · port 8001"]
            Internal["FastAPI · ffmpeg/server.py"]
            Battle["ffmpeg/battle.py · size search and metrics"]
            CLI["FFmpeg CLI · per-request temporary files"]

            Internal -->|"/resize and /chroma"| CLI
            Internal -->|"/battle"| Battle
            Battle --> CLI
        end

        HTTPClient <-->|"HTTP · ffmpeg:8001"| Internal
    end

    Client <-->|"HTTP · localhost:8000"| Public
```

Only the API port is published on the host. The public FastAPI app serves `/health` and Swagger UI (`/docs`) directly. The FFmpeg service returns PNG bytes for resize and chroma, and JSON with file size, PSNR and SSIM for each codec in the battle.
