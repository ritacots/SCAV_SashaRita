// Browser test of the Monster API page (P2 exercise 6).
//
// Usage (Node 22 or newer, Google Chrome installed, API running with
// docker compose, from the repository root):
//   node P2/ex6/gui_test.mjs [scenario ...]
// Scenarios: vp8 vp9 h265 av1 ladder not_video image too_big busy
//            ffmpeg_down restart (default: all, in this order).
// A browser without an H.265 decoder (Chrome flag that turns it off):
//   CHROME_FLAGS=--disable-features=PlatformHEVCDecoderSupport
//     node P2/ex6/gui_test.mjs h265_no_hevc
//
// Starts headless Chrome and uses the page like a user: drops or picks
// the file, chooses the recipe, clicks Start, and reads the progress
// bars every 250 ms until the result or an error appears. Each output is
// then checked with ffprobe inside the FFmpeg container. Saves
// gui_test.json and screenshots in this folder.
// Protocol: https://chromedevtools.github.io/devtools-protocol/
import { spawn, execFileSync } from "node:child_process";
import { mkdtempSync, writeFileSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = resolve(HERE, "../..");
const P1 = join(ROOT, "P1");
const CLIP = join(ROOT, "P2/videos/bbb_1080_20s.mp4");
const API = "http://localhost:8000";
const CHROME = process.env.CHROME ??
  "C:/Program Files/Google/Chrome/Application/chrome.exe";
const PORT = 9334;
const ALL = ["vp8", "vp9", "h265", "av1", "ladder", "not_video", "image",
             "too_big", "busy", "ffmpeg_down", "restart"];
const chosen = process.argv.slice(2).length ? process.argv.slice(2) : ALL;
const sleep = (ms) => new Promise((done) => setTimeout(done, ms));

// Test files that are not good videos, made in a temporary folder
const TMP = mkdtempSync(join(tmpdir(), "monster-"));
const NOT_VIDEO = join(TMP, "not_a_video.mp4");
writeFileSync(NOT_VIDEO, "This is a text file with a .mp4 name.\n");
const IMAGE = join(TMP, "picture.png");
// A 1x1 PNG
writeFileSync(IMAGE, Buffer.from(
  "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwAD" +
  "hgGAWjR9awAAAABJRU5ErkJggg==", "base64"));
const TOO_BIG = join(TMP, "too_big.mp4");
writeFileSync(TOO_BIG, Buffer.alloc(40 * 1024 * 1024));

const chrome = spawn(CHROME, [
  "--headless=new", `--remote-debugging-port=${PORT}`,
  `--user-data-dir=${mkdtempSync(join(tmpdir(), "monster-chrome-"))}`,
  "--autoplay-policy=no-user-gesture-required",
  "--window-size=1280,900",
  ...(process.env.CHROME_FLAGS ?? "").split(" ").filter(Boolean),
  "about:blank",
]);

let socket, nextId = 1;
const pending = new Map();
function send(method, params = {}) {
  const id = nextId++;
  socket.send(JSON.stringify({ id, method, params }));
  return new Promise((done) => pending.set(id, done));
}
async function evaluate(expression) {
  const reply = await send("Runtime.evaluate",
    { expression, returnByValue: true, awaitPromise: true });
  if (reply.result?.exceptionDetails) {
    throw new Error(JSON.stringify(reply.result.exceptionDetails));
  }
  return reply.result?.result?.value;
}
// Screenshot of the whole page, not only the window
async function screenshot(name) {
  const metrics = await send("Page.getLayoutMetrics");
  const { width, height } = metrics.result.cssContentSize;
  const reply = await send("Page.captureScreenshot", {
    format: "png", captureBeyondViewport: true,
    clip: { x: 0, y: 0, width, height, scale: 1 },
  });
  writeFileSync(join(HERE, name), Buffer.from(reply.result.data, "base64"));
  return name;
}

async function openPage() {
  await send("Page.navigate", { url: API + "/" });
  // Wait until the page asked /video/encoders
  for (let i = 0; i < 40; i++) {
    await sleep(250);
    const pill = await evaluate(
      `document.getElementById("ffmpeg-pill")?.textContent`);
    if (pill && !pill.startsWith("checking")) return pill;
  }
  return "no answer";
}

// Pick the file with the hidden <input type="file">, like the dialog
async function pickFile(path) {
  const doc = await send("DOM.getDocument", {});
  const input = await send("DOM.querySelector",
    { nodeId: doc.result.root.nodeId, selector: "#file-input" });
  await send("DOM.setFileInputFiles",
    { nodeId: input.result.nodeId, files: [path] });
}

// Drag the file from "outside" and drop it on the drop zone
async function dropFile(path) {
  const box = await evaluate(`(() => {
    window.scrollTo(0, 0);
    const r = document.getElementById("drop").getBoundingClientRect();
    return { x: r.x + r.width / 2, y: r.y + r.height / 2 };
  })()`);
  const data = { items: [], files: [path], dragOperationsMask: 1 };
  for (const type of ["dragEnter", "dragOver", "drop"]) {
    await send("Input.dispatchDragEvent", { type, ...box, data });
  }
}

const STATE = `(() => {
  const text = (id) => document.getElementById(id).textContent;
  const shown = (id) => !document.getElementById(id).hidden;
  return {
    upload: text("pct-upload"), ffmpeg: text("pct-ffmpeg"),
    status: text("status"), quip: text("quip"),
    error: shown("error") ? text("error-title") + ": " + text("error-text")
                          : null,
    result: shown("result"),
  };
})()`;

// Read the page every 250 ms until a result or an error is shown.
// onSample can act during the job (screenshots, restart FFmpeg).
async function watch(name, onSample = async () => {}) {
  const samples = [];
  const start = Date.now();
  let progressShot = false;
  while (Date.now() - start < 400_000) {
    await sleep(250);
    const state = await evaluate(STATE);
    const sample = { t: (Date.now() - start) / 1000, ...state };
    const last = samples.at(-1);
    if (!last || last.upload !== sample.upload ||
        last.ffmpeg !== sample.ffmpeg || last.error !== sample.error ||
        last.status.split(" · ")[0] !== sample.status.split(" · ")[0]) {
      samples.push(sample);
      console.log(`  ${sample.t.toFixed(1)}s up=${sample.upload} ` +
        `ffmpeg=${sample.ffmpeg} ${sample.status} ${sample.error ?? ""}`);
    }
    const percent = parseFloat(sample.ffmpeg);
    if (!progressShot && percent >= 35 && percent <= 75) {
      progressShot = await screenshot(`${name}_progress.png`);
    }
    await onSample(sample);
    if (sample.result || sample.error) {
      return { samples, progressShot, seconds: sample.t, end: sample };
    }
  }
  return { samples, progressShot, seconds: null, end: samples.at(-1) };
}

// What the result card shows
const RESULT = `(() => {
  const facts = {};
  for (const box of document.querySelectorAll("#facts div")) {
    facts[box.querySelector("dt").textContent] =
      box.querySelector("dd").textContent;
  }
  const links = [...document.querySelectorAll("#result a")].map((a) => ({
    text: a.textContent, href: a.getAttribute("href"),
    download: a.getAttribute("download"),
  }));
  const warn = document.getElementById("cant-play");
  return {
    title: document.getElementById("result-title").textContent, facts,
    links, cant_play: warn.hidden ? null : warn.textContent.trim()
      .replace(/\\s+/g, " "),
  };
})()`;

// Play the <video> of the result for 3 s and say what the browser did
const PLAY = `(async () => {
  const video = document.querySelector("video.result");
  video.muted = true;
  let played = true;
  try { await video.play(); } catch (error) { played = String(error); }
  await new Promise((done) => setTimeout(done, 3000));
  return {
    can_play_type: video.canPlayType(OUTPUT_CODECS[
      Object.keys(OUTPUT_CODECS).find((k) =>
        document.getElementById("result-title").textContent
          .includes(OUTPUT_CODECS[k].name))].type),
    play: played, time: video.currentTime, width: video.videoWidth,
    height: video.videoHeight, ready_state: video.readyState,
    error: video.error ? video.error.code + " " + video.error.message : null,
    hidden: video.hidden,
  };
})()`;

function ffprobe(path) {
  // execFileSync passes the arguments as a list, so Git Bash never
  // turns the container path into a Windows path
  const output = execFileSync("docker", [
    "compose", "exec", "-T", "ffmpeg", "ffprobe", "-v", "error",
    "-show_entries",
    "stream=codec_type,codec_name,profile,width,height,codec_tag_string" +
    ":format=format_name,duration,size,bit_rate",
    "-of", "json", "/data/" + path,
  ], { cwd: P1 }).toString();
  return JSON.parse(output);
}

async function convert(codec, useDrop, name = codec) {
  await openPage();
  if (useDrop) await dropFile(CLIP); else await pickFile(CLIP);
  await evaluate(`document.getElementById("codec-${codec}").click();
                  setBitrate(2000);`);
  await sleep(300);
  const before = await screenshot(`${name}_ready.png`);
  await evaluate(`document.getElementById("start").click()`);
  const run = await watch(name);
  const out = { codec, chrome_flags: process.env.CHROME_FLAGS ?? "",
                picked_with: useDrop ? "drag and drop" : "dialog",
                ready_shot: before, ...run };
  if (!run.end.result) return out;
  out.result = await evaluate(RESULT);
  out.playback = await evaluate(PLAY);
  out.result_shot = await screenshot(`${name}_result.png`);
  const link = out.result.links.find((l) => l.download);
  const head = await fetch(API + link.href, { method: "HEAD" });
  out.download = { status: head.status,
                   type: head.headers.get("content-type"),
                   bytes: Number(head.headers.get("content-length")) };
  out.ffprobe = ffprobe(link.href.replace("/media/", ""));
  return out;
}

async function ladder() {
  await openPage();
  await pickFile(CLIP);
  await evaluate(`document.querySelector('[data-mode="ladder"]').click()`);
  await sleep(300);
  await screenshot("ladder_ready.png");
  await evaluate(`document.getElementById("start").click()`);
  let packaging = null;
  const run = await watch("ladder", async (sample) => {
    if (!packaging && sample.status.startsWith("Encoded. Packaging")) {
      packaging = await screenshot("ladder_packaging.png");
    }
  });
  const out = { ...run, packaging_shot: packaging };
  if (!run.end.result) return out;
  out.result = await evaluate(RESULT);
  // The HLS player inside the iframe (same origin, so we can read it)
  const PLAYER = `(() => {
    const doc = document.querySelector("#player-box iframe")
      .contentDocument;
    const v = doc.getElementById("video");
    return { quality: doc.getElementById("quality").textContent,
             buttons: [...doc.querySelectorAll("#levels button")]
               .map((b) => b.textContent),
             active: doc.querySelector("#levels .active")?.textContent,
             time: v.currentTime, height: v.videoHeight,
             error: doc.getElementById("error").textContent };
  })()`;
  await sleep(5000);
  out.player = await evaluate(PLAYER);
  out.result_shot = await screenshot("ladder_result.png");
  await evaluate(`document.querySelector("#player-box iframe")
    .contentDocument.querySelectorAll("#levels button")
    .forEach((b) => b.textContent === "360p" && b.click())`);
  await sleep(4000);
  out.after_360p_click = await evaluate(PLAYER);
  await screenshot("ladder_click_360p.png");
  const job = out.result.links[0].href.split("/")[3];
  out.ffprobe = Object.fromEntries(["1080p", "720p", "480p", "360p"].map(
    (name) => [name, ffprobe(`ladder/${job}/${name}.mp4`)]));
  out.master = await (await fetch(
    `${API}/media/ladder/${job}/master.m3u8`)).text();
  return out;
}

async function badFile(name, path) {
  await openPage();
  await pickFile(path);
  await evaluate(`document.getElementById("start").click()`);
  const run = await watch(name);
  return { ...run, shot: await screenshot(`${name}_error.png`) };
}

async function tooBig() {
  await openPage();
  await dropFile(TOO_BIG);
  await sleep(300);
  const page = await evaluate(`({ ...${STATE},
    start_disabled: document.getElementById("start").disabled,
    start_label: document.getElementById("start").textContent,
    file_size: document.getElementById("file-size").textContent })`);
  const shot = await screenshot("too_big_error.png");
  // The page never sends it. Would the API refuse it too? Send the same
  // 40 MB from the page with fetch, without the page's check.
  const server = await evaluate(`(async () => {
    const form = new FormData();
    form.append("file", new Blob([new Uint8Array(40 * 1024 * 1024)]),
                "too_big.mp4");
    form.append("operation", "ladder");
    try {
      const r = await fetch("/video/jobs", { method: "POST", body: form });
      return { status: r.status, body: await r.text() };
    } catch (error) { return { error: String(error) }; }
  })()`);
  return { page, shot, server };
}

async function startJobFromNode(codec) {
  const form = new FormData();
  form.append("file", new Blob([readFileSync(CLIP)]), "clip.mp4");
  form.append("operation", "convert");
  form.append("codec", codec);
  form.append("bitrate", "2000");
  const response = await fetch(API + "/video/jobs",
    { method: "POST", body: form });
  return { status: response.status, ...(await response.json()) };
}

async function waitJobs(ids) {
  const states = {};
  for (let i = 0; i < 400; i++) {
    for (const id of ids) {
      states[id] = (await (await fetch(`${API}/video/jobs/${id}`)).json());
    }
    if (ids.every((id) => states[id].state !== "running")) break;
    await sleep(1000);
  }
  return Object.values(states).map((s) =>
    ({ job_id: s.job_id, state: s.state, elapsed: s.elapsed,
       error: s.error }));
}

async function busy() {
  // Two AV1 jobs started outside the page use the 2 video slots
  const jobs = [await startJobFromNode("av1"), await startJobFromNode("av1")];
  // A synchronous route is refused too while both jobs run
  const form = new FormData();
  form.append("file", new Blob([Buffer.from("x")]), "x.mp4");
  const info = await fetch(API + "/video/info",
    { method: "POST", body: form });
  await openPage();
  await pickFile(CLIP);
  await evaluate(`document.getElementById("start").click()`);
  const run = await watch("busy");
  const shot = await screenshot("busy_error.png");
  const ended = await waitJobs(jobs.map((j) => j.job_id));
  // After they end, the page can start a job again
  await openPage();
  await pickFile(CLIP);
  await evaluate(`document.getElementById("codec-vp8").click()`);
  await evaluate(`document.getElementById("start").click()`);
  await sleep(1500);
  const after = await evaluate(STATE);
  const again = await watch("busy_after");
  return { jobs, info_status: info.status, ...run, shot, ended,
           after_jobs_end: { first_state: after, end: again.end } };
}

function compose(...args) {
  return execFileSync("docker", ["compose", ...args], { cwd: P1 })
    .toString();
}

async function ffmpegDown() {
  compose("stop", "ffmpeg");
  try {
    const pill = await openPage();
    const shot1 = await screenshot("ffmpeg_down_page.png");
    await pickFile(CLIP);
    await evaluate(`document.getElementById("start").click()`);
    const run = await watch("ffmpeg_down");
    const shot2 = await screenshot("ffmpeg_down_error.png");
    return { pill, ...run, shots: [shot1, shot2] };
  } finally {
    compose("start", "ffmpeg");
    for (let i = 0; i < 60; i++) {
      await sleep(500);
      try {
        if ((await fetch(API + "/video/encoders")).ok) break;
      } catch { /* not yet */ }
    }
  }
}

async function restart() {
  // AV1 job in the page; at about 30% the FFmpeg container restarts,
  // which kills FFmpeg in the middle of the job
  await openPage();
  await pickFile(CLIP);
  await evaluate(`document.getElementById("codec-av1").click()`);
  await evaluate(`document.getElementById("start").click()`);
  let restartedAt = null;
  const run = await watch("restart", async (sample) => {
    if (restartedAt === null && parseFloat(sample.ffmpeg) >= 30) {
      restartedAt = sample.t;
      console.log("  restarting the ffmpeg container");
      compose("restart", "ffmpeg");
      await screenshot("restart_stuck.png");
    }
  });
  const shot = await screenshot("restart_error.png");
  return { restarted_at: restartedAt, ...run,
           seconds_to_failed: run.seconds - restartedAt, shot };
}

const SCENARIOS = {
  vp8: () => convert("vp8", true),
  vp9: () => convert("vp9", false),
  h265: () => convert("h265", false),
  av1: () => convert("av1", false),
  h265_no_hevc: () => convert("h265", false, "h265_no_hevc"),
  ladder, too_big: tooBig, busy, restart,
  not_video: () => badFile("not_video", NOT_VIDEO),
  image: () => badFile("image", IMAGE),
  ffmpeg_down: ffmpegDown,
};

async function main() {
  let targets;
  for (let i = 0; i < 50 && !targets; i++) {
    try {
      targets = await (await fetch(`http://127.0.0.1:${PORT}/json/list`))
        .json();
    } catch { await sleep(200); }
  }
  const page = targets.find((target) => target.type === "page");
  socket = new WebSocket(page.webSocketDebuggerUrl);
  await new Promise((done) => socket.addEventListener("open", done));
  socket.addEventListener("message", (event) => {
    const message = JSON.parse(event.data);
    if (pending.has(message.id)) {
      pending.get(message.id)(message);
      pending.delete(message.id);
    }
  });
  await send("Page.enable");
  await send("DOM.enable");
  await send("Network.enable");
  // Upload at 50 Mbit/s, so the upload bar is visible (localhost is
  // too fast); downloads are not limited
  await send("Network.emulateNetworkConditions", {
    offline: false, latency: 0, downloadThroughput: -1,
    uploadThroughput: 50e6 / 8,
  });

  const file = join(HERE, "gui_test.json");
  let results = {};
  try { results = JSON.parse(readFileSync(file)); } catch { /* new */ }
  results.chrome = (await send("Browser.getVersion")).result.product;
  for (const name of chosen) {
    console.log(`== ${name}`);
    try {
      results[name] = await SCENARIOS[name]();
    } catch (error) {
      console.error(error);
      results[name] = { failed: String(error) };
    }
    // Save after every scenario, so a crash keeps what was measured
    writeFileSync(file, JSON.stringify(results, null, 2));
  }
}

main().catch((error) => console.error(error)).finally(() => {
  socket?.close();
  chrome.kill();
});
