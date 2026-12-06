# P1 – Ship it! JPEG as a Service
**Alexandra Anashkina & Rita Cots**

## Quick start

This service converts RGB to YUV, resizes images, applies chroma subsampling, runs our mini-JPEG, and compares JPEG with JPEG2000 near a target file size.

Start Docker Desktop with Docker Compose available. From the repository root, run:

```bash
cd P1
docker compose up --build -d
docker compose ps
```

Once both services are running, open [Swagger UI](http://localhost:8000/docs). If port 8000 is occupied by the standalone container from Exercise 1, run `docker stop practice1-api` and retry. When finished, run `docker compose down` from `P1/`.

See [Exercise 8](#exercise-8---readme-and-architecture) for the architecture and example requests.

## Exercise 1 - FastAPI + Docker
For this exercice we made a Fast API app with GET/health and we used a Dockerfile based on python:3.12-slim, that starts uvicorn on port 8000. 

To build and run it we used the following commands:
```bash
docker build -t practice1-api .
docker run --rm --name practice1-api -p 8000:8000 practice1-api
```
As a result, we made a screenshot of the output of the browser [docs](ex1/docs.png) and the terminal output of docker ps. that proves the API runs in the container: [docker ps](ex1/docker_ps.png).

## Exercise 2 - FFmpeg in its own container

For this exercise we built a separate image (`practice1-ffmpeg`) from `debian:bookworm-slim` with FFmpeg as its entry point. The commands below were used with that original image. The [current Dockerfile](ffmpeg/Dockerfile) starts the HTTP server added in Exercise 5.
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
 
## Exercise 3 - Migrate S1

The objective of this exercise is to migrate the code from S1 into 
different modules inside the `services/` folder. We also migrated 
the original tests to check that everything still works correctly, 
without modifying the original S1 folder.

### Project structure

```text
P1/
├── app/
├── services/
│   ├── color.py
│   ├── ffmpeg.py
│   ├── entropy.py
│   ├── dct.py
│   ├── minijpeg.py
│   ├── metrics.py
│   └── dwt.py
├── tests/
│   └── test_s1.py
├── ffmpeg/
│   └── Dockerfile
├── ex3/
├── pytest.ini
├── requirements.txt
├── requirements-dev.txt
└── Dockerfile
```

[Project structure](ex3/structure.png)

### Structure decisions

We decided to split the original S1 code by functionality. Each 
module is responsible for a different part of the encoding or 
decoding process. This makes the code easier to understand, 
maintain and reuse in the following exercises.

We decided to keep all FFmpeg calls in `ffmpeg.py` because in 
exercise 5 we will need to change how FFmpeg is executed. With 
this structure, we can modify only this module without affecting 
the rest of the code.

We also created a separate `metrics.py` module because PSNR and 
SSIM will be used in exercise 6 to compare different codecs, 
not only MiniJPEG.

### Changes from S1

- The original code was divided into different modules.
- Class methods were defined as static methods.
- Zigzag and RLE functions were moved to `entropy.py`.
- PSNR was moved to `metrics.py`.
- The demo code and matplotlib dependency were removed.
- The uint8 bug in `MiniJPEG.encode` was fixed by converting 
  the input block to float before performing the operations.
- The requirements and Dockerfile were updated to include 
  the new dependencies and services.

### Testing and verification

We migrated the original S1 tests, adapting the imports to 
the new structure and removing the `xfail` mark from the 
uint8 bug test.

To run the tests, we used:

```bash
python -m pytest -v
```

| Version | Passed | Xfailed |
|---------|--------|---------|
| S1      | 34     | 1       |
| P1      | 35     | 0       |

All 35 tests pass. The additional passing test corresponds 
to the uint8 bug that was fixed in `minijpeg.py`.

[Test results](ex3/tests_passing.png)

### Docker verification

After updating the requirements and the Dockerfile, we rebuilt 
the API image and started the container using:

```bash
docker build -t practice1-api .
docker run --rm --name practice1-api -p 8000:8000 practice1-api
```

The image was built successfully and the `/health` endpoint 
still works correctly. This confirms that the new dependencies 
are installed correctly and that the migration of S1 does not 
affect the existing API functionality tested by this endpoint.

## Exercise 4 - Four endpoints

For this exercise we added four endpoints to the API and tested them in `/docs` with the API running in Docker. We used `S1/kodim23.png` for the image uploads.

- `POST /color/rgb-to-yuv` takes an RGB pixel and returns its YUV values. We tested it with a red pixel and got `(82, 90, 240)`. [RGB to YUV](ex4/rgb_to_yub.png)
- `POST /image/resize` resizes the uploaded image and returns a PNG. We used a factor of 4 and got a 192 × 128 image. [Resize](ex4/resize.png)
- `POST /image/chroma` applies the selected chroma subsampling mode (`4:4:4`, `4:2:2` or `4:2:0`) and returns a PNG. [Chroma subsampling](ex4/chroma.png)
- `POST /jpeg/encode` runs our mini-JPEG and returns the compressed size as a count of RLE pairs, along with the PSNR. [Mini-JPEG](ex4/encode.png)

### Testing and verification

We ran the API container as in exercise 3 and opened `http://localhost:8000/docs`. For each endpoint, we clicked **Try it out**, entered the inputs below, and clicked **Execute**. We checked for HTTP 200 and saved a screenshot of each response.

| Endpoint | Input | What we checked |
|---|---|---|
| RGB to YUV | `{"r":255,"g":0,"b":0}` | The response was `{"y":82,"u":90,"v":240}`. |
| Resize | `kodim23.png`, factor 4 | The PNG was 192 × 128, one quarter of the original width and height. |
| Chroma | `kodim23.png`, modes `4:4:4`, `4:2:2` and `4:2:0` | Each mode returned a PNG. |
| Mini-JPEG | `kodim23.png`, quality 50 | The JSON reported 42,857 RLE pairs and a PSNR of 37.77 dB. |

## Exercise 5 - Docker Compose

We added `compose.yaml` to build and start the API and FFmpeg containers together. The API is available on port 8000, and the FFmpeg server listens on port 8001 inside the Compose network.

We added a small FastAPI server in `ffmpeg/server.py` and updated its Dockerfile to start it with Uvicorn. The public resize and chroma routes use `httpx` to forward the uploaded image and its settings to `http://ffmpeg:8001`. The FFmpeg server processes the image in a temporary directory and sends the PNG back to the API, which returns it to the browser.

### Justification

A tiny HTTP server fits this exercise because each resize or chroma request needs one result. The API can send the image and its settings in one request, wait for the PNG, and return it to the browser. Docker Compose lets the API reach FFmpeg by its service name, so only the API port needs to be published on the host. [Docker Docs – Networking in Compose](https://docs.docker.com/compose/how-tos/networking/#default-network-and-service-discovery)


### Testing and verification

From `P1/`, we ran:

```bash
docker compose up --build -d
docker compose ps
docker compose logs ffmpeg
```

We tested resize with factor 4 and chroma with mode `4:2:0` using `kodim23.png`. Both requests returned a PNG, and the FFmpeg logs showed HTTP 200 for `POST /resize` and `POST /chroma`. We also downloaded the resized PNG and used `sips -g pixelWidth -g pixelHeight ~/Downloads/resized.png` to confirm that it was 192 × 128. [FFmpeg logs and resize dimensions](ex5/compose_verification.png)

## Exercise 6 - JPEG vs JPEG2000 battle

We turned the JPEG vs JPEG2000 comparison from S1 into `POST /battle`. The endpoint accepts an image and a target size in bytes (`target_bytes`). The API forwards both to the FFmpeg container, where [`battle.py`](ffmpeg/battle.py) converts the image to grayscale and tries different compression settings for each codec.

For each codec, we keep the file closest to the target among the settings tested. FFmpeg compares each decoded result with the grayscale original. The API returns the actual file size, PSNR and SSIM for both codecs as JSON.

### Testing and verification

With Docker Compose running, we opened `/docs`, uploaded `S1/kodim23.png` to `POST /battle`, and entered `11200` as the target size. The endpoint returned HTTP 200.

| Codec | Size (bytes) | PSNR (dB) | SSIM |
|---|---:|---:|---:|
| JPEG | 11,137 | 32.33 | 0.860448 |
| JPEG2000 | 11,174 | 36.34 | 0.927974 |

For this image, JPEG2000 scored higher on both metrics with a file only 37 bytes larger.

[Swagger response](ex6/battle.png)

## Exercise 7 - Tests

We used pytest and FastAPI's TestClient to test all six API endpoints. The [endpoint tests](tests/test_endpoints.py) check successful responses and invalid inputs. Resize, chroma and battle use the FFmpeg container over the Compose network.

### Testing and verification

From `P1/`, we built the images and ran the tests:

```bash
docker compose build
docker compose run api pytest
```

We got **48 passed tests**, including 14 endpoint cases. The [pytest configuration](pytest.ini) uses pytest-cov to measure coverage for `app/` and `services/` and fails the run if coverage is below 70%. Our run reached **87.21%**.

[Coverage screenshot](ex7/coverage.png)

The old resize test expected the API to launch FFmpeg locally. After we moved FFmpeg to its own container, we replaced that check with a request to `/image/resize`. The new test sends a 96 × 64 PNG with a resize factor of 4 and checks that the returned PNG is 24 × 16.

## Exercise 8 - README and architecture

The API handles health checks, RGB to YUV conversion, and mini-JPEG itself. It forwards resize, chroma and battle to the FFmpeg container at `http://ffmpeg:8001` over the Compose network. Only port 8000 is published on the host. [Mermaid architecture diagram](MERMAID.md)

### Example requests

Run these commands from `P1/` with both services running. Resize and chroma save PNG files in the current folder. The other responses are printed as JSON.

```bash
curl -fsS http://localhost:8000/health

curl -fsS http://localhost:8000/color/rgb-to-yuv \
  -H 'Content-Type: application/json' -d '{"r":255,"g":0,"b":0}'

curl -fsS http://localhost:8000/image/resize \
  -F 'file=@../S1/kodim23.png' -F 'factor=4' -o resized.png

curl -fsS http://localhost:8000/image/chroma \
  -F 'file=@../S1/kodim23.png' -F 'mode=4:2:0' -o chroma.png

curl -fsS http://localhost:8000/jpeg/encode \
  -F 'file=@../S1/kodim23.png' -F 'quality=50'

curl -fsS http://localhost:8000/battle \
  -F 'file=@../S1/kodim23.png' -F 'target_bytes=11200'
```

## Exercise 9 - Infrastructure review

We reviewed both Dockerfiles and Docker Compose, reduced both image sizes, and configured the containers to run without root privileges. The review includes the before-and-after measurements and explains which suggestions we accepted or rejected. [Full infrastructure review](AI_REVIEW.md)

## Exercise 10 - API security review

We reviewed oversized uploads, invalid images, filename handling and concurrent requests. We added request size and image dimension limits, validated images before forwarding them to FFmpeg, and limited the number of image requests processed at once.

We checked the safeguards with nine regression cases. All 57 tests passed in Docker Compose, with 90.77% coverage for `app/` and `services/`. The report records the scenarios reviewed, the checks performed, and the fix commit. [Full security review](AI_ATTACKS.md)

[Regression test screenshot](ex10/regression_tests.png)
