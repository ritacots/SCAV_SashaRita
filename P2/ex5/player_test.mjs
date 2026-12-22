// Browser test of /player (P2 exercise 5).
//
// Usage (Node 22 or newer, Google Chrome installed, API running):
//   node P2/ex5/player_test.mjs <job_id> [path to chrome.exe]
//
// Starts headless Chrome, opens /player?job=<job_id> and changes the
// network speed with the DevTools protocol (the same throttling as the
// Network tab). Every second it reads what the page shows: quality,
// bandwidth, buffer, video time and the list of quality changes.
// Saves player_test.json and screenshots in this folder.
// Protocol: https://chromedevtools.github.io/devtools-protocol/
import { spawn } from "node:child_process";
import { mkdtempSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";

const HERE = dirname(fileURLToPath(import.meta.url));
const JOB = process.argv[2];
const CHROME = process.argv[3] ??
  "C:/Program Files/Google/Chrome/Application/chrome.exe";
const PORT = 9333;
const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

// Steps of the test: [name, seconds, download kbit/s or null, action]
const STEPS = [
  ["no throttling", 20, null],
  ["1500 kbit/s", 30, 1500],
  ["3500 kbit/s", 30, 3500],
  ["7000 kbit/s", 30, 7000],
  ["no throttling again", 25, null],
  ["click 480p", 12, null, "480p"],
  ["click Auto", 15, null, "Auto"],
];

const chrome = spawn(CHROME, [
  "--headless=new", `--remote-debugging-port=${PORT}`,
  `--user-data-dir=${mkdtempSync(join(tmpdir(), "hls-test-"))}`,
  "--autoplay-policy=no-user-gesture-required",
  "--window-size=1400,900", "about:blank",
]);

let socket, nextId = 1;
const pending = new Map();
function send(method, params = {}) {
  const id = nextId++;
  socket.send(JSON.stringify({ id, method, params }));
  return new Promise((resolve) => pending.set(id, resolve));
}
async function evaluate(expression) {
  const reply = await send("Runtime.evaluate",
    { expression, returnByValue: true });
  return reply.result?.result?.value;
}
async function screenshot(name) {
  const reply = await send("Page.captureScreenshot", { format: "png" });
  writeFileSync(join(HERE, name), Buffer.from(reply.result.data, "base64"));
}

// What the page shows now
const STATE = `(() => {
  const v = document.getElementById("video");
  const text = (id) => document.getElementById(id).textContent;
  return {
    quality: text("quality"), bandwidth: text("bandwidth"),
    buffer: text("buffer"), error: text("error"),
    time: Number(v.currentTime.toFixed(2)), paused: v.paused,
    videoHeight: v.videoHeight,
    active: document.querySelector("#levels .active")?.textContent,
    changes: [...document.querySelectorAll("#changes li")]
      .map((li) => li.textContent).reverse(),
  };
})()`;

async function main() {
  // Wait until Chrome answers, then attach to its page
  let targets;
  for (let i = 0; i < 50 && !targets; i++) {
    try {
      targets = await (await fetch(`http://127.0.0.1:${PORT}/json/list`))
        .json();
    } catch { await sleep(200); }
  }
  const page = targets.find((target) => target.type === "page");
  socket = new WebSocket(page.webSocketDebuggerUrl);
  await new Promise((resolve) => socket.addEventListener("open", resolve));
  socket.addEventListener("message", (event) => {
    const message = JSON.parse(event.data);
    if (pending.has(message.id)) {
      pending.get(message.id)(message);
      pending.delete(message.id);
    }
  });

  await send("Page.enable");
  await send("Network.enable");
  // Like "Disable cache" in DevTools: when the video loops, the
  // segments are downloaded again instead of read from the cache
  await send("Network.setCacheDisabled", { cacheDisabled: true });
  await send("Page.navigate",
    { url: `http://localhost:8000/player?job=${JOB}` });
  await sleep(1500);
  const supported = await evaluate(
    `MediaSource.isTypeSupported('video/mp4; codecs="avc1.640028"')`);

  const samples = [];
  const start = Date.now();
  for (const [name, seconds, kbps, click] of STEPS) {
    await send("Network.emulateNetworkConditions", {
      offline: false, latency: kbps ? 40 : 0,
      downloadThroughput: kbps ? kbps * 1000 / 8 : -1,
      uploadThroughput: kbps ? kbps * 1000 / 8 : -1,
    });
    if (click) {
      // Click the button with this label, like a user would
      await evaluate(`[...document.querySelectorAll("#levels button")]
        .find((b) => b.textContent === "${click}").click()`);
    }
    for (let s = 0; s < seconds; s++) {
      await sleep(1000);
      const state = await evaluate(STATE);
      samples.push({ t: Math.round((Date.now() - start) / 1000),
                     step: name, ...state });
      const changes = state.changes.length;
      console.log(`${samples.at(-1).t}s [${name}] ${state.quality} ` +
        `${state.bandwidth} time=${state.time} h=${state.videoHeight} ` +
        `${state.buffer} active=${state.active} changes=${changes} ` +
        `${state.error}`);
    }
    await screenshot(`player_${name.replace(/\W+/g, "_")}.png`);
  }

  const last = samples.at(-1);
  const result = {
    job_id: JOB, avc1_640028_supported: supported, steps: STEPS,
    // The video loops if its time went back to the start while playing
    loops: samples.filter((s, i) => i > 0 && s.time < samples[i - 1].time)
      .length,
    changes: last.changes, samples,
  };
  writeFileSync(join(HERE, "player_test.json"),
    JSON.stringify(result, null, 2));
  console.log(`supported=${supported} loops=${result.loops}`);
  console.log(last.changes.join("\n"));
}

main().catch((error) => console.error(error)).finally(() => {
  socket?.close();
  chrome.kill();
});
