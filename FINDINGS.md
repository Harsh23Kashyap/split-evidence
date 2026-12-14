# Keep the evidence pipeline inspectable

This is a source-bound software and statistical diagnostic related to Maini, Jia, Papernot and Dziedzic's *LLM Dataset Inference: Did you train on my dataset?* It executes two selected native NumPy functions and one isolated native call statement, then checks authored fixtures and exact probability constructions. It does not run a language model, reproduce the paper's Pythia experiments, determine dataset membership or establish legal ownership.

The protocol was frozen at e2b8ee5 before implementation. The actual first execution was c135e5e. The original source file at upstream 6f25d41 is unchanged and MIT attributed; the precise isolation scope is recorded in results/source-isolation.json.

## A zero-sized tail is not the same as no slice

With a 5%total removal fraction, the intended per-tail count is floor(n/40). For small arrays that count is zero, but the native expression `sorted_ids[-0:]` selects the entire index array. The consequences depend on the optional mode: zero/mean replacement can modify every value, deletion can remove every row, and clipping can index an empty lower tail.

The complete 420-fixture grid includes 35deliberately empty fixtures, with repeated pattern labels for the same empty input. They are case configurations, not420distinct datasets or a prevalence estimate.

| Nonempty fixture comparison | Count |
|---|---:|
| Both implementations return a vector |355|
| Different output multisets within those355 |98|
| Native clipping exceptions on nonempty inputs |30|
| Additional native clipping exceptions on empty fixtures |5|

The 98value/length differences comprise zero 28,mean 20,mean+p-value 20 and randomize 30. Keep/p-value controls show no differences. Empty-vector refusals, clipping exceptions and returned-value mismatches remain separate; we do not combine them into a repair success rate. The guarded operator returns values with original row IDs, uses a deterministic tie rule and makes a zero-sized tail an unchanged copy. These fixtures do not show that a paper experiment using larger preprocessing arrays failed; array length is not the paper's final t-test query budget.

## Equal column lengths do not preserve row identity

The optional per-feature deletion path can remove different original rows from different columns and then restack the surviving values. Both columns can have equal length while a resulting row mixes observations.

| Authored input rows | Native stacked rows | Mixed native rows | Joint-mask rows | Mixed joint rows |
|---:|---:|---:|---:|---:|
|40|38|22|36|0|
|41|39|31|37|0|
|80|76|66|72|0|
|100|96|60|92|0|
|1000|950|924|902|0|

These are five deterministic matrices with invertible row encodings. Joint deletion removes the union of selected IDs and keeps complete rows. It retains fewer rows, so its result is not an equivalent predictive algorithm. The stronger simple no-trimming control also preserves all 1261 original rows without mixed identities. We claim an inspectable data-handling extension, not improved membership inference. The tested optional path is not evidence that the paper's selected final-score trimming corrupted its results.

## Normalization needs a declared reference

All 60normalization cases and six fitting-reference cases passed their independent Decimal oracles. Five constant-reference normalized cases are explicitly refused by the extension; zero variance is not silently replaced by a meaningful-looking score. The native main call does not forward the parsed normalization argument, so its effective mode is train even when a differently named output directory is requested. Some outputs coincide numerically across modes, which does not establish that the argument was honored.

A separate stored fitting reference stays unchanged when held-out inputs move. This access-boundary check does not establish false-positive calibration or identify an error in a published numerical result. It makes the reference's provenance visible.

## Repeated evidence can be much more conservative than it looks

The paper's exact Equation2 is P=1−product(1−p_i). For any valid probability vector, P≥max(p_i). The diagnostic checks every one of 43758nondecreasing10-tuples from a fixed nine-value grid, plus 9000authored dependence/alternative cases and eight numerical stresses. Maximum-p and Bonferroni-minimum controls are established methods with different purposes, not new algorithms.

At a strict 0.1 threshold in the comonotone discrete-uniform null construction, the product formula rejects 10/1000 cases, maximum-p 99/1000, and Bonferroni-minimum 9/1000. All are at or below the nominal level in the tested null constructions. The result describes how conservativeness depends on the chosen evidence rule; it does not validate component p-values produced by a learned/trimmed score pipeline.

Under the authored comonotone fourth-power alternative, rejection counts are 319, 562 and 316respectively. Under the shifted fourth-power alternative they are 0, 0 and 1000. Thus maximum-p is not universally the strongest power control, and a favorable single construction cannot establish a generally better inference method. These are exact finite constructions, not observed LLM detection rates or simulations requiring confidence intervals.

All eight tiny-probability stresses expose cancellation in our literal binary64 translation of the equation at the frozen relative/absolute stress tolerance. The stable log1p/expm1 implementation agrees with the rational oracle. This is not a measured defect in an acquired author aggregation function: no such function was acquired. The equation itself remains mathematically exact.

## Validation and limits

The first independent checker passed. A documented coverage follow-up checked every literal-formula value against an absolute rounding envelope and verified the actual invalid-merger payloads. The first checker is preserved byte-for-byte in executed/, with original hashes mapped by SOURCE_EXECUTION.json. The enhanced check does not rewrite the first scientific outputs or relax the separate stricter stress comparisons. Its maximum literal absolute error was 5.87e−16; all 52,766 stable-merger cases and exact decisions passed.

All nine scientific bodies reproduced byte-for-byte in an isolated fresh run on the recorded local runtime, followed by another complete independent check. Timing, gzip container timestamps and execution metadata are excluded from scientific equality. Cross-platform bit identity is not assumed; the default source sort does not promise stable identity ordering at tied values.

The practical application is a review desk for preprocessing, row identity and repeated-test decisions, with the full source-bound fixture and a portable review export. It cannot certify IID/private-validation/loss-access assumptions, turn a low p-value into a membership probability, or prove that a model used a dataset. Source figures, model results and authors' conclusions remain attributed to the paper.
