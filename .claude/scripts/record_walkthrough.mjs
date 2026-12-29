#!/usr/bin/env node
// Records a narrated browser walkthrough: record_walkthrough.mjs <scenes.mjs> <out.mp4>
// Run from a repo that has Playwright installed. Needs macOS `say`, ffmpeg and Google Chrome.
//
// scenes.mjs: export default {
//   setup?: async (page) => {},                 // not recorded: sign in, prepare data
//   teardown?: async (page) => {},              // not recorded: put settings back
//   scenes: [
//     { say: "Narration.", slide: { title: "Title", items: ["HTML allowed"] } },
//     { say: "Narration.", run: async (page) => {} },
//   ],
// }
import { execFileSync } from "node:child_process";
import { mkdtempSync, readdirSync } from "node:fs";
import { createRequire } from "node:module";
import { tmpdir } from "node:os";
import path from "node:path";
import { pathToFileURL } from "node:url";

const [scenesFile, out] = process.argv.slice(2);
if (!scenesFile || !out) {
  console.error("usage: record_walkthrough.mjs <scenes.mjs> <out.mp4>");
  process.exit(2);
}
const { chromium } = createRequire(path.join(process.cwd(), "package.json"))("@playwright/test");
const { setup, teardown, scenes } = (await import(pathToFileURL(path.resolve(scenesFile)))).default;
const dir = mkdtempSync(path.join(tmpdir(), "walkthrough-"));
const size = { width: 1440, height: 900 };

const slideHtml = ({ title, items = [] }) => `<!doctype html><meta charset="utf-8"><style>
body{margin:0;height:100vh;box-sizing:border-box;padding:0 120px;display:grid;align-content:center;background:#1c1a1b;color:#fff;font:28px/1.5 "Helvetica Neue",sans-serif}
h1{font-size:50px;line-height:1.2;margin:0 0 24px}li{margin:14px 0}code{color:#fbbf24}
</style><h1>${title}</h1><ul>${items.map((item) => `<li>${item}</li>`).join("")}</ul>`;

const probeMs = (file) =>
  Number(execFileSync("ffprobe", ["-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", file])) * 1000;

const clips = scenes.map(({ say }, i) => {
  const file = path.join(dir, `${i}.aiff`);
  execFileSync("say", ["-o", file, say]);
  return { file, ms: probeMs(file) };
});

const browser = await chromium.launch({ channel: "chrome", slowMo: 250 });
const starts = [];
let ended;
try {
  const prep = await browser.newContext({ viewport: size });
  const prepPage = await prep.newPage();
  await setup?.(prepPage);
  try {
    const context = await browser.newContext({
      viewport: size,
      storageState: await prep.storageState(),
      recordVideo: { dir, size },
    });
    // Playwright's mouse is invisible in the recording.
    await context.addInitScript(() => {
      const dot = document.createElement("div");
      dot.style.cssText =
        "position:fixed;width:22px;height:22px;margin:-11px;border-radius:50%;background:#f59e0bb3;z-index:2147483647;pointer-events:none";
      addEventListener("mousemove", (e) => {
        if (!dot.isConnected) document.documentElement.append(dot);
        dot.style.left = `${e.clientX}px`;
        dot.style.top = `${e.clientY}px`;
      }, true);
    });
    const page = await context.newPage();
    // Chrome records nothing until the first navigation.
    await page.goto("data:text/html,<body style='background:%231c1a1b'>");
    for (const [i, { run, slide }] of scenes.entries()) {
      const start = Date.now();
      starts.push(start);
      if (slide) await page.setContent(slideHtml(slide));
      await run?.(page);
      await page.waitForTimeout(Math.max(0, clips[i].ms - (Date.now() - start)) + 600);
    }
    ended = Date.now();
    await context.close();
  } finally {
    await teardown?.(prepPage);
  }
} finally {
  await browser.close();
}

const video = path.join(dir, readdirSync(dir).find((f) => f.endsWith(".webm")));
// The recording starts at an unknown moment but ends with the context, so the sound is placed from the end.
const began = ended - probeMs(video);
const delayed = clips.map((_, i) => `[${i + 1}:a]adelay=${Math.max(0, Math.round(starts[i] - began))}:all=1[a${i}]`).join(";");
const mix = `${clips.map((_, i) => `[a${i}]`).join("")}amix=inputs=${clips.length}:normalize=0[a]`;
execFileSync("ffmpeg", [
  "-y", "-v", "error", "-i", video, ...clips.flatMap((c) => ["-i", c.file]),
  "-filter_complex", `${delayed};${mix}`, "-map", "0:v", "-map", "[a]",
  "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-movflags", "+faststart", out,
]);
console.log(out);
