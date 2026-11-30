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

**Fixed by hand:** Nothing.

**Verification:** Not applicable.

---

## 3. Migrate S1

## 4. Four endpoints

## 5. docker-compose

> ⚠️ The justification paragraph of exercise 5 is written by us, without AI. Only log the prompts used for the code and the compose file here.

## 6. POST /battle

## 7. Tests

**AI test that was wrong and how we fixed it:** _(to fill)_

## 8. README + architecture

## 9. AI review: infrastructure

See [AI_REVIEW.md](AI_REVIEW.md).

## 10. AI as attacker

See [AI_ATTACKS.md](AI_ATTACKS.md).
