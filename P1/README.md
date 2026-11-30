# P1 – Ship it! JPEG as a Service
**Alexandra Anashkina & Rita Cots**

## Exercise 1 - FastAPI + Docker
For this exercice we made a Fast API app with GET/health and we used a Dockerfile based on python:3.12-slim, that starts uvicorn on port 8000. 

To build and run it we used the following commands:
```bash
docker build -t practice1-api .
docker run --rm --name practice1-api -p 8000:8000 practice1-api
```
As a result, we made a screenshot of the output of the browser [docs](ex1/docs.png) and the terminal output of docker ps. that proves the API runs in the container: [docker ps](ex1/docker_ps.png).

## Exercise 2 - FFmpeg in its own container

For this exercise we built a separate image (practice1-ffmpeg) from debian:bookworm-slim that only contains FFmpeg, with ENTRYPOINT ["ffmpeg"].This is the dockerfile [ffmpeg/Dockerfile](ffmpeg/Dockerfile).
To build and run it we used the following commands:
```bash
docker build -t practice1-ffmpeg ./ffmpeg
docker run --rm practice1-ffmpeg -version
```
These are the results obtained from the terminal once runned [ffmpeg -version](ex2/ffmpeg_version.png). We also cheked that it works by using the command 
```bash
docker run --rm practice1-ffmpeg -hide_banner -encoders | findstr jpeg
```
In the output [ffmpeg -encoders](ex2/ffmpeg_encoders.png) we can observe the libopenjpeg and jpeg2000 are there.
 
