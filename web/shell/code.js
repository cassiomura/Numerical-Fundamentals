/*
 * Numerical Fundamentals, the web version: the CODE PANEL (window.NF.code), the page's side of gui/widgets.CodePanel:
 * "View code" opens one real function of the method on screen beside the laboratory, which keeps its state.
 *
 *   NF.code.render(host, code, where)
 *       host   the panel's element (an <aside> lab.js places: beside the page, under it, or a phone's sheet)
 *       code   the view's code panel (web/README.md, "The code panel"): {open: false} or null hides it and forgets
 *              the host (lab.js closes a panel so before it drops its tree)
 *       where  {mode: "beside" | "below" | "sheet", behind: the page under a sheet (made inert)}
 *
 * What it shows, as the desktop's panel: the book icon, the chip "Python", the reading's title and the close button
 * (code {open: false}); the functions box when the reading has two or more (code {function: index}); the note (HTML);
 * the SOURCE, coloured with the build's code.json (fetched once, code.json?v=<build>): its entry code.key, used only
 * when its source is exactly code.source, else the plain source uncoloured (never a wrong colouring); then the
 * described parts, the locations and the reference to the book (HTML). The source is drawn line by line: hovering,
 * focusing or clicking a part marks its lines full width (the desktop's line colour, --code-line) and scrolls the first
 * into view inside the source box only (the panel itself never jumps under the pointer).
 *
 * The incremental update: the panel is built again only when what it shows changed (the reading, the function, the
 * texts, the place, code.json arriving), so the part marked and the scroll survive the answers to pointer moves.
 * A phone's sheet covers the page: a modal dialog named by its title (pushed on NF.layers: Esc closes it through the
 * bridge), with the page under it AND the bar inert (the focus cannot leave it), takes the focus on its close button and
 * gives it back to what opened it.
 */
"use strict";
(() => {
  const NF = window.NF;
  const el = (...args) => NF.el(...args);
  const { html, tip } = NF.lab;                                     // lab.js's setters (lab.js is loaded before this file)
  const BUILD = document.body.dataset.build || "";
  const panels = new Map();                                         // host -> what it shows
  const bar = document.getElementById("bar");
  const hosts = new WeakMap();                                      // host -> the id of its title (a sheet's name)
  let data = null, loading = null, titles = 0;

  function titleId(host) {
    if (!hosts.has(host)) hosts.set(host, "code-title-" + (++titles));
    return hosts.get(host);
  }

  function load() {
    if (loading) return;
    loading = fetch("code.json?v=" + encodeURIComponent(BUILD))
      .then((response) => (response.ok ? response.json() : null))
      .catch(() => null)
      .then((found) => {
        data = found && found.functions ? found : { functions: {} };
        for (const [host, panel] of panels) if (panel.code) render(host, panel.code, panel.where);
      });
  }

  function render(host, code, where) {
    if (!host) return;
    if (!code || !code.open) {
      const panel = panels.get(host);
      if (panel) release(panel);
      panels.delete(host);
      if (!host.hidden) {
        host.hidden = true;
        host.replaceChildren();
      }
      return;
    }
    const panel = panels.get(host) || { signature: "", code: null, where: null, layer: null, opener: null, lines: [] };
    panels.set(host, panel);
    panel.host = host;
    load();
    panel.code = code;
    panel.where = where;
    host.hidden = false;
    host.dataset.mode = where.mode;
    const signature = JSON.stringify([code.reading, code.key, code.current, code.title, code.note, code.source, code.parts,
                                      code.locations, code.reference, code.functions, code.close, where.mode, !!data]);
    if (signature !== panel.signature) {
      const marked = panel.signature ? panel.marked : -1;
      const same = panel.key === code.key;
      const focused = host.contains(document.activeElement) ? document.activeElement.className : "";
      panel.signature = signature;
      panel.key = code.key;
      build(host, panel, code);
      if (same && marked >= 0) mark(panel, marked, false);
      if (focused) {                                               // drawn again under the keyboard: the focus stays inside
        const again = host.querySelector("." + focused.split(" ")[0]) || host.querySelector(".code-close");
        if (again) again.focus({ preventScroll: true });
      }
    }
    if (where.mode === "sheet") hold(host, panel, where);
    else release(panel);
  }

  // ---------------------------------------------------------------- a phone's sheet
  function hold(host, panel, where) {
    if (panel.layer) {
      if (!NF.layers.includes(panel.layer)) NF.layers.push(panel.layer);
      return;
    }
    panel.opener = document.activeElement;
    panel.behind = where.behind || null;
    if (panel.behind) panel.behind.inert = true;
    if (bar) bar.inert = true;
    host.setAttribute("role", "dialog");
    host.setAttribute("aria-modal", "true");
    host.setAttribute("aria-labelledby", titleId(host));
    document.body.classList.add("lab-sheet-open");
    panel.layer = { close: () => NF.ask({ op: "code", open: false }) };
    NF.layers.push(panel.layer);
    const close = host.querySelector(".code-close");
    if (close) close.focus({ preventScroll: true });
  }

  function release(panel) {
    if (!panel.layer) return;
    const at = NF.layers.indexOf(panel.layer);
    if (at >= 0) NF.layers.splice(at, 1);
    panel.layer = null;
    if (panel.behind) panel.behind.inert = false;
    panel.behind = null;
    if (panel.host) {
      for (const name of ["role", "aria-modal", "aria-labelledby"]) panel.host.removeAttribute(name);
    }
    if (![...panels.values()].some((other) => other.layer)) {
      document.body.classList.remove("lab-sheet-open");
      if (bar) bar.inert = false;
    }
    const back = panel.opener;
    panel.opener = null;
    if (back && back.isConnected && !back.hidden) back.focus({ preventScroll: true });
  }

  // ---------------------------------------------------------------- the panel's body
  function build(host, panel, code) {
    const close = el("button", { class: "code-close", type: "button", "aria-label": code.close,
                                 on: { click: () => NF.ask({ op: "code", open: false }) } }, "✕");
    tip(close, code.close);
    const head = el("div", { class: "code-head" }, el("span", { class: "code-book" }, NF.icon("book")),
                    el("span", { class: "code-chip" }, code.chip), el("h2", { class: "code-title", id: titleId(host) }, code.title),
                    close);
    const body = el("div", { class: "code-body" });
    if (code.functions && code.functions.length > 1) {
      const select = el("select", { class: "code-functions", "aria-label": code.functions_label,
                                    on: { change: (event) => NF.ask({ op: "code", function: Number(event.target.value) }) } },
                        code.functions.map((each, index) => el("option", { value: String(index), selected: index === code.current },
                                                               each.name)));
      select.value = String(code.current);
      tip(select, code.functions_tip);
      body.append(el("span", { class: "code-select" }, select));
    }
    if (code.note) {
      const note = el("div", { class: "code-note" });
      html(note, code.note);
      body.append(note);
    }
    const source = el("pre", { class: "code-source", tabindex: "0", role: "region", "aria-label": code.name });
    const lines = el("code", { class: "code-lines" });
    panel.lines = sourceLines(code).map((runs) => {
      const line = el("span", { class: "code-line" });
      for (const [text, kind] of runs) line.append(kind ? el("span", { class: "tok-" + kind }, text) : text);
      lines.append(line);
      return line;
    });
    source.append(lines);
    panel.source = source;
    body.append(source);
    panel.parts = [];
    panel.marked = -1;
    if (code.parts && code.parts.length) {
      body.append(el("h3", { class: "code-parts-heading" }, code.parts_heading));
      code.parts.forEach((part, index) => {
        const row = el("div", { class: "code-part", tabindex: "0", role: "button", "aria-pressed": "false" });
        html(row, part.html);
        const choose = () => mark(panel, index, true);
        row.addEventListener("pointerenter", (event) => { if (event.pointerType === "mouse") choose(); });
        row.addEventListener("focus", choose);
        row.addEventListener("click", choose);
        row.addEventListener("keydown", (event) => {
          if (event.key === "Enter" || event.key === " ") {
            event.preventDefault();
            choose();
          }
        });
        panel.parts.push({ row, lines: part.lines || [] });
        body.append(row);
      });
    }
    for (const place of code.locations || []) body.append(el("p", { class: "code-location" }, place));
    if (code.reference) {
      const reference = el("div", { class: "code-reference" });
      html(reference, code.reference);
      body.append(reference);
    }
    host.setAttribute("aria-label", code.chip + " · " + code.title);
    host.replaceChildren(el("div", { class: "code-inner" }, head, body));
  }

  // The source's lines as runs [text, kind]: code.json's tokens when its entry is this very source, else plain.
  function sourceLines(code) {
    const source = String(code.source || "");
    const entry = data && data.functions ? data.functions[code.key] : null;
    if (entry && entry.source === source && Array.isArray(entry.lines)) {
      return entry.lines.map((runs) => (Array.isArray(runs) ? runs.map(([text, kind]) => [text, kind || "default"]) : []));
    }
    return source.split("\n").map((line) => (line ? [[line, ""]] : []));
  }

  function mark(panel, index, scroll) {
    const part = panel.parts[index];
    if (!part) return;
    panel.marked = index;
    panel.parts.forEach((each, i) => {
      each.row.classList.toggle("current", i === index);
      each.row.setAttribute("aria-pressed", String(i === index));
    });
    const marked = new Set(part.lines);
    panel.lines.forEach((line, i) => line.classList.toggle("marked", marked.has(i)));
    if (!scroll || !part.lines.length) return;
    const first = panel.lines[Math.min(...part.lines)];
    const source = panel.source;
    if (!first || !source || source.scrollHeight <= source.clientHeight + 1) return;
    const top = first.offsetTop, bottom = top + first.offsetHeight;
    if (top < source.scrollTop) source.scrollTop = top - 8;
    else if (bottom > source.scrollTop + source.clientHeight) source.scrollTop = bottom - source.clientHeight + 8;
  }

  NF.code = { render };
})();
