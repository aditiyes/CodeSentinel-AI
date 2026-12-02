# Demo video script (3–5 minutes)

Record this only after the deployed application has been tested. Show the real application and actual output; do not describe the heuristic score as a trained ML prediction.

## Introduction (20–30 seconds)

“CodeSentinel AI is a Python code-quality analysis demo. It extracts software metrics and uses transparent rules to highlight files that may deserve closer review. Its risk score is not a confirmed bug or a trained model prediction.”

## Suggested recording sequence

1. Open the landing page and explain the problem: complexity and maintainability signals can be difficult to compare during review.
2. Briefly show the technology and architecture: FastAPI, Python AST, Radon, Jinja templates, and a Render deployment.
3. Upload a small `.py` file with a few functions, branches, and a nested condition. Do not upload private code.
4. Walk through the file count, risk-band distribution, complexity, maintainability, and the factors listed under “Why this score?”
5. Expand recommendations and explain that they are metric-based guidance, not automatically verified fixes.
6. Download the CSV and open it to show the exported metrics.
7. Point out the demonstration-mode disclaimer and explain that no validated labeled dataset or trained model is included in this release.
8. End by showing the live URL and `/healthz` response, if deployment has been completed and verified.

## Conclusion

“This first release prioritizes safe parsing and transparent measurements. A validated defect-prediction model would require a compatible, licensed dataset and project-aware evaluation before it should be presented as machine learning.”
