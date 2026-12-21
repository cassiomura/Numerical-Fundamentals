/*
 * Numerical Fundamentals, the web version: the Web Worker that runs the laboratory in Python.
 *
 * Pyodide (CPython compiled to WebAssembly) from jsDelivr, at the exact version web/build.py stamps here, with NumPy
 * and matplotlib; then app.zip, the application's own package without the window (the cores, explorers/, the Qt-free
 * part of gui/, the catalogs, fundamentals_ui's theme) and web/bridge.py, unpacked into Pyodide's file system. The
 * figures are drawn by matplotlib's Agg canvas with its own faces, as on the desktop: no face is registered here.
 * Every number and every picture comes from that Python code, the desktop's: the page (app.js) only shows them. The
 * worker keeps the page from freezing while Python computes.
 *
 * Messages from the page:
 *   {type: "start", build}            once: load Pyodide, the packages, app.zip?v=<build>, then bridge.Bridge()
 *   {type: "ask", id, request}        a request of bridge.Bridge.handle: an object (sent as JSON text) or JSON text;
 *                                     id an integer the reply carries back
 * Messages to the page:
 *   {type: "progress", stage, fraction, next, step, steps, expected}
 *       a stage begins: stage "python" | "numpy" | "matplotlib" | "app" | "bridge" (STAGES), fraction the share of the
 *       start it begins at and next the share the next stage begins at (0..1), step its number (1..steps), expected
 *       how long it usually takes on a first visit, in ms (the page creeps toward next meanwhile, never reaching it)
 *   {type: "ready", timing}                       timing: {python, numpy, matplotlib, app, bridge, total} in ms
 *   {type: "failed", error}                       the start failed (a download, the import of the bridge): its text
 *   {type: "reply", id, text, meta, pixels, timing}
 *       text: the view as JSON text; meta: the figure's geometry as JSON text ("{}" when there is none); pixels: the
 *       figure's RGBA pixels as a transferred ArrayBuffer, or null when the picture on the page is still the right
 *       one; timing: {handle, copy, total} in ms (performance.now() around Bridge.handle, around the copy of the
 *       pixels out of WebAssembly's memory, and the whole request); on an error nothing handled, text is null and
 *       error holds its text with the stack.
 */
"use strict";
const PYODIDE = "{{PYODIDE}}";
const APP_DIR = "/app";                        // in Pyodide's in-memory file system
let pyodide = null;
let bridge = null;
// The stages of the start in order: [name, the share of the start it begins at, its usual length on a first visit in
// ms (Python's download is the largest)]; the page is ready at READY.
const STAGES = [["python", 0.03, 6000], ["numpy", 0.4, 2500], ["matplotlib", 0.55, 5000], ["app", 0.85, 800], ["bridge", 0.93, 1500]];
const READY = 0.97;

// A download the page's own security policy refuses (a host left out of its connect-src, as in a sandboxed frame) does
// not reject Pyodide's start: loadPyodide waits for ever. The refusal is said at once as the start's failure.
let refused = false;
self.addEventListener("securitypolicyviolation", (event) => {
  if (bridge !== null || refused) return;
  refused = true;
  postMessage({ type: "failed", error: "refused by the page's security policy (" + event.violatedDirective + "): " + event.blockedURI });
});

function progress(stage) {
  const at = STAGES.findIndex((entry) => entry[0] === stage);
  const [, fraction, expected] = STAGES[at];
  const next = at + 1 < STAGES.length ? STAGES[at + 1][1] : READY;
  postMessage({ type: "progress", stage, fraction, next, step: at + 1, steps: STAGES.length, expected });
}

async function start(build) {
  const timing = {};
  const begun = performance.now();
  let mark = begun;
  const lap = (name) => {
    const now = performance.now();
    timing[name] = Math.round(now - mark);
    mark = now;
  };
  progress("python");
  importScripts(PYODIDE + "pyodide.js");
  pyodide = await loadPyodide({ indexURL: PYODIDE });
  lap("python");
  progress("numpy");
  await pyodide.loadPackage("numpy");
  lap("numpy");
  progress("matplotlib");
  await pyodide.loadPackage("matplotlib");
  lap("matplotlib");
  progress("app");
  const response = await fetch("app.zip?v=" + encodeURIComponent(build));
  if (!response.ok) {
    throw new Error("app.zip: " + response.status + " " + response.statusText);
  }
  pyodide.unpackArchive(await response.arrayBuffer(), "zip", { extractDir: APP_DIR });
  lap("app");
  progress("bridge");
  pyodide.runPython(
    "import sys\n" +
    "sys.path.insert(0, '" + APP_DIR + "')\n" +
    "import matplotlib\n" +
    "matplotlib.use('Agg')\n"
  );
  bridge = pyodide.pyimport("bridge").Bridge();
  lap("bridge");
  timing.total = Math.round(performance.now() - begun);
  return timing;
}

function copied(array) {
  // An RGBA picture of the bridge (a NumPy array) copied out of WebAssembly's memory into an ArrayBuffer.
  const view = array.getBuffer("u8clamped");
  try {
    return new Uint8ClampedArray(view.data).buffer;
  } finally {
    view.release();
    array.destroy();
  }
}

function ask(id, request) {
  const begun = performance.now();
  const result = bridge.handle(typeof request === "string" ? request : JSON.stringify(request));
  const handled = performance.now();
  let text, meta, pixels = null;
  const transfer = [];
  try {
    text = result.get(0);                                            // (view, pixels, meta, []): web/README.md, "The call"
    const array = result.get(1);
    meta = result.get(2);
    if (array !== undefined && array !== null) {
      pixels = copied(array);
      transfer.push(pixels);
    }
  } finally {
    result.destroy();
  }
  const done = performance.now();
  const timing = { handle: Math.round(handled - begun), copy: Math.round(done - handled), total: Math.round(done - begun) };
  postMessage({ type: "reply", id, text, meta: meta || "{}", pixels, timing }, transfer);
}

onmessage = async (event) => {
  const message = event.data;                                       // only the page that made this worker can post here
  if (!message || typeof message !== "object") return;
  if (message.type === "start") {
    if (pyodide !== null) return;                                   // started once
    pyodide = false;
    try {
      const timing = await start(String(message.build || ""));
      postMessage({ type: "ready", timing });
    } catch (error) {
      postMessage({ type: "failed", error: String(error && error.message ? error.message : error) });
    }
  } else if (message.type === "ask" && bridge !== null && Number.isInteger(message.id)) {
    try {
      ask(message.id, message.request);
    } catch (error) {
      postMessage({ type: "reply", id: message.id, text: null, meta: "{}", pixels: null, timing: null,
                    error: String(error && error.stack ? error.stack : error) });
    }
  }
};
