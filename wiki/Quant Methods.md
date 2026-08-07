---
id: quant-methods
type: method-matrix
status: active
updated: 2026-08-07
sources:
  - docs/missions/MISSION_12_GREENFIELD_PROFITABLE_CRYPTO_FUTURES_BOT.md
  - DECISIONS.md
  - artifacts/results
---

# Quant Methods

`USED` means material use in an economic evaluation, not mention, source reading or helper code.

| Status | Methods | Honest scope |
|---|---|---|
| **USED** | descriptive/predictive statistics; bootstrap; walk-forward; panel/cross-sectional models; regularized regression; logistic probability; EVT-style tail summaries; Monte Carlo/bootstrap path risk; capped risk sizing | Mainly evaluation, diagnostics, calibration and risk. Logistic calibration failed F3; use is not success. |
| **PARTIALLY_USED** | first-passage/barrier labels; survival concepts; regime/state features; conformal uncertainty; expected utility/geometric growth; Kelly/capped Kelly; ensembles | Labels or diagnostics were built, but most did not become a validated alpha engine. Geometric return appears in G008, not yet for L035. |
| **NOT_MATERIALLY_USED** | gradient boosting, XGBoost, CatBoost, quantile regression, explicit survival models, state-space/Kalman, HMM/regime switching, mixture models, Bayesian inference, OU, jump diffusion, Lévy, Heston/CIR, Hawkes, conditional Monte Carlo, optimal stopping, stochastic control, temporal ML, deep learning, reinforcement learning | Open opportunity space only where a predeclared economic question and sample size justify it. |
| **REJECTED / NOT_JUSTIFIED** | LLM-as-trader; agent consensus as probability; deep/RL complexity without a strong baseline; stochastic models chosen for appearance | No evidence that complexity alone creates alpha; TradingAgents signal route rejected in D-053. |

## Next legitimate quantitative question

Can a causal, walk-forward model predict a **persistent conditional payoff distribution** whose lower
confidence bound clears symbol/size-specific cost and improves geometric growth, ES and ruin relative
to L035? Candidate tools may include boosting, state probability, survival/first-passage and quantile
loss, but model selection follows the question—not the reverse. Evidence: [[Alpha Memory]], D-061.
