# P1 – Ship it! JPEG as a Service
**Alexandra Anashkina & Rita Cots**

## Exercise 1 - FastAPI + Docker
For this exercice we made a Fast API app with GET/health and we used a Dockerfile based on python:3.12-slim, that starts uvicorn on port 8000. 

To build and run it we used the following commands:
```bash
docker build -t practice1-api .
docker run --rm --name practice1-api -p 8000:8000 practice1-api
```
As a result, we made a screenshot of the outpot of the browser of http://localhost:8000/docs ![docs](ex1/docs.jpeg) and the terminal output of docker ps. that proves the API runs in the container: [docker ps](ex1/docker_ps.png).
