/*
 * Numerical Fundamentals, the web version: the cover's six drawings (NF.drawings), one per chapter in the cover's order.
 *
 * The cover stands before Python has started, so these few numbers are computed here and not by the course's cores:
 * tests/test_web_drawings.py runs this file in Node and compares every number with the cores in Python.
 *
 * A drawing is {still, held(at, across), compute(setting), shapes(numbers)}:
 *   still     its setting when nobody holds it;
 *   held      the setting a pointer asks for: `at` = [x, y] in the drawing's own coordinates, `across` = its place over
 *             the panel's width, 0 to 1; a setting is kept within what the drawing can show;
 *   compute   the numbers of a setting: what the method gives, nothing about the screen;
 *   shapes    those numbers as shapes, in units of the box BOX.
 * draw(svg, index, pointer) draws one; pointer = {x, y, across} (x, y in units of the box) or null.
 *
 * The colours say one thing each (style.css): white (.hand) is where the hand acts, cyan (.follows, .answer) is what
 * answers, slate (.given) is what is given, .area is an area. The box is always whole in its panel; the lines go on past
 * it, to the panel's edges.
 */
"use strict";
(() => {
  const NF = window.NF;
  const BOX = [400, 200];
  const SVG = "http://www.w3.org/2000/svg";
  const kept = (value, least, most) => Math.min(most, Math.max(least, value));
  const sum = (values) => values.reduce((total, value) => total + value, 0);
  const samples = (f, a, b, n) => Array.from({ length: n + 1 }, (_, i) => a + (b - a) * i / n).map((x) => [x, f(x)]);

  // ---------------------------------------------------------------- shapes
  function shape(tag, name, attrs) {
    const node = document.createElementNS(SVG, tag);
    node.setAttribute("class", name);
    for (const [key, value] of Object.entries(attrs)) node.setAttribute(key, String(value));
    return node;
  }
  const said = (points) => points.map(([x, y]) => `${x.toFixed(2)} ${y.toFixed(2)}`).join("L");
  const line = (name, points) => shape("path", name, { d: "M" + said(points) });
  const area = (points) => shape("path", "area", { d: "M" + said(points) + "Z" });
  const dot = (name, [x, y]) => shape("path", "dot " + name, { d: `M${x.toFixed(2)} ${y.toFixed(2)}h0.01` });   // a round cap: the same size at any scale
  const ring = (at) => [dot("answer", at), dot("answer-hole", at)];

  // the drawing's coordinates to the box's, and back: x to x0 + x sx, y to y0 - y sy
  const plane = (x0, sx, y0, sy) => ({ to: ([x, y]) => [x0 + x * sx, y0 - y * sy], from: ([x, y]) => [(x - x0) / sx, (y0 - y) / sy] });

  // ---------------------------------------------------------------- the six
  const lines = {                                                    // x + y/2 = b and x/2 + y = 3/2: the hand moves the first
    plane: plane(105, 95, 195, 95),
    still: { b: 1.5, y: 0.36 },
    held: ([x, y]) => ({ b: kept(x + 0.5 * y, 0.65, 2.35), y: kept(y, 0.05, 1.95) }),
    compute({ b, y }) {
      const m = 0.5;                                                 // E2 <- E2 - m E1
      const crossing = (1.5 - m * b) / (1 - m * 0.5);
      return { crossing: [b - 0.5 * crossing, crossing], hand: [b - 0.5 * y, y], first: [[b + 5, -10], [b - 5, 10]],
               second: [[-10, 6.5], [12, -4.5]] };
    },
    shapes({ crossing, hand, first, second }, to) {
      return [line("given", second.map(to)), line("given", first.map(to)), ...ring(to(crossing)), dot("hand", to(hand))];
    },
  };

  const cubic = (x) => x ** 3 - 2 * x - 5;
  const newton = {                                                   // Newton on x^3 - 2x - 5 = 0: the hand moves the first guess
    plane: plane(-133, 150, 150, 5.4),
    still: { start: 1.3 },
    held: ([x]) => ({ start: kept(x, 1.25, 3.25) }),
    compute({ start }) {
      const iterates = [start];
      for (let k = 0; k < 5; k++) {
        const x = iterates[k];
        iterates.push(x - cubic(x) / (3 * x * x - 2));
      }
      return { iterates, values: iterates.map(cubic) };
    },
    shapes({ iterates, values }, to) {
      const steps = iterates.slice(0, -1);
      return [line("axis", [[-9, 0], [12, 0]].map(to)), line("given", samples(cubic, -2, 5, 280).map(to)),
              ...steps.map((x, k) => line("drop", [[x, 0], [x, values[k]]].map(to))),
              ...steps.map((x, k) => line("follows", [[x, values[k]], [iterates[k + 1], 0]].map(to))),
              ...ring(to([iterates[iterates.length - 1], 0])), dot("hand", to([iterates[0], values[0]]))];
    },
  };

  const DATA = [0.1, 0.3, 0.5, 0.7, 0.9].map((x) => [x, x * x]);
  const fit = {                                                      // the line of least squares: the hand lifts the nearest point
    plane: plane(50, 300, 175, 165),
    still: { points: DATA },
    held([x, y]) {
      const nearest = DATA.reduce((best, point, i) => (Math.abs(point[0] - x) < Math.abs(DATA[best][0] - x) ? i : best), 0);
      return { points: DATA.map((point, i) => (i === nearest ? [point[0], kept(y, 0, 1)] : point)) };
    },
    compute({ points }) {                                            // the normal equations of a + b x
      const n = points.length, xs = points.map(([x]) => x), ys = points.map(([, y]) => y);
      const sx = sum(xs), sy = sum(ys), sxx = sum(xs.map((x) => x * x)), sxy = sum(points.map(([x, y]) => x * y));
      const b = (n * sxy - sx * sy) / (n * sxx - sx * sx), a = (sy - b * sx) / n;
      return { points, a, b, residuals: points.map(([x, y]) => y - (a + b * x)) };
    },
    shapes({ points, a, b, residuals }, to) {                        // each side is its residual, on the one scale of y
      const squares = points.map(([x, y], i) => {
        const [left, top] = to([x, Math.max(y, y - residuals[i])]), side = Math.abs(to([x, y])[1] - to([x, y - residuals[i]])[1]);
        return area([[left, top], [left + side, top], [left + side, top + side], [left, top + side]]);
      });
      return [...squares, line("follows", [[-3, a - 3 * b], [4, a + 4 * b]].map(to)), ...points.map((point) => dot("hand", to(point)))];
    },
  };

  const runge = (x) => 1 / (1 + 25 * x * x);
  const polynomial = {                                               // the polynomial by five points: the hand moves the inner two
    plane: plane(200, 185, 140, 105),
    still: { inner: 0.5 },
    held: ([x]) => ({ inner: kept(Math.abs(x), 0.25, 0.85) }),
    compute({ inner }) {
      const nodes = [-1, -inner, 0, inner, 1], values = nodes.map(runge);
      const p = (x) => sum(nodes.map((xi, i) => nodes.reduce((l, xj, j) => (i === j ? l : l * (x - xj) / (xi - xj)), values[i])));   // Lagrange
      return { nodes, values, curve: samples(p, -1, 1, 160) };
    },
    shapes({ nodes, values, curve }, to) {
      return [line("given", samples(runge, -4, 4, 640).map(to)), line("follows", curve.map(to)),
              ...nodes.map((x, i) => dot(i % 2 ? "hand" : "datum", to([x, values[i]])))];
    },
  };

  const bell = (x) => 0.35 + 2.4 * Math.exp(-((x - 0.62) ** 2) / 0.07);
  const trapezoids = {                                               // the trapezoids on [0, 1]: the hand sets how many
    plane: plane(70, 260, 185, 58),
    still: { n: 4 },
    held: (at, across) => ({ n: Math.round(kept(1 + 11 * across, 1, 12)) }),
    compute({ n }) {
      const points = samples(bell, 0, 1, n);
      return { points, area: sum(points.slice(1).map(([x, y], i) => (x - points[i][0]) * (y + points[i][1]) / 2)) };
    },
    shapes({ points }, to) {
      return [...points.slice(1).map(([x, y], i) => area([[points[i][0], 0], points[i], [x, y], [x, 0]].map(to))),
              line("axis", [[-6, 0], [7, 0]].map(to)), line("given", samples(bell, -3, 4, 560).map(to)),
              ...points.map((point) => dot("hand small", to(point)))];
    },
  };

  const euler = {                                                    // Euler on y' = -2y, y(0) = 1: the hand sets the step
    plane: plane(58, 140, 170, 132),
    still: { h: 0.3 },
    held: (at, across) => ({ h: kept(0.08 + 0.49 * across, 0.08, 0.57) }),
    compute({ h }) {
      const steps = [[0, 1]];
      for (let n = 0; n * h < 6; n++) {
        const y = steps[n][1];
        steps.push([(n + 1) * h, y + h * (-2 * y)]);
      }
      return { steps };
    },
    shapes({ steps }, to) {
      return [line("axis", [[-6, 0], [10, 0]].map(to)), line("given", samples((t) => Math.exp(-2 * t), 0, 6, 240).map(to)),
              line("follows", steps.map(to)), dot("datum", to(steps[0])), dot("hand", to(steps[1]))];
    },
  };

  const drawings = [lines, newton, fit, polynomial, trapezoids, euler];

  function draw(svg, index, pointer) {
    const drawing = drawings[index];
    const setting = pointer ? drawing.held(drawing.plane.from([pointer.x, pointer.y]), pointer.across) : drawing.still;
    svg.replaceChildren(...drawing.shapes(drawing.compute(setting), drawing.plane.to));
  }

  function sheet() {                                                 // an empty drawing: decorative, the panel names the chapter
    const svg = shape("svg", "drawing", { viewBox: `0 0 ${BOX[0]} ${BOX[1]}`, preserveAspectRatio: "xMidYMid meet" });
    svg.setAttribute("aria-hidden", "true");
    return svg;
  }

  NF.drawings = { all: drawings, draw, sheet };
})();
