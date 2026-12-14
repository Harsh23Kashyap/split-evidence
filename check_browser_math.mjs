import assert from "node:assert/strict";
import fs from "node:fs";
import zlib from "node:zlib";
import {
  mergeProbabilities,
  savedGridId,
  dependenceInputs,
  preprocess,
  jointRemove,
  normalize,
  methods,
} from "./site/math.mjs";
const read = (name) =>
  JSON.parse(
    name.endsWith(".gz")
      ? zlib.gunzipSync(fs.readFileSync(name))
      : fs.readFileSync(name, "utf8"),
  );
const data = read("site/study.json");
for (const [key, name] of [
  ["scalar", "scalar.json.gz"],
  ["rows", "rows.json"],
  ["normalization", "normalization.json"],
  ["fitting", "fitting.json"],
  ["summary", "summary.json"],
  ["isolation", "source-isolation.json"],
])
  assert.deepEqual(data[key], read(`results/${name}`));
assert.deepEqual(
  data.calibration,
  read("independent-check-coverage.json").exact_rejection_counts,
);
const near = (actual, expected) =>
  assert.ok(
    Number.isFinite(actual) &&
      Math.abs(actual - expected) <=
        Math.max(1e-40, 1e-12 * Math.abs(expected)),
    `${actual} versus ${expected}`,
  );
for (const row of data.scalar) {
  if (row.guarded.state === "exception")
    assert.throws(() => preprocess(row.input, row.mode));
  else assert.deepEqual(preprocess(row.input, row.mode), row.guarded.output);
}
for (const row of data.rows)
  assert.deepEqual(jointRemove(row.input), row.joint);
for (const row of data.normalization) {
  if (row.guarded.state === "exception")
    assert.throws(() => normalize(row.suspect, row.validation, row.mode));
  else {
    const output = normalize(row.suspect, row.validation, row.mode),
      expected = row.guarded.output;
    assert.equal(output.reference.mode, expected.reference.mode);
    assert.equal(
      output.reference.reference_count,
      expected.reference.reference_count,
    );
    near(output.reference.mean, expected.reference.mean);
    near(output.reference.std, expected.reference.std);
    for (const key of ["suspect", "validation"])
      output[key].forEach((value, i) => near(value, expected[key][i]));
  }
}
const mergers = read("results/mergers.json.gz");
let values = 0,
  decisions = 0,
  gridIds = 0;
for (const row of mergers) {
  const inputs =
    row.kind === "stress"
      ? row.pattern === "equal"
        ? Array(10).fill(row.probability)
        : [row.probability, ...Array(9).fill("0")]
      : row.kind === "dependence"
        ? dependenceInputs(row.family, row.power, row.t)
        : row.probabilities.map(String);
  if (row.kind === "grid") {
    assert.equal(savedGridId(inputs), row.id);
    gridIds++;
  }
  for (const [i, alpha] of ["0.01", "0.05", "0.1"].entries()) {
    const result = mergeProbabilities(inputs, alpha);
    for (const key of methods) {
      near(result.values[key], row.scores[key]);
      values++;
      assert.equal(
        result.below[key],
        row.rejections[key][i],
        `${row.id}/${alpha}/${key}`,
      );
      decisions++;
    }
  }
}
const invalid = [
  [],
  Array(9).fill(".1"),
  Array(11).fill(".1"),
  ["-.1", ...Array(9).fill(".1")],
  ["1.1", ...Array(9).fill(".1")],
  ["NaN", ...Array(9).fill(".1")],
  ["Infinity", ...Array(9).fill(".1")],
  ["x", ...Array(9).fill(".1")],
];
for (const inputs of invalid) assert.throws(() => mergeProbabilities(inputs));
console.log(
  JSON.stringify({
    state: "passed",
    scalar: 420,
    normalization: 60,
    rows: 5,
    fitting_projection: 6,
    merger_cases: mergers.length,
    numerical_values: values,
    exact_decisions: decisions,
    canonical_grid_ids: gridIds,
    invalid_merger_guards: 8,
    scope:
      "Full native fixture projection and shipped browser arithmetic; source/independent scientific oracles are separate",
  }),
);
