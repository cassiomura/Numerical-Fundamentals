/*
 * Numerical Fundamentals, the web version: a PLACEHOLDER page script, only to check the pipeline end to end (the
 * build, the worker, Pyodide, app.zip, the bridge) before the real shell exists; the next phase replaces this file and
 * style.css. It reads texts.json, says what loads, starts the worker, sends "boot" and shows "ready" with the first
 * title of the first view and the timings the worker measured. Texts only through textContent; no style attribute.
 */
"use strict";
(() => {
  const BUILD = document.body.dataset.build;
  const byId = (id) => document.getElementById(id);
  let texts = {};

  function language() {
    const asked = new URLSearchParams(location.search).get("lang");
    if (asked === "en" || asked === "pt_BR") return asked;
    return (navigator.language || "").toLowerCase().startsWith("pt") ? "pt_BR" : "en";
  }

  function say(key) {
    return texts[key] || "";
  }

  function fail(message) {
    const error = byId("loading-error");
    error.textContent = say("web.loading_failed") + (message ? " (" + message + ")" : "");
    error.hidden = false;
    const retry = byId("loading-retry");
    retry.textContent = say("web.retry");
    retry.hidden = false;
    retry.addEventListener("click", () => location.reload(), { once: true });
  }

  function firstTitle(view) {
    // The cover's title (bridge.Bridge.view: view.cover.title), else the first "title" found breadth first.
    if (view.cover && typeof view.cover.title === "string") return view.cover.title;
    const queue = [view];
    while (queue.length) {
      const item = queue.shift();
      if (!item || typeof item !== "object") continue;
      if (typeof item.title === "string" && item.title) return item.title;
      queue.push(...Object.values(item));
    }
    return "";
  }

  function show(view, started, replied) {
    byId("loading").hidden = true;
    const screen = byId("screen");
    const title = document.createElement("h1");
    title.className = "placeholder-title";
    title.textContent = firstTitle(view);
    const status = document.createElement("p");
    status.className = "placeholder-status";
    status.id = "placeholder-status";
    status.textContent = "ready";
    const timing = document.createElement("pre");
    timing.className = "placeholder-timing";
    timing.textContent = JSON.stringify({ start: started, boot: replied }, null, 1);
    screen.replaceChildren(title, status, timing);
    byId("app").hidden = false;
  }

  async function run() {
    const chosen = language();
    document.documentElement.lang = chosen === "pt_BR" ? "pt-BR" : "en";
    try {
      const response = await fetch("texts.json?v=" + encodeURIComponent(BUILD));
      texts = (await response.json())[chosen] || {};
    } catch (error) {
      texts = {};
    }
    byId("loading-title").textContent = say("web.loading");
    if (typeof WebAssembly !== "object" || typeof Worker !== "function") {
      byId("loading-stage").textContent = say("web.unsupported");
      return;
    }
    const worker = new Worker("worker.js?v=" + encodeURIComponent(BUILD));
    let started = null;
    worker.onmessage = (event) => {
      const message = event.data;
      if (message.type === "progress") {
        byId("loading-fill").style.transform = "scaleX(" + message.fraction + ")";
        byId("loading-percent").textContent = Math.round(100 * message.fraction) + " %";
        byId("loading-stage").textContent = say(message.stage === "python" ? "web.loading_python" : "web.loading");
      } else if (message.type === "ready") {
        started = message.timing;
        console.info("worker ready", message.timing);
        const ratio = Math.min(window.devicePixelRatio || 1, 2);
        worker.postMessage({ type: "ask", id: 1, request: { op: "boot", language: chosen,
          size: { width: window.innerWidth, height: window.innerHeight, ratio } } });
      } else if (message.type === "failed") {
        fail(message.error);
      } else if (message.type === "reply") {
        console.info("reply", message.id, message.timing);
        if (message.text === null) {
          fail(message.error);
          return;
        }
        const view = JSON.parse(message.text);
        if (view.error) console.error(view.error);
        show(view, started, message.timing);
      }
    };
    worker.onerror = (event) => fail(event.message);
    worker.postMessage({ type: "start", build: BUILD });
  }

  run();
})();
