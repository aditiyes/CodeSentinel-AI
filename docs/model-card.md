# Risk assessment model card

## Current status

There is no supervised machine-learning model in this release. No training dataset, model artifact, validation metrics, or calibrated probability is claimed.

## Current assessment

The application combines transparent thresholds for AST-derived code metrics into a 0–100 heuristic score. It assigns LOW (0–39), MEDIUM (40–69), and HIGH (70–100) bands and lists metric signals that crossed thresholds.

## Intended use and limitations

Use the score to prioritize human review of Python files. Do not interpret it as a confirmed defect, probability, causal explanation, or substitute for tests, static analysis, and code review. The thresholds have not been benchmarked against labeled defect data and may not generalize across projects or programming styles.

## Work needed before an ML model

Select a redistributable defect dataset with documented labels and compatible features; split by project or time to reduce leakage; compare suitable classifiers; report class balance, precision, recall, F1, ROC-AUC, PR-AUC, and a confusion matrix; retain a reproducible training pipeline; and document the evaluated model before enabling model-backed output.
