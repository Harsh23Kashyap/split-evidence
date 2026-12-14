const grid = ["0", "0.001", "0.01", "0.05", "0.1", "0.25", "0.5", "0.9", "1"];
export const methods = ["source_product", "maximum_p", "bonferroni_minimum"];
function gcd(a, b) {
  while (b) [a, b] = [b, a % b];
  return a;
}
function fraction(n, d = 1n) {
  const g = gcd(n, d);
  return { n: n / g, d: d / g };
}
function multiply(a, b) {
  return fraction(a.n * b.n, a.d * b.d);
}
function less(a, b) {
  return a.n * b.d < b.n * a.d;
}
export function parseProbability(input) {
  const text = String(input).trim();
  if (
    text.length > 64 ||
    !/^(?:\d+(?:\.\d*)?|\.\d+)(?:e[+-]?\d+)?$/i.test(text)
  )
    throw Error("Use a decimal probability from 0 through 1.");
  const [mantissa, exp = "0"] = text.toLowerCase().split("e");
  const exponent = Number(exp);
  if (!Number.isInteger(exponent) || Math.abs(exponent) > 60)
    throw Error("Use an exponent from −60 through 60.");
  const parts = mantissa.split(".");
  const places = (parts[1] || "").length - exponent;
  const digits = BigInt(parts.join(""));
  const answer =
    places >= 0
      ? fraction(digits, 10n ** BigInt(places))
      : fraction(digits * 10n ** BigInt(-places));
  if (answer.n > answer.d) throw Error("Every probability must be at most 1.");
  return answer;
}
export function numeric(f) {
  if (!f.n) return 0;
  const a = f.n.toString(),
    b = f.d.toString();
  const k = Math.min(16, a.length),
    l = Math.min(16, b.length);
  return (
    (Number(a.slice(0, k)) / Number(b.slice(0, l))) *
    10 ** (a.length - k - b.length + l)
  );
}
export function exactText(f) {
  return `${f.n}/${f.d}`;
}
export function mergeProbabilities(inputs, alpha = "0.1") {
  if (!Array.isArray(inputs) || inputs.length !== 10)
    throw Error("Enter exactly ten split probabilities.");
  const ps = inputs.map(parseProbability);
  const threshold = parseProbability(alpha);
  if (!threshold.n) throw Error("Use a positive threshold.");
  let remaining = fraction(1n),
    maximum = ps[0],
    minimum = ps[0];
  for (const p of ps) {
    remaining = multiply(remaining, fraction(p.d - p.n, p.d));
    if (less(maximum, p)) maximum = p;
    if (less(p, minimum)) minimum = p;
  }
  const ten = fraction(10n * minimum.n, minimum.d);
  const fractions = {
    source_product: fraction(remaining.d - remaining.n, remaining.d),
    maximum_p: maximum,
    bonferroni_minimum: ten.n > ten.d ? fraction(1n) : ten,
  };
  return {
    inputs: inputs.map(String),
    alpha: String(alpha),
    exact: Object.fromEntries(methods.map((k) => [k, exactText(fractions[k])])),
    values: Object.fromEntries(methods.map((k) => [k, numeric(fractions[k])])),
    below: Object.fromEntries(
      methods.map((k) => [k, less(fractions[k], threshold)]),
    ),
  };
}
function choose(n, k) {
  let answer = 1;
  for (let i = 1; i <= k; i++) answer = (answer * (n - k + i)) / i;
  return Math.round(answer);
}
export function savedGridId(inputs) {
  const indices = inputs.map((x) =>
    grid.findIndex(
      (v) => exactText(parseProbability(v)) === exactText(parseProbability(x)),
    ),
  );
  if (indices.some((x) => x < 0) || indices.length !== 10) return null;
  indices.sort((a, b) => a - b);
  let rank = 0,
    previous = 0;
  indices.forEach((value, i) => {
    for (let v = previous; v < value; v++) rank += choose(9 - i + 8 - v, 9 - i);
    previous = value;
  });
  return rank;
}
export function dependenceInputs(family, power, t) {
  if (
    !["comonotone", "shifted", "alternating"].includes(family) ||
    ![1, 2, 4].includes(power) ||
    !Number.isInteger(t) ||
    t < 0 ||
    t > 999
  )
    throw Error("Invalid saved rank construction.");
  return Array.from({ length: 10 }, (_, i) => {
    const rank =
      family === "comonotone"
        ? t
        : family === "shifted"
          ? (t + 100 * i) % 1000
          : i % 2 === 0
            ? t
            : 999 - t;
    const digits = (BigInt(rank + 1) ** BigInt(power))
      .toString()
      .padStart(3 * power + 1, "0");
    return `${digits.slice(0, -3 * power)}.${digits.slice(-3 * power)}`;
  });
}
export function preprocess(input, mode) {
  if (
    !input.length ||
    input.some((x) => typeof x !== "number" || !Number.isFinite(x))
  )
    throw Error("Use a nonempty finite numeric vector.");
  if (
    ![
      "zero",
      "mean",
      "mean+p-value",
      "clip",
      "randomize",
      "keep",
      "p-value",
    ].includes(mode)
  )
    throw Error("Unknown outlier mode.");
  const n = input.length,
    count = Math.floor(n / 40),
    order = Array.from({ length: n }, (_, i) => i).sort(
      (a, b) => input[a] - input[b] || a - b,
    );
  const low = order.slice(0, count),
    high = count ? order.slice(-count) : [],
    selected = new Set([...low, ...high]);
  let ids = Array.from({ length: n }, (_, i) => i),
    output = [...input];
  if (mode === "randomize") {
    ids = ids.filter((i) => !selected.has(i));
    output = ids.map((i) => input[i]);
  } else if (count && !["keep", "p-value"].includes(mode)) {
    if (mode === "clip") {
      low.forEach((i) => (output[i] = input[low.at(-1)]));
      high.forEach((i) => (output[i] = input[high[0]]));
    } else {
      const replacement =
        mode === "zero" ? 0 : input.reduce((s, x) => s + x, 0) / n;
      selected.forEach((i) => (output[i] = replacement));
    }
  }
  return { values: output, row_ids: ids, tail_count: count };
}
export function jointRemove(matrix) {
  if (
    !matrix.length ||
    !matrix[0].length ||
    matrix.some(
      (row) =>
        row.length !== matrix[0].length || row.some((x) => !Number.isFinite(x)),
    )
  )
    throw Error("Use a nonempty rectangular numeric matrix.");
  const selected = new Set(),
    count = Math.floor(matrix.length / 40);
  for (let column = 0; column < matrix[0].length; column++) {
    const order = matrix
      .map((_, i) => i)
      .sort((a, b) => matrix[a][column] - matrix[b][column] || a - b);
    if (count)
      [...order.slice(0, count), ...order.slice(-count)].forEach((i) =>
        selected.add(i),
      );
  }
  const ids = matrix.map((_, i) => i).filter((i) => !selected.has(i));
  return {
    row_ids: ids,
    values: ids.map((i) => matrix[i]),
    excluded_ids: [...selected].sort((a, b) => a - b),
  };
}
export function normalize(suspect, validation, mode) {
  if (
    ![suspect, validation].every(
      (a) =>
        a.length && a.every((x) => typeof x === "number" && Number.isFinite(x)),
    )
  )
    throw Error("Use nonempty finite vectors.");
  if (!["no", "train", "combined"].includes(mode))
    throw Error("Unknown normalization.");
  const sample = mode === "train" ? suspect : [...suspect, ...validation];
  const mean =
    mode === "no" ? 0 : sample.reduce((a, b) => a + b, 0) / sample.length;
  const std =
    mode === "no"
      ? 1
      : Math.sqrt(
          sample.reduce((s, x) => s + (x - mean) ** 2, 0) / sample.length,
        );
  if (!std) throw Error("Zero reference variance.");
  const transform = (a) =>
    mode === "no" ? [...a] : a.map((x) => (x - mean) / std);
  return {
    reference: {
      mode,
      mean,
      std,
      reference_count: mode === "no" ? 0 : sample.length,
    },
    suspect: transform(suspect),
    validation: transform(validation),
  };
}
