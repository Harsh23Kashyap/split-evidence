# Source review — Pratyush Maini

The selected22-page preprint, arXiv2406.06443v1, was read through the introduction, related attacks, operational assumptions, dataset inference, experimental analysis, limitations, references and Appendices A–C. All11figures were inspected in rendered source pages2,7,8,9,15,16,18–22, because extracted figure labels contain corrupt font glyphs. This is reading, not reproduction of the paper's model results.

A later24-page NeurIPS2024 version was acquired from the official proceedings. Its noncorrupt prose was token-compared with the fully read preprint; every changed prose block and the added checklist were reviewed. The later version explicitly calls Equation2 a Sidak-method-based conservative aggregator and adds Blakesley2009/Šidák1967 citations, clarifies Pile deduplication, expands acknowledgements/references and adds the checklist. The final-version figures have not been separately rendered/audited; the preprint's11figures were. Do not describe this as a complete independent visual audit of the final version. Source hashes and exact prose differences remain private acquisition evidence.

## Interpretation

Dataset inference aggregates weak per-example signals rather than guaranteeing individual membership inference. Its key assumptions are IID suspect/validation distributions, a genuinely unseen validation set, and access to the suspect model's loss. The learned score uses separate fitting and held-out splits. It treats overlapping repeated split tests as dependent; Equation2 is1−product(1−p_i). The stated t-test direction is lower scores for suspected training examples. Distinguishing a dataset's scores is not a legal finding, proof of copyright ownership, or permission to contact a model provider.

The paper reports its own20-Pile-domain/Pythia experiments, not ours. It studies52features and1000training updates, multiple model scales and query budgets, and preprocessing ablations with false-positive controls. Its descriptive claims are not evidence that an arbitrary shifted or correlated user's data meet the assumptions.

## Selected implementation reading

Official repository commit6f25d41f133c94b1272341f11224ae6f628c7b5e was inventoried:22blobs,2,207,311bytes. Eleven selected files were acquired and read to EOF, totaling743newline-terminated lines:README,LICENSE,di.py,linear_di.py,analysis.py,correction_script.py,transform.py,results_reader.py,selected_features.py,utils.py,requirements.txt. The MIT license credits Pratyush Maini. Other tree files, including metrics.py, dataloader.py, scripts and notebook, are not yet read. Nothing from this repository was executed or installed.

Static observations to verify prospectively, not measured results:

- remove_outliers uses negative-zero slicing when floor(n*0.05/2)=0. The behavior can differ by outlier mode; small-size edge cases need actual native execution before calling this a demonstrated defect.
- normalize_and_stack supports no/train/combined normalization, but main currently calls it without the parsed normalization argument. Main also preprocesses full per-group feature arrays before its fitting/held-out split. These are code-path observations; their effects on calibrated inference are not established.
- Constant-feature standardization, row alignment when deleting per-feature outliers, final-score trimming, and repeated testing warrant source-bound diagnostics. None establishes that the reported paper results are false.
- prepare_model has model-loading branches requiring separate source/installation review before any execution. No large model should load alongside the existing Mert run.

A focused later-work search located further inference/calibration discussions; no comprehensive later-literature review or novelty claim is made. Before freezing a study, finish the relevant aggregation/metrics/notebook source review, determine whether released per-example score evidence exists, and distinguish a native preprocessing diagnostic from a full LLM reproduction.

## Extended code review

Read the additional metrics.py, dataloader.py, data_creator.py and all five acquired shell scripts to EOF. The notebook's complete402-line source/markdown projection was read; saved execution outputs/plots were inventoried but not independently audited or treated as our results. No scripts, source model-loader calls, package installs or notebook cells were executed. Source launchers require external cluster paths/GPU resources; those requirements are not a local successful reproduction. The original notebooks and source files remain unchanged.

Hugging Face metadata for the linked dataset at27bdb27a53e1cf219ecc5759cf8b3b4f0de8dab3 lists42files:README,attributes and40train/validation parquet shards across20domains. No per-example model-score cache was observed in those filenames or the22-blob GitHub tree. No raw data was downloaded. This focused observation does not prove no released scores exist elsewhere. A full model reproduction would require independent data/license review and actual forward passes; neither is complete.

The notebook prepares fitting and held-out batches with separate normalizations, while the linear CLI normalizes the full feature arrays before splitting. The native metrics extractor removes empty/zero token-loss rows without returning original row indices. These are additional static hypotheses to verify with source-bound fixtures. They do not establish empirical paper errors or a general improvement. No scientific protocol or outcome has been frozen/produced yet.
