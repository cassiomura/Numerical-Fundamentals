/*
 * Numerical Fundamentals, the web version: the cover (NF.screens.cover), as the window's (gui/cover.py): the title's
 * column at the left (the purpose in the accent, the title, the lead), the journey at the right, six cards down a
 * thread through six numbered nodes, each card with its chapter's method at work in one picture (painted here on a
 * canvas from the marks the bridge computed, by gui/cover.paint_picture's rules: view.geometry.picture), its title and
 * the sentence of its role; and the discreet "i" button at the top right that opens the sheet of the author and the
 * literature, sliding from the right edge.
 *
 * Placed by the window's numbers (view.geometry.cover, CoverView.arrange): the title beside the journey from a width
 * of `wide` px, above it in a narrower window; the six cards share the first screen's height up to `row_most` each, or
 * keep `row_narrow` when the page scrolls; every card's title stands at the same height (the tallest card's texts
 * centred). On a phone (body[data-layout="phone"]) only what leads into a chapter: the title on one line beside the
 * "i" (no purpose, no lead, no thread), then six compact rows, each its picture at the left, painted for the box
 * style.css gives it, and its title and role at the right. A card is a button: a click, Enter or Space, or its digit (1 to 6) open
 * the chapter; the arrow keys go from card to card, starting from the chapter last open (cover.last). Under the hand
 * or the keyboard's focus a card is lit (its ground, its node, its picture, the way in "→"), lifted under the pointer
 * and sunk while pressed, as the window's springs do; the cards arrive one after another the first time the cover is
 * seen; nothing moves when the reader asked for reduced motion. Esc, the close button or a press outside put the sheet
 * away (NF.layers), the focus back on the "i" button.
 */
"use strict";
(() => {
  const NF = window.NF;
  if (!NF) return;
  const { el } = NF;
  const root = document.getElementById("cover");
  const LIT_MS = 350;                                // gui/cover.ChapterTile: the hover spring's response (Pressable(0.35, ...))
  let parts = null;                                  // the cover's nodes, built once
  let tiles = [];                                    // [{card, item, button, box, canvas, lit, shown, pressed, frame}]
  let shown = false;                                 // on screen now
  let entered = false;                               // seen once: the cards arrive only the first time
  let lastIndex = 0;                                 // the card the arrow keys start from
  let colours = null;                                // the theme's colours the canvas needs, read once from theme.css
  let arrangeFrame = 0;

  // ---------------------------------------------------------------- building
  function build() {
    const purpose = el("p", { class: "cover-purpose" });
    const title = el("h1", { class: "cover-title" });
    const lead = el("p", { class: "cover-lead" });
    const lede = el("div", { class: "lede" }, purpose, title, lead);
    const journey = el("ol", { class: "journey" });
    const aboutButton = el("button", { class: "about-button", type: "button", "aria-haspopup": "dialog", "aria-expanded": "false",
                                       on: { click: () => (aboutOpen() ? dismiss(true) : present()) } }, "i");
    const body = el("div", { class: "cover-body" }, aboutButton, el("div", { class: "cover-column" }, lede, journey));
    const scroll = el("div", { class: "cover-scroll" }, body);
    const about = buildAbout();
    root.replaceChildren(scroll, about.layer);
    parts = { purpose, title, lead, lede, journey, aboutButton, body, scroll, about };
    if (window.ResizeObserver) {
      const observer = new ResizeObserver(() => schedule());
      observer.observe(root);
      observer.observe(body);
    }
    if (document.fonts) {
      if (document.fonts.ready) document.fonts.ready.then(() => schedule());
      document.fonts.addEventListener("loadingdone", () => schedule());
    }
    NF.onLayout(() => schedule());
  }

  function buildTiles(cards) {
    for (const tile of tiles) cancelAnimationFrame(tile.frame);
    tiles = cards.map((card, index) => {
      const canvas = el("canvas", { class: "picture", "aria-hidden": "true" });
      const box = el("span", { class: "picture-box" }, canvas);
      const titleNode = el("span", { class: "card-title" });
      const role = el("span", { class: "card-role", id: "card-role-" + card.chapter });
      const number = el("span", { class: "node", "aria-hidden": "true" });
      const button = el("button", { class: "tile", type: "button", dataset: { chapter: String(card.chapter) },
                                    "aria-describedby": role.id },
                        el("span", { class: "thread", "aria-hidden": "true" }), number,
                        el("span", { class: "card" }, box, el("span", { class: "card-texts" }, titleNode, role),
                           el("span", { class: "arrow", "aria-hidden": "true" }, "→")));
      const item = el("li", { class: "station" + (index === 0 ? " first" : "") + (index === cards.length - 1 ? " last" : "") }, button);
      const tile = { card, item, button, box, canvas, number, titleNode, role, lit: 0, target: 0, hovered: false, ring: false,
                     pressed: false, frame: 0 };
      wireTile(tile, index);
      return tile;
    });
    parts.journey.replaceChildren(...tiles.map((tile) => tile.item));
  }

  function wireTile(tile, index) {
    const { button } = tile;
    button.addEventListener("click", () => NF.ask({ op: "open", chapter: tile.card.chapter, size: null }));
    button.addEventListener("pointerenter", (event) => { if (event.pointerType === "mouse") { tile.hovered = true; light(tile); } });
    button.addEventListener("pointerleave", () => { tile.hovered = false; press(tile, false); light(tile); });
    button.addEventListener("pointerdown", (event) => { if (event.button === 0) press(tile, true); });
    button.addEventListener("pointerup", () => press(tile, false));
    button.addEventListener("pointercancel", () => press(tile, false));
    button.addEventListener("focus", () => {
      lastIndex = index;
      tile.ring = button.matches(":focus-visible");
      light(tile);
    });
    button.addEventListener("blur", () => { tile.ring = false; light(tile); });
  }

  // ---------------------------------------------------------------- words
  function fill(cover) {
    parts.purpose.textContent = cover.purpose;
    parts.title.textContent = cover.title;
    parts.lead.textContent = cover.lead;
    const chapters = cover.cards.map((card) => card.chapter).join(",");
    if (tiles.map((tile) => tile.card.chapter).join(",") !== chapters) buildTiles(cover.cards);
    cover.cards.forEach((card, index) => {
      const tile = tiles[index];
      tile.card = card;
      tile.number.textContent = card.number;
      tile.titleNode.textContent = card.title;
      tile.role.textContent = card.role;
      tile.role.hidden = !card.role;
      tile.button.setAttribute("aria-label", card.name);
    });
    const about = cover.about;
    parts.aboutButton.setAttribute("aria-label", about.about);
    NF.tip(parts.aboutButton, about.about_tip);
    fillAbout(about);
  }

  // ---------------------------------------------------------------- the place of everything (CoverView.arrange)
  function schedule() {
    cancelAnimationFrame(arrangeFrame);
    arrangeFrame = requestAnimationFrame(arrange);
  }

  function arrange() {
    if (!shown || !parts || root.hidden) return;
    const g = NF.geometry.cover;
    const style = root.style;
    if (NF.phone() || !g) {
      root.classList.remove("wide", "narrow", "no-picture");      // a phone's row: its picture box is style.css's (88 x 64)
      for (const name of ["--lede", "--path", "--column-most", "--row", "--picture", "--text-width", "--text-top"]) {
        style.removeProperty(name);
      }
      paintAll();
      return;
    }
    for (const [name, value] of [["--rail", g.rail], ["--node", g.node], ["--edge", g.edge], ["--pad-x", g.pad_x], ["--pad-y", g.pad_y],
                                 ["--radius", g.radius], ["--arrow", g.arrow], ["--stage-gap", g.stage_gap], ["--button", g.button],
                                 ["--panel-width", g.panel_width], ["--rise", g.rise]]) {
      style.setProperty(name, value + "px");
    }
    const body = getComputedStyle(parts.body);
    const marginX = parseFloat(body.paddingLeft) + parseFloat(body.paddingRight);
    const marginY = parseFloat(body.paddingTop) + parseFloat(body.paddingBottom);
    const available = parts.scroll.clientWidth - marginX;
    const wide = available >= g.wide;
    root.classList.toggle("wide", wide);
    root.classList.toggle("narrow", !wide);
    const most = wide ? g.column : g.path_width;
    const width = Math.min(available, most);
    let path = width;
    if (wide) {
      const lede = Math.min(Math.max(g.lede_share * width, g.lede_least), g.lede_most);
      style.setProperty("--lede", Math.round(lede) + "px");
      path = Math.min(width - lede - g.stage_gap, g.path_width);
    } else {
      style.removeProperty("--lede");
    }
    path = Math.min(path, g.path_width);
    style.setProperty("--column-most", most + "px");
    style.setProperty("--path", Math.round(path) + "px");
    const card = path - g.rail - g.edge;
    const picture = pictureWidth(card, g);
    const text = card - 2 * g.pad_x - g.arrow - (picture ? picture + g.pad_x : 0);
    style.setProperty("--picture", picture + "px");
    style.setProperty("--text-width", Math.max(Math.floor(text), 40) + "px");
    root.classList.toggle("no-picture", !picture);
    // the texts laid out at that width: the tallest title and the tallest sentence place every card's title alike
    let titleMost = 0, roleMost = 0;
    for (const tile of tiles) {
      titleMost = Math.max(titleMost, tile.titleNode.getBoundingClientRect().height);
      if (!tile.role.hidden) roleMost = Math.max(roleMost, tile.role.getBoundingClientRect().height);
    }
    const block = titleMost + (roleMost ? 4 + roleMost : 0);
    const least = 2 * g.edge + 2 * g.pad_y + block;
    let row;
    if (wide) {
      const room = parts.scroll.clientHeight - marginY;
      row = Math.min(Math.max(room / Math.max(tiles.length, 1), least), g.row_most);
    } else {
      row = Math.max(least, g.row_narrow);
    }
    row = Math.floor(row);
    style.setProperty("--row", row + "px");
    style.setProperty("--text-top", ((row - 2 * g.edge - block) / 2).toFixed(2) + "px");
    paintAll();
  }

  function pictureWidth(card, g) {                                   // ChapterTile.picture_width
    return card < g.picture_least_card ? 0 : Math.round(Math.min(g.picture_share * card, g.picture_most));
  }

  // ---------------------------------------------------------------- the pictures (gui/cover.paint_picture)
  function themeColours() {
    const read = getComputedStyle(document.documentElement);
    const take = (name) => read.getPropertyValue(name).trim();
    return { card: take("--palette-card"), hover: take("--palette-hover"), pressed: take("--palette-pressed") };
  }

  function rgb(hex) {                                               // "#RRGGBB" (or channels already) -> [r, g, b]
    if (Array.isArray(hex)) return hex;
    const value = String(hex).trim().replace("#", "");
    return [0, 2, 4].map((at) => parseInt(value.slice(at, at + 2), 16) || 0);
  }

  function mix(first, second, share) {                              // fundamentals_ui/controls.mix: channel by channel
    const t = Math.min(Math.max(share, 0), 1);
    const a = rgb(first), b = rgb(second);
    return a.map((channel, index) => Math.round(channel + (b[index] - channel) * t));
  }

  function css(channels, alpha) {
    return alpha === undefined ? `rgb(${channels.join(", ")})` : `rgba(${channels.join(", ")}, ${alpha})`;
  }

  function paintAll() {
    for (const tile of tiles) paint(tile);
  }

  function paint(tile) {
    const { box, canvas } = tile;
    const width = box.clientWidth, height = box.clientHeight;
    const grown = 6;                                                 // the clip: the box grown by 6 px
    if (!width || !height) {
      canvas.width = canvas.height = 0;
      return;
    }
    const ratio = window.devicePixelRatio || 1;
    const pixelWidth = Math.round((width + 2 * grown) * ratio), pixelHeight = Math.round((height + 2 * grown) * ratio);
    if (canvas.width !== pixelWidth) canvas.width = pixelWidth;
    if (canvas.height !== pixelHeight) canvas.height = pixelHeight;
    const context = canvas.getContext("2d");
    context.setTransform(1, 0, 0, 1, 0, 0);
    context.clearRect(0, 0, pixelWidth, pixelHeight);
    context.setTransform(pixelWidth / (width + 2 * grown), 0, 0, pixelHeight / (height + 2 * grown), grown * ratio, grown * ratio);
    const picture = tile.card.picture, g = NF.geometry.picture;
    if (!picture || !g) return;
    if (!colours) colours = themeColours();
    const lit = tile.lit;
    let ground = mix(colours.card, colours.hover, 0.75 * lit);
    if (tile.pressed) ground = mix(ground, colours.pressed, 0.5);
    const [x0, x1, y0, y1] = picture.window;
    const place = ([x, y]) => [(x - x0) / (x1 - x0) * width, height - (y - y0) / (y1 - y0) * height];
    const bold = Math.min(Math.max(height / g.stroke, 1), g.bold_most);
    for (const mark of picture.marks) {
      const points = mark.points.map(place);
      if (!points.length) continue;
      const colour = rgb(mark.color);
      if (mark.kind === "area") {
        context.beginPath();
        points.forEach(([x, y], index) => (index ? context.lineTo(x, y) : context.moveTo(x, y)));
        context.closePath();
        context.fillStyle = css(colour, g.area_alpha + g.area_alpha_lit * lit);
        context.fill("evenodd");
      } else if (mark.kind === "line") {
        const line = mark.width * bold;
        context.lineWidth = line;
        context.strokeStyle = css(colour);
        context.lineJoin = "round";
        context.lineCap = mark.dashed ? "butt" : "round";
        context.setLineDash(mark.dashed ? g.dash.map((dash) => dash * line) : []);
        context.beginPath();
        points.forEach(([x, y], index) => (index ? context.lineTo(x, y) : context.moveTo(x, y)));
        context.stroke();
        context.setLineDash([]);
      } else {
        context.lineWidth = g.dot_pen * bold;
        context.strokeStyle = css(mark.hollow ? colour : ground);
        context.fillStyle = css(mark.hollow ? ground : colour);
        for (const [x, y] of points) {
          context.beginPath();
          context.arc(x, y, g.dot_radius * bold, 0, 2 * Math.PI);
          context.fill();
          context.stroke();
        }
      }
    }
  }

  // ---------------------------------------------------------------- lit, pressed (the window's springs, eased)
  function light(tile) {
    const target = tile.hovered || tile.ring ? 1 : 0;
    tile.button.classList.toggle("lit", !!target);
    tile.button.classList.toggle("hovered", tile.hovered);
    tile.button.classList.toggle("ring", tile.ring);
    if (target === tile.target) return;
    tile.target = target;
    cancelAnimationFrame(tile.frame);
    tile.frame = 0;
    if (NF.reducedMotion() || !shown) {
      tile.lit = target;
      paint(tile);
      return;
    }
    const from = tile.lit, begun = performance.now();
    const step = (now) => {
      const t = Math.min((now - begun) / LIT_MS, 1);
      tile.lit = from + (target - from) * (1 - Math.pow(1 - t, 3));
      paint(tile);
      tile.frame = t < 1 ? requestAnimationFrame(step) : 0;
    };
    tile.frame = requestAnimationFrame(step);
  }

  function press(tile, on) {
    if (tile.pressed === on) return;
    tile.pressed = on;
    tile.button.classList.toggle("pressed", on);
    paint(tile);
  }

  // ---------------------------------------------------------------- the sheet of the author and the literature
  function buildAbout() {
    const title = el("h2", { class: "about-kicker about-title", id: "about-title" });
    const close = el("button", { class: "about-close", type: "button", on: { click: () => dismiss(true) } });
    const authorLabel = el("p", { class: "about-kicker" });
    const authorName = el("p", { class: "about-name" });
    const authorNote = el("p", { class: "about-muted about-note" });
    const link = el("a", { class: "about-link", target: "_blank", rel: "noopener noreferrer" });
    const literatureLabel = el("p", { class: "about-kicker" });
    const bookTitle = el("p", { class: "about-book" });
    const bookAuthors = el("p", { class: "about-text" });
    const bookEdition = el("p", { class: "about-muted" });
    const bookNote = el("p", { class: "about-muted about-book-note" });
    const bookCited = el("p", { class: "about-muted about-cited" });
    const version = el("p", { class: "about-faint" });
    const panel = el("aside", { class: "about-panel", role: "dialog", "aria-modal": "true", "aria-labelledby": "about-title",
                                tabindex: "-1" },
                     el("div", { class: "about-head" }, title, close),
                     el("div", { class: "about-author" }, authorLabel, authorName, authorNote, link),
                     el("hr", { class: "about-rule" }),
                     el("div", { class: "about-literature" }, literatureLabel, bookTitle, bookAuthors, bookEdition, bookNote, bookCited),
                     el("div", { class: "about-spring" }), version);
    const scrim = el("div", { class: "about-scrim" });
    scrim.addEventListener("pointerdown", (event) => { event.preventDefault(); dismiss(true); });   // on the press, as the window
    const layer = el("div", { class: "about", hidden: true }, scrim, panel);
    panel.addEventListener("keydown", (event) => {                   // Tab stays in the sheet
      if (event.key !== "Tab") return;
      const stops = [...panel.querySelectorAll("button, a[href]")].filter((node) => node.offsetParent !== null);
      if (!stops.length) return;
      const first = stops[0], last = stops[stops.length - 1];
      const at = document.activeElement;
      if (event.shiftKey && (at === first || at === panel)) {
        event.preventDefault();
        last.focus();
      } else if (!event.shiftKey && at === last) {
        event.preventDefault();
        first.focus();
      }
    });
    panel.addEventListener("transitionend", (event) => {
      if (event.target === panel && !layer.classList.contains("open")) layer.hidden = true;
    });
    return { layer, panel, title, close, authorLabel, authorName, authorNote, link, literatureLabel, bookTitle, bookAuthors, bookEdition,
             bookNote, bookCited, version, entry: null, timer: 0 };
  }

  function fillAbout(about) {
    const a = parts.about;
    a.title.textContent = about.about_title;
    a.close.textContent = about.about_close_mark;
    a.close.setAttribute("aria-label", about.about_close);
    NF.tip(a.close, about.about_close);
    a.authorLabel.textContent = about.author_label;
    a.authorName.textContent = about.author_name;
    a.authorNote.textContent = about.author_note;
    a.link.textContent = about.author_link;
    a.link.setAttribute("href", about.author_url);
    a.literatureLabel.textContent = about.literature_label;
    a.bookTitle.textContent = about.book_title;
    a.bookTitle.setAttribute("lang", "pt-BR");                     // the book's title is Portuguese in both languages
    a.bookAuthors.textContent = about.book_authors;
    a.bookEdition.textContent = about.book_edition;
    a.bookNote.textContent = about.book_note;
    a.bookCited.textContent = about.book_cited;
    a.version.textContent = about.version;
  }

  function aboutOpen() {
    return !!(parts && parts.about.layer.classList.contains("open"));
  }

  function present() {
    const a = parts.about;
    clearTimeout(a.timer);
    a.layer.hidden = false;
    a.layer.getBoundingClientRect();                                 // the closed place first: the sheet slides from it
    a.layer.classList.add("open");
    parts.aboutButton.classList.add("active");
    parts.aboutButton.setAttribute("aria-expanded", "true");
    a.entry = { close: () => dismiss(true) };
    NF.layers.push(a.entry);
    a.close.focus({ preventScroll: true });
  }

  function dismiss(back, atOnce) {                                   // back to the edge it came from; the focus to the "i"
    const a = parts.about;
    const at = NF.layers.indexOf(a.entry);
    if (at >= 0) NF.layers.splice(at, 1);
    a.entry = null;
    if (!a.layer.classList.contains("open") && a.layer.hidden) return;
    a.layer.classList.remove("open");
    parts.aboutButton.classList.remove("active");
    parts.aboutButton.setAttribute("aria-expanded", "false");
    clearTimeout(a.timer);
    const durations = getComputedStyle(a.panel).transitionDuration.split(",");
    const lasts = Math.max(0, ...durations.map((d) => parseFloat(d) * (d.includes("ms") ? 1 : 1000)));
    if (atOnce || NF.reducedMotion() || !lasts) a.layer.hidden = true;
    else a.timer = setTimeout(() => { if (!a.layer.classList.contains("open")) a.layer.hidden = true; }, lasts + 80);   // or transitionend
    if (back) parts.aboutButton.focus({ preventScroll: true });
  }

  // ---------------------------------------------------------------- the keys of the cover
  document.addEventListener("keydown", (event) => {
    if (!shown || root.hidden || event.defaultPrevented || NF.layers.length) return;
    if (event.altKey || event.ctrlKey || event.metaKey) return;
    const target = event.target;
    if (target && target.closest && target.closest("input, select, textarea, dialog, #apart")) return;
    const digit = tiles.find((tile) => tile.card.digit === event.key);
    if (digit) {
      event.preventDefault();
      NF.ask({ op: "open", chapter: digit.card.chapter, size: null });
      return;
    }
    const move = { ArrowLeft: -1, ArrowUp: -1, ArrowRight: 1, ArrowDown: 1 }[event.key];   // the journey has one direction
    if (!move || event.shiftKey) return;
    const focused = tiles.findIndex((tile) => tile.button === document.activeElement);
    const to = focused < 0 ? lastIndex : focused + move;
    if (to < 0 || to >= tiles.length) return;
    event.preventDefault();
    lastIndex = to;
    tiles[to].button.focus();
    tiles[to].button.scrollIntoView({ block: "nearest" });
  });

  // ---------------------------------------------------------------- the screen
  function show(view) {
    const cover = view.cover;
    if (!cover) return;
    if (!parts) build();
    const arriving = !shown;
    shown = true;
    root.hidden = false;
    fill(cover);
    if (arriving) {
      const at = tiles.findIndex((tile) => tile.card.chapter === cover.last);
      lastIndex = at >= 0 ? at : 0;
      for (const tile of tiles) {                                     // at rest and whole: the cover comes back as it was left
        tile.hovered = tile.ring = false;
        press(tile, false);
        tile.button.classList.remove("lit", "hovered", "ring");
        tile.lit = tile.target = 0;
      }
      if (!entered) enter();
    }
    arrange();
  }

  function enter() {                                                 // the first time: the cards one after the other
    entered = true;
    if (NF.reducedMotion() || NF.phone()) return;
    const stagger = (NF.geometry.cover && NF.geometry.cover.stagger_ms) || 70;
    parts.journey.classList.add("entering");
    tiles.forEach((tile, index) => tile.item.style.setProperty("--delay", stagger * index + "ms"));
    const done = () => parts.journey.classList.remove("entering");
    tiles[tiles.length - 1].item.addEventListener("animationend", done, { once: true });
    setTimeout(done, stagger * tiles.length + 1000);
  }

  function hide() {
    if (!shown) return;
    shown = false;
    if (parts) dismiss(false, true);
    for (const tile of tiles) {
      cancelAnimationFrame(tile.frame);
      tile.frame = 0;
    }
    root.hidden = true;
  }

  NF.screens.cover = { show, hide };
})();
