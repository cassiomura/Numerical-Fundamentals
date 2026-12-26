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
 *   {type: "ready", timing}                       timing: {python, app, bridge, total} in ms (python: with its packages)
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
let reached = -1;                              // the stage last said
// What Pyodide's list has matplotlib bring along and the course never imports: fontTools only cuts faces for PDF and
// PostScript, and pytz is not imported at all (1.6 MB in all). tests/test_web_numbers.py draws every laboratory without them.
const UNUSED = ["fonttools", "pytz"];
// The bytecode Python compiles on a first visit (matplotlib's modules and the course's, about 1.3 s of a desktop's
// start), kept in the browser's Cache Storage for the next visits, under this build and this Pyodide.
const BYTECODE_DIR = "/bytecode";              // sys.pycache_prefix
const KEPT = "numerical-fundamentals-bytecode";
const STORAGE_LIMIT = 1000;                    // ms the start waits for the browser's storage, then goes on without it
const KEEP_AFTER = 500;                        // ms without a request before the bytecode is kept (packing it takes some 30 ms)
let keepTimer = 0, keepAt = "";                // keepAt: where to keep it, "" once kept (or found)

// A download the page's own security policy refuses (a host left out of its connect-src, as in a sandboxed frame) does
// not reject Pyodide's start: loadPyodide waits for ever. The refusal is said at once as the start's failure.
let refused = false;
self.addEventListener("securitypolicyviolation", (event) => {
  if (bridge !== null || refused) return;
  refused = true;
  postMessage({ type: "failed", error: "refused by the page's security policy (" + event.violatedDirective + "): " + event.blockedURI });
});

function progress(stage) {                                           // each stage once, never backwards
  const at = STAGES.findIndex((entry) => entry[0] === stage);
  if (at <= reached) return;
  reached = at;
  const [, fraction, expected] = STAGES[at];
  const next = at + 1 < STAGES.length ? STAGES[at + 1][1] : READY;
  postMessage({ type: "progress", stage, fraction, next, step: at + 1, steps: STAGES.length, expected });
}

// Python and its packages download together; a download that ends says which of them the start still waits for.
function watchDownloads() {
  if (typeof PerformanceObserver !== "function") return null;
  const observer = new PerformanceObserver((list) => {
    for (const { name } of list.getEntries()) {
      if (name.endsWith("/pyodide.asm.wasm")) progress("numpy");
      else if (name.includes("/numpy-")) progress("matplotlib");
    }
  });
  observer.observe({ type: "resource" });
  return observer;
}

async function download(address) {
  const response = await fetch(address);
  if (!response.ok) throw new Error(address.split("?")[0] + ": " + response.status + " " + response.statusText);
  return response;
}

async function packageList() {                                       // Pyodide's own list, without UNUSED
  const list = await (await download(PYODIDE + "pyodide-lock.json")).json();
  const matplotlib = list.packages.matplotlib;
  matplotlib.depends = matplotlib.depends.filter((name) => !UNUSED.includes(name));
  return list;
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
  const watched = watchDownloads();
  const archive = download("app.zip?v=" + encodeURIComponent(build)).then((response) => response.arrayBuffer());
  archive.catch(() => {});                                           // said below, where it is awaited
  importScripts(PYODIDE + "pyodide.js");
  pyodide = await loadPyodide({ indexURL: PYODIDE, packageBaseUrl: PYODIDE, lockFileContents: packageList(),
                                packages: ["numpy", "matplotlib"] });
  if (watched) watched.disconnect();
  lap("python");
  progress("app");
  pyodide.unpackArchive(await archive, "zip", { extractDir: APP_DIR });
  await useBytecode("bytecode?v=" + encodeURIComponent(build) + "&pyodide=" + encodeURIComponent(PYODIDE));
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

// ---------------------------------------------------------------- the bytecode kept between visits
// Only a saving: where Cache Storage is missing, full, refused or silent, Python compiles its modules as on a first visit.
function inTime(work) {                                              // a storage that never answers holds nothing up
  let timer = 0;
  const late = new Promise((_, reject) => { timer = setTimeout(() => reject(new Error("the storage did not answer")), STORAGE_LIMIT); });
  return Promise.race([work, late]).finally(() => clearTimeout(timer));
}

async function keptBytecode(address) {
  const found = await (await caches.open(KEPT)).match(address);
  return found && found.arrayBuffer().catch(() => new ArrayBuffer(0));    // one the browser cannot read is as one cut short
}

async function useBytecode(address) {
  try {
    const kept = await inTime(keptBytecode(address));
    pyodide.runPython("import os, sys\nos.makedirs('" + BYTECODE_DIR + "')\nsys.pycache_prefix = '" + BYTECODE_DIR + "'\n" +
                      "sys.dont_write_bytecode = " + (kept ? "True" : "False"));
    if (kept) unpackBytecode(kept, address);
    else keepAt = address;
  } catch (error) {
    keepAt = "";
  }
}

function unpackBytecode(kept, address) {
  try {
    pyodide.unpackArchive(kept, "zip", { extractDir: BYTECODE_DIR });
  } catch (error) {                                                  // cut short or spoiled: nothing of it stays, and it is kept anew
    pyodide.runPython("import shutil\nshutil.rmtree('" + BYTECODE_DIR + "')\nos.makedirs('" + BYTECODE_DIR + "')\nsys.dont_write_bytecode = False");
    caches.delete(KEPT).catch(() => {});
    keepAt = address;
  }
}

function keepLater() {                                               // once the reader leaves the worker at rest
  clearTimeout(keepTimer);
  if (keepAt) keepTimer = setTimeout(keepBytecode, KEEP_AFTER);
}

async function keepBytecode() {
  const address = keepAt;
  keepAt = "";
  try {
    // Every file is marked valid as it is (PEP 552, unchecked): the sources are unpacked anew at each visit, with other dates.
    const packed = pyodide.runPython(
      "import io, os, sys, zipfile\n" +
      "sys.dont_write_bytecode = True\n" +
      "def pack(root):\n" +
      "    packed = io.BytesIO()\n" +
      "    with zipfile.ZipFile(packed, 'w') as archive:\n" +
      "        for folder, _, names in os.walk(root):\n" +
      "            for path in (os.path.join(folder, name) for name in names):\n" +
      "                with open(path, 'rb') as file:\n" +
      "                    data = file.read()\n" +
      "                archive.writestr(os.path.relpath(path, root), data[:4] + b'\\1' + bytes(11) + data[16:])\n" +
      "    return packed.getvalue()\n" +
      "pack('" + BYTECODE_DIR + "')", { globals: pyodide.toPy({}) });
    const bytes = packed.toJs();
    packed.destroy();
    await caches.delete(KEPT);                                       // another build's
    await (await caches.open(KEPT)).put(address, new Response(bytes));
  } catch (error) {
    console.info("Numerical Fundamentals: the bytecode was not kept", error);
  }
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
      keepLater();
    } catch (error) {
      if (self.caches) await inTime(caches.delete(KEPT)).catch(() => {});    // "Try again" starts from the sources alone
      postMessage({ type: "failed", error: String(error && error.message ? error.message : error) });
    }
  } else if (message.type === "ask" && bridge !== null && Number.isInteger(message.id)) {
    try {
      ask(message.id, message.request);
    } catch (error) {
      postMessage({ type: "reply", id: message.id, text: null, meta: "{}", pixels: null, timing: null,
                    error: String(error && error.stack ? error.stack : error) });
    }
    keepLater();
  }
};
