import {
  mergeProbabilities,
  savedGridId,
  dependenceInputs,
  methods,
} from "./math.mjs";
const el = (id) => document.getElementById(id);
const names = {
  source_product: "Equation 2 · Product",
  maximum_p: "Maximum p · All-split agreement",
  bonferroni_minimum: "Bonferroni · Any-split evidence",
};
const colors = {
  source_product: "var(--violet)",
  maximum_p: "var(--green)",
  bonferroni_minimum: "var(--rust)",
};
const s = {
  view: "merger",
  steps: { merger: 0, preprocess: 0, identity: 2 },
  scalarStart: 0,
  rowStart: 0,
  zoom: false,
  inputsSource: "illustrative preset",
};
let data,
  timer = null,
  merged = null;
const fmt = (x) =>
  typeof x !== "number"
    ? "—"
    : x === 0
      ? "0"
      : Math.abs(x) < 0.0001
        ? x.toExponential(4)
        : Number(x.toPrecision(6)).toString();
const node = (tag, value, className) => {
  const n = document.createElement(tag);
  if (value !== undefined) n.textContent = value;
  if (className) n.className = className;
  return n;
};
function add(svg, tag, attrs, value) {
  const n = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, v);
  if (value !== undefined) n.textContent = value;
  svg.append(n);
  return n;
}
function frame(id, height) {
  const svg = el(id),
    width = matchMedia("(max-width:600px)").matches ? 350 : 760;
  svg.replaceChildren();
  svg.setAttribute("viewBox", `0 0 ${width} ${height}`);
  return { svg, width };
}
function table(target, headings, rows, bad = () => false) {
  const t = node("table"),
    head = node("thead"),
    h = node("tr"),
    body = node("tbody");
  headings.forEach((text) => {
    const th = node("th", text);
    th.scope = "col";
    h.append(th);
  });
  head.append(h);
  rows.forEach((row, i) => {
    const tr = node("tr");
    row.forEach((v, j) =>
      tr.append(node("td", v, bad(i, j) ? "mismatch" : "")),
    );
    body.append(tr);
  });
  t.append(head, body);
  el(target).replaceChildren(t);
}
function stop() {
  clearTimeout(timer);
  timer = null;
  el("play").textContent = "Play trace";
}
function inputs() {
  return Array.from({ length: 10 }, (_, i) => el(`prob-${i}`).value);
}
function scalarCase() {
  return data.scalar.find(
    (r) =>
      r.n === Number(el("length").value) &&
      r.pattern === el("pattern").value &&
      r.mode === el("mode").value,
  );
}
function normalizationCase() {
  return data.normalization.find(
    (r) =>
      r.n === Number(el("norm-length").value) &&
      r.pattern === el("norm-pattern").value &&
      r.mode === el("norm-mode").value,
  );
}
function identityCase() {
  return data.rows.find((r) => r.n === Number(el("row-count").value));
}
function renderMerger() {
  try {
    merged = mergeProbabilities(inputs(), el("alpha").value);
    el("probability-error").textContent = "";
    el("merger-results").hidden = false;
    for (let i = 0; i < 10; i++) {
      el(`prob-${i}`).removeAttribute("aria-invalid");
      el(`prob-${i}`).parentElement.classList.toggle(
        "active",
        s.steps.merger === i + 1,
      );
    }
    const { svg, width } = frame("merger-chart", 310),
      span = width - 30,
      alpha = Number(el("alpha").value);
    const readout = [];
    methods.forEach((key, i) => {
      const top = 16 + i * 98,
        v = merged.values[key];
      add(
        svg,
        "text",
        { x: 15, y: top + 15, fill: colors[key], "font-size": 14 },
        names[key],
      );
      add(svg, "line", {
        x1: 15,
        y1: top + 43,
        x2: width - 15,
        y2: top + 43,
        stroke: "var(--line)",
      });
      add(svg, "rect", {
        x: 15,
        y: top + 32,
        width: Math.max(0, span * v),
        height: 22,
        fill: colors[key],
        opacity: 0.8,
      });
      add(svg, "line", {
        x1: 15 + span * alpha,
        y1: top + 25,
        x2: 15 + span * alpha,
        y2: top + 61,
        stroke: "var(--ink)",
        "stroke-width": 2,
        "stroke-dasharray": "3 3",
      });
      add(
        svg,
        "text",
        { x: 15, y: top + 80, fill: "var(--ink)", "font-size": 14 },
        `p = ${fmt(v)} · ${merged.below[key] ? "below" : "not below"} α`,
      );
      const article = node("article");
      article.style.borderColor = colors[key];
      article.append(
        node("h4", names[key]),
        node("strong", fmt(v)),
        node(
          "p",
          merged.below[key]
            ? "Below the selected threshold."
            : "Not below the selected threshold.",
        ),
      );
      readout.push(article);
    });
    el("merger-readout").replaceChildren(...readout);
    const id = savedGridId(inputs());
    el("exact-values").textContent = JSON.stringify(
      {
        exact_fraction_values: merged.exact,
        strict_threshold: merged.alpha,
        canonical_sorted_saved_grid_id: id,
        interpretation:
          id === null
            ? "Custom mathematical review; not a saved-grid model output."
            : "Matches this saved probability multiset, irrespective of input ordering.",
        scope:
          "Assumed-valid component p-values; no membership or ownership verdict.",
      },
      null,
      2,
    );
  } catch (error) {
    merged = null;
    stop();
    el("probability-error").textContent = error.message;
    el("merger-results").hidden = true;
    for (let i = 0; i < 10; i++) {
      try {
        mergeProbabilities(Array(10).fill(el(`prob-${i}`).value));
        el(`prob-${i}`).removeAttribute("aria-invalid");
      } catch {
        el(`prob-${i}`).setAttribute("aria-invalid", "true");
      }
    }
  }
  renderCalibration();
}
function renderCalibration() {
  const family = el("family").value,
    power = Number(el("power").value),
    selected = data.calibration.filter(
      (r) => r.family === family && r.power === power,
    );
  el("dependence-context").textContent =
    power === 1
      ? "Discrete-uniform null construction: every component has the same superuniform marginal. This does not validate real model scores."
      : `Authored power-${power} alternative. These smaller probabilities are constructed, not observed model detection results.`;
  const max = s.zoom
    ? Math.max(
        0.1,
        Math.ceil(
          Math.max(...selected.flatMap((r) => r.counts_at_alpha_001_005_01)) /
            100,
        ) / 10,
      )
    : 1;
  const { svg, width } = frame("calibration-chart", 300),
    left = 55,
    right = width - 25,
    top = 30,
    bottom = 244;
  for (const fraction of [0, 0.5, 1]) {
    const y = bottom - fraction * (bottom - top);
    add(svg, "line", {
      x1: left,
      y1: y,
      x2: right,
      y2: y,
      stroke: "var(--line)",
      opacity: 0.5,
    });
    add(
      svg,
      "text",
      {
        x: left - 8,
        y: y + 5,
        "text-anchor": "end",
        fill: "var(--muted)",
        "font-size": 12,
      },
      `${fmt(fraction * max * 100)}%`,
    );
  }
  ["1%", "5%", "10%"].forEach((label, i) =>
    add(
      svg,
      "text",
      {
        x: left + ((right - left) * i) / 2,
        y: 270,
        "text-anchor": "middle",
        fill: "var(--ink)",
        "font-size": 13,
      },
      label,
    ),
  );
  for (const row of selected) {
    const points = row.counts_at_alpha_001_005_01.map((count, i) => [
      left + ((right - left) * i) / 2,
      bottom - (count / 1000 / max) * (bottom - top),
    ]);
    add(svg, "polyline", {
      points: points.map((p) => p.join(",")).join(" "),
      fill: "none",
      stroke: colors[row.method],
      "stroke-width": 2.5,
      "stroke-dasharray":
        row.method === "maximum_p"
          ? "6 3"
          : row.method === "bonferroni_minimum"
            ? "2 4"
            : "none",
    });
    points.forEach(([x, y]) =>
      add(svg, "circle", { cx: x, cy: y, r: 4, fill: colors[row.method] }),
    );
  }
  add(
    svg,
    "text",
    { x: left, y: 18, fill: "var(--muted)", "font-size": 12 },
    `Exact rejection fraction · vertical range 0–${max * 100}%`,
  );
  table(
    "calibration-values",
    ["Method", "p < 0.01", "p < 0.05", "p < 0.10"],
    methods.map((key) => {
      const row = selected.find((r) => r.method === key);
      return [
        names[key],
        ...row.counts_at_alpha_001_005_01.map((x) => `${x}/1000`),
      ];
    }),
  );
  el("rank-label").textContent = `${el("rank").value} of 999`;
}
function renderScalar() {
  const row = scalarCase(),
    guard = row.guarded,
    original = row.native;
  const a = original.state === "returned" ? original.output : [],
    b = guard.state === "returned" ? guard.output.values : [],
    size = Math.max(row.input.length, a.length, b.length),
    maximumStart = Math.max(0, Math.floor((size - 1) / 8) * 8);
  s.scalarStart = Math.min(s.scalarStart, maximumStart);
  const start = s.scalarStart,
    end = Math.min(size, start + 8);
  el("scalar-status").textContent =
    `Saved fixture ${row.id + 1} of 420 · per-tail count floor(${row.n}/40) = ${Math.floor(row.n / 40)}. ${row.scalar_multiset_matches_guarded === null ? "Return/refusal states shown separately." : row.scalar_multiset_matches_guarded ? "Returned scalar multisets agree." : "Returned scalar multisets differ."}`;
  const cards = [
    ["Native selected function", original, a],
    ["Guarded contract", guard, b],
  ].map(([title, result, output]) => {
    const item = node("article");
    item.append(
      node("h4", title),
      node(
        "p",
        result.state === "exception"
          ? `${result.type}: ${result.message}`
          : `Returned ${output.length} values.`,
      ),
    );
    if (result.warnings.length)
      item.append(
        node(
          "p",
          `${result.warnings.length} saved warning(s); read the full fixture below.`,
        ),
      );
    return item;
  });
  el("scalar-outcomes").replaceChildren(...cards);
  const { svg, width } = frame("scalar-chart", 280),
    all = [...row.input, ...a, ...b];
  if (!all.length)
    add(
      svg,
      "text",
      { x: 20, y: 90, fill: "var(--ink)", "font-size": 16 },
      "Empty fixture · no values to plot.",
    );
  else {
    let lo = Math.min(...all),
      hi = Math.max(...all);
    const pad = Math.max(1, (hi - lo) * 0.12);
    lo -= pad;
    hi += pad;
    const x = (i) =>
        35 + ((width - 70) * (i - start)) / Math.max(1, end - start - 1),
      y = (v) => 225 - (180 * (v - lo)) / (hi - lo);
    for (const [values, color, offset] of [
      [row.input, "var(--muted)", -3],
      [a, "var(--violet)", 0],
      [b, "var(--green)", 3],
    ]) {
      const points = [];
      for (let i = start; i < end && i < values.length; i++) {
        points.push(`${x(i) + offset},${y(values[i])}`);
        add(svg, "circle", {
          cx: x(i) + offset,
          cy: y(values[i]),
          r: 4,
          fill: color,
        });
      }
      if (points.length > 1)
        add(svg, "polyline", {
          points: points.join(" "),
          fill: "none",
          stroke: color,
          "stroke-width": 1.5,
        });
    }
    add(
      svg,
      "text",
      { x: 15, y: 20, fill: "var(--muted)", "font-size": 12 },
      "Input: gray · native: violet · guarded: green",
    );
    add(
      svg,
      "text",
      { x: 20, y: 255, fill: "var(--muted)", "font-size": 12 },
      `Output positions ${start}–${end - 1} · values ${fmt(lo)} to ${fmt(hi)}`,
    );
  }
  const rows = [];
  for (let i = start; i < end; i++)
    rows.push([
      i,
      fmt(row.input[i]),
      fmt(a[i]),
      fmt(b[i]),
      guard.state === "returned" ? (guard.output.row_ids[i] ?? "—") : "—",
    ]);
  table(
    "scalar-table",
    [
      "Output index",
      "Input value",
      "Native value",
      "Guarded value",
      "Guarded row ID",
    ],
    rows,
  );
  el("scalar-window").textContent = size
    ? `${start + 1}–${end} of ${size} positions`
    : "No positions";
  el("scalar-prev").disabled = start === 0;
  el("scalar-next").disabled = start >= maximumStart;
  el("scalar-position").max = maximumStart;
  el("scalar-position").value = start;
  el("scalar-position").disabled = maximumStart === 0;
  el("scalar-full").textContent = JSON.stringify(row, null, 2);
  renderNormalization();
}
function renderNormalization() {
  const row = normalizationCase();
  const guarded = row.guarded;
  const format = (v) =>
    v && typeof v === "object" && "nonfinite" in v
      ? { nan: "NaN", inf: "+∞", "-inf": "−∞" }[v.nonfinite] || v.nonfinite
      : typeof v === "number"
        ? Number(v.toPrecision(7)).toString()
        : "—";
  el("norm-status").textContent =
    `Saved normalization ${row.id + 1} of 60 · requested ${row.mode}; native main effective mode train. Guarded result: ${guarded.state === "exception" ? guarded.message : "finite values with an explicit reference"}.`;
  const rows = [];
  for (const [group, key] of [
    [0, "suspect"],
    [1, "validation"],
  ]) {
    for (let i = 0; i < Math.min(3, row.n); i++) {
      rows.push([
        `${key} ${i}`,
        format(row.native_direct.output?.[group]?.[i]?.[0]),
        format(row.native_main_call.output?.[group]?.[i]?.[0]),
        guarded.state === "exception"
          ? "refused"
          : format(guarded.output[key][i]),
      ]);
    }
  }
  table(
    "norm-table",
    ["First positions", "Native requested", "Native main (train)", "Guarded"],
    rows,
  );
  const reference = guarded.output?.reference;
  el("norm-reference").textContent = reference
    ? `Reference: mean ${format(reference.mean)}, standard deviation ${format(reference.std)}, ${reference.reference_count} values. Showing up to three positions from each group; complete arrays below.`
    : "The guarded operation refused this fixture. Complete native values and the refusal are available below.";
  el("norm-values").textContent = JSON.stringify(row, null, 2);
  el("fit-values").textContent = JSON.stringify(data.fitting, null, 2);
}
function renderIdentity() {
  const row = identityCase(),
    stage = s.steps.identity,
    native = row.native_matrix;
  const ids =
    stage === 3
      ? row.joint.row_ids
      : stage === 2
        ? native.map((pair) => [
            pair[0],
            ((((pair[1] - 17) * inverse(73, row.n)) % row.n) + row.n) % row.n,
          ])
        : row.input.map((_, i) => i);
  const total = ids.length,
    maxStart = Math.max(0, Math.floor((total - 1) / 12) * 12);
  s.rowStart = Math.min(s.rowStart, maxStart);
  const start = s.rowStart,
    end = Math.min(total, start + 12);
  const labels = [
    "Original rows / no-trimming control",
    "Separate tail selection",
    "Native per-feature restacking",
    "Joint-mask alternative",
  ];
  el("identity-status").textContent =
    `${labels[stage]} · ${total} displayed-path rows. Native: ${row.native_mixed_rows.length}/${native.length} mixed; joint: 0/${row.joint.row_ids.length}; no trimming: 0/${row.n}.`;
  document
    .querySelectorAll("[data-row-stage]")
    .forEach((button) =>
      button.setAttribute(
        "aria-pressed",
        String(Number(button.dataset.rowStage) === stage),
      ),
    );
  const { svg, width } = frame("identity-chart", 430),
    left = 55,
    right = width - 55;
  add(
    svg,
    "text",
    {
      x: left,
      y: 25,
      "text-anchor": "middle",
      fill: "var(--muted)",
      "font-size": 12,
    },
    "Column 0 ID",
  );
  add(
    svg,
    "text",
    {
      x: right,
      y: 25,
      "text-anchor": "middle",
      fill: "var(--muted)",
      "font-size": 12,
    },
    "Column 1 ID",
  );
  const excluded = [0, 1].map((column) => {
    const order = row.input
        .map((_, i) => i)
        .sort((a, b) => row.input[a][column] - row.input[b][column]),
      r = Math.floor(row.n / 40);
    return new Set([...order.slice(0, r), ...order.slice(-r)]);
  });
  const tabular = [];
  for (let i = start; i < end; i++) {
    const [a, b] = stage === 2 ? ids[i] : [ids[i], ids[i]],
      y = 48 + (i - start) * 30,
      mixed = a !== b;
    const color = mixed ? "var(--rust)" : "var(--green)";
    add(svg, "path", {
      d: `M${left + 24},${y} C${width * 0.4},${y + (mixed ? 10 : 0)} ${width * 0.6},${y - (mixed ? 10 : 0)} ${right - 24},${y}`,
      fill: "none",
      stroke: color,
      "stroke-width": mixed ? 2.5 : 1.5,
    });
    [a, b].forEach((id, column) => {
      const selected = stage === 1 && excluded[column].has(id),
        x = column ? right : left;
      add(svg, "rect", {
        x: x - 23,
        y: y - 11,
        width: 46,
        height: 23,
        fill: selected ? "var(--rust)" : "var(--white)",
        stroke: color,
      });
      add(
        svg,
        "text",
        {
          x,
          y: y + 5,
          "text-anchor": "middle",
          fill: selected ? "var(--paper)" : "var(--ink)",
          "font-size": 13,
        },
        id,
      );
    });
    tabular.push([i, a, b, mixed ? "MIXED" : "same row"]);
  }
  table(
    "row-table",
    ["Output position", "Column 0 row ID", "Column 1 row ID", "Identity"],
    tabular,
    (i, j) => j === 3 && tabular[i][3] === "MIXED",
  );
  el("row-window").textContent = `${start + 1}–${end} of ${total} rows`;
  el("row-position").max = maxStart;
  el("row-position").value = start;
  el("row-position").disabled = maxStart === 0;
  el("row-prev").disabled = start === 0;
  el("row-next").disabled = start >= maxStart;
  el("identity-comparisons").replaceChildren(
    ...[
      [
        "Native",
        `${row.native_mixed_rows.length} mixed`,
        `${native.length} rows retained`,
      ],
      ["Joint mask", "0 mixed", `${row.joint.row_ids.length} rows retained`],
      ["No trimming", "0 mixed", `${row.n} rows retained`],
    ].map(([name, number, detail]) => {
      const a = node("article");
      a.append(node("h4", name), node("strong", number), node("p", detail));
      return a;
    }),
  );
  el("identity-full").textContent = JSON.stringify(row, null, 2);
}
function inverse(a, n) {
  for (let k = 1; k < n; k++) if ((a * k) % n === 1) return k;
  throw Error("Missing invertible row encoding.");
}
function stepText() {
  if (s.view === "merger")
    return s.steps.merger === 0
      ? "Ready · the chart always compares the complete ten-split vector."
      : `${s.steps.merger}/10 · reading split ${s.steps.merger}. All reported mergers still use all ten inputs.`;
  if (s.view === "preprocess")
    return `${s.steps.preprocess + 1}/3 · ${["Compute the per-tail count floor(n/40).", "Inspect what the unchanged native slice returned.", "Compare the guarded contract and original row IDs."][s.steps.preprocess]}`;
  return `${s.steps.identity + 1}/4 · ${["Original observations; the no-trimming control preserves every row.", "Each feature chooses its own extreme row IDs.", "Equal-length columns can restack different observations.", "The joint mask keeps complete rows, with a different retained budget."][s.steps.identity]}`;
}
function render() {
  if (!data) return;
  if (s.view === "merger") renderMerger();
  if (s.view === "preprocess") renderScalar();
  if (s.view === "identity") renderIdentity();
  el("step").textContent = stepText();
  const valid = s.view !== "merger" || Boolean(merged);
  el("export").disabled = !valid;
  el("next").disabled = !valid;
  el("play").disabled = !valid;
}
function advance() {
  s.steps[s.view] =
    (s.steps[s.view] + 1) %
    (s.view === "merger" ? 11 : s.view === "identity" ? 4 : 3);
  if (s.view === "identity") s.rowStart = 0;
  render();
}
function update() {
  stop();
  render();
}
for (let i = 0; i < 10; i++) {
  const label = node("label", `Split ${String(i + 1).padStart(2, "0")}`),
    input = node("input");
  input.id = `prob-${i}`;
  input.value = "0.05";
  input.inputMode = "decimal";
  input.maxLength = 64;
  input.setAttribute("aria-label", `Split ${i + 1} p-value`);
  input.addEventListener("input", () => {
    s.inputsSource = "edited mathematical inputs";
    s.steps.merger = 0;
    update();
  });
  label.append(input);
  el("probabilities").append(label);
}
document.querySelectorAll("[data-view]").forEach((button) =>
  button.addEventListener("click", () => {
    stop();
    s.view = button.dataset.view;
    document
      .querySelectorAll("[data-view]")
      .forEach((b) => b.setAttribute("aria-pressed", String(b === button)));
    for (const view of ["merger", "preprocess", "identity"])
      el(`${view}-panel`).hidden = view !== s.view;
    render();
  }),
);
document.querySelectorAll("[data-preset]").forEach((button) =>
  button.addEventListener("click", () => {
    const preset = button.dataset.preset,
      ps =
        preset === "steady"
          ? Array(10).fill("0.05")
          : preset === "small"
            ? ["0.001", ...Array(9).fill("0.5")]
            : [...Array(9).fill("0.001"), "0.9"];
    ps.forEach((p, i) => (el(`prob-${i}`).value = p));
    s.inputsSource = `illustrative ${preset} preset`;
    s.steps.merger = 0;
    update();
  }),
);
for (const id of [
  "alpha",
  "length",
  "pattern",
  "mode",
  "norm-length",
  "norm-pattern",
  "norm-mode",
  "row-count",
  "family",
  "power",
])
  el(id).addEventListener("change", () => {
    s.scalarStart = s.rowStart = 0;
    update();
  });
el("rank").addEventListener("input", () => {
  stop();
  el("rank-label").textContent = `${el("rank").value} of 999`;
});
el("load-rank").addEventListener("click", () => {
  const ps = dependenceInputs(
    el("family").value,
    Number(el("power").value),
    Number(el("rank").value),
  );
  ps.forEach((p, i) => (el(`prob-${i}`).value = p));
  s.inputsSource = "selected authored rank construction";
  s.steps.merger = 0;
  update();
});
el("zoom").addEventListener("click", () => {
  s.zoom = !s.zoom;
  el("zoom").setAttribute("aria-pressed", String(s.zoom));
  el("zoom").textContent = s.zoom
    ? "Restore 0–100% scale"
    : "Zoom vertical scale";
  update();
});
for (const [id, key, delta] of [
  ["scalar-prev", "scalarStart", -8],
  ["scalar-next", "scalarStart", 8],
  ["row-prev", "rowStart", -12],
  ["row-next", "rowStart", 12],
])
  el(id).addEventListener("click", () => {
    s[key] = Math.max(0, s[key] + delta);
    update();
  });
for (const [id, key] of [
  ["scalar-position", "scalarStart"],
  ["row-position", "rowStart"],
]) {
  el(id).addEventListener("input", () => {
    stop();
    s[key] = Number(el(id).value);
    update();
  });
}
document.querySelectorAll("[data-row-stage]").forEach((button) =>
  button.addEventListener("click", () => {
    s.steps.identity = Number(button.dataset.rowStage);
    s.rowStart = 0;
    update();
  }),
);
el("next").addEventListener("click", () => {
  stop();
  advance();
});
el("play").addEventListener("click", () => {
  if (timer) {
    stop();
    return;
  }
  if (matchMedia("(prefers-reduced-motion:reduce)").matches) {
    advance();
    return;
  }
  s.steps[s.view] = 0;
  render();
  el("play").textContent = "Stop trace";
  function tick() {
    const last = s.view === "merger" ? 10 : s.view === "identity" ? 3 : 2;
    if (s.steps[s.view] >= last) {
      stop();
      return;
    }
    advance();
    timer = setTimeout(tick, 800);
  }
  timer = setTimeout(tick, 800);
});
el("theme").addEventListener("click", () => {
  const dark = document.body.classList.toggle("dark");
  el("theme").textContent = dark ? "Light view" : "Dark view";
  el("theme").setAttribute("aria-pressed", String(dark));
});
document.addEventListener("visibilitychange", () => {
  if (document.hidden) stop();
});
new IntersectionObserver(
  (entries) => {
    if (!entries[0].isIntersecting) stop();
  },
  { threshold: 0 },
).observe(el("desk"));
window.addEventListener("resize", update);
el("export").addEventListener("click", () => {
  if (!data || (s.view === "merger" && !merged)) return;
  const review = {
    application: "Split Evidence",
    workspace: s.view,
    scope: data.meta.scope,
    original_execution_commit: data.meta.original_execution_commit,
    source_isolation: data.isolation,
  };
  if (s.view === "merger")
    Object.assign(review, {
      computed_on_device: true,
      inputs_source: s.inputsSource,
      exact_mathematical_review: merged,
      canonical_sorted_saved_grid_id: savedGridId(inputs()),
      construction_panel: {
        family: el("family").value,
        power: Number(el("power").value),
        rank: Number(el("rank").value),
        note: "Separate authored construction; edited inputs need not be its selected vector.",
      },
      component_p_validity_verified: false,
    });
  if (s.view === "preprocess")
    Object.assign(review, {
      complete_scalar_fixture: scalarCase(),
      complete_normalization_fixture: normalizationCase(),
      fitting_reference_fixtures: data.fitting,
    });
  if (s.view === "identity")
    Object.assign(review, {
      complete_row_fixture: identityCase(),
      displayed_stage: s.steps.identity,
    });
  const url = URL.createObjectURL(
      new Blob([JSON.stringify(review, null, 2) + "\n"], {
        type: "application/json",
      }),
    ),
    a = node("a");
  a.href = url;
  a.download = "split-evidence-review.json";
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
});
async function load() {
  stop();
  el("load-state").textContent = "Loading the checked fixtures…";
  el("retry").hidden = true;
  el("ready").hidden = true;
  el("export").disabled = true;
  try {
    const response = await fetch("study.json", { cache: "no-store" });
    if (!response.ok) throw Error(`HTTP ${response.status}`);
    const value = await response.json();
    if (
      value.scalar?.length !== 420 ||
      value.rows?.length !== 5 ||
      value.normalization?.length !== 60 ||
      value.fitting?.length !== 6 ||
      value.calibration?.length !== 27 ||
      value.meta?.state !== "independently_checked"
    )
      throw Error("Unexpected study projection");
    data = value;
    el("ready").hidden = false;
    el("load-state").textContent =
      "Complete native fixtures and exact decision diagnostics · independently checked.";
    render();
  } catch (error) {
    data = null;
    el("load-state").textContent =
      `Could not load the saved study (${error.message}). Retry when the file is available.`;
    el("retry").hidden = false;
  }
}
el("retry").addEventListener("click", load);
load();
