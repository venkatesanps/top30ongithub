# Sources (checked 2026-12-16)

The skill's text and code are original. The ideas come from:

- Galileo, *Mastering LLM as a Judge* (e-book, galileo.ai, Mastering GenAI series): scoring approaches (single
  output, pairwise, reference-based), the bias catalogue (nepotism, fallacy oversight, authority,
  beauty, verbosity, positional, attention), validation with precision/recall, AUROC and Cohen's
  kappa, and mitigations (multiple judges, both orders, claim extraction, repeated runs).
- Chip Huyen, *AI Engineering* (O'Reilly, 2024), chapter 3 "Evaluation Methodology": AI as a
  judge, its limitations (inconsistency, criteria ambiguity, cost, biases), what models can act
  as judges, comparative evaluation.
- Avi Chawla and Akshay Pachaar, *AI Engineering* (Daily Dose of Data Science, 2025 edition),
  "LLM Evaluation" chapter.
- Kappa bands follow Landis and Koch (1977), "The Measurement of Observer Agreement for
  Categorical Data", *Biometrics* 33(1).

Rules of thumb in SKILL.md (kappa 0.6 for dashboards, 0.8 for gates, 30-100 labels) are this
kit's working defaults, not figures from the sources.
