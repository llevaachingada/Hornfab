// GUI sweep driver (2026-12-08 GUI freeze lane): every page except Explorer, at 1440 and 390 px,
// light and dark, in a real browser (Microsoft Edge, headless, driven over CDP).
//
// No npm packages: Node >= 22 global WebSocket + fetch against the DevTools endpoint.
// Usage: CDP_PORT=<port> node sweep.mjs <base-url> <out-dir> [run-id]
// Writes <out-dir>/results.json and <out-dir>/shots/<page>_<theme>_<width>.png.
import fs from "node:fs";
import path from "node:path";

const base = process.argv[2];
const outDir = process.argv[3];
const runId = process.argv[4] || "";
const port = Number(process.env.CDP_PORT);

const pages = [
  ["home", "/#/home"],
  ["overview", "/#/overview"],
  ["status", "/#/status"],
  ["runs", "/#/runs"],
  ...(runId ? [["run_detail", `/#/run/${runId}`]] : []),
  ["campaigns", "/#/campaigns"],
  ["elites", "/#/elites"],
  ["compare", "/#/compare"],
  ["analysis", "/#/analysis"],
  ["briefs", "/#/briefs"],
  ["typologies", "/#/typologies"],
  ["typology_sandbox", "/#/typology/conical"],
  ["launch", "/#/launch"],
  ["compose", "/#/compose"],
  ["studies", "/#/bayes/studies"],
  ["method_board", "/#/bayes/board"],
  ["hw_overview", "/#/hw"],
  ["hw_quick", "/#/hw/quick"],
  ["hw_new", "/#/hw/new"],
  ["hw_screens", "/#/hw/screens"],
  ["hw_cases", "/#/hw/cases"],
  ["hw_readiness", "/#/hw/readiness"],
  ["glossary", "/#/glossary"],
];

const views = [
  { width: 1440, height: 900, label: "1440" },
  { width: 390, height: 844, label: "390" },
];
const themes = ["light", "dark"];

const onlyPages = (process.env.PAGES || "").split(",").filter(Boolean);
const onlyThemes = (process.env.THEMES || "").split(",").filter(Boolean);
const onlyViews = (process.env.VIEWS || "").split(",").filter(Boolean);

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

const targets = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json();
const target = targets.find((t) => t.type === "page");
if (!target) {
  console.error("no page target on the CDP endpoint");
  process.exit(2);
}
const ws = new WebSocket(target.webSocketDebuggerUrl);
await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });

let seq = 0;
const pending = new Map();
let hook = null;
ws.onmessage = (ev) => {
  const m = JSON.parse(ev.data);
  if (m.id) {
    const p = pending.get(m.id);
    if (p) {
      pending.delete(m.id);
      if (m.error) p.rej(new Error(JSON.stringify(m.error)));
      else p.res(m.result);
    }
    return;
  }
  if (hook) hook(m);
};
const send = (method, params = {}) => new Promise((res, rej) => {
  const id = ++seq;
  pending.set(id, { res, rej });
  ws.send(JSON.stringify({ id, method, params }));
});

await send("Page.enable");
await send("Runtime.enable");
await send("Log.enable");
await send("Network.enable");

// The app honours both prefers-color-scheme and a pinned localStorage "hl-theme". A fresh profile
// has no pin, so Emulation.setEmulatedMedia alone decides the theme BEFORE any page renders --
// flipping data-theme after load would re-route the SPA mid-fetch and screenshot a loading state.
// (No warm-up navigation here: a second navigate while the module graph is still loading aborts it.)
// Wait for the launcher tab's own first load to mount the app before the loop starts.
for (let i = 0; i < 60; i++) {
  try {
    const r = await send("Runtime.evaluate", {
      returnByValue: true,
      expression: `(() => { const root = document.getElementById("view-root");
        return !!root && !root.querySelector(".skeleton") && (root.innerText || "").trim().length > 30; })()`,
    });
    if (r.result?.value) break;
  } catch (e) { /* document swapping */ }
  await sleep(500);
}

const shots = path.join(outDir, "shots");
fs.mkdirSync(shots, { recursive: true });

const results = [];
for (const theme of themes.filter((t) => !onlyThemes.length || onlyThemes.includes(t))) {
  await send("Emulation.setEmulatedMedia", {
    features: [{ name: "prefers-color-scheme", value: theme }],
  });
  for (const view of views.filter((v) => !onlyViews.length || onlyViews.includes(v.label))) {
    await send("Emulation.setDeviceMetricsOverride", {
      width: view.width, height: view.height, deviceScaleFactor: 1, mobile: view.width < 500,
    });
    for (const [name, route] of pages.filter(([n]) => !onlyPages.length || onlyPages.includes(n))) {
      const consoleErrors = [];
      const failedRequests = [];
      const badStatuses = [];
      let docStatus = null;
      const urls = new Map();
      hook = (m) => {
        if (m.method === "Runtime.consoleAPICalled" && m.params.type === "error") {
          const text = (m.params.args || []).map((a) => a.value ?? a.description ?? a.type).join(" ");
          consoleErrors.push(text.slice(0, 500));
        } else if (m.method === "Runtime.exceptionThrown") {
          const d = m.params.exceptionDetails || {};
          const ex = d.exception || {};
          const desc = ex.description || ex.value || "";
          consoleErrors.push(`uncaught: ${d.text || ""} ${desc} @${d.url || ""}:${d.lineNumber ?? ""}`
            .replace(/\s+/g, " ").slice(0, 500));
        } else if (m.method === "Log.entryAdded" && m.params.entry.level === "error") {
          consoleErrors.push(String(m.params.entry.text || "").slice(0, 500));
        } else if (m.method === "Network.requestWillBeSent") {
          urls.set(m.params.requestId, m.params.request.url);
        } else if (m.method === "Network.loadingFailed") {
          const err = m.params.errorText || "";
          if (err !== "net::ERR_ABORTED") {
            failedRequests.push({ url: urls.get(m.params.requestId) || "", error: err });
          }
        } else if (m.method === "Network.responseReceived") {
          const r = m.params.response;
          if (m.params.type === "Document") docStatus = r.status;
          if (r.status >= 400) badStatuses.push({ url: r.url, status: r.status });
        }
      };
      const url = base + route;
      let nav = null;
      try {
        nav = await send("Page.navigate", { url });
      } catch (e) {
        nav = { error: String(e) };
      }
      // Wait for the SPA to paint real content (a cold /api/configs listing can take ~15 s here,
      // and Launch then fetches /api/typologies too); bounded at 60 s so a genuinely blank page is
      // still recorded as blank, not hidden by the wait. ``.skeleton`` is skel()'s placeholder.
      let ready = false;
      for (let i = 0; i < 120; i++) {
        await sleep(500);
        try {
          const r = await send("Runtime.evaluate", {
            returnByValue: true,
            expression: `(() => {
              const root = document.getElementById("view-root") || document.body;
              const text = (root.innerText || "").trim();
              return { len: text.length,
                       vis: !!root.querySelector("svg, canvas, img, table, form, select"),
                       loading: !!root.querySelector(".skeleton, [aria-busy='true']") };
            })()`,
          });
          const v = r.result?.value || {};
          if ((v.len > 30 || v.vis) && !v.loading) { ready = true; break; }
        } catch (e) { /* page swapping; retry */ }
      }
      await sleep(1200);                     // charts/previews settle after the first paint
      let metrics = {};
      try {
        const r = await send("Runtime.evaluate", {
          returnByValue: true,
          expression: `(() => {
            const de = document.documentElement;
            const root = document.getElementById("view-root") || document.body;
            const text = (root.innerText || "").trim();
            const cs = getComputedStyle(document.body);
            return {
              title: document.title,
              hash: location.hash,
              viewTextLen: text.length,
              viewSample: text.slice(0, 160),
              hasVisual: !!root.querySelector("svg, canvas, img, table, form, select"),
              innerWidth: window.innerWidth,
              scrollWidth: de.scrollWidth,
              scrollHeight: de.scrollHeight,
              bodyBg: cs.backgroundColor,
              theme: de.getAttribute("data-theme") || "",
              prefersDark: matchMedia("(prefers-color-scheme: dark)").matches,
            };
          })()`,
        });
        metrics = r.result?.value ?? {};
      } catch (e) {
        metrics = { error: String(e) };
      }
      const shot = path.join(shots, `${name}_${theme}_${view.label}.png`);
      try {
        const cap = await send("Page.captureScreenshot", { format: "png", fromSurface: true });
        fs.writeFileSync(shot, Buffer.from(cap.data, "base64"));
      } catch (e) {
        console.error(`screenshot failed ${name} ${theme} ${view.label}: ${e}`);
      }
      results.push({
        page: name, route, theme, width: view.width, height: view.height,
        docStatus, ready,
        sideways: (metrics.scrollWidth ?? 0) > (metrics.innerWidth ?? 0) + 1,
        blank: (metrics.viewTextLen ?? 0) < 30 && !metrics.hasVisual,
        consoleErrors, failedRequests, badStatuses,
        metrics,
        navError: nav?.error ?? null,
        screenshot: path.relative(outDir, shot).replace(/\\/g, "/"),
      });
      process.stdout.write(`.${name}:${theme}:${view.label}`);
    }
  }
}
fs.writeFileSync(path.join(outDir, "results.json"), JSON.stringify(results, null, 2));
console.log(`\nwrote ${results.length} rows to ${path.join(outDir, "results.json")}`);
ws.close();
