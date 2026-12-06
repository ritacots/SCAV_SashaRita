# P1 – Prompts log
**Alexandra Anashkina & Rita Cots**

AI policy for P1: AI is allowed in every exercise, except the justification paragraph of exercise 5, which we write ourselves. This file records every prompt we used, what the AI gave us, what we had to fix by hand and how we checked the result.

**AI tool:** Claude (Opus 5.5), claude.ai project "Audio and Video Coding Systems".

## Format of each entry

```
### Prompt X.Y (author)
> literal text we sent (+ attached files, if any)

**AI output:** short summary of what we got.
**Fixed by hand:** what was wrong or what we changed ourselves ("Nothing" if it worked as given).
**Verification:** how we checked it works.
```

---

## 0. Setup and planning

### Prompt 0.1 (Rita)
> I have to do P1, s1 is completed and you can see it in the .git.zip everything that our repository contains, read carefully the pptx and observe the git to have enough context. For this practice we can use ai and we will have to do a prompt.md have this in mind for the end because i will ask you to do it. For now I want you to guide me step by step with exercice, telling me what i have to create, put inside each file, capture, add in the readme... Be concise and clear. If you have any doubt do not assume anything, ask it.

(Attached: our repo as a zip, including `.git`, and the slides `02 - P1 - Ship it JPEG as a Service 2026.pptx`.)

**AI output:** Before starting, it asked us four questions:
1. Start P1 from zero, or continue an earlier draft? We said **from zero**.
2. Which OS? We said **Windows + Docker Desktop**.
3. Where do screenshots go? We said **`P1/exN/`**, like S1.
4. Write PROMPTS.md at the end or as we go? We said **at the end**.

Then it gave us the guide for exercise 1 (see section 1).

**Fixed by hand:** Nothing.

**Verification:** Not applicable (planning only).

---

## 1. FastAPI + Docker

### Prompt 1.1 (Rita)
Answers to the four questions above (Prompt 0.1).

**AI output:** A step-by-step guide for exercise 1:
- Structure: `P1/app/__init__.py`, `P1/app/main.py`, `P1/requirements.txt`, `P1/Dockerfile`, `P1/README.md`, `P1/ex1/`.
- `requirements.txt`: `fastapi`, `uvicorn[standard]`, `python-multipart`. The S1 libraries are added in ex3.
- `app/main.py`: a FastAPI app with `GET /health` returning `{"status": "ok"}`.
- `Dockerfile`: based on `python:3.12-slim`. It copies `requirements.txt` and installs it before copying the code, so Docker can cache that layer, and runs uvicorn on `0.0.0.0:8000`.
- Commands: `docker build -t practice1-api .` and `docker run --rm --name practice1-api -p 8000:8000 practice1-api`.
- It named the image `practice1-api`, which covers the "project called practice1" requirement, and kept the folder as `P1` to match `S1`.

**Fixed by hand:** Nothing in the code.

**Verification:** See Prompt 1.2.

### Prompt 1.2 (Rita)
> (Screenshot of Docker Desktop + PowerShell output) `docker build` finished OK, but `docker run --rm --name practice1-api -p` → `flag needs an argument: 'p' in -p`, and then `8000:8000 practice1-api` → "El término '8000:8000' no se reconoce como nombre de un cmdlet…". what is wrong?

**AI output:** Pasting split the command over two lines, so PowerShell ran `docker run ... -p` without a port and then tried to run `8000:8000 practice1-api` as a separate command. The fix is to type the whole command on one line. It also explained that the old stopped containers in Docker Desktop (`at_project_...`, port 8080) belong to another project and don't conflict with port 8000.

**Fixed by hand:** We re-typed `docker run --rm --name practice1-api -p 8000:8000 practice1-api` on a single line.

**Verification:**
- Closed any local uvicorn first, so the response had to come from the container.
- `http://localhost:8000/health` → `{"status":"ok"}`.
- `http://localhost:8000/docs` shows Swagger UI with `/health`, and "Execute" returns `200`.
- `docker ps` lists `practice1-api` with `0.0.0.0:8000->8000/tcp`.
- Screenshots: `ex1/docs.png`, `ex1/docker_ps.png`.

---

## 2. FFmpeg in its own container

### Prompt 2.1 (Rita)
> everything works, go to exercise 2. i have thought that once i finish exercise 2 i will ask you to do the prompts.md file because me teamate can continue working on the project and updating the file with its prompts

**AI output:**
- `P1/ffmpeg/Dockerfile`: based on `debian:bookworm-slim`. It installs `ffmpeg` with `apt-get install --no-install-recommends`, deletes the apt lists to keep the image small, sets `WORKDIR /data` and uses `ENTRYPOINT ["ffmpeg"]`.
- Why the Debian package and not a third-party image: it includes the JPEG2000 encoder (`libopenjpeg`), which we need for the ex6 battle.
- Commands: `docker build -t practice1-ffmpeg ./ffmpeg` and `docker run --rm practice1-ffmpeg -version`.
- An extra check that the JPEG2000 encoder is present: `docker run --rm practice1-ffmpeg -hide_banner -encoders | findstr jpeg`.
- An optional test with a mounted folder (`-v "${PWD}\..\S1:/data"`), as a preview of the shared volume in ex5.
- It asked whether we wanted the bonus (a multi-stage build compiling FFmpeg with the S1 ex1 libraries), and which libraries those were.

**Fixed by hand:** Nothing.

**Verification:**
- `docker run --rm practice1-ffmpeg -version` prints the FFmpeg version and its configuration.
- Screenshot: `ex2/ffmpeg_version.png`.

### Prompt 2.2 (Rita)
> no, i don't want to do the bonus. everything works you can do the PROMPT.md now i will save it in the folder and then do the commit

**AI output:** This file. We didn't do the bonus.

**Fixed by hand:** _(fill in if you edited it)_

**Verification:** Not applicable.

---

## 3. Migrate S1

### Prompt 3.1 (Rita)
> Im going to continue with exercice 3 do it as before

**AI output:** It asked us two questions first, because the slide says we must decide the structure ourselves:
1. How to split `first_seminar.py`? We chose **split by concept**. In S1, `ColorTranslator` also held resize, zigzag and RLE, which aren't colour operations.
2. Fix the S1 uint8 bug (`MiniJPEG.encode` on a uint8 block wraps around when it subtracts 128, marked `xfail(strict=True)` in S1)? We chose **fix it**, because uploaded images are uint8.

It then gave us a zip with:
- `services/`:
  - `color.py`: `ColorTranslator`, rgb↔yuv.
  - `ffmpeg.py`: `resize`, the only module that calls FFmpeg, so ex5 only changes this file.
  - `entropy.py`: zigzag, inverse zigzag, RLE, inverse RLE.
  - `dct.py`: `DCT`.
  - `minijpeg.py`: `MiniJPEG`.
  - `metrics.py`: `psnr`. Separate because ex6 needs PSNR and SSIM for both codecs.
  - `dwt.py`: `DWT`.
- `tests/test_s1.py`: the S1 tests with the same assertions; only the imports and class names changed.
- `pytest.ini` (`pythonpath = .`, so `import services` works from `P1/`).
- `requirements-dev.txt` (`pytest`).

Other changes compared with S1:
- `@staticmethod` added to every class method.
- `MiniJPEG.encode` casts the block to `float` first, which fixes the bug. The `xfail` mark was removed.
- The demo code and `matplotlib` were left out.

We added `numpy`, `scipy`, `pillow` and `PyWavelets` to `requirements.txt`, and `COPY services ./services` to the Dockerfile. The original `S1/` folder was not touched.

**Fixed by hand:** See Prompt 3.2.

**Verification:** See Prompt 3.2.

### Prompt 3.2 (Rita)
> (PowerShell output pasted) `.venv\Scripts\Activate.ps1` → "la ejecución de scripts está deshabilitada en este sistema"; after `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` the venv activated, but `python -m pytest -v` → `No module named pytest`, even after `pip install -r requirements.txt -r requirements-dev.txt`. why its not working

**AI output:** The pip output only mentioned `requirements.txt`, so the `requirements-dev.txt` inside `P1\` was empty. It wasn't the one from the zip, which contains `pytest`. It suggested checking with `Get-Content requirements-dev.txt` and `dir`: Windows "Extract All" may have created a `P1_ex3\` subfolder. It also pointed out that we had created an extra `.venv` in the repo root by running `python -m venv .venv` before `cd P1`.

**Fixed by hand:**
- PowerShell blocked `Activate.ps1`, so we ran `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once.
- `requirements-dev.txt` was empty, so we wrote `pytest` in it and reinstalled.
- We deleted the extra `.venv` in the repo root.

**Verification:** `python -m pytest -v` → **35 passed**. In S1 it was 34 passed + 1 xfailed; the uint8 test now passes because of the fix. We rebuilt the API image (`docker build -t practice1-api .`) and `/health` still answers. Screenshots: `ex3/structure.png`, `ex3/tests_passing.png`.

---

## 4. Four endpoints

### Prompt 4.1 (Rita)
> now it works, explain how to do exercice 4 before doing the prompt.md and the commit

**AI output:** It asked one question first: `/image/resize` and `/image/chroma` used FFmpeg in S1, but the API container has no FFmpeg, and the containers aren't connected until ex5. We chose **Pillow/numpy now, FFmpeg container in ex5**, so the API image doesn't need FFmpeg.

It then gave us a zip with:
- `app/main.py`: `/health` + the 4 endpoints.
  - `POST /color/rgb-to-yuv`: JSON in (Pydantic model `RGB`, each value 0–255, so values out of range get a 422), JSON out (`YUV`).
  - `POST /image/resize`: upload + `factor` (1–16), returns a PNG.
  - `POST /image/chroma`: upload + `mode` (`Literal["4:4:4","4:2:2","4:2:0"]`, shown as a dropdown in `/docs`), returns a PNG.
  - `POST /jpeg/encode`: upload + `quality` (1–100), returns JSON with `width`, `height`, `original_size`, `compressed_size` (RLE pairs, as in S1), `compression_ratio` and `psnr_db`. It returns `null` if the PSNR is infinite, because JSON has no infinity.
  - Files that aren't valid images get a 400.
- `services/image_ops.py`: `load_image`, `to_png_bytes`, `resize` (Pillow bicubic), `chroma_subsample`, `to_gray_matrix` (grayscale, cropped to a multiple of 8).
  - `chroma_subsample` converts to YCbCr, averages Cb and Cr over 2×1 (4:2:2) or 2×2 (4:2:0) blocks, then repeats them back to full size.

The AI tested the endpoints with FastAPI's TestClient and `kodim23.png` before giving them to us.

**Fixed by hand:** Nothing.

**Verification** (in `/docs`, running from the container, with `S1/kodim23.png`):
- rgb-to-yuv: `{"r":255,"g":0,"b":0}` → `{"y":82,"u":90,"v":240}`; `"r":300` → 422.
- resize, factor 4 → 192×128 PNG.
- chroma, 4:4:4 / 4:2:2 / 4:2:0 → PNG returned.
- jpeg/encode, quality 50 → `compressed_size: 42857`, `psnr_db: 37.77`. These are the same values as our S1 ex8 table.
- At quality 90 the API gives 108077 RLE pairs, while S1 gave 108076. The PSNR is the same (43.34 dB).
- Screenshots: `ex4/rgb_to_yuv.png`, `ex4/resize.png`, `ex4/chroma.png`, `ex4/jpeg_encode.png`.

### Prompt 4.2 (Rita)
> do the prompt.md so i can do the push

**AI output:** This update of PROMPTS.md (sections 3 and 4).

**Fixed by hand:** Nothing.

**Verification:** Not applicable.

### Prompt 4.3 (Sasha)
> explain step by step how to continue with exercise 4

**AI output:** A step-by-step guide for continuing exercise 4 with the four endpoints already in `app/main.py`:
- Rebuild and run the API image from `P1/`, then open `http://localhost:8000/docs`.
- Use **Try it out** and **Execute** to test RGB to YUV with a red pixel, resize with factor 4, chroma with mode `4:2:0`, and mini-JPEG with quality 50. Use `S1/kodim23.png` for the image uploads.
- Check the HTTP status and response for each endpoint, save one screenshot per endpoint in `P1/ex4/`, and link the screenshots in the README.
- It explained that `compressed_size` counts RLE pairs and that the chroma PNG shows the effect of subsampling.

**Fixed by hand:** Nothing.

**Verification:** Sasha confirmed that exercise 4 works. Screenshots: `ex4/rgb_to_yub.png`, `ex4/resize.png`, `ex4/chroma.png`, `ex4/encode.png`.

## 5. docker-compose

> ⚠️ The justification paragraph of exercise 5 is written by us, without AI. Only log the prompts used for the code and the compose file here.

### Prompt 5.1 (Sasha)
> Explain step by step how to do exercise 5. Don't provide the justification paragraph. Do it using a tiny HTTP server.


**AI output:** A step-by-step guide for connecting the API and FFmpeg containers:
- Create `ffmpeg/server.py` with two internal routes, `POST /resize` and `POST /chroma`. Each route receives the uploaded image and its setting (`factor` or `mode`), runs FFmpeg with temporary input and output files, and returns a PNG.
- Update `ffmpeg/Dockerfile` to install Python and the server dependencies, copy `server.py`, and start the HTTP server on `0.0.0.0:8001`.
- Create `compose.yaml` with two services. The `api` service publishes port 8000 and uses `FFMPEG_URL=http://ffmpeg:8001`. The hostname `ffmpeg` is the service name on the Compose network, so port 8001 stays internal.
- Add `httpx` to `requirements.txt` and update `services/ffmpeg.py` to send the image and form field to the internal server. Update `/image/resize` and `/image/chroma` in `app/main.py` to call that client and return the PNG bytes. The public paths and form fields stay the same as in exercise 4.
- Run `docker compose up --build` from `P1/`. In `/docs`, test resize with factor 4 and chroma with mode `4:2:0` using `S1/kodim23.png`. Use `docker compose ps` to check that both services are running and `docker compose logs ffmpeg` to verify that the FFmpeg service handled both requests.

**Fixed by hand:** Nothing.

**Verification:** The old `practice1-api` container was still using port 8000. We stopped it and rebuilt the Compose API image with `httpx` from `requirements.txt`. With `S1/kodim23.png`, `/image/resize` at factor 4 returned a 192 × 128 PNG and `/image/chroma` at 4:2:0 returned a 768 × 512 PNG. The FFmpeg container logs showed HTTP 200 for both requests.

### Prompt 5.2 (Sasha)
> Attaching to api-1, ffmpeg-1
> Container p1-api-1 Error response from daemon: failed to set up container networking: driver failed programming external connectivity on endpoint p1-api-1 (3d44bb6f8951991f910f7410a7991cfe0e44632dd507428063e534ca70128500): Bind for 0.0.0.0:8000 failed: port is already allocated
> Error response from daemon: failed to set up container networking: driver failed programming external connectivity on endpoint p1-api-1 (3d44bb6f8951991f910f7410a7991cfe0e44632dd507428063e534ca70128500): Bind for 0.0.0.0:8000 failed: port is already allocated

**AI output:** It found that the standalone Exercise 4 container (`practice1-api`) was still using port 8000 and stopped it. On restart, the API image was missing `httpx`. It rebuilt the image using the updated `requirements.txt` and started the Compose services.

**Fixed by hand:** Nothing.

**Verification:** `/health` returned `{"status":"ok"}`. With `S1/kodim23.png`, resize at factor 4 returned a 192 × 128 PNG and chroma at 4:2:0 returned a 768 × 512 PNG. The FFmpeg container logged HTTP 200 for both requests.

## 6. POST /battle

### Prompt 6.1 (Rita)
> Explain step by step how to perform ex 6 and provide code


**AI output:** A step-by-step guide with code for turning the S1 JPEG vs JPEG2000 comparison into an API endpoint:
- Create `ffmpeg/battle.py` to convert the upload to grayscale, try JPEG quality settings and JPEG2000 layer rates, and keep the result closest to the target size for each codec.
- Use FFmpeg's PSNR and SSIM filters to compare both results with the grayscale original. Return the actual size in bytes and both metrics for each codec.
- Add the internal `POST /battle` route to `ffmpeg/server.py` and copy the new module into the FFmpeg image.
- Add a longer timeout for battle requests in `services/ffmpeg.py` and expose `POST /battle` in `app/main.py`.
- Rebuild with Docker Compose and test in `/docs` using `S1/kodim23.png` and a target of 11,200 bytes.

**Fixed by hand:** None reported.

**Verification:** The AI ran the FFmpeg encoding and metric commands locally with `kodim23.png`. Sasha then tested `POST /battle` in `/docs` with the same image and a target of 11,200 bytes. The endpoint returned HTTP 200. JPEG measured 11,137 bytes, 32.33 dB PSNR and 0.860448 SSIM. JPEG2000 measured 11,174 bytes, 36.34 dB PSNR and 0.927974 SSIM. [Swagger response](ex6/battle.png)

## 7. Tests

### Prompt 7.1 (Sasha)
> generate tests for every endpoint (ex 7)

**AI output:** It added FastAPI TestClient tests for all six endpoints, including invalid input checks. Resize, chroma and battle tests use the FFmpeg service over the Compose network. It also added `pytest-cov` and copied the tests into the API image.

**Fixed by hand:** None reported.

**Verification:** From `P1/`, we ran `docker compose run --build --rm api pytest --cov=app --cov=services --cov-report=term-missing --cov-fail-under=70`. All 48 tests passed, including 14 endpoint cases. Coverage was 87.21% for the API and its Python service modules.

**AI test that was wrong and how we fixed it:** The migrated resize test still tried to patch a local FFmpeg subprocess in the API. It failed after the API switched to HTTP in exercise 5. We replaced that check with a TestClient request that uploads a 96 × 64 PNG, asks for a resize by a factor of 4, and verifies that the FFmpeg service returns a 24 × 16 PNG.

### Prompt 7.2 (Sasha)
> (Pasted Docker Compose test output, excerpt)
>
> `docker compose run --build --rm api pytest --cov=app --cov=services --cov-report=term-missing --cov-fail-under=70`
>
> Required test coverage of 70% reached. Total coverage: 87.21%
>
> 48 passed, 1 warning in 2.62s

**AI output:** It confirmed that the run met the coverage requirement and explained that the `httpx` message was a deprecation warning. It suggested capturing the coverage table and final pass count for the exercise.

**Fixed by hand:** Nothing.

**Verification:** Sasha reproduced the Docker Compose run. All 48 tests passed, including 14 endpoint cases, with 87.21% coverage for `app/` and `services/`.

## 8. README + architecture

### Prompt 8.1 (Sasha)
> Generate a mermaid architecture diagram of my code MERMAID.md

**AI output:** It created `MERMAID.md` showing the routes handled by the API container and the requests forwarded to the FFmpeg container over HTTP.

**Fixed by hand:** None reported.

**Verification:** The AI checked the routes, ports and service names against the FastAPI code and `compose.yaml`.

### Prompt 8.2 (Sasha)
> Check and complete our README based on exercise 8 requirements

**AI output:** It added a quick start, linked the Mermaid diagram, and included curl commands for all six endpoints. It also clarified the historical FFmpeg commands and updated the battle screenshot link.

**Fixed by hand:** None reported.

**Verification:** The AI checked the local README links and the curl inputs against the API routes. The six requests were previously verified against Docker Compose, with PNG responses for resize and chroma and JSON for the other four routes.

## 9. AI review: infrastructure

### Prompt 9.1 (Rita)
> Review my Dockerfiles and Docker Compose file. Check for improvements in image size, running as root, layer caching, secrets, and general security.
>
> Measure the image sizes before making changes using docker images. Apply the improvements that make sense, rebuild the images, and measure their sizes again.
>
> Create an `AI_REVIEW.md` file with all the suggestions, which ones were accepted or rejected and a short explanation of why. Also include the image sizes before and after the changes.
>
> Keep it simple and don't change things that aren't needed. (ex 9)

**AI output:** It reviewed both Dockerfiles and Compose, then configured both containers to run as non-root, dropped Linux capabilities, restricted the published API port to localhost, limited the API build context, and skipped generating Python bytecode. The accepted and rejected suggestions are in [AI_REVIEW.md](AI_REVIEW.md).

**Fixed by hand:** I rejected splitting the API into separate runtime and test images. Keeping pytest in the API image lets us run `docker compose run api pytest` directly and keeps the Compose setup simple.

**Verification:** After rebuilding, `docker images` showed the API image went from 629 MB to 534 MB and the FFmpeg image from 801 MB to 779 MB. Both containers ran as UID 10001, and all 48 tests passed with 87.21% coverage for `app/` and `services/`.

## 10. AI as attacker

### Prompt 10.1 (Sasha)
> Try to break my API locally using huge files, corrupt images, unsafe file names and 100 requests at once, test every attack, fix the ones that work and create an `AI_ATTACKS.md` file explaining each attack, if it worked and the fix with a link to the commit. (ex 10)

**AI output:** It reviewed all four scenarios and added upload size and pixel limits, image validation before forwarding to FFmpeg, and a limit on simultaneous image requests. It recorded the findings and linked the fix in [AI_ATTACKS.md](AI_ATTACKS.md).

**Fixed by hand:** None reported.

**Verification:** Eight new regression cases used small fixtures and a controlled busy state. A Docker Compose run passed all 56 tests with 90.77% coverage for `app/` and `services/`. Live attack attempts and the 100-request burst were not run.

A follow-up Compose run included a small incomplete PNG and two overlapping ordinary image requests at a one-slot limit. All 57 tests passed with 90.77% coverage.

Sasha ran the nine regression cases separately in Docker Compose. All nine passed. [Regression test screenshot](ex10/regression_tests.png)
